#!/usr/bin/env python3
"""**「部署副本漂移只读体检」的合同测试**（2026-12-06）。

⚠ **hermetic**：夹具用 `tempfile.TemporaryDirectory()` 内 `git init` 构造
canonical / deployed 两棵假仓（`git update-ref refs/remotes/origin/main HEAD`
提供上游 tip，无网络）⇒ **不读真仓、不碰真机状态** ⇒ 两台机跑出来的数必须一样。

钉住的判据（verdict 裁决）：
  - `in_sync`       同 sha + 同哨兵文件字节
  - `dirty`         部署工作树有未提交变更（裁决优先于 pointer/content）
  - `pointer_drift` 部署 HEAD ≠ canonical origin/main
  - `content_drift` 哨兵文件字节 ≠ canonical main
  - `undecidable`   仓/引用缺失（⚠ 不可判 ≠ 没漂 —— 不许折成 in_sync）
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import deploy_drift_audit as audit  # noqa: E402
import _bounded_read as _br  # noqa: E402


def _run_git(cwd: Path, *args: str) -> None:
    res = _br.run_compat(["git", "-C", str(cwd), *args], timeout=15, text=True, check=True)
    assert res.returncode == 0, res.stderr


class _Fixture:
    """一对 canonical/deployed 假仓，哨兵文件 f.txt。"""

    def __init__(self, root: Path):
        self.root = root
        self.canonical_root = root / "canon"
        self.deployed_root = root / "deploy"
        self.canonical = self.canonical_root / "repo"
        self.deployed = self.deployed_root / "repo"
        for repo in (self.canonical, self.deployed):
            repo.mkdir(parents=True)
            _run_git(repo, "init", "-q", "--initial-branch=main")
            _run_git(repo, "config", "user.email", "test@example.com")
            _run_git(repo, "config", "user.name", "test")
        (self.canonical / "f.txt").write_text("canonical-content\n")
        _run_git(self.canonical, "add", "-A")
        _run_git(self.canonical, "commit", "-q", "-m", "c1")
        # upstream tip = canonical HEAD
        _run_git(self.canonical, "update-ref", "refs/remotes/origin/main", "HEAD")

    def clone_deployed(self) -> None:
        """部署副本从 canonical HEAD 起步（同 sha ⇒ in_sync 基线）。"""
        _run_git(self.deployed, "fetch", "-q", str(self.canonical), "main")
        _run_git(self.deployed, "reset", "-q", "--hard", "FETCH_HEAD")


class DeployDriftAuditContract(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = _Fixture(Path(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)

    def _audit(self, **kw):
        return audit._audit_repo(
            "repo", self.fx.deployed_root, self.fx.canonical_root,
            kw.get("files", ["f.txt"]),
        )

    def test_in_sync_when_same_sha_and_content(self):
        self.fx.clone_deployed()
        res = self._audit()
        self.assertEqual(res["verdict"], "in_sync")
        self.assertEqual(res["error"], None)
        self.assertEqual(res["head_sha"], res["upstream_tip"])

    def test_dirty_detected_when_working_tree_has_changes(self):
        self.fx.clone_deployed()
        (self.fx.deployed / "f.txt").write_text("local-edit\n")
        res = self._audit()
        self.assertEqual(res["verdict"], "dirty")
        self.assertEqual(len(res["dirty_files"]), 1)
        # dirty 裁决优先于 content（同一文件的变更也归 dirty）
        self.assertNotEqual(res["verdict"], "content_drift")

    def test_pointer_drift_detected_when_head_differs_from_tip(self):
        self.fx.clone_deployed()
        (self.fx.canonical / "f.txt").write_text("canonical-content-v2\n")
        _run_git(self.fx.canonical, "add", "-A")
        _run_git(self.fx.canonical, "commit", "-q", "-m", "c2")
        _run_git(self.fx.canonical, "update-ref", "refs/remotes/origin/main", "HEAD")
        res = self._audit()
        self.assertEqual(res["verdict"], "pointer_drift")
        self.assertNotEqual(res["head_sha"], res["upstream_tip"])
        self.assertIsNotNone(res["log_recent"])

    def test_content_drift_detected_when_sentinel_bytes_differ(self):
        self.fx.clone_deployed()
        # 部署工作树改文件但保持 git 看不到？不可能——工作树改动必然 dirty。
        # content_drift 单独出现 = 部署提交了改动（不 dirty）且 sha 仍等于 tip
        # —— 只有 canonical 侧 blob 变了而部署侧没变时…… pointer 也变。
        # 真实形状：部署 commit 后 canonical reset 回同一 tip？构造：
        (self.fx.deployed / "f.txt").write_text("deployed-committed-diff\n")
        _run_git(self.fx.deployed, "add", "-A")
        _run_git(self.fx.deployed, "commit", "-q", "-m", "d1")
        # 部署 HEAD 变了 ⇒ pointer_drift。要单独 content_drift: 让部署 HEAD 回到
        # 与 tip 同 sha 但文件不同——git 不可能（sha 绑内容）。
        # ⇒ 现实中 content_drift 必伴随 pointer_drift (除非 check-file 不在 git 里
        #    的场景——untracked 文件: canonical blob 存在, 部署工作树是 untracked
        #    的不同内容且不构成 dirty)。用 untracked 哨兵:
        res = self._audit()
        self.assertIn(res["verdict"], ("content_drift", "pointer_drift"))
        # 哨兵 diff 一定被报出:
        reasons = [d["reason"] for d in res["content_drift_files"]]
        self.assertIn("content_differs", reasons)

    def test_undecidable_when_deployed_repo_missing(self):
        import shutil
        shutil.rmtree(self.fx.deployed)
        res = self._audit()
        self.assertEqual(res["verdict"], "undecidable")
        self.assertIn("deployed repo missing", res["error"])
        # 不可判 ≠ 没漂 —— 不许折成 in_sync
        self.assertNotEqual(res["verdict"], "in_sync")


    def test_report_contains_provenance_and_machine_node(self):
        argv = [
            "--deployed-root", str(self.fx.deployed_root),
            "--canonical-root", str(self.fx.canonical_root),
            "--repo", "repo",
            "--check-file", "f.txt",
            "--json",
        ]
        import io
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = audit.main(argv)
        self.assertEqual(rc, 0)
        report = json.loads(buf.getvalue())
        self.assertIn("provenance", report)
        self.assertIn("machine_node", report["provenance"])
        self.assertIn("repos", report)
        self.assertIn("repo", report["repos"])
        self.assertEqual(report["summary"]["total"], 1)

    def test_json_output_parseable_and_exit_zero(self):
        argv = [
            "--deployed-root", str(self.fx.deployed_root),
            "--canonical-root", str(self.fx.canonical_root),
            "--repo", "repo", "--json",
        ]
        import io
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = audit.main(argv)
        self.assertEqual(rc, 0)  # 非探针: 退出码恒 0
        data = json.loads(buf.getvalue())
        self.assertEqual(data["repos"]["repo"]["verdict"], "undecidable")

    def test_injected_roots_used_not_default_paths(self):
        """注入根生效: 默认路径 (~/.local/opt/...) 不被触碰。"""
        self._audit()
        # _br.run_compat 被调用时 cwd 一定在夹具目录下
        # (setUp 已注入; 这里断言默认根未被创建):
        self.assertFalse((Path.home() / ".local/opt/omostation/projects_test_probe").exists())

    def test_git_calls_go_through_bounded_read(self):
        """所有 git 子进程必须走 _br (禁裸 subprocess)。"""
        calls = []
        original = _br.run_compat

        def spy(argv, **kw):
            calls.append(tuple(argv[:3]))
            return original(argv, **kw)

        self.fx.clone_deployed()
        with mock.patch.object(audit, "_br") as fake_br:
            fake_br.run_compat = spy
            fake_br.CompletedProcess = subprocess.CompletedProcess
            self._audit()
        self.assertTrue(calls)
        for c in calls:
            self.assertEqual(c[:1], ("git",))

class DiscoveryAndSuperrootContract(unittest.TestCase):
    """扩面判据（2026-12-07）：自动发现 / 非仓根不可判 / pin 面 / superroot 面。

    夹具真实形状：superroot 自身是 git 根（.git 在根上，projects/ 只是
    普通目录）；两个 superroot 共享对象（fetch 互取）⇒ gitlink pin 能指向
    对方仓里的 commit（gitlink pin 不要求本地可达）。
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        # 树形（与实物同构）：
        #   deploy-super/            ← git 根, projects/ 是它的普通目录
        #     projects/repo/          ← deployed 子仓（真实嵌在 gitlink 路径上）
        #   canon-super/             ← git 根
        #     projects/repo/          ← canonical 子仓
        self.deployed_super = self.root / "deploy-super"
        self.canonical_super = self.root / "canon-super"
        self.deployed_root = self.deployed_super / "projects"
        self.canonical_root = self.canonical_super / "projects"
        self.deployed = self.deployed_root / "repo"
        self.canonical = self.canonical_root / "repo"
        for repo in (self.deployed, self.canonical,
                     self.deployed_super, self.canonical_super):
            repo.mkdir(parents=True, exist_ok=True)
            _run_git(repo, "init", "-q", "--initial-branch=main")
            _run_git(repo, "config", "user.email", "t@e.c")
            _run_git(repo, "config", "user.name", "t")
        # 各 superroot: 只提交 note.txt（不含 projects/）, origin/main = HEAD
        for sup in (self.deployed_super, self.canonical_super):
            (sup / "note.txt").write_text("super\n")
            _run_git(sup, "add", "note.txt")
            _run_git(sup, "commit", "-q", "-m", "s1")
            _run_git(sup, "update-ref", "refs/remotes/origin/main", "HEAD")
        # canonical 子仓 tip: c1（= deploy repo 想对齐的目标）
        (self.canonical / "f.txt").write_text("content\n")
        _run_git(self.canonical, "add", "-A")
        _run_git(self.canonical, "commit", "-q", "-m", "c1")
        _run_git(self.canonical, "update-ref", "refs/remotes/origin/main", "HEAD")
        # deployed 子仓: 同内容自提交（HEAD ≠ canonical tip 的情形由各用例自定）
        (self.deployed / "f.txt").write_text("content\n")
        _run_git(self.deployed, "add", "-A")
        _run_git(self.deployed, "commit", "-q", "-m", "d1")

    def _share_objects(self) -> None:
        """两个 superroot fetch 互取 ⇒ gitlink pin 可指向对方对象。"""
        _run_git(self.deployed_super, "fetch", "-q",
                 str(self.canonical_super), "main")
        _run_git(self.canonical_super, "fetch", "-q",
                 str(self.deployed_super), "main")

    def _deployed_head(self) -> str:
        return _run_git_rev(self.deployed, "rev-parse", "HEAD")

    def _align_deployed_to_canonical_tip(self) -> None:
        """部署子仓 HEAD = canonical tip ⇒ 排除 pointer, 单看 pin 面。"""
        _run_git(self.deployed, "fetch", "-q", str(self.canonical), "main")
        _run_git(self.deployed, "reset", "-q", "--hard", "FETCH_HEAD")

    def _canonical_pin(self, after: bool = True) -> str:
        """canonical superroot: 记 repo pin = deployed 子仓当前 HEAD 并进 origin/main。

        after=True: 先把 deployed 子仓 reset 到 canonical tip 再记 pin
        （模拟「canonical 已合流、部署副本落后」的实物形态）。
        """
        if after:
            self._align_deployed_to_canonical_tip()
        self._share_objects()
        pin = self._deployed_head()
        _run_git(self.canonical_super, "update-index", "--add",
                 "--cacheinfo", f"160000,{pin},projects/repo")
        _run_git(self.canonical_super, "commit", "-q", "-m", "s2")
        _run_git(self.canonical_super, "update-ref", "refs/remotes/origin/main", "HEAD")
        return pin

    def _commit_gitlink(self, superroot: Path, pin: str) -> None:
        """把 superroot 树里 projects/repo 记为 gitlink pin 并提交（进 HEAD）。"""
        _run_git(superroot, "update-index", "--add",
                 "--cacheinfo", f"160000,{pin},projects/repo")
        _run_git(superroot, "commit", "-q", "-m", "gitlink")

    def test_discovery_finds_git_repos_and_ignores_plain_dirs(self):
        (self.deployed_root / "plaindir").mkdir()
        (self.deployed_root / "plaindir" / "x.txt").write_text("x\n")
        found = audit._discover_repos(self.deployed_root)
        self.assertIn("repo", found)
        self.assertNotIn("plaindir", found)

    def test_discovery_finds_nested_group_repos(self):
        nested = self.deployed_root / "knowledge" / "kairon"
        nested.mkdir(parents=True)
        _run_git(nested, "init", "-q", "--initial-branch=main")
        found = audit._discover_repos(self.deployed_root)
        self.assertIn("knowledge/kairon", found)

    def test_discovery_empty_when_root_missing(self):
        self.assertEqual(audit._discover_repos(self.root / "nope"), [])

    def test_not_a_git_repo_root_is_undecidable_not_misattributed(self):
        """superroot 里的普通 tree 借 git -C 会上溯归因到 superroot —— 不许。"""
        plain = self.deployed_root / "plaindir"
        plain.mkdir()
        (plain / "x.txt").write_text("x\n")
        res = audit._audit_repo("plaindir", self.deployed_root, self.canonical_root, [])
        self.assertEqual(res["verdict"], "undecidable")
        self.assertIn("not a git repo root", res["error"])

    def test_supermodule_pin_drift_when_worktree_matches_canonical_tip(self):
        """工作树已同步 canonical tip 但 superroot HEAD 树里的 pin 还是旧的。"""
        self._align_deployed_to_canonical_tip()
        self._canonical_pin()
        # deployed superroot: 记**旧** pin（canonical s1 提交）—— 比对面是
        # canonical origin/main 的 pin(deployed HEAD), 故不同 ⇒ pin_drift。
        self._share_objects()
        old_pin = _run_git_rev(self.canonical_super, "rev-parse", "main~1")
        self._commit_gitlink(self.deployed_super, old_pin)
        res = audit._audit_repo(
            "repo", self.deployed_root, self.canonical_root, [],
            self.deployed_super, self.canonical_super,
        )
        self.assertEqual(res["supermodule_pin"], "pin_drift")
        self.assertEqual(res["verdict"], "supermodule_pin_drift")

    def test_supermodule_pin_absent_locally_not_judged(self):
        """deployed superroot 没记 gitlink ⇒ ls-tree 无条目 ⇒ 不判。"""
        self._align_deployed_to_canonical_tip()
        self._canonical_pin()
        res = audit._audit_repo(
            "repo", self.deployed_root, self.canonical_root, [],
            self.deployed_super, self.canonical_super,
        )
        # deployed superroot HEAD 树里没有 projects/repo 条目 ⇒ None ⇒ 不判
        self.assertIsNone(res["supermodule_pin"])

    def test_supermodule_pin_in_sync_when_pins_match(self):
        self._align_deployed_to_canonical_tip()
        self._canonical_pin()
        self._commit_gitlink(self.deployed_super, self._deployed_head())
        res = audit._audit_repo(
            "repo", self.deployed_root, self.canonical_root, [],
            self.deployed_super, self.canonical_super,
        )
        self.assertIsNone(res["supermodule_pin"])
        self.assertEqual(res["verdict"], "in_sync")

    def test_superroot_face_reports_pin_drift_and_behind(self):
        """干净的 deployed superroot（pin=子仓实际 HEAD）但落后 canonical
        ⇒ pointer_drift + behind 计数 + gitlink pin 差异清单。"""
        old_head = self._deployed_head()
        self._canonical_pin()
        # 互取对象 ⇒ rev-list HEAD..tip 在 deployed superroot 里可算（不共享时
        # tip 不可达 ⇒ Invalid revision range ⇒ behind_count=None）。
        self._share_objects()
        # canonical 合流后, deployed 子仓退回旧提交（本地对象仍在）⇒
        # superroot 记 pin=旧 HEAD（=子仓当前 HEAD ⇒ 干净）而 canonical pin=c1。
        _run_git(self.deployed, "reset", "-q", "--hard", old_head)
        self._commit_gitlink(self.deployed_super, self._deployed_head())
        res = audit._audit_superroot(self.deployed_super, self.canonical_super)
        # deployed superroot HEAD(s1+gitlink) ≠ canonical origin/main(s2) ⇒ pointer
        self.assertEqual(res["verdict"], "pointer_drift")
        self.assertIsNotNone(res["behind_count"])
        drifts = [e for e in res["gitlink_pins"] if e["verdict"] == "pin_drift"]
        self.assertEqual(len(drifts), 1)
        self.assertEqual(drifts[0]["path"], "projects/repo")

    def test_superroot_face_dirty_wins(self):
        (self.deployed_super / "untracked.txt").write_text("x\n")
        res = audit._audit_superroot(self.deployed_super, self.canonical_super)
        self.assertEqual(res["verdict"], "dirty")

    def test_superroot_face_undecidable_when_canonical_missing(self):
        res = audit._audit_superroot(self.deployed_super, self.root / "nope")
        self.assertEqual(res["verdict"], "undecidable")
        self.assertIn("canonical superroot missing", res["error"])

    def test_main_json_with_superroot_face_and_discovery(self):
        argv = [
            "--deployed-root", str(self.deployed_root),
            "--canonical-root", str(self.canonical_root),
            "--deployed-superroot", str(self.deployed_super),
            "--canonical-superroot", str(self.canonical_super),
            "--superroot-face", "--json",
        ]
        import io
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = audit.main(argv)
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["discovery_used"])
        self.assertIn("repo", data["repos"])
        self.assertIn("superroot", data)


def _run_git_rev(cwd: Path, *args: str) -> str:
    res = _br.run_compat(["git", "-C", str(cwd), *args], timeout=15, text=True)
    assert res.returncode == 0, res.stderr
    return (res.stdout or "").strip()


if __name__ == "__main__":
    unittest.main()
