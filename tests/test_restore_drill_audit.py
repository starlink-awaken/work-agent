#!/usr/bin/env python3
"""**恢复演练回执对账的合同测试**（§5.129）。

⚠⚠⚥⚠▣ **hermetic**：⚠ 夹具自带【假仓根 ＋ 假回执 ＋ 夹具声明方脚本】
⚠ ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。

⚠ **CI 上的真闸是这些合同测试**（⚠ 判据本身只产读数、⚠ 不判红）。

⚠⚠⚥ **本文件不许出现 `subprocess.run(timeout=)` / `check_output` / `check_call`**
⚠ （⚠ §5.115 的 POSIX 陷阱形状契约扫 `scripts/` ＋ `tests/`）。
"""
from __future__ import annotations

import ast
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

import restore_drill_audit as AUDIT  # noqa: E402

SCRIPT = ROOT / 'scripts' / 'restore_drill_audit.py'

NOW = '2026-10-27T18:30:00+00:00'


class Fixture(object):
    """⚠ 一整套 hermetic 夹具（⚠ 假仓根 ＋ 假 home ＋ 三份回执）。"""

    def __init__(self, with_peer=True, peer_payload=None):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa79-rd-'))
        self.home = self.tmp / 'home'
        self.root = self.tmp / 'root'
        self.home.mkdir(parents=True, exist_ok=True)
        (self.root / 'ops' / 'studio').mkdir(parents=True, exist_ok=True)
        (self.root / 'scripts').mkdir(parents=True, exist_ok=True)

        # ⚠ 声明方 ①：⚠ shell 里那个【写死的】NOT_RUN
        (self.root / 'ops' / 'studio' / 'pull-backups.sh').write_text(
            "#!/bin/bash\n"
            "root=${1:-.}\n"
            "result={'schema':'x','restore_drill': 'NOT_RUN',"
            "'retention_cleanup':'DISABLED'}\n"
            "python3 - \"$root\" <<'PY'\n"
            "import json,sys\n"
            "from pathlib import Path\n"
            "root=Path(sys.argv[1])\n"
            "(root / 'last-sync.json').write_text(json.dumps(result))\n"
            "PY\n",
            encoding='utf-8')

        # ⚠ 声明方 ②：⚠ Python 里的【get 默认值】NOT_RUN
        (self.root / 'ops' / 'studio' / 'health.py').write_text(
            "import json\n"
            "from pathlib import Path\n"
            "def read(home):\n"
            "    p = home / '.local/share/work-agent/second-host-backup.json'\n"
            "    o = json.loads(p.read_text())\n"
            "    return o.get('restore_drill', 'NOT_RUN')\n",
            encoding='utf-8')

        # ⚠ 仓内 ops 汇总的输入表（⚠ tuple 长度 4 ⇒ 落在口径里）
        (self.root / 'scripts' / 'ops_digest.py').write_text(
            "INPUTS = [\n"
            "    ('native', 'reports/local/ops-inputs/native-fleet.json', 7200, 'observed_at'),\n"
            "    ('backup', 'reports/local/ops-inputs/second-host-backup.json', 172800, 'observed_at'),\n"
            "]\n"
            "# ⚠ 两元素字符串元组（⚠ 到处都有 ⇒ ⇒ 不许被当成输入表）\n"
            "DEFAULTS = ('a.json', 'b.json')\n",
            encoding='utf-8')

        # ⚠ 判据自己的同名副本（⚠ 用来咬住「排除自己」那个闸）
        (self.root / 'scripts' / 'restore_drill_audit.py').write_text(
            "KEY = 'restore_drill'\n",
            encoding='utf-8')

        # ⚠ 三份回执
        self.sync = self.home / 'Backups' / 'studio-work-agent' / 'last-sync.json'
        self.sync.parent.mkdir(parents=True, exist_ok=True)
        self.sync.write_text(json.dumps({
            'schema': 'work-agent.backup/v1',
            'observed_at': '2026-10-26T19:30:06+00:00',
            'restore_drill': 'NOT_RUN',
            'retention_cleanup': 'DISABLED',
        }), encoding='utf-8')

        self.digest = self.root / 'reports' / 'local' / 'ops-inputs' / 'second-host-backup.json'
        self.digest.parent.mkdir(parents=True, exist_ok=True)
        self.digest.write_text(json.dumps({
            'schema': 'work-agent.ops-second-host-backup/v1',
            'scope': 'configuration',
            'observed_at': '2026-10-19T14:32:10+00:00',
            'status': 'CONFIGURATION_RESTORE_VERIFIED',
        }), encoding='utf-8')

        self.peer_path = '/peer/second-host-backup.json'
        if peer_payload is None:
            peer_payload = {
                'schema': 'work-agent.backup/v1',
                'observed_at': '2026-10-19T14:32:10+00:00',
                'restore_drill': 'PASS_CONFIG_FILES_TO_ISOLATED_DIRECTORY',
                'restored_files': 31,
            }
        self.peer_payload = peer_payload
        self.with_peer = with_peer

    def peer_reader(self, peer, path):
        if not self.with_peer:
            return None
        return self.peer_payload

    def audit(self, **kwargs):
        params = dict(root=self.root, home=self.home,
                      receipts=[self.sync, self.digest],
                      now=NOW, ttl=172800, focus_key='restore_drill',
                      peer='studio', peer_receipt=self.peer_path,
                      peer_reader=self.peer_reader)
        params.update(kwargs)
        return AUDIT.audit(**params)

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class ReceiptCandidates(unittest.TestCase):
    """⚠ 按【路径】归组，⚠ 不按【文件名】（⚠ 同名 ≠ 同一个东西）。"""

    def setUp(self):
        self.home = Path('/tmp/fake-home')

    def test_a_home_relative_path_yields_both_forms(self):
        path = Path('/tmp/fake-home/.local/share/work-agent/second-host-backup.json')
        names = AUDIT.receipt_candidates(path, self.home)
        self.assertIn('.local/share/work-agent/second-host-backup.json', names)

    def test_two_receipts_with_the_same_basename_are_not_merged(self):
        """⚠⚠⚥⚠▣ **⚠ 同名不同物** —— ⚠ 两个不同路径、⚠ 同一个文件名
        ⇒ ⇒ **⇒ 候选串必须能区分它们**"""
        first = AUDIT.receipt_candidates(
            Path('/tmp/fake-home/.local/share/work-agent/second-host-backup.json'),
            self.home)
        second = AUDIT.receipt_candidates(
            Path('/tmp/fake-home/reports/local/ops-inputs/second-host-backup.json'),
            self.home)
        self.assertNotEqual(first, second)


class HardcodeDetection(unittest.TestCase):
    """⚠ 硬编码判定（⚠ Python 两种形状 · shell 字面量规则）。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa79-hc-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, text, name='m.py'):
        target = self.tmp / name
        target.write_text(text, encoding='utf-8')
        return str(target.relative_to(self.tmp)) if False else name

    def test_a_dict_literal_value_is_a_constant(self):
        name = self._write("d = {'restore_drill': 'NOT_RUN'}\n")
        found = AUDIT._hardcoded_in_python(self.tmp, name, 'restore_drill')
        self.assertTrue(found[0]['constant'])
        self.assertEqual(found[0]['literal'], 'NOT_RUN')

    def test_a_get_default_value_is_a_constant(self):
        name = self._write("v = o.get('restore_drill', 'NOT_RUN')\n")
        found = AUDIT._hardcoded_in_python(self.tmp, name, 'restore_drill')
        constants = [f for f in found if f['constant']]
        self.assertEqual(len(constants), 1)
        self.assertEqual(constants[0]['shape'], 'get-default')

    def test_a_computed_value_is_not_a_constant(self):
        name = self._write("d = {'restore_drill': observed.get('restore_drill', 'NOT_RUN')}\n")
        found = AUDIT._hardcoded_in_python(self.tmp, name, 'restore_drill')
        computed = [f for f in found if not f['constant']]
        self.assertTrue(computed)

    def test_an_unreadable_module_is_undetermined_not_false(self):
        name = self._write("x = 1\n")
        os.remove(self.tmp / name)
        self.assertIsNone(AUDIT._hardcoded_in_python(self.tmp, name, 'restore_drill'))

    def test_a_shell_literal_is_a_constant(self):
        name = self._write("r={'restore_drill': 'NOT_RUN'}\n", name='m.sh')
        found = AUDIT._hardcoded_in_shell(self.tmp, name, 'restore_drill')
        self.assertTrue(found[0]['constant'])
        self.assertEqual(found[0]['literal'], 'NOT_RUN')

    def test_a_shell_expansion_is_not_a_constant(self):
        name = self._write("r={'restore_drill': \"$DRILL\"}\n", name='m.sh')
        found = AUDIT._hardcoded_in_shell(self.tmp, name, 'restore_drill')
        self.assertFalse(found[0]['constant'])

    def test_a_commented_out_shell_line_is_ignored(self):
        name = self._write("# r={'restore_drill': 'NOT_RUN'}\n", name='m.sh')
        self.assertIsNone(AUDIT._hardcoded_in_shell(self.tmp, name, 'restore_drill'))


class ConsumedPaths(unittest.TestCase):
    """⚠ 「输入表」口径（⚠ tuple 长度 ≥ 3 · 窄但准确）。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa79-cp-'))
        (self.tmp / 'scripts').mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_four_element_tuple_is_picked_up(self):
        (self.tmp / 'scripts' / 'd.py').write_text(
            "X = [('backup', 'reports/local/ops-inputs/second-host-backup.json',"
            " 172800, 'observed_at')]\n", encoding='utf-8')
        found = AUDIT._consumed_paths(self.tmp)
        self.assertIn('reports/local/ops-inputs/second-host-backup.json', found)

    def test_a_two_element_tuple_is_not_picked_up(self):
        """⚠⚠⚥ **⚠ 两元素字符串元组到处都是**（⚠ 连判据自己的常量都是）
        ⇒ ⇒ **⇒ 收紧到 ≥ 3 才不会自匹配**"""
        (self.tmp / 'scripts' / 'd.py').write_text(
            "X = ('a.json', 'b.json')\n", encoding='utf-8')
        found = AUDIT._consumed_paths(self.tmp)
        self.assertEqual(found, [])

    def test_a_home_division_is_not_picked_up(self):
        """⚠⚠⚥ **⚠ `home / '...'` 那种形状不收** —— ⚠ 否则白名单每一项都会进来"""
        (self.tmp / 'scripts' / 'd.py').write_text(
            "p = home / 'Library/Application Support/Code/User/settings.json'\n",
            encoding='utf-8')
        found = AUDIT._consumed_paths(self.tmp)
        self.assertEqual(found, [])


class AuditEndToEnd(unittest.TestCase):
    """⚠ hermetic 端到端（⚠ 全部路径可注入）。"""

    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.cleanup()

    def test_the_three_accounting_parties_are_counted(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['receipt_total'], 3)
        self.assertEqual(data['summary']['receipt_read'], 3)

    def test_the_focus_key_has_two_claims(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['focus_claim_count'], 2)

    def test_the_two_claims_conflict(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['conflict_count'], 1)
        values = sorted(json.dumps(e['value'], sort_keys=True)
                        for e in data['focus_values'])
        self.assertEqual(values, ['"NOT_RUN"',
                                   '"PASS_CONFIG_FILES_TO_ISOLATED_DIRECTORY"'])

    def test_the_hardcoded_claims_are_reported(self):
        """⚠⚠⚥⚠▣ **⚠ 本波那个数** —— ⚠ 「NOT_RUN」在仓里被写死了几处"""
        data = self.fx.audit()
        self.assertEqual(data['summary']['hardcoded_declarer_count'], 2)
        self.assertEqual(data['summary']['hardcoded_count'], 2)

    def test_the_hardcoded_declarer_points_at_its_receipt(self):
        data = self.fx.audit()
        targets = set()
        for entry in data['hardcoded']:
            if entry['constant'] and entry['literal'] == 'NOT_RUN':
                targets.update(entry['targets'])
        self.assertIn('last-sync.json', targets)

    def test_the_declarer_count_is_reported(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['declarer_count'], 2)

    def test_the_digest_input_paths_are_reported(self):
        data = self.fx.audit()
        self.assertIn('reports/local/ops-inputs/second-host-backup.json',
                      data['digest_input_paths'])

    def test_the_orphan_key_is_reported(self):
        """⚠⚠⚥ **⚠ 第三个记账方连键名都不统一** ⇒ ⇒ 机器上判不出它一致"""
        data = self.fx.audit()
        keys = set(entry['key'] for entry in data['orphan_keys'])
        self.assertIn('status', keys)

    def test_a_stale_receipt_is_marked(self):
        data = self.fx.audit()
        stale = [r['path'] for r in data['receipts'] if r['stale'] is True]
        self.assertEqual(len(stale), 2)

    def test_a_fresh_receipt_is_not_marked(self):
        data = self.fx.audit()
        fresh = [r['path'] for r in data['receipts'] if r['stale'] is False]
        self.assertEqual(len(fresh), 1)

    def test_an_unreadable_peer_receipt_is_undetermined(self):
        """⚠⚠⚥ **⚠ 对端读不到 ⇒ ⇒ 不可判**（⚠ 不是「没有对端」）"""
        data = self.fx.audit(peer_reader=lambda peer, path: None)
        self.assertIs(data['summary']['peer_read'], False)
        peer_records = [r for r in data['receipts'] if r['source'].startswith('peer:')]
        self.assertEqual(len(peer_records), 1)
        self.assertIs(peer_records[0]['read'], False)

    def test_a_peer_reader_that_raises_is_undetermined(self):
        def boom(peer, path):
            raise OSError('no route')
        data = self.fx.audit(peer_reader=boom)
        self.assertIs(data['summary']['peer_read'], False)

    def test_an_unreadable_local_receipt_is_a_read_failure_record(self):
        data = self.fx.audit(receipts=[Path('/nonexistent/x.json')], peer=None)
        self.assertEqual(data['summary']['receipt_total'], 1)
        self.assertEqual(data['summary']['receipt_read'], 0)

    def test_the_render_does_not_crash(self):
        data = self.fx.audit()
        text = AUDIT.render(data)
        self.assertIn('§5.129', text)
        self.assertIn('矛盾', text)

    def test_the_json_form_is_serialisable(self):
        data = self.fx.audit()
        text = json.dumps(data, ensure_ascii=False, sort_keys=True)
        self.assertIn('restore_drill_audit', text)


class Discipline(unittest.TestCase):
    """⚠ 纪律（⚠ §5.122 只读 ＋ §5.115 POSIX 陷阱 ＋ 不加门禁面）。"""

    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.cleanup()

    def test_the_audit_writes_nothing(self):
        before = sorted(p.name for p in self.fx.tmp.iterdir())
        self.fx.audit()
        after = sorted(p.name for p in self.fx.tmp.iterdir())
        self.assertEqual(before, after)

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥⚠▣ **⚠ 不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ 门禁面仍是 41）。

        ⚠⚠⚥⚠▣ **⚠ 必须用 AST** —— ⚠ 文本扫会把 docstring 里的提及算进去
        （⚠ §5.65 的坑）。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        flags.append(arg.value)
        self.assertEqual([f for f in flags if f.startswith('--fail-on')], [])

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥ **⚠ 不起子进程**（⚠ 这一波全是静态分析 ＋ 读 json）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in (
                    'run', 'check_output', 'check_call'):
                if isinstance(node.value, ast.Name) and node.value.id == 'subprocess':
                    bad.append(node.lineno)
        self.assertEqual(bad, [])

    def test_main_returns_zero(self):
        self.assertEqual(AUDIT.main(['--root', str(self.fx.root),
                                     '--home', str(self.fx.home)]), 0)


# ══════════════════════════════════════════════════════════════
#  ⑤ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_pull_script_does_not_adjudicate_restore(self):
        """同步只报告本次未演练，不再覆盖全局恢复裁决。"""
        shell = ROOT / 'ops/studio/pull-backups.sh'
        helper = ROOT / 'ops/studio/backup_pull.py'
        self.assertTrue(shell.is_file())
        self.assertTrue(helper.is_file())
        self.assertIn('backup_pull.py', shell.read_text())
        found = AUDIT._hardcoded_in_shell(
            ROOT, 'ops/studio/pull-backups.sh', 'restore_drill')
        self.assertIsNone(found)
        helper_source = helper.read_text()
        self.assertNotIn("'restore_drill'", helper_source)
        self.assertIn("'restore_validation_performed': False", helper_source)

    def test_the_health_script_reports_missing_restore_as_unknown(self):
        """未提供恢复证据时，只可报 UNKNOWN，不能编造 NOT_RUN 裁决。"""
        found = AUDIT._hardcoded_in_python(
            ROOT, 'ops/studio/health.py', 'restore_drill')
        self.assertTrue(found)
        defaults = [f for f in found if f.get('shape') == 'get-default']
        self.assertTrue(defaults)
        self.assertTrue(all(f['literal'] == 'UNKNOWN' for f in defaults))
        self.assertFalse(any(f['literal'] == 'NOT_RUN' for f in found))

    def test_the_repo_digest_declares_the_repo_local_receipt_path(self):
        """⚠⚠⚥⚠▣ **⚠ 仓内事实**：⚠ 仓内 ops 汇总的输入表里确实写着【仓内那份回执】的路径
        ⇒ ⇒ 【它是接上缝的】⇒ ⇒ 而 ②（mini 那份）不在里面

        ⚠⚠⚥ **⚠ 这条断言【不许读 `reports/` 下的文件】** —— ⚠ 那是【本机产物】
        （⚠ `.gitignore` 的 `reports/*` ⇒ ⇒ CI runner 上压根没有）⇒ ⇒ **那不是仓内事实**
        ⇒ ⇒ ⇒ 【⇒ CI 抓到的正是这一条（⚠ runner / mini / MBP 三处同一失败）】
        """
        src = (ROOT / 'scripts' / 'ops_digest.py').read_text(encoding='utf-8')
        self.assertIn('reports/local/ops-inputs/second-host-backup.json', src)

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.129', text)
        self.assertIn('restore_drill_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.129', etext)
        self.assertIn('tests/test_restore_drill_audit.py', atext)
        self.assertIn('tests.test_restore_drill_audit', atext)


if __name__ == '__main__':
    unittest.main()
