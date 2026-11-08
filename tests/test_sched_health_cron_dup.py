"""调度链健康守卫的合同测试：crontab 完全重复条目检测。

背景（2026-11-08）：本机 crontab 曾出现 5 条**完全相同**的条目
（`make hygiene-patrol` / `make worktree-prune` / `l4-kernel/scripts/harness-cron.sh`
/ `mof-kems-bridge.py --freshness` / `mof-sla.py --snapshot-only`）⇒ 同一作业每次跑两遍
⇒ 可能互相踩（worktree-prune 与 worktree-hygiene 抢同一批 worktree）。
根因不是 scheduler 生成重复（它的候选表本身没有重复），而是**装机时「逐条 merge」用了追加**。

⇒ `scripts/sched_health_check.py` 增了 `cron_duplicate_lines()`；本测试固定它的口径：

  ① 空行与注释行重复**不算**重复条目；
  ② 比较前 strip ⇒ 首尾空白不同仍算同一条目的重复；
  ③ 只认【完全相同】的行 ⇒ 同命令但不同计划**不算**重复（那是两件事）；
  ④ 只报【出现 >1 次】的行，且每个条目只报一次（附次数）。
"""
from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import sched_health_check as shc  # noqa: E402


class CronDuplicateDetectionTests(unittest.TestCase):
    def test_no_duplicates(self):
        text = "\n".join([
            "# 注释",
            "*/5 * * * * /bin/bash a.sh",
            "0 3 * * * /bin/bash b.sh",
        ])
        self.assertEqual(shc.cron_duplicate_lines(text), [])

    def test_exact_duplicate_reported_once_with_count(self):
        text = "\n".join([
            "0 7 * * 1 make hygiene-patrol",
            "0 7 * * 1 make hygiene-patrol",
            "0 7 * * 1 make hygiene-patrol",
            "30 4 * * * make worktree-prune",
            "30 4 * * * make worktree-prune",
            "*/5 * * * * make ok.sh",
        ])
        dups = shc.cron_duplicate_lines(text)
        self.assertEqual(len(dups), 2)
        self.assertEqual(dups[0], ("0 7 * * 1 make hygiene-patrol", 3))
        self.assertEqual(dups[1], ("30 4 * * * make worktree-prune", 2))

    def test_comments_and_blank_lines_are_ignored(self):
        text = "\n".join([
            "# note",
            "# note",
            "",
            "   ",
            "*/5 * * * * real.sh",
            "*/5 * * * * real.sh",
        ])
        dups = shc.cron_duplicate_lines(text)
        self.assertEqual(dups, [("*/5 * * * * real.sh", 2)])

    def test_same_command_different_schedule_is_not_duplicate(self):
        text = "\n".join([
            "0 4 * * * make worktree-prune",
            "30 4 * * * make worktree-prune",
        ])
        self.assertEqual(shc.cron_duplicate_lines(text), [])

    def test_leading_trailing_whitespace_counts_as_same_entry(self):
        text = "\n".join([
            "*/5 * * * * make x.sh",
            "  */5 * * * * make x.sh  ",
        ])
        dups = shc.cron_duplicate_lines(text)
        self.assertEqual(dups, [("*/5 * * * * make x.sh", 2)])

    def test_empty_crontab_has_no_duplicates(self):
        self.assertEqual(shc.cron_duplicate_lines(""), [])

    def test_main_reports_duplicate_via_exit_code_and_prefix(self):
        """重复 ⇒ 打印 SCHED_CRON_DUP 且退出码 2；不重复 ⇒ 退出码 0。

        ⚠⚠⚥ **必须 hermetic**，两处都要隔离：
        ① **PUSH**：生产路径命中问题会调 `scripts/push_alert.sh` ⇒ **真的往手机推 Bark**
        （`.secrets/push-url` 存在时）⇒ 测试期间把 PUSH 指向不存在的路径；
        ② **日志新鲜度**：`main()` 还会判 `kems-daily.log` / `cards-daily.log` 的 mtime
        ⇒ 那些文件在本机新鲜、在 CI 上不存在 ⇒ **退出码会被另一维判掉** ⇒
        ⇒ 测试期间把 `LOGS` 置空 ⇒ 退出码只由 crontab 这一维决定 ⇒ 两台机/CI 同判。
        """
        import contextlib
        import io
        import tempfile

        real_push, real_logs = shc.PUSH, shc.LOGS
        with tempfile.TemporaryDirectory() as td:
            shc.PUSH = pathlib.Path(td) / "no-such-push-alert.sh"
            shc.LOGS = {}
            try:
                dup = "0 7 * * 1 make hygiene-patrol\n0 7 * * 1 make hygiene-patrol\n"
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = shc.main(crontab_text=dup)
                out = buf.getvalue()
                self.assertEqual(rc, 2)
                self.assertIn('SCHED_CRON_DUP:', out)
                self.assertIn('出现 2 次', out)

                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    rc2 = shc.main(crontab_text="*/5 * * * * ok.sh\n")
                self.assertEqual(rc2, 0)
                self.assertIn('OK crontab: 无重复条目', buf2.getvalue())
            finally:
                shc.PUSH, shc.LOGS = real_push, real_logs

    def test_main_is_machine_independent_for_crontab_dimension(self):
        """⚠ 退出码不得被【日志新鲜度】那一维污染 ⇒ CI 上（无那些日志）也必须同判。"""
        import contextlib
        import io

        real_logs = shc.LOGS
        shc.LOGS = {}
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = shc.main(crontab_text="*/5 * * * * ok.sh\n")
            self.assertEqual(rc, 0)
            self.assertNotIn('SCHED_STALE', buf.getvalue())
        finally:
            shc.LOGS = real_logs


if __name__ == '__main__':
    unittest.main()
