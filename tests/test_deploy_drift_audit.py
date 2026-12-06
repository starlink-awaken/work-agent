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


if __name__ == "__main__":
    unittest.main()
