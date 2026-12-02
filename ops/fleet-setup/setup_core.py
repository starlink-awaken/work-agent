"""安装后向导内核：侦测、只读计划、有限执行与真实验收。"""
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import sys

HERE = Path(__file__).resolve().parent
DEPENDENCY = HERE / 'lib/_bounded_read.py'
if not DEPENDENCY.is_file():
    DEPENDENCY = HERE.parents[1] / 'scripts/_bounded_read.py'
_spec = importlib.util.spec_from_file_location('fleet_setup_bounded', DEPENDENCY)
_bounded = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bounded)
run_bounded = _bounded.run_bounded

ROLES = {'235h-A': 'ubuntu', 'infra-ops-01': 'ubuntu', '285h-01': 'pve', '285h-03': 'pve',
         '285h-02': 'audit', 'UM870': 'audit', '235h-B-角色未定': 'audit', 'unit-hv-04': 'pve'}
HV04_HARDWARE = {'product_uuid': '4b850900-8967-11ed-9ab8-1a537bfe0e00',
                 'product_serial': 'STI9322610290277', 'nic1_mac': 'c8:ff:bf:0d:3a:65'}
CRITICAL = re.compile(r'^(?:proxmox|pve-|qemu-server|pve-container|corosync|ceph|linux-image|systemd|libc6|apt$|dpkg$|openssh-server)')
SAFE_ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'LANG': 'C', 'NEEDRESTART_SUSPEND': '1'}


class Blocked(Exception):
    """条件不成立或无法判断。"""


class StepFailure(Exception):
    """执行失败，已有动作不可折成未执行。"""


class FileOps:
    def __init__(self, bundle, rootfs):
        self.bundle, self.rootfs = str(bundle), str(rootfs)

    def call(self, operation, **parameters):
        request = dict(op=operation, bundle=self.bundle, rootfs=self.rootfs, **parameters)
        result = run_bounded([sys.executable, '-B', str(HERE / 'fs_ops.py')], timeout=20,
                             input=json.dumps(request).encode(), env=SAFE_ENV)
        if result['status'] == 'TIMEOUT':
            raise Blocked('文件操作超时，状态UNKNOWN；停止后续写入并人工核查: ' + operation)
        try:
            data = json.loads(result['stdout'])
        except (ValueError, TypeError):
            raise Blocked('文件操作无法读取: ' + operation)
        if not data.get('ok'):
            raise Blocked(data.get('reason', '文件操作失败'))
        return data['payload']


class Engine:
    def __init__(self, bundle=HERE, rootfs='/', runner=run_bounded, facts_reader=None, arch=None, system=None):
        self.bundle = Path(bundle).absolute()
        self.rootfs = Path(rootfs).absolute()
        self.runner = runner
        self.facts_reader = facts_reader
        self.arch = arch or platform.machine()
        self.system = system or platform.system()
        if self.rootfs == Path('/') and (runner is not run_bounded or facts_reader is not None or self.system != platform.system() or self.arch != platform.machine()):
            raise ValueError('测试注入禁止使用真实根目录，必须指定独立rootfs')
        if runner is run_bounded and (self.rootfs != Path('/') or facts_reader is not None or self.system != platform.system() or self.arch != platform.machine()):
            raise ValueError('测试rootfs/身份注入必须同时注入命令runner，拒绝落入真实系统命令')
        self.io = FileOps(self.bundle, self.rootfs)

    def command(self, argv, capture=True, timeout=30):
        return self.runner(argv, timeout=timeout, capture=capture, env=dict(SAFE_ENV))

    def installed(self):
        result = self.command(['dpkg-query', '-W', '-f=${binary:Package}\t${db:Status-Abbrev}\t${Version}\n'])
        if result['status'] != 'OK':
            raise Blocked('dpkg安装状态读不到；不可当成缺包')
        output = {}
        for line in result['stdout'].splitlines():
            fields = line.split('\t')
            if len(fields) != 3 or len(fields[1]) != 3:
                raise Blocked('dpkg包状态格式未知；不可当成缺包')
            name, state, version = fields
            if state[2] != ' ' or state[1] not in ('i', 'c', 'n') or state[1] == 'i' and state[0] not in ('i', 'h'):
                raise Blocked('dpkg存在半安装/待处理/需重装状态: ' + name + ' (' + state + ')；先人工核对dpkg --audit，不自动repair')
            if state[1] == 'i':
                output[name.split(':')[0]] = version
        return output

    def snapshot(self):
        data = self.facts_reader() if self.facts_reader else self.io.call('facts')
        data = dict(data)
        data['arch'] = self.arch
        data['pve_manager_version'] = self.installed().get('pve-manager')
        return data

    def profile(self, facts):
        release = facts['os']
        pve = facts['pve_manager_version']
        if release.get('ID') == 'ubuntu' and release.get('VERSION_ID') in ('24.04', '26.04') and self.arch in ('x86_64', 'aarch64') and not facts['pve_present'] and not pve:
            expected = {'24.04': 'noble', '26.04': 'resolute'}[release['VERSION_ID']]
            if release.get('VERSION_CODENAME') != expected:
                raise Blocked('Ubuntu版本与代号冲突')
            return 'ubuntu'
        if release.get('ID') == 'debian' and release.get('VERSION_ID') == '13' and release.get('VERSION_CODENAME') == 'trixie' and self.arch == 'x86_64' and pve and pve.startswith('9.') and facts['pve_present']:
            return 'pve'
        raise Blocked('仅支持Ubuntu24.04/26.04 amd64/arm64与PVE9 Debian13 amd64；识别未知或冲突')

    def assert_hv04_identity(self, report=None, facts=None):
        if report is not None and report.get('role') != 'unit-hv-04':
            return
        facts = self.io.call('facts') if facts is None else facts
        hardware = self.io.call('hardware_identity')
        if facts['hostname'].lower().rstrip('.') not in ('unit-hv-04', 'unit-hv-04.unit.internal') or hardware != HV04_HARDWARE:
            raise Blocked('unit-hv-04角色仅限已核第三台实物：主机名、DMI UUID/序列号及nic1 MAC必须全部匹配；停止后续写入，不自动改名或绑定其他机器')
        if report is not None and facts['machine_id_sha256'] != report['identity']['machine_id_sha256']:
            raise Blocked('unit-hv-04的machine-id在执行阶段漂移，停止后续写入')
        return hardware

    def plan(self, role, timezone=False, tailscale=False, login=False):
        plan = dict(status='BLOCKED', role=role, profile=None, configs=[], packages=[], missing_packages=[],
                    options=dict(timezone=timezone, tailscale=tailscale, login=login),
                    identity_binding='OPERATOR_ATTESTED_NOT_CANONICAL', reasons=[],
                    notices=['角色由操作者本机确认，未与权威资产身份绑定。',
                             'APT将联网刷新索引，只请求缺失白名单及其必需的新依赖；模拟逐名披露新依赖，任何升级/移除/关键包变化停止。包维护脚本可能操作服务，NEEDRESTART_SUSPEND不能阻止全部postinst动作。',
                             '不自动重启；包安装不能自动卸载回退。'])
        try:
            if self.system != 'Linux':
                raise Blocked('当前不是Linux；此宿主不能初始化')
            if role not in ROLES:
                raise Blocked('未知角色')
            plan['integrity'] = self.io.call('integrity')
            facts = self.snapshot()
            plan['identity'] = facts
            if role == 'unit-hv-04':
                facts['hardware_identity'] = self.assert_hv04_identity(facts=facts)
                plan['identity_binding'] = 'PHYSICAL_HOST_BOUND_NOT_CANONICAL'
                plan['asset_id'] = '285h-02'
                plan['notices'].append('第三台物理身份已匹配；旧285h-02角色仍audit，正式库存/生产准入仍由原owner处理。')
            if ROLES[role] == 'audit':
                plan['status'] = 'AUDIT_ONLY'
                plan['reasons'].append('此角色仅允许审计，禁止初始化写入')
                return plan
            profile = self.profile(facts)
            plan['profile'] = profile
            if profile != ROLES[role]:
                raise Blocked('所选角色与本机系统分支冲突')
            if profile == 'ubuntu':
                if facts['guard_paths']:
                    raise Blocked('发现旧lab-egress-guard: ' + ', '.join(facts['guard_paths']) + '；请独立核对旧出口链，不自动删除/停用')
                if any(value != '0' for value in facts['forwarding'].values()) or len(facts['forwarding']) != 2:
                    raise Blocked('转发已开启或读数UNKNOWN；请独立核对/proc/sys/net/ipv4/ip_forward与ipv6 forwarding，不改NAT/网关')
                plan['configs'] = self.io.call('configs')
                plan['ssh_activation'] = self.ssh_activation()
                if plan['ssh_activation']['eligible']:
                    plan['notices'].append('必要时启动既有SSH service完成验收：仅active ssh.socket双向关联loaded/inactive ssh.service且仅缺/run/sshd时，执行systemctl start ssh.service，由systemd创建RuntimeDirectory；不enable、不改端口/认证/keys。')
                if any(item['changed'] and 'journald' in item['path'] for item in plan['configs']):
                    plan['notices'].append('journald配置变化时将实际重启systemd-journald.service并验证active。')
            elif facts['pve_workloads']:
                raise Blocked('现有PVE集群/Ceph/VM/CT配置保护: ' + ', '.join(facts['pve_workloads']))
            plan['packages'] = self.io.call('packages', profile=profile)
            if not all(re.fullmatch(r'[a-z0-9][a-z0-9+.-]+', name) for name in plan['packages']):
                raise Blocked('包白名单含无效名称')
            installed = self.installed()
            plan['missing_packages'] = [name for name in plan['packages'] if name not in installed]
            plan['installed_versions'] = {name: installed.get(name) for name in plan['packages']}
            plan['tailscale_existing'] = 'tailscale' in installed or bool(facts.get('tailscale_evidence'))
            if tailscale:
                daemon = self.command(['systemctl', 'is-active', 'tailscaled.service'])
                if daemon['status'] == 'OK':
                    plan['tailscale_existing'] = True
                elif not daemon.get('ran') or daemon.get('returncode') not in (3, 4):
                    raise Blocked('Tailscale daemon状态读不到；不能判定为全新安装')
            if timezone:
                plan['notices'].append('时区将设为Asia/Shanghai并验收；不改变RTC或NTP配置。')
            if tailscale:
                plan['notices'].append('可选Tailscale使用固定官方Signed-By源；新登录会增加覆盖接口、路由及netfilter；不接管DNS、不接受路由、不启用SSH。已有安装保留，登录另行人工处理。')
            if login and not tailscale:
                raise Blocked('登录选项必须同时选择Tailscale')
            plan['status'] = 'READY'
        except (Blocked, KeyError, ValueError) as exc:
            plan['reasons'].append(str(exc))
        return plan

    def step(self, report, name, argv, capture=False, timeout=300):
        self.assert_hv04_identity(report)
        record = dict(name=name, state='IN_PROGRESS', returncode=None, ran=None)
        report['steps'].append(record)
        self.io.call('report', report_dir=report['report_dir'], report=report)
        print('正在执行：' + name, flush=True)
        result = self.command(argv, capture=capture, timeout=timeout)
        state = 'PASS' if result['status'] == 'OK' else 'UNKNOWN' if result['status'] == 'TIMEOUT' else 'FAILED'
        record.update(state=state, returncode=result.get('returncode'), ran=result.get('ran', False))
        self.io.call('report', report_dir=report['report_dir'], report=report)
        print('步骤%s：%s（exit=%s）' % (name, state, result.get('returncode')), flush=True)
        if state != 'PASS':
            if argv[0] == 'apt-get':
                report['next_steps'].append('保留原APT源；若终端为401，核对enterprise/Ceph订阅凭据和适用仓库，不自动删源；先检查dpkg --audit与APT锁/进程，再人工运行dpkg --configure -a（可能执行维护脚本），确认状态后重新运行向导。')
            elif argv[0] == 'tailscale':
                report['next_steps'].append('Tailscale登录超时/取消，终端认证URL未保存；核对tailscale status后由操作者重新登录。')
            else:
                report['next_steps'].append('步骤失败或状态未知，停止后续写入；核对终端与系统日志后运行--check。')
            raise StepFailure(name + '失败或超时')
        return result

    def package_transaction(self, report, packages, installed):
        missing = [name for name in packages if name not in installed]
        if not missing:
            report['steps'].append(dict(name='packages', state='SKIPPED', reason='白名单已安装'))
            return
        self.step(report, 'apt-update', ['apt-get', 'update', '--error-on=any'])
        options = ['--no-remove', '--no-upgrade', '--no-install-recommends']
        simulation = self.step(report, 'apt-simulate', ['apt-get', '-s'] + options + ['install'] + missing, capture=True)
        observed = set()
        for line in simulation['stdout'].splitlines():
            if line.startswith('Remv '):
                raise StepFailure('APT模拟包含移除，停止')
            if line.startswith('Inst '):
                parts = line.split()
                name = parts[1].split(':')[0]
                observed.add(name)
                if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]+', name) or CRITICAL.match(name) or name in installed or len(parts) > 2 and parts[2].startswith('['):
                    raise StepFailure('APT模拟包含升级或关键包变化: ' + name + '；需人工核对，向导不自动接受')
        for line in simulation['stdout'].splitlines():
            if line.startswith('Conf '):
                name = line.split()[1].split(':')[0]
                if name not in observed:
                    raise StepFailure('APT模拟包含非本次新增包的配置/repair动作: ' + name + '；停止并人工核对dpkg --audit')
        dependencies = sorted(observed - set(missing))
        report.setdefault('apt_new_dependencies', []).extend(dependencies)
        if dependencies:
            print('APT模拟新增必需依赖（不升级既有包）：' + ', '.join(dependencies), flush=True)
        self.step(report, 'apt-install', ['apt-get', '-y'] + options + ['install'] + missing, timeout=900)
        after = self.installed()
        if any(name not in after for name in missing):
            raise StepFailure('APT退出成功但缺包仍存在')

    def tailscale(self, plan, report):
        if not plan['options']['tailscale']:
            report['steps'].append(dict(name='tailscale', state='SKIPPED', reason='未选择'))
            return
        if plan['tailscale_existing']:
            report['steps'].append(dict(name='tailscale', state='PRESERVED', reason='发现现有包/CLI/daemon/注册state，不改源、不安装、不up、不reset、不重新认证'))
            return
        codename = plan['identity']['os']['VERSION_CODENAME']
        distribution = 'ubuntu' if plan['profile'] == 'ubuntu' else 'debian'
        if (distribution, codename) not in (('ubuntu', 'noble'), ('ubuntu', 'resolute'), ('debian', 'trixie')):
            raise StepFailure('Tailscale系统映射未验证')
        keyfile = report['report_dir'] + '/tailscale-public.gpg'
        url = 'https://pkgs.tailscale.com/stable/' + distribution + '/' + codename + '.noarmor.gpg'
        self.step(report, 'tailscale-key-download', ['curl', '--fail', '--show-error', '--silent', '--proto', '=https', '--tlsv1.2', '--max-time', '45', '--output', keyfile, url], timeout=60)
        source = 'deb [signed-by=/usr/share/keyrings/work-agent-tailscale.gpg] https://pkgs.tailscale.com/stable/' + distribution + ' ' + codename + ' main\n'
        self.assert_hv04_identity(report)
        source_step = dict(name='tailscale-source', state='IN_PROGRESS', paths=['/usr/share/keyrings/work-agent-tailscale.gpg', '/etc/apt/sources.list.d/work-agent-tailscale.list'])
        report['steps'].append(source_step)
        self.io.call('report', report_dir=report['report_dir'], report=report)
        self.io.call('tailscale_source', keyfile=keyfile, source=source)
        source_step['state'] = 'PASS'
        self.io.call('report', report_dir=report['report_dir'], report=report)
        self.package_transaction(report, ['tailscale'], self.installed())
        self.step(report, 'tailscaled-enable', ['systemctl', 'enable', '--now', 'tailscaled.service'])
        if not plan['options']['login']:
            report['next_steps'].append('Tailscale已安装，尚未登录；需操作者另行在本机终端登录。')
            report['status'] = 'PARTIAL'
            return
        self.step(report, 'tailscale-login', ['tailscale', 'up', '--accept-dns=false', '--accept-routes=false', '--ssh=false'], timeout=180)
        state = self.command(['tailscale', 'status', '--json'])
        try:
            connected = state['status'] == 'OK' and json.loads(state['stdout']).get('BackendState') == 'Running'
        except (ValueError, TypeError):
            connected = False
        if not connected:
            raise StepFailure('Tailscale未验证为Running；认证响应不保存')

    def ssh_activation(self):
        """只读识别既有socket与service的双向关联，不触发连接。"""
        socket = self.command(['systemctl', 'show', 'ssh.socket', '--property=LoadState', '--property=ActiveState', '--property=Triggers'])
        service = self.command(['systemctl', 'show', 'ssh.service', '--property=LoadState', '--property=ActiveState', '--property=TriggeredBy'])
        def properties(result):
            return dict(line.split('=', 1) for line in (result.get('stdout') or '').splitlines() if '=' in line)
        left, right = properties(socket), properties(service)
        known = socket['status'] == 'OK' and service['status'] == 'OK'
        linked = 'ssh.service' in left.get('Triggers', '').split() and 'ssh.socket' in right.get('TriggeredBy', '').split()
        eligible = known and linked and left.get('LoadState') == 'loaded' and left.get('ActiveState') == 'active' and right.get('LoadState') == 'loaded' and right.get('ActiveState') == 'inactive'
        return dict(eligible=eligible, socket_state=left.get('ActiveState', 'UNKNOWN'),
                    service_state=right.get('ActiveState', 'UNKNOWN'), service_load=right.get('LoadState', 'UNKNOWN'),
                    linked=linked, readable=known)

    def activate_existing_ssh(self, plan, report):
        """只在预览覆盖的Ubuntu冷socket场景启动既有service。"""
        if plan['profile'] != 'ubuntu' or not plan.get('ssh_activation', {}).get('eligible'):
            return
        current = self.ssh_activation()
        if not current['eligible']:
            report['steps'].append(dict(name='ssh-service-start', state='SKIPPED', reason='既有SSH关联/状态已改变或service已active，不启动'))
            return
        syntax = self.command(['sshd', '-t'])
        missing_runtime = (syntax['status'] == 'FAILED' and syntax.get('ran') and
                           (syntax.get('stderr') or '').strip() == 'Missing privilege separation directory: /run/sshd' and
                           not (syntax.get('stdout') or '').strip())
        if not missing_runtime:
            report['steps'].append(dict(name='ssh-service-start', state='SKIPPED', reason='不是单独缺少/run/sshd的冷socket情形；保留严格SSH验收，不修复其他语法错误'))
            return
        self.step(report, 'ssh-service-start', ['systemctl', 'start', 'ssh.service'])

    def check(self, role):
        plan = self.plan(role)
        result = dict(status='PARTIAL', plan=plan, checks={})
        if plan['status'] not in ('READY', 'AUDIT_ONLY'):
            result['status'] = 'BLOCKED'
            return result
        if self.system != 'Linux':
            result['status'] = 'BLOCKED'
            return result
        syntax = self.command(['sshd', '-t'])
        service = self.command(['systemctl', 'is-active', 'ssh.service'])
        socket = self.command(['systemctl', 'is-active', 'ssh.socket'])
        listeners = self.command(['ss', '-H', '-ltnp'])
        socket_listen = self.command(['systemctl', 'show', 'ssh.socket', '--property=Listen', '--value']) if socket['status'] == 'OK' else {'status': 'FAILED', 'stdout': ''}
        socket_ports = set(re.findall(r':([0-9]+)\s+\(Stream\)', socket_listen['stdout'] or ''))
        listener_ok = False
        if listeners['status'] == 'OK':
            for line in (listeners['stdout'] or '').splitlines():
                fields = line.split()
                if len(fields) < 4:
                    continue
                local_port = fields[3].rsplit(':', 1)[-1]
                if '"sshd"' in line or ('"systemd"' in line and socket_listen['status'] == 'OK' and local_port in socket_ports):
                    listener_ok = True
        ssh_ok = syntax['status'] == 'OK' and (service['status'] == 'OK' or socket['status'] == 'OK') and listener_ok
        result['checks']['ssh'] = dict(state='PASS' if ssh_ok else 'PARTIAL', syntax_returncode=syntax.get('returncode'), service_returncode=service.get('returncode'), socket_returncode=socket.get('returncode'),
                                       guidance='' if ssh_ok else '确认安装器已勾选OpenSSH server；人工核对sshd -t、ssh.socket/ssh.service及监听。可在批准后安装openssh-server，本向导不改SSH入口。')
        result['checks']['packages'] = dict(state='PASS' if not plan['missing_packages'] else 'PARTIAL', missing=plan['missing_packages'])
        if plan['profile'] == 'ubuntu':
            apt = self.command(['apt-config', 'dump'])
            effective = {}
            for key, value in re.findall(r'^(Unattended-Upgrade::Automatic-Reboot(?:-WithUsers)?)\s+"([^"]+)";', apt['stdout'] or '', re.M):
                effective[key] = value
            apt_ok = apt['status'] == 'OK' and all(effective.get(key) == 'false' for key in ('Unattended-Upgrade::Automatic-Reboot', 'Unattended-Upgrade::Automatic-Reboot-WithUsers'))
            journal = self.command(['systemd-analyze', 'cat-config', 'systemd/journald.conf'])
            section = ''
            config = {}
            for line in (journal['stdout'] or '').splitlines():
                line = line.strip()
                if line.startswith('['):
                    section = line
                elif section == '[Journal]' and '=' in line and not line.startswith(('#', ';')):
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()
            active = self.command(['systemctl', 'is-active', 'systemd-journald.service'])
            journal_ok = journal['status'] == 'OK' and active['status'] == 'OK' and all(config.get(key) == value for key, value in {'SystemMaxUse': '512M', 'RuntimeMaxUse': '64M', 'MaxRetentionSec': '14day'}.items())
            result['checks']['apt_policy'] = {'state': 'PASS' if apt_ok else 'PARTIAL'}
            result['checks']['journald'] = {'state': 'PASS' if journal_ok else 'PARTIAL'}
        if all(item['state'] == 'PASS' for item in result['checks'].values()):
            result['status'] = 'PASS'
        return result

    def apply(self, plan, confirmed=False, interactive=False, uid=None, report_base='/var/lib/work-agent/fleet-setup'):
        report = dict(status='BLOCKED', steps=[], backups=[], next_steps=[],
                      role=plan.get('role'), identity_binding=plan.get('identity_binding', 'OPERATOR_ATTESTED_NOT_CANONICAL'),
                      started_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      rollback_notice='包安装不能自动撤销；仅本工具配置提供逐文件备份和带摘要的人工恢复说明。')
        directory = None
        try:
            if not confirmed or not interactive or (os.geteuid() if uid is None else uid) != 0 or self.system != 'Linux':
                raise Blocked('apply必须Linux root、TTY且已确认预览')
            if self.rootfs == Path('/') and platform.system() != 'Linux':
                raise Blocked('真实runner只允许实际Linux宿主，拒绝伪装system身份')
            if plan.get('status') != 'READY':
                raise Blocked('计划不可执行: ' + ','.join(plan.get('reasons', [])))
            integrity = self.io.call('integrity')
            if integrity['state'] != 'VERIFIED':
                raise Blocked('apply拒绝无清单的UNPACKAGED开发树')
            fresh = self.plan(plan['role'], **plan['options'])
            if fresh != plan:
                raise Blocked('预览后身份、保护条件、包或配置已漂移；请重新预览')
            outstanding = self.io.call('prior_transactions', base=str(report_base))
            if outstanding:
                raise Blocked('存在状态未知/未结束的先前事务，禁止自动重试: ' + ', '.join(outstanding) + '；先核对dpkg --audit及APT/dpkg/postinst后代和锁，不自动repair/删锁。人工恢复确认后将该run目录移至保留归档目录，再重新预览。')
            directory = self.io.call('report_dir', base=str(report_base))
            report['report_dir'] = directory
            report['report_path'] = directory + '/report.json'
            report['identity'] = plan['identity']
            prechecked = self.check(plan['role'])
            report['pre_checks'] = prechecked['checks']
            if prechecked['status'] == 'BLOCKED':
                raise Blocked('初始化前独立检查BLOCKED，停止所有后续初始化写入；重新核对身份与保护条件')
            report['planned_configs'] = plan['configs']
            report['source'] = integrity
            report['status'] = 'RUNNING'
            self.io.call('report', report_dir=directory, report=report)
            self.package_transaction(report, plan['packages'], self.installed())
            for item in plan['configs']:
                config_step = dict(name=item['path'], state='IN_PROGRESS', backup_candidate=directory + '/backup-' + Path(item['path']).name)
                report['steps'].append(config_step)
                self.io.call('report', report_dir=directory, report=report)
                outcome = self.io.call('apply_config', item=item, report_dir=directory)
                if outcome['changed']:
                    report['backups'].append(outcome['backup'])
                config_step['state'] = 'PASS' if outcome['changed'] else 'SKIPPED'
                self.io.call('report', report_dir=directory, report=report)
            if any('journald' in backup['path'] for backup in report['backups']):
                self.step(report, 'journald-restart', ['systemctl', 'restart', 'systemd-journald.service'])
            if plan['options']['timezone']:
                self.step(report, 'timezone', ['timedatectl', 'set-timezone', 'Asia/Shanghai'])
                check = self.command(['timedatectl', 'show', '--property=Timezone', '--value'])
                if check['status'] != 'OK' or check['stdout'].strip() != 'Asia/Shanghai':
                    raise StepFailure('时区有效值验收失败')
            self.tailscale(plan, report)
            self.activate_existing_ssh(plan, report)
            checked = self.check(plan['role'])
            report['checks'] = checked['checks']
            report['package_versions'] = self.installed()
            if checked['status'] == 'PASS' and report['status'] == 'RUNNING':
                report['status'] = 'PASS'
            if checked['status'] != 'PASS':
                report['status'] = 'PARTIAL'
                report['next_steps'].append('基线实际检查未全部通过，尤其SSH入口须现场核对；请运行--check查看。')
        except Blocked as exc:
            report['status'] = 'PARTIAL' if directory else 'BLOCKED'
            report['first_error'] = str(exc)
            report['next_steps'].append(str(exc))
        except (StepFailure, KeyboardInterrupt) as exc:
            report['status'] = 'PARTIAL'
            report['first_error'] = str(exc) or '操作员中断；已执行动作需核对'
            report['next_steps'].append(report['first_error'])
        finally:
            if directory:
                try:
                    self.io.call('report', report_dir=directory, report=report)
                except Blocked as exc:
                    report['status'] = 'PARTIAL'
                    report.setdefault('first_error', str(exc))
                    report['next_steps'].append('最终报告落盘失败，保留前次回执；终端错误: ' + str(exc))
        return report
