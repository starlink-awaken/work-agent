#!/usr/bin/env python3
"""**「断言可达性」体检** —— 合同测试在闸上【真的跑过吗】？（只读 · §5.151）

⚠⚠⚥⚠▣ **主题**：⚠ **CI 的真闸是合同测试** ⇒ ⇒ 而【合同测试在 CI 上到底跑了多少条断言】
⚠ **从来没被查过** ⇒ ⇒ ⇒ **「CI 全绿」是一个【分母不明】的绿**

⚠⚠⚥⚠▣ **与 §5.136 的分工**（⚠ 两个不同的问题 ⇒ ⇒ 不许折）——
| 波 | 问的是 |
|---|---|
| §5.136 | CI 里**脚本步骤**有没有判红面、踩不踩得到 |
| ⚠ **§5.151（本波）** | CI 里**合同测试步骤**的**断言**跑到过没有 |

⚠⚠⚥⚠▣ **两态 ＋ 不许折** ——
⚠ `CI_UNREACHABLE` —— **可证**：⚠ 条件要的环境变量 CI 明确没设 ⇒ ⇒ **CI 上恒跳过**
⚠ `UNKNOWN` —— **不可判**：⚠ 路径 / 机器 / 版本这类条件 ⇒ ⇒ 本判据【不猜】
⇒ ⇒ ⚠ **不许把 `UNKNOWN` 折成「CI 上可达」**（⚠ 那就是假绿）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/skip_surface_audit.py
    python3 scripts/skip_surface_audit.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源
from _skip_surface import (  # noqa: E402  —— 扫描逻辑唯一真源
    ci_env_vars,
    classify_faces,
    runner_python_requirement,
    scan_faces,
)


def audit(root=ROOT):
    """⚠ **只读体检**（⚠ 不写任何东西 ⇒ ⇒ 不碰机器状态）。"""
    root = Path(root)
    faces = scan_faces(root)
    ci_env = ci_env_vars(root)
    classified = classify_faces(faces, ci_env)
    unreachable = [f for f in classified if f['ci_state'] == 'CI_UNREACHABLE']
    unknown = [f for f in classified if f['ci_state'] == 'UNKNOWN']
    return {
        'provenance': provenance(),
        'summary': {
            'faces_total': len(classified),
            'faces_ci_unreachable': len(unreachable),
            'faces_unknown': len(unknown),
            'ci_env_vars': sorted(ci_env),
            'runner_required_python': runner_python_requirement(root),
        },
        'faces': classified,
    }


def render(data):
    out = []
    summary = data['summary']
    out.append('【断言可达性】体检（只读 · §5.151）')
    out.append('  skip 面总数：%d' % summary['faces_total'])
    out.append('  ⚠ CI 上【可证不可达】（⇒ 恒跳过）：%d 个面' % summary['faces_ci_unreachable'])
    out.append('  ⚠ 【不可判】（⚠ 本判据不猜 ⇒ ⇒ 不许折成「CI 上可达」）：%d 个面'
               % summary['faces_unknown'])
    out.append('  ⚠ CI 工作流里显式设的环境变量：%d 个' % len(summary['ci_env_vars']))
    out.append('  ⚠ 被测脚本自己要求的 Python：%s'
               % (summary['runner_required_python'],))
    out.append('')
    out.append('【CI 上可证不可达的面】')
    for face in data['faces']:
        if face['ci_state'] != 'CI_UNREACHABLE':
            continue
        out.append('  ⚠ %s' % face['key'])
        out.append('     ⚠ 缺的环境变量：%s' % '、'.join(face['missing_in_ci']))
        for reason in face['reasons']:
            if reason:
                out.append('     ⚠ 跳过理由：%s' % reason)
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 「CI 全绿」这句话，⚠ 它的【分母】是「跑过的断言」')
    out.append('  ⇒ ⇒ 而恒跳过的断言【不在分母里】⇒ ⇒ ⇒ 绿是真的，⚠ 覆盖面是未知的')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「断言可达性」体检（只读 · §5.151）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
