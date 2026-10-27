"""memory_secret_scan 的合同测试：两档闸的判据必须自洽。

只在本机临时目录里造夹具，不读任何真实密钥、不联网、不碰用户的真实面。

存在理由（2026-10-21）：这个扫描器是「记忆体系密钥暴露面」的唯一判据，而它
自己就踩过两次坑 ——
  ① 判据用文本模式扫二进制（.lance / .sqlite）→ 假阴性
  ② 用被验对象（funes）自己的判定来判 → 漏掉 funes ruleset 覆盖不到的形态
所以判据的两条性质必须被钉住：二进制不漏、非登记形态也报。
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
SCRIPT = ROOT / 'scripts' / 'memory_secret_scan.py'
HOME = Path.home()
DETECTORS = HOME / 'local-ops/bin/secret-scan'
REGISTRY = HOME / 'local-ops/config/secrets/registry.yaml'

# 测试专用检测器 mock。
#
# 为什么不用真检测器：真检测器在 ~/local-ops/bin/secret-scan，CI 机器上没有 ——
# 上一会话把这一步加进 CI 时没解决这一点，跑上去必然是「缺少检测器」退出码 2。
# 判据合同要测的是「两档闸的行为」，不是「真检测器覆盖了多少形态」，
# 所以这里自带一份最小形态集，测试就自包含了。
MOCK_DETECTOR = '''#!/usr/bin/env python3
"""测试用检测器 mock —— 只含本测试用到的密钥形态。"""
DETECTORS = [
    ("openai", r"sk-(?:proj-)?[A-Za-z0-9_\\-]{32,}"),
]
'''


def load_module():
    spec = importlib.util.spec_from_file_location('memory_secret_scan_mod', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fingerprint(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()[:10]


class SurfaceListContract(unittest.TestCase):
    """面清单必须覆盖：funes 索引层、远端镜像、agent 会话聚合面、真源。"""

    def setUp(self):
        self.mod = load_module()
        self.names = {s[0] for s in self.mod.SURFACES}

    def test_core_surfaces_present(self):
        for required in ('funes-index', 'funes-spool', 'funes-pushed', 'hf-mirror',
                         'agent-sessions', 'magpie-recovery', 'magpie-config'):
            self.assertIn(required, self.names, f'面 {required} 缺失')

    def test_orca_and_gbrain_present(self):
        """2026-10-21 普查新发现：Orca 是覆盖 20 个 agent 的会话检索层，
        gbrain 是 MOS 的 PGlite 后端 —— 两者都是真实的暴露面，必须在扫。"""
        self.assertIn('orca-vault', self.names)
        self.assertIn('gbrain', self.names)

    def test_runtime_db_and_state_root_present(self):
        """2026-10-22 实测：mavis 运行态数据库曾存 127 处已登记密钥明文，
        ~/.local/state 下的脱敏前备份 / 隔离区有 873 处 —— 两者此前都不在面清单里，
        闸门因此看不见它们。面清单必须覆盖这两处，否则「Tier1 零命中」是假保证。"""
        self.assertIn('mavis-runtime-db', self.names)
        self.assertIn('local-state', self.names)

    def test_state_root_is_not_a_fast_surface(self):
        """local-state 有 9.6GB，进快面会把每次快扫拖成十几分钟。
        它必须是 full 面 —— 慢，但不能不扫。"""
        fast = {s[0]: s[2] for s in self.mod.SURFACES}
        self.assertFalse(fast['local-state'], 'local-state 不得进快面')
        self.assertTrue(fast['mavis-runtime-db'], '运行态数据库只有 161MB，应进快面')

    def test_agent_sessions_covers_many_agents(self):
        """会话落盘目录就是暴露面本身。新增 agent 必须被并进来。"""
        roots = ' '.join(str(p) for p in self.mod.AGENT_SESSION_ROOTS)
        for agent in ('.claude/projects', '.codex', '.kiro/sessions', '.copilot/session-state'):
            self.assertIn(agent, roots, f'agent 会话根 {agent} 未纳入')

    def test_magpie_config_marked_as_source(self):
        """magpie 现行配置是密钥真源，允许含明文但必须被标成 source，
        否则会对它报警，噪声淹没真信号。"""
        src = {s[0]: s[3] for s in self.mod.SURFACES}
        self.assertTrue(src['magpie-config'])

    def test_surfaces_have_no_plaintext_key_material(self):
        """面清单本身不得含明文密钥 —— 它会进仓、进 CI 日志。"""
        blob = json.dumps([list(s) for s in self.mod.SURFACES])
        self.assertNotIn('sk-', blob.replace('masked-', ''))

    @unittest.skipUnless(os.path.exists(os.path.expanduser('~/.codex')),
                         '仅开发机本地检查：CI 上没有这些 agent 目录')
    def test_aggregated_surface_roots_all_exist(self):
        """面清单里聚合面的每个根在本机都应存在 —— 根没了说明清单已过期，
        而过期的根会让那个面变成新的静默零。
        （2026-10-22 实测抓到 ~/.droid 已不存在，已从清单移除。）

        2026-10-22 订正（mini 上实测暴露）：面清单是**跨机共享**的一份并集，
        而 mini 与 MBP 装的 agent 不一样 —— mini 没有 `.kimi-code` / `.prime`，
        `.reasonix` 也只装了 skills、没有会话落盘目录。原来的「每个根都必须存在」
        只在清单策展机（MBP）上成立，在 mini 上是假红。
        判据改为：**该 agent 在本机确实是会话落盘位置、却缺清单里这个根**，
        才算清单过期；agent 本机没装、或装了但不落盘会话 → 该根在本机不适用。
        """
        home = os.path.expanduser('~')
        session_dirs = {'sessions', 'projects', 'session-state', 'session',
                        'chats', 'chat', 'conversation', 'conversations'}
        for name, path, _fast, _source in self.mod.SURFACES:
            roots = [b.strip() for b in path.split(',') if b.strip()]
            if len(roots) < 2:
                continue
            for root in roots:
                if os.path.exists(root):
                    continue
                relative = os.path.relpath(root, home)
                family = os.path.join(home, relative.split(os.sep)[0])
                if not os.path.isdir(family):
                    continue  # 该 agent 本机未安装
                stores_sessions = any(
                    entry in session_dirs and os.path.isdir(os.path.join(family, entry))
                    for entry in os.listdir(family)
                )
                if not stores_sessions:
                    continue  # 该 agent 本机不落盘会话，该根不适用
                self.fail(f'面 {name} 的根不存在且该 agent 本机确有会话落盘: {root}')


class RegistryParsingContract(unittest.TestCase):
    """登记表解析不能依赖 PyYAML —— 它只装在 user site-packages，换机器就没了。"""

    def setUp(self):
        self.mod = load_module()

    def test_minimal_parser_reads_live_and_retired_fingerprints(self):
        text = ('secrets:\n'
                '- id: key-a\n'
                '  source: external\n'
                '  provider: 示例 · 说明\n'
                '  consumers:\n'
                '  - 某个脚本\n'
                '  fingerprints:\n'
                '  - aaaaaaaaaa\n'
                '  - bbbbbbbbbb\n'
                '- id: key-b\n'
                '  retired_fingerprints:\n'
                '  - cccccccccc\n')
        known = self.mod._parse_registry_minimal(text)
        self.assertEqual(known.get('aaaaaaaaaa'), 'key-a')
        self.assertEqual(known.get('bbbbbbbbbb'), 'key-a')
        self.assertEqual(known.get('cccccccccc'), 'key-b(retired)')
        self.assertNotIn('某个脚本', known.values(), '非指纹字段不得被误当成指纹')

    def test_minimal_parser_matches_pyyaml_on_real_registry(self):
        """内置解析器与 PyYAML 对真实注册表的读数必须一致 —— 否则两台机器判据不同。"""
        reg = REGISTRY
        if not reg.exists():
            self.skipTest('本机没有密钥登记表')
        text = reg.read_text(encoding='utf-8')
        minimal = self.mod._parse_registry_minimal(text)
        try:
            import yaml
        except ImportError:
            self.skipTest('本机没有 PyYAML')
        full = self.mod.load_known(reg)
        self.assertEqual(minimal, full, '内置解析器与 PyYAML 读数不一致')

    def test_empty_registry_is_environment_error(self):
        """登记表读不出内容 → 必须退出码 2（环境错误）。

        不能带空登记表继续跑：那样所有命中都是 Tier2，Tier1 闸门永远不可能阻断，
        工具还会打印「✅ Tier1 零命中」。
        """
        tmp = tempfile.mkdtemp(prefix='memscan-emptyreg-')
        try:
            det = Path(tmp) / 'secret-scan'
            det.write_text(MOCK_DETECTOR, encoding='utf-8')
            reg = Path(tmp) / 'registry.yaml'
            reg.write_text('# 空表\n', encoding='utf-8')
            surf = Path(tmp) / 'surfaces.txt'
            face = Path(tmp) / 'face'
            face.mkdir()
            (face / 'a.txt').write_bytes(b'sk-' + b'K' * 32)
            surf.write_text(f'face|{face}|1|\n', encoding='utf-8')
            env = dict(os.environ)
            env['MEMORY_SCAN_DETECTORS'] = str(det)
            env['MEMORY_SCAN_REG'] = str(reg)
            env['MEMORY_SCAN_SURFACES'] = str(surf)
            res = _br.run_compat([sys.executable, str(SCRIPT), '--json'],
                                 capture_output=True, text=True, env=env, timeout=120)
            self.assertEqual(res.returncode, 2, '登记表为空必须报环境错误（码 2），不能报零命中')
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


class TwoTierJudgeContract(unittest.TestCase):
    """两档闸的判据行为：登记的阻断、未登记的也要报。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='memscan-test-')
        self.tmp = Path(self.tmp)
        # 自带检测器 mock —— 不依赖本机 ~/local-ops，CI 上同样可跑
        self.detector = self.tmp / 'secret-scan'
        self.detector.write_text(MOCK_DETECTOR, encoding='utf-8')
        # 必须匹配检测形态：openai 形态 = sk- + >=32 位字母数字
        self.known = b'sk-' + b'K' * 32
        self.known_fp = fingerprint(self.known)
        # 造一个只含这条指纹的登记表
        self.reg = self.tmp / 'registry.yaml'
        self.reg.write_text(
            'secrets:\n'
            f'- id: test-key\n  source: external\n  fingerprints:\n  - {self.known_fp}\n',
            encoding='utf-8')
        self.surf = self.tmp / 'surfaces.txt'
        self.root = self.tmp / 'face'
        self.root.mkdir()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, extra=()):
        env = dict(os.environ)
        env['MEMORY_SCAN_DETECTORS'] = str(self.detector)
        env['MEMORY_SCAN_REG'] = str(self.reg)
        env['MEMORY_SCAN_SURFACES'] = str(self.surf)
        return _br.run_compat([sys.executable, str(SCRIPT), '--json', *extra],
                              capture_output=True, text=True, env=env, timeout=180)

    def _write_surface(self, name, path, fast='1', source=''):
        line = f'{name}|{path}|{fast}|{source}\n'
        with open(self.surf, 'a', encoding='utf-8') as fh:
            fh.write(line)

    def test_registered_fingerprint_is_tier1_and_blocks(self):
        (self.root / 'a.txt').write_bytes(b'prefix ' + self.known + b' suffix')
        self._write_surface('face', str(self.root))
        res = self._run()
        self.assertEqual(res.returncode, 1, 'Tier1 命中必须阻断')
        data = json.loads(res.stdout)
        self.assertEqual(data['tier1_total'], 1)
        self.assertIn(self.known_fp, data['surfaces'][0]['tier1'])

    def test_unregistered_shape_is_tier2_and_reported(self):
        """未登记的密钥形态必须报出来 —— funes 自己的 push 闸就是漏在这里：
        它只认登记指纹，登记表没覆盖的形态一律静默放行。"""
        other = b'sk-' + b'Z' * 32
        (self.root / 'b.txt').write_bytes(b'prefix ' + other + b' suffix')
        self._write_surface('face', str(self.root))
        res = self._run()
        data = json.loads(res.stdout)
        self.assertEqual(data['tier2_total'], 1)
        self.assertIn(fingerprint(other), data['surfaces'][0]['tier2'])

    def test_strict_turns_tier2_into_a_failure(self):
        other = b'sk-' + b'Z' * 32
        (self.root / 'c.txt').write_bytes(other)
        self._write_surface('face', str(self.root))
        self.assertEqual(self._run(('--strict',)).returncode, 1)
        self.assertEqual(self._run().returncode, 0, '非 strict 模式下 Tier2 不阻断')

    def test_source_surface_is_excluded_from_totals(self):
        (self.root / 'd.txt').write_bytes(self.known)
        self._write_surface('face', str(self.root), source='source')
        res = self._run()
        data = json.loads(res.stdout)
        self.assertEqual(data['tier1_total'], 0, '真源面不计入 Tier1')
        self.assertEqual(res.returncode, 0)

    def test_binary_files_are_scanned(self):
        """二进制必须按字节扫 —— 早期用文本模式扫 .lance 得到过假阴性。"""
        (self.root / 'e.bin').write_bytes(b'\x00\x01' + self.known + b'\x00\xff')
        self._write_surface('face', str(self.root))
        res = self._run()
        self.assertEqual(json.loads(res.stdout)['tier1_total'], 1)

    def test_output_never_contains_plaintext(self):
        """输出只能是指纹与计数 —— 明文进日志等于再泄漏一次。"""
        (self.root / 'f.txt').write_bytes(self.known)
        self._write_surface('face', str(self.root))
        res = self._run()
        self.assertNotIn(self.known.decode(), res.stdout)
        self.assertNotIn(self.known.decode(), res.stderr)

    def test_single_file_surface_is_scanned(self):
        """面路径指向单个文件时必须被扫到。

        2026-10-22 实测的坑：os.walk 对「文件」产出为空，于是面清单里一个
        文件级路径会静默得到 files=0 / 零命中 —— 看起来像干净，实际根本没扫。
        """
        target = self.root / 'single.db'
        target.write_bytes(self.known)
        self._write_surface('face', str(target))
        res = self._run()
        self.assertEqual(res.returncode, 1, '文件级面必须被扫到并阻断')
        data = json.loads(res.stdout)
        self.assertEqual(data['surfaces'][0]['files'], 1, '文件级面必须计入文件数')
        self.assertEqual(data['tier1_total'], 1)

    def test_comma_aggregated_surface_is_scanned(self):
        """聚合面（逗号分隔的多个根）必须被扫到。

        2026-10-22 实测的第三个静默零：主循环用 os.path.exists(整串) 判断面是否存在，
        对逗号拼接的路径恒为 False —— 整个面被跳过并报「零命中」。
        agent-sessions（.claude/projects / .codex / .kiro/sessions / .copilot/session-state …）
        此前就是这样一次都没跑过的。
        """
        a = self.root / 'a-part'
        b = self.root / 'b-part'
        a.mkdir()
        b.mkdir()
        (a / 'x.txt').write_bytes(self.known)
        self._write_surface('face', f'{a},{b}')
        res = self._run()
        self.assertEqual(res.returncode, 1, '聚合面必须被扫到并阻断')
        data = json.loads(res.stdout)
        self.assertEqual(data['surfaces'][0]['files'], 1, '聚合面必须计入文件数')
        self.assertEqual(data['tier1_total'], 1)


if __name__ == '__main__':
    unittest.main()
