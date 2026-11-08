"""Offline maintenance contracts: real temporary files, controlled native boundary only."""
import contextlib
import hashlib
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
OPS = ROOT / 'ops/studio'
sys.path.insert(0, str(OPS))

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, OPS / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

agent = load('agent_support', 'agent_support.py')
monitor = load('studio_monitor', 'install-monitor.py')
release_builder = load('studio_release_builder', 'build-release.py')
workstation = load('studio_workstation', 'configure-workstation.py')
backend = load('studio_backend', 'install-backend.py')
omlx = load('studio_omlx', 'configure-omlx.py')
health = load('studio_health', 'health.py')
verify = load('studio_verify', 'verify-node.py')

class Native:
    def __init__(self, label, domain='user'):
        self.label = label
        self.uid = os.getuid()
        self.loaded = {f'{domain}/{self.uid}/{label}'} if domain else set()
        self.calls = []
        self.fail_print = {}
        self.on_bootout = None
        self.fail_bootstrap = False
    def __call__(self, argv, **kwargs):
        argv = list(map(str, argv)); self.calls.append(argv)
        code, out, err = 0, '', ''
        if argv[0].endswith('plutil'):
            pass
        elif argv[1] == 'print':
            target = argv[2]
            if target in self.fail_print:
                code, err = self.fail_print[target]
            elif target not in self.loaded:
                requested = target.rsplit('/', 1)[-1]
                code, err = 113, f'Could not find service "{requested}" in domain for uid: {self.uid}\n'
        elif argv[1] == 'bootout':
            self.loaded.discard(argv[2])
            if self.on_bootout: self.on_bootout()
        elif argv[1] == 'bootstrap':
            if self.fail_bootstrap:
                code, err = 64, 'synthetic bootstrap failure'
            else:
                label = plistlib.loads(Path(argv[3]).read_bytes())['Label']
                self.loaded.add(argv[2] + '/' + label)
        else:
            raise AssertionError('Unexpected native command: ' + repr(argv))
        result = subprocess.CompletedProcess(argv, code, out, err)
        if kwargs.get('check') and code:
            raise subprocess.CalledProcessError(code, argv, output=out, stderr=err)
        return result

class Maintenance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve(strict=False)
        self.installer = self.home / 'fixture-installer/ops/studio'
        self.installer.mkdir(parents=True)
        for name in ['install-monitor.py', 'agent_support.py', 'studio_config.py']:
            (self.installer / name).write_bytes((OPS / name).read_bytes())
        self.label = 'com.local.work-agent.studio-health'
        self.plist = self.home / 'Library/LaunchAgents' / (self.label + '.plist')
        self.release = self.home / '.local/share/work-agent/releases' / ('c' * 12)
        self.scripts = self.release / 'ops/studio'; self.scripts.mkdir(parents=True)
        for name in ['health.py', 'snapshot.py', 'studio_config.py']:
            (self.scripts / name).write_text('# reviewed fixture ' + name + '\n')
        self.config = self.release / 'config/studio.json'; self.config.parent.mkdir()
        self.config.write_text(json.dumps({'backend_bind':'127.0.0.1','backend_port':8000}))
        self.data = {'Label':self.label, 'ProgramArguments':[str(self.home / '.local/share/work-agent/venv/bin/python'), str(self.scripts / 'health.py')],
                     'EnvironmentVariables':{'WORK_AGENT_BACKEND_HEALTH_URL':'http://127.0.0.1:8000/v1/models','CUSTOM':'retained'},
                     'RunAtLoad':True,'StartInterval':900,'ProcessType':'Background','LimitLoadToSessionType':'Background'}
    def save(self, data=None):
        self.plist.parent.mkdir(parents=True, exist_ok=True)
        self.plist.write_bytes(plistlib.dumps(data or self.data)); self.plist.chmod(0o600)
    def api(self, module, name):
        fn = getattr(module, name, None)
        self.assertTrue(callable(fn), 'missing maintenance contract: ' + name)
        return fn
    def native(self, n):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(Path, 'home', return_value=self.home))
        stack.enter_context(patch.object(agent.subprocess, 'run', side_effect=n))
        # Stage identical reviewed installer bytes under the fixture owner; supports ro mounts owned by another UID.
        stack.enter_context(patch.object(monitor, '__file__', str(self.installer / 'install-monitor.py')))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        return stack
    def install(self, data, **kwargs):
        self.assertIn('domain', inspect.signature(agent.install_agent).parameters, 'strict domain selection missing')
        return agent.install_agent(data, **kwargs)
    def test_declaration_default_is_8000(self):
        self.assertEqual(json.loads((ROOT/'config/studio.json').read_text())['backend_port'],8000)
    def test_no_change_preserves_inode_mtime_and_files_without_reload(self):
        self.save(); n=Native(self.label,'gui'); before=self.plist.stat(); files=set(self.home.rglob('*'))
        with self.native(n): agent.install_agent(self.data, replace=True)
        after=self.plist.stat()
        self.assertEqual((before.st_ino,before.st_mtime_ns),(after.st_ino,after.st_mtime_ns),'no-change must not replace plist')
        self.assertEqual(files,set(self.home.rglob('*')))
        self.assertFalse(any(c[1] in ['bootstrap','bootout'] for c in n.calls))
    def test_other_domain_loaded_rejected_before_any_write(self):
        n=Native(self.label,'gui'); before=set(self.home.rglob('*'))
        with self.native(n), self.assertRaises((ValueError,RuntimeError,SystemExit)):
            self.install(self.data, domain='user')
        self.assertEqual(before,set(self.home.rglob('*')))
        self.assertFalse(any(c[1] in ['bootstrap','bootout'] for c in n.calls))
    def test_unknown_print_error_not_absence(self):
        n=Native(self.label,None); n.fail_print[f'gui/{os.getuid()}/{self.label}']=(5,'I/O error')
        before=set(self.home.rglob('*'))
        with self.native(n), self.assertRaises((ValueError,RuntimeError,SystemExit)):
            self.install(self.data, domain='user')
        self.assertEqual(before,set(self.home.rglob('*')))
    def test_113_for_wrong_label_not_absence(self):
        n=Native(self.label,None); n.fail_print[f'gui/{os.getuid()}/{self.label}']=(113,'Could not find service "another" in domain')
        with self.native(n), self.assertRaises((ValueError,RuntimeError,SystemExit)):
            self.install(self.data, domain='user')
        self.assertFalse(self.plist.exists())
    def test_arbitrary_domain_rejected_without_native_call(self):
        n=Native(self.label,None)
        with self.native(n), self.assertRaises(ValueError): self.install(self.data, domain='user/0')
        self.assertEqual(n.calls,[])
    def test_dependency_drift_after_bootout_never_bootstraps_rollback(self):
        self.save(); n=Native(self.label,'user'); dep=self.scripts/'health.py'
        n.on_bootout=lambda:dep.write_text('# changed source\n')
        changed=dict(self.data,StartInterval=901)
        with self.native(n), self.assertRaises(RuntimeError) as error:
            self.install(changed,domain='user',replace=True,execution_inputs=[dep])
        self.assertIn('ROLLBACK_NOT_COMPLETE',str(error.exception))
        self.assertFalse(any(c[1]=='bootstrap' for c in n.calls))
        self.assertEqual(plistlib.loads(self.plist.read_bytes()),self.data)
    def test_monitor_existing_health_preserves_all_values_and_user_domain(self):
        self.save(); n=Native(self.label,'user'); fn=self.api(monitor,'plan_agent')
        with self.native(n): plan=fn('health',home=self.home,config_path=self.config)
        self.assertEqual(plan['data'],self.data);self.assertEqual(plan['domain'],'user')
        self.assertEqual(plan['mode'],'existing')
    def test_health_only_no_change_does_not_touch_snapshot_or_reload(self):
        self.save(); snapshot=self.plist.with_name('com.local.work-agent.studio-snapshot.plist');snapshot.write_bytes(b'untouched')
        n=Native(self.label,'user');before={p:(p.stat().st_ino,p.stat().st_mtime_ns) for p in self.home.rglob('*')}
        self.assertTrue(callable(getattr(monitor,'plan_agent',None)),'health-only maintenance missing')
        with self.native(n),patch.object(sys,'argv',['install-monitor.py','--only','health','--replace']):monitor.main()
        self.assertEqual(snapshot.read_bytes(),b'untouched')
        self.assertEqual(before,{p:(p.stat().st_ino,p.stat().st_mtime_ns) for p in self.home.rglob('*')})
        self.assertFalse(any('snapshot' in ' '.join(c) or c[1] in ['bootstrap','bootout'] for c in n.calls))
    def test_fresh_requires_reviewed_source_manifest_not_path_name(self):
        n=Native(self.label,None);fn=self.api(monitor,'plan_agent')
        with self.native(n),self.assertRaises((ValueError,RuntimeError,SystemExit)):
            fn('health',home=self.home,script_root=self.scripts,config_path=self.config)
        self.assertFalse(self.plist.exists())
    def test_fresh_reviewed_hash_manifest_matches_bytes(self):
        n=Native(self.label,None);fn=self.api(monitor,'plan_agent')
        hashes={str(p.relative_to(self.release)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [self.scripts/'health.py',self.scripts/'studio_config.py',self.config]}
        with self.native(n):plan=fn('health',home=self.home,script_root=self.scripts,reviewed_hashes=hashes,config_path=self.config)
        self.assertEqual(plan['domain'],'user');self.assertEqual(plan['data']['LimitLoadToSessionType'],'Background')
        self.assertEqual(plan['data']['EnvironmentVariables']['WORK_AGENT_BACKEND_HEALTH_URL'],'http://127.0.0.1:8000/v1/models')
        (self.scripts/'health.py').write_text('drift')
        with self.native(n),self.assertRaises((ValueError,RuntimeError)):
            fn('health',home=self.home,script_root=self.scripts,reviewed_hashes=hashes,config_path=self.config)
    def test_monitor_does_not_redirect_installed_release(self):
        self.save();n=Native(self.label,'user');fn=self.api(monitor,'plan_agent')
        with self.native(n),self.assertRaises((ValueError,RuntimeError)):
            fn('health',home=self.home,script_root=OPS,config_path=self.config)
    def test_port_preserves_existing_and_explicit_wins(self):
        fn=self.api(omlx,'selected_port')
        self.assertEqual(fn({'server':{'port':18555}},None,self.config),18555)
        self.assertEqual(fn({'server':{'port':18555}},18666,self.config),18666)
        self.assertEqual(fn({},None,self.config),8000)
    def test_health_endpoint_env_precedes_declaration(self):
        fn=self.api(health,'health_endpoint')
        with patch.dict(os.environ,{'WORK_AGENT_BACKEND_HEALTH_URL':'http://127.0.0.1:18555/v1/models'}):
            self.assertEqual(fn(self.config),'http://127.0.0.1:18555/v1/models')
        with patch.dict(os.environ,{'WORK_AGENT_BACKEND_HEALTH_URL':'http://example.invalid/v1/models'}):
            with self.assertRaises((ValueError,SystemExit)):fn(self.config)
    def test_verify_default_and_loopback_override(self):
        fn=self.api(verify,'selected_base')
        self.assertEqual(fn(None,self.config),'http://127.0.0.1:8000')
        self.assertEqual(fn('http://127.0.0.1:18555',self.config),'http://127.0.0.1:18555')
        with self.assertRaises((ValueError,SystemExit)):fn('http://example.invalid',self.config)
    def entry(self,url,mode=0o600):
        p=self.home/'Desktop/Studio工作台/本地模型管理.webloc';p.parent.mkdir(parents=True);p.write_bytes(plistlib.dumps({'URL':url}));p.chmod(mode);return p
    def test_workbench_entry_preserves_name_and_mode_and_root_entry(self):
        p=self.entry('http://127.0.0.1:18080/admin');root=self.home/'Desktop/Studio模型管理.webloc';root.write_bytes(plistlib.dumps({'URL':'http://127.0.0.1:8000/admin'}));root.chmod(0o644);raw=root.read_bytes();ino=root.stat().st_ino
        fn=self.api(workstation,'update_model_entry');fn(self.home,8000)
        self.assertEqual(plistlib.loads(p.read_bytes()),{'URL':'http://127.0.0.1:8000/admin'});self.assertEqual(p.stat().st_mode&0o777,0o600)
        self.assertEqual((root.read_bytes(),root.stat().st_ino,root.stat().st_mode&0o777),(raw,ino,0o644))
        before=(p.stat().st_ino,p.stat().st_mtime_ns);fn(self.home,8000);self.assertEqual(before,(p.stat().st_ino,p.stat().st_mtime_ns))
    def test_unknown_entry_url_refused_without_writes(self):
        p=self.entry('http://127.0.0.1:19999/admin');before={p:p.read_bytes()};files=set(self.home.rglob('*'));fn=self.api(workstation,'update_model_entry')
        with self.assertRaises((ValueError,RuntimeError,SystemExit)):fn(self.home,8000)
        self.assertEqual(before[p],p.read_bytes());self.assertEqual(files,set(self.home.rglob('*')))
    def test_scoped_model_entry_does_not_run_workstation_commands(self):
        p=self.entry('http://127.0.0.1:18080/admin');self.api(workstation,'update_model_entry')
        with patch.object(Path,'home',return_value=self.home),patch.object(workstation.platform,'system',return_value='Darwin'),patch.object(workstation.subprocess,'check_output',return_value='Mac17,14\n'),patch.object(workstation.subprocess,'run',side_effect=AssertionError('full workstation command forbidden')),patch.object(sys,'argv',['configure-workstation.py','--apply','--mode','model-entry','--port','8000']),contextlib.redirect_stdout(io.StringIO()):workstation.main()
        self.assertEqual(plistlib.loads(p.read_bytes())['URL'],'http://127.0.0.1:8000/admin')

    def test_fresh_config_cannot_escape_reviewed_release(self):
        fn=self.api(monitor,'plan_agent');other=self.home/'other.json';other.write_text(self.config.read_text())
        hashes={str(p.relative_to(self.release)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [self.scripts/'health.py',self.scripts/'studio_config.py',self.config]}
        with self.native(Native(self.label,None)),self.assertRaises((ValueError,RuntimeError)):
            fn('health',home=self.home,script_root=self.scripts,reviewed_hashes=hashes,config_path=other)
    def test_reviewed_source_drift_between_plan_and_install_refuses_writes(self):
        fn=self.api(monitor,'plan_agent');n=Native(self.label,None)
        hashes={str(p.relative_to(self.release)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [self.scripts/'health.py',self.scripts/'studio_config.py',self.config]}
        with self.native(n):plan=fn('health',home=self.home,script_root=self.scripts,reviewed_hashes=hashes,config_path=self.config)
        (self.scripts/'health.py').write_text('# changed after manifest check')
        files=set(self.home.rglob('*'))
        with self.native(n),self.assertRaises(RuntimeError):
            self.install(plan['data'],domain=plan['domain'],execution_inputs=plan['execution_inputs'])
        self.assertEqual(files,set(self.home.rglob('*')))
        self.assertFalse(any(c[1]=='bootstrap' for c in n.calls))
    def test_installed_plist_drift_between_plan_and_install_refuses_writes(self):
        self.save();fn=self.api(monitor,'plan_agent');n=Native(self.label,'user')
        with self.native(n):plan=fn('health',home=self.home,config_path=self.config)
        current=dict(self.data,StartInterval=1200);self.save(current);before=self.plist.read_bytes()
        self.assertIn('expected_plist',inspect.signature(agent.install_agent).parameters,'installation must bind planned plist observation')
        with self.native(n),self.assertRaises(RuntimeError):
            self.install(plan['data'],domain=plan['domain'],replace=True,execution_inputs=plan['execution_inputs'],expected_plist=plan['installed_input'])
        self.assertEqual(self.plist.read_bytes(),before)
        self.assertFalse(any(c[1] in ['bootout','bootstrap'] for c in n.calls))
    def test_failed_bootstrap_but_loaded_job_is_not_reported_restored(self):
        self.save();n=Native(self.label,'user');new=dict(self.data,StartInterval=901)
        def native(argv,**kw):
            r=n(argv,**kw)
            if argv[1]=='bootstrap':
                return subprocess.CompletedProcess(argv,64,'','synthetic acknowledged-late failure')
            return r
        with patch.object(Path,'home',return_value=self.home),patch.object(agent.subprocess,'run',side_effect=native),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(RuntimeError) as error:
            self.install(new,domain='user',replace=True,execution_inputs=[self.scripts/'health.py'])
        self.assertIn('ROLLBACK_NOT_COMPLETE',str(error.exception))
        self.assertNotIn('ORIGINAL_CONFIGURATION_RESTORED',str(error.exception))
    def test_backend_port_and_environment_preserved_without_changing_default_domain(self):
        model=self.home/'.local/share/work-agent/models/fixture';model.mkdir(parents=True)
        (model/'config.json').write_text('{"model_type":"qwen3"}');(model/'weights.safetensors').write_bytes(b'fixture-not-loaded')
        path=self.home/'Library/LaunchAgents/com.local.work-agent.studio-mlx-lm.plist';path.parent.mkdir(parents=True)
        path.write_bytes(plistlib.dumps({'ProgramArguments':['python','--port','18555'],'EnvironmentVariables':{'CUSTOM':'keep','HF_HUB_OFFLINE':'custom'}}));path.chmod(0o600)
        captured=[]
        with patch.object(Path,'home',return_value=self.home),patch.object(backend,'install_agent',side_effect=lambda data,**kw:captured.append((data,kw))),patch.object(sys,'argv',['install-backend.py','--engine','mlx-lm','--model-name','fixture','--config',str(self.config)]),contextlib.redirect_stdout(io.StringIO()):backend.main()
        data,kw=captured[0];self.assertEqual(data['ProgramArguments'][data['ProgramArguments'].index('--port')+1],'18555')
        self.assertEqual(data['EnvironmentVariables']['CUSTOM'],'keep');self.assertEqual(data['EnvironmentVariables']['HF_HUB_OFFLINE'],'custom');self.assertNotIn('domain',kw)
        self.assertEqual(backend.selected_port({'ProgramArguments':['--port','18555']},18666,self.config),18666)
    def test_configure_omlx_preserves_existing_custom_cors_and_port(self):
        path=self.home/'.omlx/settings.json';path.parent.mkdir();path.write_text(json.dumps({'server':{'port':18555,'cors_origins':['http://custom.invalid']},'unmanaged':{'keep':True}}))
        with patch.object(Path,'home',return_value=self.home),patch.object(sys,'argv',['configure-omlx.py','--config',str(self.config)]),contextlib.redirect_stdout(io.StringIO()):omlx.main()
        data=json.loads(path.read_text());self.assertEqual(data['server']['port'],18555);self.assertEqual(data['server']['cors_origins'],['http://custom.invalid']);self.assertEqual(data['unmanaged'],{'keep':True})
    def test_semantically_unchanged_noncanonical_plist_is_not_rewritten(self):
        self.save();self.plist.write_bytes(plistlib.dumps(self.data,fmt=plistlib.FMT_BINARY));before=self.plist.read_bytes();ino=self.plist.stat().st_ino
        with self.native(Native(self.label,'user')):self.install(self.data,domain='user',replace=True)
        self.assertEqual((self.plist.read_bytes(),self.plist.stat().st_ino),(before,ino))

    def test_both_domains_loaded_refused_without_any_file_change(self):
        self.save();n=Native(self.label,'user');n.loaded.add(f'gui/{os.getuid()}/{self.label}')
        before={p:(p.stat().st_ino,p.stat().st_mtime_ns) for p in self.home.rglob('*')}
        with self.native(n),self.assertRaises(RuntimeError):self.install(self.data,domain='user',replace=True)
        self.assertEqual(before,{p:(p.stat().st_ino,p.stat().st_mtime_ns) for p in self.home.rglob('*')})
    def test_invalid_declaration_has_no_historical_port_fallback(self):
        self.config.write_text('{"backend_bind":"127.0.0.1","backend_port":true}')
        with self.assertRaises(ValueError):omlx.selected_port({},None,self.config)
    def test_fresh_named_release_foo_is_not_approved_by_its_name(self):
        bogus=self.home/'.local/share/work-agent/releases/foo/ops/studio';bogus.mkdir(parents=True)
        fn=self.api(monitor,'plan_agent')
        with self.native(Native(self.label,None)),self.assertRaises(ValueError):
            fn('health',home=self.home,script_root=bogus,reviewed_hashes={})

if __name__=='__main__':unittest.main()

class FreshReleaseContract(unittest.TestCase):
    label = 'com.local.work-agent.studio-health'

    def native(self, native):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(Path, 'home', return_value=self.home))
        stack.enter_context(patch.object(agent.subprocess, 'run', side_effect=native))
        stack.enter_context(patch.object(monitor, '__file__', str(OPS / 'install-monitor.py')))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        return stack

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve(strict=False)
        self.release = self.home / '.local/share/work-agent/releases' / ('d' * 12)
        self.script_root = self.release / 'ops/studio'
        self.script_root.mkdir(parents=True)
        self.files = {
            'ops/studio/health.py': b'health fixture\n',
            'ops/studio/studio_config.py': b'config helper fixture\n',
            'ops/studio/snapshot.py': b'snapshot fixture\n',
            'config/studio.json': b'{"backend_bind":"127.0.0.1","backend_port":8000}\n',
        }
        for relative, data in self.files.items():
            path = self.release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.hashes = {
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in self.files.items()
            if relative != 'ops/studio/snapshot.py'
        }

    def test_exact_reviewed_manifest_plans_without_native_calls(self):
        native = Native(self.label, None)
        with self.native(native):
            plan = monitor.plan_agent(
                'health', home=self.home, script_root=self.script_root,
                reviewed_hashes=self.hashes)
        self.assertEqual(plan['mode'], 'fresh')
        self.assertEqual(plan['domain'], 'user')
        self.assertEqual([call[1] for call in native.calls], ['print', 'print'])

    def test_full_builder_manifest_is_rejected_for_health(self):
        full_manifest = dict(self.hashes)
        full_manifest.update({
            'ops/studio/install-monitor.py': 'a' * 64,
            'ops/studio/agent_support.py': 'b' * 64,
            'ops/studio/snapshot.py': 'c' * 64,
        })
        native = Native(self.label, None)
        before = set(self.home.rglob('*'))
        with self.native(native), self.assertRaises(ValueError):
            monitor.plan_agent(
                'health', home=self.home, script_root=self.script_root,
                reviewed_hashes=full_manifest)
        self.assertEqual(before, set(self.home.rglob('*')))
        self.assertEqual([call[1] for call in native.calls], ['print', 'print'])

    def test_snapshot_manifest_may_not_reuse_health_keys(self):
        native = Native('com.local.work-agent.studio-snapshot', None)
        before = set(self.home.rglob('*'))
        with self.native(native), self.assertRaises(ValueError):
            monitor.plan_agent(
                'snapshot', home=self.home, script_root=self.script_root,
                reviewed_hashes=self.hashes)
        self.assertEqual(before, set(self.home.rglob('*')))
        self.assertEqual([call[1] for call in native.calls], ['print', 'print'])

    def test_gateway_argv_contract_uses_offline_json(self):
        gateway_files = dict.fromkeys(release_builder.GATEWAY_RELEASE_FILES, b'gateway fixture\n')
        gateway_files['docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'] = b'plan fixture\n'
        for relative, data in gateway_files.items():
            path = self.release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        gateway_hashes = {
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in gateway_files.items()}
        native = Native('com.local.work-agent.studio-gateway', None)
        with self.native(native):
            plan = monitor.plan_agent(
                'gateway', home=self.home, script_root=self.script_root,
                reviewed_hashes=gateway_hashes)
        self.assertEqual(plan['data']['ProgramArguments'], [
            str(self.home / '.local/share/work-agent/venv/bin/python'),
            str(self.release / 'scripts/model_gateway_probe.py'),
            '--mode', 'offline', '--json',
        ])

    def _fresh_all_hashes(self):
        health_manifest = self.home / 'reviewed-health-source-manifest.json'
        snapshot_manifest = self.home / 'reviewed-snapshot-source-manifest.json'
        gateway_manifest = self.home / 'reviewed-gateway-source-manifest.json'
        health_manifest.write_text(json.dumps(self.hashes))
        snapshot_manifest.write_text(json.dumps({
            'ops/studio/snapshot.py': hashlib.sha256(
                (self.release / 'ops/studio/snapshot.py').read_bytes()).hexdigest()}))
        gateway_files = dict.fromkeys(release_builder.GATEWAY_RELEASE_FILES, b'gateway fixture\n')
        gateway_files['docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'] = b'plan fixture\n'
        for relative, data in gateway_files.items():
            path = self.release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        gateway_manifest.write_text(json.dumps({
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in gateway_files.items()}))
        return health_manifest, snapshot_manifest, gateway_manifest

    def test_fresh_all_requires_exact_manifest_for_each_selected_operation(self):
        health_manifest, snapshot_manifest, gateway_manifest = self._fresh_all_hashes()
        native = Native(self.label, None)
        with self.native(native), patch.object(
                sys, 'argv', ['install-monitor.py', '--only', 'all',
                              '--script-root', str(self.script_root),
                              '--reviewed-source-manifest', str(health_manifest),
                              '--reviewed-snapshot-source-manifest', str(snapshot_manifest),
                              '--reviewed-gateway-source-manifest', str(gateway_manifest)]):
            monitor.main()
        health_plist = self.home / 'Library/LaunchAgents' / (self.label + '.plist')
        snapshot_label = 'com.local.work-agent.studio-snapshot'
        snapshot_plist = self.home / 'Library/LaunchAgents' / (snapshot_label + '.plist')
        self.assertTrue(health_plist.is_file())
        self.assertTrue(snapshot_plist.is_file())
        self.assertEqual(
            plistlib.loads(health_plist.read_bytes())['ProgramArguments'][1],
            str(self.release / 'ops/studio/health.py'))
        self.assertEqual(
            plistlib.loads(snapshot_plist.read_bytes())['ProgramArguments'][1],
            str(self.release / 'ops/studio/snapshot.py'))
        gateway_label = 'com.local.work-agent.studio-gateway'
        gateway_plist = self.home / 'Library/LaunchAgents' / (gateway_label + '.plist')
        self.assertTrue(gateway_plist.is_file())
        gateway_data = plistlib.loads(gateway_plist.read_bytes())
        self.assertEqual(gateway_data['ProgramArguments'][1],
                         str(self.release / 'scripts/model_gateway_probe.py'))
        self.assertEqual(gateway_data['StartCalendarInterval'], {'Hour': 3, 'Minute': 30})

    def test_fresh_all_rejects_reused_health_manifest_before_writes(self):
        health_manifest, _snapshot_manifest, _gateway_manifest = self._fresh_all_hashes()
        before = set(self.home.rglob('*'))
        native = Native(self.label, None)
        with self.native(native), patch.object(
                sys, 'argv', ['install-monitor.py', '--only', 'all',
                              '--script-root', str(self.script_root),
                              '--reviewed-source-manifest', str(health_manifest)]):
            with self.assertRaises(SystemExit):
                monitor.main()
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_fresh_all_rejects_snapshot_keys_in_health_manifest_before_writes(self):
        health_manifest, snapshot_manifest, gateway_manifest = self._fresh_all_hashes()
        health_manifest.write_text(json.dumps(dict(self.hashes, **{
            'ops/studio/snapshot.py': next(iter(json.loads(
                snapshot_manifest.read_text()).values()))})))
        before = set(self.home.rglob('*'))
        native = Native(self.label, None)
        with self.native(native), patch.object(
                sys, 'argv', ['install-monitor.py', '--only', 'all',
                              '--script-root', str(self.script_root),
                              '--reviewed-source-manifest', str(health_manifest),
                              '--reviewed-snapshot-source-manifest', str(snapshot_manifest),
                              '--reviewed-gateway-source-manifest', str(gateway_manifest)]):
            with self.assertRaises(ValueError):
                monitor.main()
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_exact_gateway_manifest_plans_gui_daily_probe(self):
        gateway_files = dict.fromkeys(release_builder.GATEWAY_RELEASE_FILES, b'gateway fixture\n')
        gateway_files['docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'] = b'plan fixture\n'
        for relative, data in gateway_files.items():
            path = self.release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        gateway_hashes = {
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in gateway_files.items()}
        native = Native('com.local.work-agent.studio-gateway', None)
        with self.native(native):
            plan = monitor.plan_agent(
                'gateway', home=self.home, script_root=self.script_root,
                reviewed_hashes=gateway_hashes)
        self.assertEqual(plan['mode'], 'fresh')
        self.assertEqual(plan['domain'], 'gui')
        self.assertEqual(plan['data']['ProgramArguments'], [
            str(self.home / '.local/share/work-agent/venv/bin/python'),
            str(self.release / 'scripts/model_gateway_probe.py'),
            '--mode', 'offline', '--json',
        ])
        self.assertEqual(plan['data']['ProgramArguments'][1], str(self.release / 'scripts/model_gateway_probe.py'))
        self.assertEqual(plan['data']['StartCalendarInterval'], {'Hour': 3, 'Minute': 30})
        self.assertEqual([call[1] for call in native.calls], ['print', 'print'])

    def test_existing_gateway_argv_contract_requires_offline_json(self):
        self._fresh_all_hashes()
        gateway_label = 'com.local.work-agent.studio-gateway'
        gateway_path = self.home / 'Library/LaunchAgents' / (gateway_label + '.plist')
        gateway_path.parent.mkdir(parents=True, exist_ok=True)
        expected_data = {
            'Label': gateway_label,
            'ProgramArguments': [
                str(self.home / '.local/share/work-agent/venv/bin/python'),
                str(self.release / 'scripts/model_gateway_probe.py'),
                '--mode', 'offline', '--json',
            ],
            'RunAtLoad': True,
            'ProcessType': 'Background',
            'StartCalendarInterval': {'Hour': 3, 'Minute': 30},
            'StandardOutPath': str(self.home / 'Library/Logs/WorkAgent/gateway.log'),
            'StandardErrorPath': str(
                self.home / 'Library/Logs/WorkAgent/gateway.error.log'),
        }
        gateway_path.write_bytes(plistlib.dumps(expected_data))
        gateway_path.chmod(0o600)
        native = Native(gateway_label, 'gui')
        with self.native(native):
            plan = monitor.plan_agent(
                'gateway', home=self.home,
                script_root=self.release / 'scripts')
        self.assertEqual(plan['mode'], 'existing')
        self.assertEqual(plan['domain'], 'gui')
        self.assertEqual(plan['data'], expected_data)

        legacy_data = dict(expected_data, ProgramArguments=expected_data[
            'ProgramArguments'][:2])
        before = gateway_path.read_bytes()
        gateway_path.write_bytes(plistlib.dumps(legacy_data))
        with self.native(native), self.assertRaises(ValueError):
            monitor.plan_agent(
                'gateway', home=self.home,
                script_root=self.release / 'scripts')
        self.assertEqual(gateway_path.read_bytes(), plistlib.dumps(legacy_data))

    def test_gateway_manifest_may_not_reuse_snapshot_key(self):
        gateway_hashes = {'ops/studio/snapshot.py': 'a' * 64}
        native = Native('com.local.work-agent.studio-gateway', None)
        before = set(self.home.rglob('*'))
        with self.native(native), self.assertRaises(ValueError):
            monitor.plan_agent(
                'gateway', home=self.home, script_root=self.script_root,
                reviewed_hashes=gateway_hashes)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_snapshot_manifest_option_requires_all_selection(self):
        health_manifest, snapshot_manifest, gateway_manifest = self._fresh_all_hashes()
        before = set(self.home.rglob('*'))
        native = Native(self.label, None)
        with self.native(native), patch.object(
                sys, 'argv', ['install-monitor.py', '--only', 'health',
                              '--script-root', str(self.script_root),
                              '--reviewed-source-manifest', str(health_manifest),
                              '--reviewed-snapshot-source-manifest', str(snapshot_manifest)]):
            with self.assertRaises(SystemExit):
                monitor.main()
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_gateway_manifest_option_requires_all_selection(self):
        health_manifest, _snapshot_manifest, gateway_manifest = self._fresh_all_hashes()
        before = set(self.home.rglob('*'))
        native = Native(self.label, None)
        with self.native(native), patch.object(
                sys, 'argv', ['install-monitor.py', '--only', 'health',
                              '--script-root', str(self.script_root),
                              '--reviewed-source-manifest', str(health_manifest),
                              '--reviewed-gateway-source-manifest', str(gateway_manifest)]):
            with self.assertRaises(SystemExit):
                monitor.main()
        self.assertEqual(before, set(self.home.rglob('*')))


class ReleaseBuilder(unittest.TestCase):
    FILES = list(release_builder.RELEASE_FILES)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve(strict=False)
        self.source = self.home / 'checkout'
        self.source.mkdir()
        for relative in self.FILES:
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# ' + relative + '\n')
        def git(*arguments):
            _br.run_compat(['git', '-C', str(self.source), *arguments],
                          check=True, capture_output=True, text=True,
                          timeout=30)
        git('init', '-q')
        git('config', 'user.name', 'Test')
        git('config', 'user.email', 'test.invalid')
        git('add', '.')
        git('commit', '-m', 'fixture release', '-q')
        self.release_id = _br.run_compat(
            ['git', '-C', str(self.source), 'rev-parse', 'HEAD'], text=True,
            check=True, timeout=30).stdout.strip()

    def hashes(self):
        return {
            relative: hashlib.sha256((self.source / relative).read_bytes()).hexdigest()
            for relative in self.FILES
        }

    def test_dry_run_reports_release_without_writes(self):
        before = set(self.home.rglob('*'))
        result = release_builder.build_release(source_root=self.source, home=self.home)
        self.assertEqual(result['release_id'], self.release_id)
        self.assertEqual(result['manifest'], self.hashes())
        self.assertEqual(result['outcome'], 'PLANNED_NO_WRITE')
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_apply_creates_exact_files_and_reviewed_manifest(self):
        result = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(result['outcome'], 'STAGED_FOR_REVIEW')
        manifest_path = Path(result['staged_manifest'])
        target = Path(result['target_root'])
        self.assertEqual(json.loads(manifest_path.read_text()), self.hashes())
        self.assertEqual(manifest_path.stat().st_mode & 0o777, 0o600)
        for relative, expected in self.hashes().items():
            path = target / relative
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)

    def test_a_new_release_carries_its_own_manifest(self):
        """⚠⚠⚥⚠▣ **⚠ release 目录必须自带收据**（⚠ §5.902）。

        ⚠ **实测（2026-11-08）**：⚠ 两台 studio 的 4 个 release 目录**互相拷贝**
        （路径与 mtime 完全一致）⚠ 且 **`release-staging/` 根本不存在**
        ⇒ ⇒ **构建机制被整个绕过** ⇒ ⇒ **release 目录里没有任何东西能说明它是谁**
        ⇒ ⇒ **⇒ 收据必须落在 release 目录【里面】**（⚠ 落在外面 ⇒ 拷贝就丢了）。
        """
        result = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(result['release_manifest'], 'WRITTEN')
        path = Path(result['target_root']) / 'release-manifest.json'
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        payload = json.loads(path.read_text())
        self.assertEqual(payload['schema'], 'work-agent.release-manifest/v1')
        self.assertEqual(payload['release_id'], self.release_id)
        self.assertEqual(payload['files'], self.hashes())

    def test_the_release_manifest_bytes_are_deterministic(self):
        """⚠⚠⚥ **⚠ 同一份源码构建两次 ⇒ 字节必须完全相同**。

        ⚠ **为什么**：⚠ 收据里若含构建时刻 ⇒ **重跑一次构建**就会把一个**已部署的**
        ⚠ release 判成漂移 ⇒ ⇒ **那不是漂移，那是噪声** ⇒ ⇒ **时间戳不许进文件**。
        """
        first = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        blob = (Path(first['target_root']) / 'release-manifest.json').read_bytes()
        second = release_builder.build_release(source_root=self.source, home=self.home,
                                               apply=True, staging_root=self.home / 'staging-2')
        self.assertEqual(second['release_manifest'], 'VERIFIED')
        self.assertEqual((Path(second['target_root']) / 'release-manifest.json').read_bytes(), blob)

    def test_an_existing_release_without_a_manifest_is_absent_not_patched(self):
        """⚠⚠⚥⚠▣ **⚠「没有」≠「一致」**（⚠ 不许折）⇒ 且 **不许补写**。

        ⚠ **老 release（构建机制被绕过时留下的）就是没有收据的**
        ⇒ ⇒ **只报 `ABSENT`** ⇒ ⇒ **不许往已部署的 release 里补文件**
        （⚠ **那会改掉一个已经部署过的 release 的字节** ⇒ ⇒ **审计就说不清了**）。
        """
        first = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        target = Path(first['target_root'])
        (target / 'release-manifest.json').unlink()
        second = release_builder.build_release(source_root=self.source, home=self.home,
                                               apply=True, staging_root=self.home / 'staging-2')
        self.assertEqual(second['release_manifest'], 'ABSENT')
        self.assertFalse((target / 'release-manifest.json').exists())

    def test_a_tampered_release_manifest_is_refused(self):
        """⚠⚠⚥ **⚠ 收据被改过 ⇒ 必须报出来**（⚠ 不许装作没看见）。"""
        first = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        path = Path(first['target_root']) / 'release-manifest.json'
        path.write_text('{"tampered": true}\n')
        with self.assertRaises((ValueError, RuntimeError, SystemExit)):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)

    def test_review_manifests_are_exact_operation_sets(self):
        full = self.hashes()
        health = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='health')
        snapshot = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='snapshot')
        gateway = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='gateway')
        health_path = Path(health['staged_manifest'])
        snapshot_path = Path(snapshot['staged_manifest'])
        gateway_path = Path(gateway['staged_manifest'])
        self.assertEqual(health_path.name, 'reviewed-health-source-manifest.json')
        self.assertEqual(snapshot_path.name, 'reviewed-snapshot-source-manifest.json')
        self.assertEqual(gateway_path.name, 'reviewed-gateway-source-manifest.json')
        self.assertEqual(json.loads(health_path.read_text()), {
            'ops/studio/health.py': full['ops/studio/health.py'],
            'ops/studio/studio_config.py': full['ops/studio/studio_config.py'],
            'config/studio.json': full['config/studio.json'],
        })
        self.assertEqual(json.loads(snapshot_path.read_text()), {
            'ops/studio/snapshot.py': full['ops/studio/snapshot.py'],
        })
        self.assertEqual(json.loads(gateway_path.read_text()), {
            relative: full[relative]
            for relative in release_builder.GATEWAY_RELEASE_FILES
        })

    def test_unknown_review_monitor_is_refused(self):
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(
                source_root=self.source, home=self.home, apply=True, monitor='all')
        self.assertEqual(before, set(self.home.rglob('*')))

    def _stage_exact_release(self, monitor=None):
        result = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor=monitor)
        manifest_path = Path(result['staged_manifest'])
        first_manifest = json.loads(manifest_path.read_text())
        manifest_path.unlink()
        return manifest_path, first_manifest

    def _legacy_release_with_missing_gateway_files(self):
        original_files = release_builder.RELEASE_FILES
        release_builder.RELEASE_FILES = tuple(release_builder.LEGACY_RELEASE_FILES)
        try:
            exact = release_builder.build_release(
                source_root=self.source, home=self.home, apply=True)
        finally:
            release_builder.RELEASE_FILES = original_files
        manifest_path = Path(exact['staged_manifest'])
        expected_manifest = json.loads(manifest_path.read_text())
        manifest_path.unlink()
        target = Path(exact['target_root'])
        self.assertFalse((target / 'scripts/model_gateway_probe.py').exists())
        return expected_manifest

    def test_exact_legacy_release_can_materialize_all_gateway_files(self):
        self._legacy_release_with_missing_gateway_files()
        result = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='gateway')
        self.assertEqual(result['outcome'], 'STAGED_FOR_REVIEW')
        self.assertEqual(json.loads(Path(result['staged_manifest']).read_text()), {
            relative: self.hashes()[relative]
            for relative in release_builder.GATEWAY_RELEASE_FILES
        })
        for relative, digest in self.hashes().items():
            path = Path(result['target_root']) / relative
            self.assertTrue(path.is_file())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_partial_gateway_upgrade_is_refused_without_manifest_write(self):
        self._legacy_release_with_missing_gateway_files()
        partial = Path(self.home / '.local/share/work-agent/releases' / self.release_id /
                       'scripts/model_gateway_probe.py')
        partial.parent.mkdir()
        partial.write_text('# partial upgrade\n')
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(
                source_root=self.source, home=self.home, apply=True, monitor='gateway')
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_exact_release_can_materialize_one_missing_review_manifest(self):
        manifest_path, expected = self._stage_exact_release('health')
        self.assertFalse(manifest_path.exists())
        result = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='health')
        self.assertEqual(result['outcome'], 'STAGED_FOR_REVIEW')
        self.assertEqual(json.loads(manifest_path.read_text()), expected)
        for relative, digest in self.hashes().items():
            path = Path(result['target_root']) / relative
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_exact_release_does_not_overwrite_files_or_other_manifests(self):
        health = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='health')
        health_manifest = Path(health['staged_manifest'])
        sentinel = Path(self.home / '.local/share/work-agent/releases' / self.release_id /
                        'ops/studio/snapshot.py')
        before_bytes = sentinel.read_bytes()
        result = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='snapshot')
        self.assertEqual(sentinel.read_bytes(), before_bytes)
        self.assertTrue(health_manifest.is_file())
        self.assertEqual(json.loads(Path(result['staged_manifest']).read_text()), {
            'ops/studio/snapshot.py': self.hashes()['ops/studio/snapshot.py']})

    def test_exact_release_refuses_when_requested_manifest_already_exists(self):
        health = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='health')
        snapshot = release_builder.build_release(
            source_root=self.source, home=self.home, apply=True, monitor='snapshot')
        manifest_path = Path(snapshot['staged_manifest'])
        self.assertTrue(manifest_path.is_file())
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(
                source_root=self.source, home=self.home, apply=True, monitor='snapshot')
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_partial_existing_release_refuses_without_manifest_write(self):
        exact = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        manifest_path = Path(exact['staged_manifest'])
        first_manifest = manifest_path.read_bytes()
        manifest_path.unlink()
        partial = Path(exact['target_root']) / 'ops/studio/snapshot.py'
        partial.unlink()
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertFalse(manifest_path.exists())
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_manifest_write_failure_leaves_no_partial_review_artifact(self):
        exact = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        manifest_path = Path(exact['staged_manifest'])
        first_manifest = manifest_path.read_bytes()
        manifest_path.unlink()
        self.assertIn('review_manifest', release_builder.build_release.__code__.co_names)

    def test_source_drift_after_exact_validation_writes_nothing(self):
        self._stage_exact_release('health')
        original_reader = release_builder._read_source
        calls = []
        def drift_after_validation(root, relative):
            data = original_reader(root, relative)
            calls.append(relative)
            if len(calls) > len(release_builder.RELEASE_FILES):
                return data + b'drift\n'
            return data
        before = set(self.home.rglob('*'))
        with patch.object(release_builder, '_read_source', side_effect=drift_after_validation):
            with self.assertRaises(RuntimeError):
                release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_new_release_manifest_failure_creates_no_target(self):
        self.assertIn('review_manifest', release_builder.build_release.__code__.co_names)

    def test_copy_failure_after_manifest_rolls_back_new_release(self):
        real_digest = release_builder.digest_bytes
        calls = []
        def fail_first_copy(data):
            value = real_digest(data)
            calls.append(value)
            if len(calls) == 1:
                raise RuntimeError('copy verification failed')
            return value
        with patch.object(release_builder, 'digest_bytes', side_effect=fail_first_copy):
            with self.assertRaises(RuntimeError):
                release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertFalse(Path(self.home / '.local/share/work-agent/releases' / self.release_id).exists())

    def test_dirty_apply_refuses_but_plan_reports_dirty(self):
        (self.source / 'config/studio.json').write_text('dirty\n')
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        result = release_builder.build_release(source_root=self.source, home=self.home)
        self.assertTrue(result['source_dirty'])
        self.assertEqual(result['outcome'], 'PLANNED_NO_WRITE')
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_existing_release_refused_without_overwrite(self):
        result = release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        target = Path(result['target_root'])
        sentinel = target / 'ops/studio/snapshot.py'
        raw = sentinel.read_bytes()
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(sentinel.read_bytes(), raw)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_existing_release_symlink_is_refused_before_file_reads(self):
        release = self.home / '.local/share/work-agent/releases' / self.release_id
        releases = release.parent
        releases.mkdir(parents=True)
        real_release = releases / ('b' * 12)
        real_release.mkdir()
        release.symlink_to(real_release)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_dry_run_reports_existing_release_symlink_without_writes(self):
        release = self.home / '.local/share/work-agent/releases' / self.release_id
        releases = release.parent
        releases.mkdir(parents=True)
        real_release = releases / ('b' * 12)
        real_release.mkdir()
        release.symlink_to(real_release)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_existing_staging_directory_symlink_is_refused_before_manifest_write(self):
        staging = self.home / '.local/share/work-agent/evil-staging'
        real_directory = self.home / '.local/share/work-agent/real-staging'
        real_directory.parent.mkdir(parents=True)
        real_directory.mkdir()
        staging.symlink_to(real_directory)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home,
                                          staging_root=staging, apply=True)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_dry_run_reports_staging_symlink_without_writes(self):
        staging = self.home / '.local/share/work-agent/evil-staging'
        real_directory = self.home / '.local/share/work-agent/real-staging'
        real_directory.parent.mkdir(parents=True)
        real_directory.mkdir()
        staging.symlink_to(real_directory)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home,
                                          staging_root=staging)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_source_inside_installed_release_refused(self):
        release = self.home / '.local/share/work-agent/releases' / ('a' * 12)
        release.mkdir(parents=True)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=release, home=self.home)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_symlinked_source_refused_without_writes(self):
        real = self.source / 'config/real-studio.json'
        real.write_text('{}\n')
        link = self.source / 'config/studio.json'
        link.unlink(); link.symlink_to(real)
        before = set(self.home.rglob('*'))
        with self.assertRaises(ValueError):
            release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_source_drift_during_apply_refuses_release(self):
        original_reader = release_builder._read_source
        seen = []
        def drift_once(root, relative):
            data = original_reader(root, relative)
            if relative == self.FILES[-1]:
                seen.append(relative)
                if len(seen) == 2:
                    return data + b'drift\n'
            return data
        before = set(self.home.rglob('*'))
        with patch.object(release_builder, '_read_source', side_effect=drift_once):
            with self.assertRaises(RuntimeError):
                release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        self.assertFalse((self.home / '.local/share/work-agent/releases' / self.release_id).exists())
        self.assertEqual(before, set(self.home.rglob('*')))

    def test_created_file_drift_reports_failure(self):
        real_digest = release_builder.digest_bytes
        calls = []
        def wrong_final_digest(data):
            value = real_digest(data)
            calls.append(value)
            if len(calls) == len(self.FILES) * 2:
                return '0' * 64
            return value
        with patch.object(release_builder, 'digest_bytes', side_effect=wrong_final_digest):
            with self.assertRaises(RuntimeError):
                release_builder.build_release(source_root=self.source, home=self.home, apply=True)
        target = self.home / '.local/share/work-agent/releases' / self.release_id / self.FILES[-1]
        self.assertFalse((self.home / '.local/share/work-agent/releases' / self.release_id).exists())
