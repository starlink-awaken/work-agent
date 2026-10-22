"""每日闭环的三层超时预算必须端到端自洽（2026-10-22 新增）。

背景：`daily_jobs.sh` 把任务提交给 worker 执行，链路上有三层超时：

    任务内超时（urllib timeout / page.goto timeout）
        < worker payload timeout（提交给 worker 的执行时限）
            < curl --max-time（调度侧愿意等的时限）

任何一层比它外层小，就会出现「任务其实在跑，但被中途杀掉」—— 对外表现是
`status=failed` / `stderr=timeout`，与「真的失败」**无法区分**。

2026-10-22 实测踩到过这个坑：`weather.py` 的回退链最坏是
`25 + sleep(2) + 25 + sleep(2) + 40 = 94s`，而 payload timeout 当时只有 `60s`。
即便 VM101 的出网恢复，weather 仍会被 worker 在 60s 杀掉。

修法不是「把数字调大」，而是**把预算变成显式声明并机器校验**：
每个任务文件声明 `budget-seconds`，本测试校验声明、源码里的超时总和、payload
timeout、curl --max-time 四者端到端自洽；漏声明即失败。
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "scripts" / "daily_jobs.sh"
TASKS = ROOT / "scripts" / "tasks"

# 任务文件类型 → daily_jobs.sh 里对应的 payload 命令名
PYTHON = "python3"
NODE = "node"


def _daily_source():
    return DAILY.read_text(encoding="utf-8")


def _curl_max_time():
    m = re.search(r"--max-time\s+(\d+)", _daily_source())
    assert m, "daily_jobs.sh 里找不到 --max-time"
    return int(m.group(1))


def _payload_timeout(cmd):
    m = re.search(r'"cmd":\s*"%s".*?"timeout":\s*(\d+)' % cmd, _daily_source())
    assert m, f"daily_jobs.sh 里找不到 {cmd} 任务的 payload timeout"
    return int(m.group(1))


def _budget(task):
    m = re.search(r"budget-seconds:\s*(\d+)", task.read_text(encoding="utf-8"))
    return int(m.group(1)) if m else None


def _code_only(src, cmd):
    """剥掉注释再数超时 —— 否则注释里写一句 "timeout=40" 就会被当成两处超时。

    py 用 `#` 截断；js 只剥整行 `//` 注释（不能按 `//` 截断，否则 https:// 会被切断）。
    """
    out = []
    for line in src.splitlines():
        if cmd == NODE:
            if line.strip().startswith("//"):
                continue
        else:
            line = line.split("#", 1)[0]
        out.append(line)
    return "\n".join(out)


def _timeout_sum(task, cmd):
    """任务源码里所有显式超时的秒数之和（js 的毫秒值按 >1000 折算成秒）。"""
    src = _code_only(task.read_text(encoding="utf-8"), cmd)
    total = 0
    for raw in re.findall(r"timeout\s*=\s*(\d+)", src):
        total += int(raw)
    for raw in re.findall(r"timeout:\s*(\d+)", src):
        value = int(raw)
        total += value // 1000 if value > 1000 else value
    for raw in re.findall(r"time\.sleep\(\s*(\d+)", src):
        total += int(raw)
    return total


def _task_files():
    for p in sorted(TASKS.glob("*.py")):
        yield p, PYTHON
    for p in sorted((TASKS / "102").glob("*.js")):
        yield p, NODE


class TimeoutBudgetTests(unittest.TestCase):
    """四层预算必须自洽：源码超时总和 ≤ 声明 ≤ payload timeout < curl --max-time。"""

    def test_every_task_declares_its_budget(self):
        """漏声明即失败 —— 没有声明的任务就是「预算没人负责」。"""
        files = list(_task_files())
        self.assertTrue(files, "scripts/tasks/ 下没有任务文件？")
        missing = [str(p.relative_to(ROOT)) for p, _ in files if _budget(p) is None]
        self.assertEqual(missing, [], "任务文件缺少 budget-seconds 声明")

    def test_source_timeouts_fit_inside_declared_budget(self):
        """声明的预算必须装得下源码里所有超时与 sleep 的总和。"""
        for path, kind in _task_files():
            with self.subTest(task=path.name):
                budget = _budget(path)
                self.assertIsNotNone(budget)
                self.assertGreaterEqual(budget, _timeout_sum(path, kind),
                                        f"{path.name} 的源码超时总和超过了它声明的预算")

    def test_payload_timeout_covers_declared_budget(self):
        """payload timeout 必须 ≥ 任务声明的预算 —— 否则任务会被中途杀掉。"""
        for path, kind in _task_files():
            with self.subTest(task=path.name):
                self.assertGreaterEqual(_payload_timeout(kind), _budget(path),
                                        f"{path.name}: payload timeout 小于任务声明的预算")

    def test_payload_timeout_covers_source_timeout_sum(self):
        """直接锁住 2026-10-22 的原 bug：payload timeout 不得小于源码超时总和。"""
        for path, kind in _task_files():
            with self.subTest(task=path.name):
                self.assertGreaterEqual(_payload_timeout(kind), _timeout_sum(path, kind),
                                        f"{path.name}: payload timeout 小于源码超时总和")

    def test_curl_outlives_payload_timeout(self):
        """curl --max-time 必须大于 payload timeout —— 否则调度侧先放弃，收不到 worker 的结果。"""
        for kind in (PYTHON, NODE):
            with self.subTest(kind=kind):
                self.assertGreater(_curl_max_time(), _payload_timeout(kind))

    def test_weather_budget_covers_its_fallback_chain(self):
        """weather 的回退链最坏 94s（25+2+25+2+40），声明必须覆盖它。"""
        weather = TASKS / "weather.py"
        self.assertTrue(weather.exists())
        budget = _budget(weather)
        self.assertIsNotNone(budget)
        self.assertGreaterEqual(budget, 94,
                                "weather.py 的声明预算必须 ≥ 回退链最坏 94s")


if __name__ == "__main__":
    unittest.main()
