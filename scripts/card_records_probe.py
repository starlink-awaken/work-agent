#!/usr/bin/env python3
"""卡片记录只读探针：把 A3 主环（周回顾 / 卡片记录）的燃料状态变成实测读数。

2026-10-22 用户拍板：**A3 主环改为「以卡片记录为主环（周回顾）」**
（读 `@驾驶舱/CARDS/` 的债务 / 任务 / 交付，做每周一次的真实裁决）。

选它的理由是实测出来的：纳入集近 14 天的 108 条候选**全是管道自己的产物**
（自指 100%，文档燃料 0 —— 见方案 §5.7）。**但选完当场就发现燃料本身出了问题**：

  * `@驾驶舱/CARDS/` 有 **410** 个卡片 md，**全部** mtime 停在 2026-09-17（5 周前）；
  * 每个卡片头部自报「此文件由 `cards generate` 从 SQLite 自动生成……**SSOT 在
    `data/cards/cards.db`**」；
  * 而那个 SSOT 库 `~/Workspace/data/cards/cards.db` 里**只有 2 行**
    （2026-10-11/12 的两条 `DEBT-ENFORCE-*` 违规卡），`card_history` 为 0；
  * ⇒ **文件系统上的 410 张卡，SSOT 里已经没有了**。它们是一份**孤儿快照**，
    而 SSOT 被换成了一个新的、只含执行器违规卡的库。

本探针把这三件事分开报，让「卡片燃料到底存不存在」变成机器可判的读数，
而不是靠人记得：

  1. **可见记录**（md）—— 按类型分组的张数 ＋ 最新 mtime ＋ frontmatter 状态分布；
  2. **SSOT 库**（SQLite，只读）—— 按 type/status 分组的行数 ＋ 库 mtime；
  3. **两者是否一致** —— 不一致就是「孤儿记录」：可见的卡不在 SSOT 里，
     任何基于 SSOT 的生成 / 裁决都会看不到它们。

**只读**：不写任何文件、不跑 `cards migrate`（那会写 SSOT）、
**只读卡片 frontmatter，不读正文**（正文是卡片的人写内容，探针不碰）。

用法：
    python3 scripts/card_records_probe.py
    python3 scripts/card_records_probe.py --json
    python3 scripts/card_records_probe.py --fail-on-ssot-divergence   # CI 用
    python3 scripts/card_records_probe.py --fail-on-stale             # CI 用

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-ssot-divergence` 且 md 与 SSOT 的卡片数不一致；
3 = `--fail-on-stale` 且可见记录超过阈值天数没有新增。
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

DEFAULT_CARDS_DIR = os.path.expanduser('~/Documents/@驾驶舱/CARDS')
DEFAULT_SSOT_DB = os.path.expanduser('~/Workspace/data/cards/cards.db')
DEFAULT_STALE_DAYS = 30
DEFAULT_WORKSPACE = os.path.expanduser('~/Workspace')

# 产出链的两侧 —— 哪一侧没有调度，主环的燃料就不会更新
#   发布侧：DB → md 视图（`cards generate` / `cards daemon`）
#   创建侧：事件/检查 → DB（`mof-enforce` / `cards create` / minerva ingest）
PUBLISH_SCHEDULER_PATTERNS = ('cards generate', 'cards daemon', 'omo_cards')
CREATE_SCHEDULER_PATTERNS = ('mof-enforce', 'cards create', 'minerva')

# 卡片类型目录（`CARDS/` 下的一级子目录 = 卡片类型）
CARD_TYPE_DIRS = ('debts', 'tasks', 'deliverys', 'ideas', 'researchs', 'habits',
                  '_manual')
# 周回顾真正要看的三类；ideas/researchs 是「还没立项的念头」，不算本周的活
REVIEW_TYPES = ('debts', 'tasks', 'deliverys')

_FRONT_KEY_RE = re.compile(r'^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$')
# `DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"`
_DB_PATH_RE = re.compile(
    r'DB_PATH\s*=\s*Path\(__file__\)\.resolve\(\)\.parents\[(\d+)\]'
    r'((?:\s*/\s*"[^"]+")+)')
# `Path.home() / "Documents" / "@驾驶舱" / "data" / "cards" / "cards.db"`
_HOME_CHAIN_RE = re.compile(r'Path\.home\(\)((?:\s*/\s*"[^"]+")+)')
_QUOTED_RE = re.compile(r'"([^"]+)"')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _fmt_ts(ts):
    if not ts:
        return None
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec='seconds')


def parse_frontmatter(text):
    """只解析 YAML frontmatter，不碰正文。

    卡片正文是人写的内容 —— 探针只需要 `status` / `type` / `domain` 这几个
    机器字段就够了，读正文既没必要也不该。
    """
    if not text.startswith('---'):
        return {}
    parts = text.split('---', 2)
    if len(parts) < 3:
        return {}
    out = {}
    for raw in parts[1].split('\n'):
        line = raw.rstrip()
        if not line or line.startswith('#'):
            continue
        m = _FRONT_KEY_RE.match(line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val.startswith(('"', "'")) and val.endswith(('"', "'")) and len(val) > 1:
            val = val[1:-1]
        out[key] = val
    return out


def scan_cards(cards_dir):
    """扫 `CARDS/` 下的卡片 md，按类型分组统计。"""
    out = {
        'cards_dir': cards_dir,
        'exists': os.path.isdir(cards_dir),
        'total': 0,
        'by_type': {},
        'status_counts': {},
        'ids': [],
        'ids_missing_frontmatter': 0,
        'newest_mtime': None,
        'newest_epoch': None,
        'newest_file': None,
        'oldest_mtime': None,
    }
    if not out['exists']:
        return out
    newest = 0.0
    oldest = None
    newest_file = None
    ids = []
    for type_dir in sorted(os.listdir(cards_dir)):
        p = os.path.join(cards_dir, type_dir)
        if not os.path.isdir(p):
            continue
        count = 0
        for root, _dirs, files in os.walk(p):
            for fn in files:
                if not fn.endswith('.md') or fn == 'README.md':
                    continue
                full = os.path.join(root, fn)
                count += 1
                out['total'] += 1
                try:
                    mt = os.path.getmtime(full)
                except OSError:
                    continue
                if mt > newest:
                    newest, newest_file = mt, full
                if oldest is None or mt < oldest:
                    oldest = mt
                text = _read_head(full)
                if text is None:
                    continue
                fm = parse_frontmatter(text)
                cid = fm.get('id')
                if cid:
                    ids.append(cid)
                else:
                    out['ids_missing_frontmatter'] += 1
                status = fm.get('status') or '(无 status)'
                out['status_counts'][status] = out['status_counts'].get(status, 0) + 1
        if count:
            out['by_type'][type_dir] = count
    out['ids'] = sorted(ids)
    out['newest_epoch'] = newest or None
    out['newest_mtime'] = _fmt_ts(newest) if newest else None
    out['newest_file'] = newest_file
    out['oldest_mtime'] = _fmt_ts(oldest) if oldest else None
    out['age_days'] = (_now().timestamp() - newest) / 86400.0 if newest else None
    return out


def _read_head(path, limit=4096):
    """只读文件开头若干字节 —— 足够拿到 frontmatter，不必读全文。"""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read(limit)
    except OSError:
        return None


def _read_text(path):
    """整读一个**源码/配置**文件（不是卡片正文）。"""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def read_ssot(db_path):
    """只读地读 SSOT 库（**不建连接、不写**）。"""
    out = {
        'db_path': db_path,
        'exists': os.path.isfile(db_path),
        'rows': None,
        'by_type': {},
        'by_status': {},
        'ids': [],
        'history_rows': None,
        'mtime': None,
        'age_days': None,
        'error': None,
    }
    if not out['exists']:
        return out
    try:
        out['mtime'] = _fmt_ts(os.path.getmtime(db_path))
        out['age_days'] = (_now().timestamp() - os.path.getmtime(db_path)) / 86400.0
    except OSError:
        pass
    try:
        # `mode=ro` + `immutable=1`：绝不写库，也不会建 -wal/-shm 旁文件
        con = sqlite3.connect(f'file:{db_path}?mode=ro&immutable=1', uri=True)
        try:
            cur = con.cursor()
            tables = [r[0] for r in cur.execute(
                "select name from sqlite_master where type='table'")]
            if 'cards' in tables:
                out['rows'] = cur.execute('select count(*) from cards').fetchone()[0]
                for t, n in cur.execute(
                        'select type, count(*) from cards group by type'):
                    out['by_type'][t] = n
                for s, n in cur.execute(
                        'select status, count(*) from cards group by status'):
                    out['by_status'][s] = n
                out['ids'] = sorted(r[0] for r in cur.execute('select id from cards'))
            if 'card_history' in tables:
                out['history_rows'] = cur.execute(
                    'select count(*) from card_history').fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error as exc:
        out['error'] = str(exc)
    return out


def read_schedulers(workspace=None, crontab_output=None, agents_dir=None):
    """产出链两侧**有没有被调度**。

    只读：`crontab -l` 与 `~/Library/LaunchAgents/*.plist` 的文本。
    **绝不执行**调度项 —— `cards generate` 会写 md 视图，`cards migrate` 会写 SSOT。

    `crontab_output` / `agents_dir` 可注入，便于合同测试不依赖本机真实调度表。
    """
    out = {
        'crontab_lines': [],
        'crontab_available': None,
        'launchd': [],
        'publish_side': [],
        'create_side': [],
        'error': None,
    }
    if crontab_output is None:
        try:
            proc = subprocess.run(['crontab', '-l'], capture_output=True, text=True,
                                  timeout=10)
            out['crontab_available'] = proc.returncode == 0
            crontab_output = proc.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            out['crontab_available'] = False
            out['error'] = str(exc)
            crontab_output = ''
    else:
        out['crontab_available'] = True
    out['crontab_lines'] = [ln for ln in crontab_output.splitlines() if ln.strip()]

    if agents_dir is None:
        agents_dir = os.path.expanduser('~/Library/LaunchAgents')
    if os.path.isdir(agents_dir):
        for name in sorted(os.listdir(agents_dir)):
            if not name.endswith('.plist'):
                continue
            path = os.path.join(agents_dir, name)
            try:
                with open(path, encoding='utf-8', errors='replace') as fh:
                    text = fh.read()
            except OSError:
                continue
            out['launchd'].append({'label': name, 'text': text})

    # 命中的调度项（只取可读的标签，不回显整行）
    for ln in out['crontab_lines']:
        low = ln.lower()
        for pat in PUBLISH_SCHEDULER_PATTERNS:
            if pat in low:
                out['publish_side'].append(f'crontab: {pat}')
        for pat in CREATE_SCHEDULER_PATTERNS:
            if pat in low:
                out['create_side'].append(f'crontab: {pat}')
    for item in out['launchd']:
        # plist 是 XML：`<string>cards</string><string>daemon</string>` ——
        # 标签会把模式串打断，先去标签、压空白再匹配
        low = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', item['text'])).lower()
        for pat in PUBLISH_SCHEDULER_PATTERNS:
            if pat in low:
                out['publish_side'].append(f"launchd: {item['label']}")
        for pat in CREATE_SCHEDULER_PATTERNS:
            if pat in low:
                out['create_side'].append(f"launchd: {item['label']}")
    out['publish_side'] = sorted(set(out['publish_side']))
    out['create_side'] = sorted(set(out['create_side']))
    out['has_scheduler'] = bool(out['publish_side']) or bool(out['create_side'])
    return out


def check_ssot_path_consistency(workspace):
    """代码里声明的 SSOT 路径，与实际存在的那个是不是同一个。

    `omo_cards.py` 从 `parents[N]` 推导；`omo_audit_cards.py` 另有一份
    `DEFAULT_DB_PATHS` 候选表。**两份不一致 = 审计永远找不到库**，
    而审计工具会诚实地报「找不到」—— 于是卡片子系统**从未被真正审计过**。
    """
    out = {
        'workspace': workspace,
        'declared_ssot': None,
        'declared_ssot_source': None,
        'audit_candidate_paths': [],
        'audit_can_find_ssot': None,
        'error': None,
    }
    cards_src = os.path.join(workspace, 'projects', 'omo', 'src', 'omo', 'omo_cards.py')
    audit_src = os.path.join(workspace, 'projects', 'omo', 'src', 'omo',
                             'omo_audit_cards.py')
    if not os.path.isfile(cards_src):
        out['error'] = '找不到 omo_cards.py'
        return out
    text = _read_text(cards_src) or ''
    m = _DB_PATH_RE.search(text)
    if m:
        n = int(m.group(1))
        segments = _QUOTED_RE.findall(m.group(2))
        real = os.path.realpath(cards_src)
        root = os.path.realpath(os.path.join(real, *([os.pardir] * (n + 1))))
        out['declared_ssot'] = os.path.join(root, *segments)
        out['declared_ssot_source'] = (
            f'omo_cards.py: DB_PATH = parents[{n}] / ' + ' / '.join(segments))
    if os.path.isfile(audit_src):
        atext = _read_text(audit_src) or ''
        for chain in _HOME_CHAIN_RE.findall(atext):
            segments = _QUOTED_RE.findall(chain)
            if segments:
                out['audit_candidate_paths'].append(
                    os.path.join(os.path.expanduser('~'), *segments))
    if out['declared_ssot']:
        out['audit_can_find_ssot'] = any(
            os.path.realpath(p) == os.path.realpath(out['declared_ssot'])
            for p in out['audit_candidate_paths'])
    return out


def collect(cards_dir, db_path, stale_days, workspace=None,
            crontab_output=None, agents_dir=None):
    cards = scan_cards(cards_dir)
    ssot = read_ssot(db_path)
    md_count = cards.get('total') or 0
    db_count = ssot.get('rows')
    # **按身份比，不只按张数比** —— 同样 408 张但不是同一批卡，也是分叉
    md_ids = set(cards.get('ids') or [])
    db_ids = set(ssot.get('ids') or [])
    id_list = list(cards.get('ids') or [])
    dup_counts = collections.Counter(id_list)
    duplicates = sorted(k for k, v in dup_counts.items() if v > 1)
    orphans = sorted(md_ids - db_ids)
    missing = sorted(db_ids - md_ids)
    divergent = None
    if db_count is not None:
        divergent = bool(orphans) or bool(missing)
    age = cards.get('age_days')
    stale = None
    if age is not None:
        stale = age > stale_days
    review_counts = {t: cards['by_type'].get(t, 0) for t in REVIEW_TYPES}
    sched = read_schedulers(workspace, crontab_output, agents_dir)
    paths = check_ssot_path_consistency(workspace) if workspace else None
    return {
        'generated_at': _now().isoformat(timespec='seconds'),
        'cards': cards,
        'ssot': ssot,
        'schedulers': sched,
        'ssot_path_consistency': paths,
        'review_types': list(REVIEW_TYPES),
        'summary': {
            'visible_cards': md_count,
            'unique_ids': len(md_ids),
            'duplicate_ids': len(duplicates),
            'duplicate_id_sample': duplicates[:5],
            'ssot_cards': db_count,
            'ssot_divergent': divergent,
            'orphans': len(orphans) if divergent else 0,
            'orphans_sample': orphans[:5],
            'missing_from_files': len(missing) if divergent else 0,
            'missing_sample': missing[:5],
            'review_cards_total': sum(review_counts.values()),
            'review_cards_by_type': review_counts,
            'cards_age_days': age,
            'cards_stale': stale,
            'stale_threshold_days': stale_days,
            'publish_scheduler': sched.get('publish_side'),
            'create_scheduler': sched.get('create_side'),
            'has_scheduler': sched.get('has_scheduler'),
            'audit_can_find_ssot': (paths or {}).get('audit_can_find_ssot'),
        },
    }


def render(data):
    s = data['summary']
    c = data['cards']
    ss = data['ssot']
    lines = []
    lines.append('卡片记录现状（只读 · 实测）—— A3 主环（周回顾）的燃料')
    lines.append(f"  卡片目录 {c['cards_dir']} 存在={c['exists']}")
    lines.append(f"  可见卡片（md）: {s['visible_cards']} 张"
                 f"  唯一 id {s['unique_ids']}"
                 f"  最新 mtime {c.get('newest_mtime')}"
                 f"  （{(s['cards_age_days'] or 0):.0f} 天前）")
    if s['duplicate_ids']:
        lines.append(f"    ⚠ {s['duplicate_ids']} 个 id 重复（身份不唯一）: "
                     f"{', '.join(s['duplicate_id_sample'])}")
    if c.get('ids_missing_frontmatter'):
        lines.append(f"    ⚠ {c['ids_missing_frontmatter']} 张卡没有可解析的 id")
    if c.get('by_type'):
        lines.append('    ' + '  '.join(f"{k}={v}" for k, v in sorted(c['by_type'].items())))
    if c.get('status_counts'):
        lines.append('    status: ' + '  '.join(
            f"{k}={v}" for k, v in sorted(c['status_counts'].items(), key=lambda kv: -kv[1])))
    lines.append(f"  周回顾三类（{'/'.join(data['review_types'])}）: "
                 f"{s['review_cards_total']} 张  {s['review_cards_by_type']}")
    lines.append(f"  SSOT 库 {ss['db_path']}")
    lines.append(f"    存在={ss['exists']}  行数={ss['rows']}  历史={ss['history_rows']}"
                 f"  mtime {ss.get('mtime')}")
    if ss.get('by_type'):
        lines.append('    by type: ' + '  '.join(
            f"{k}={v}" for k, v in sorted(ss['by_type'].items())))
    if s['ssot_divergent']:
        lines.append(f"  ⚠ **SSOT 分叉**：可见 {s['visible_cards']} 张，SSOT 只有 "
                     f"{s['ssot_cards']} 行 → **{s['orphans']} 张孤儿记录**"
                     f"（SSOT 里有但文件里没有的：{s['missing_from_files']} 张）")
        lines.append("    （卡片头自报「SSOT 在 data/cards/cards.db」，但那些卡已不在库里）")
        lines.append("    修复杠杆：`omo_cards_migrate.py` 的 `cmd_migrate` 可把 v1 "
                     "CARDS/*.md 导入 SQLite —— **那是写 SSOT，需你点头**")
    else:
        lines.append("  ✓ 可见记录与 SSOT 一致")
    if s['cards_stale']:
        lines.append(f"  ⚠ 可见记录已 {s['cards_age_days']:.0f} 天没有新增"
                     f"（阈值 {s['stale_threshold_days']} 天）—— 卡片系统产出侧可能已停")
    lines.append('  产出链调度（发布侧 = DB→视图；创建侧 = 事件/检查→DB）:')
    lines.append(f"    发布侧调度: {s['publish_scheduler'] or '无'}")
    lines.append(f"    创建侧调度: {s['create_scheduler'] or '无'}")
    if not s['has_scheduler']:
        lines.append('    ⚠ **两侧都没有调度** —— 卡片产出链不会自己更新，'
                     '主环的燃料只能靠人手触发')
    pc = data.get('ssot_path_consistency') or {}
    if pc.get('declared_ssot'):
        lines.append(f"    代码声明的 SSOT: {pc.get('declared_ssot')}")
        lines.append(f"    审计候选路径: {len(pc.get('audit_candidate_paths') or [])} 条")
        if pc.get('audit_can_find_ssot') is False:
            lines.append('    ⚠ **审计工具的候选路径里没有真正的 SSOT** —— '
                         '卡片审计永远只能报「找不到库」，从未真正审计过')
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='卡片记录只读探针')
    ap.add_argument('--cards-dir', default=DEFAULT_CARDS_DIR)
    ap.add_argument('--ssot-db', default=DEFAULT_SSOT_DB)
    ap.add_argument('--max-stale-days', type=int, default=DEFAULT_STALE_DAYS)
    ap.add_argument('--workspace', default=DEFAULT_WORKSPACE,
                    help='omo 工作区根（用于查调度与 SSOT 路径声明）')
    ap.add_argument('--crontab-file', default=None,
                    help='读这个文件代替 `crontab -l`（便于复核备份或做门禁测试）')
    ap.add_argument('--agents-dir', default=None,
                    help='读这个目录代替 ~/Library/LaunchAgents（便于复核与测试）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-ssot-divergence', action='store_true')
    ap.add_argument('--fail-on-stale', action='store_true')
    ap.add_argument('--fail-on-no-scheduler', action='store_true',
                    help='产出链两侧都没有调度时退出码 4')
    args = ap.parse_args(argv)

    cards_dir = os.path.abspath(os.path.expanduser(args.cards_dir))
    db_path = os.path.abspath(os.path.expanduser(args.ssot_db))

    crontab_output = None
    if args.crontab_file:
        crontab_output = _read_text(args.crontab_file) or ''
    data = collect(cards_dir, db_path, args.max_stale_days, args.workspace,
                   crontab_output, args.agents_dir)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    if args.fail_on_ssot_divergence and data['summary']['ssot_divergent']:
        s = data['summary']
        print(f"SSOT 分叉: 可见 {s['visible_cards']} 张卡片，SSOT 只有 {s['ssot_cards']} 行"
              f"（{s['orphans']} 张孤儿记录）", file=sys.stderr)
        return 2
    if args.fail_on_stale and data['summary']['cards_stale']:
        print(f"可见记录已 {data['summary']['cards_age_days']:.0f} 天没有新增",
              file=sys.stderr)
        return 3
    if args.fail_on_no_scheduler and not data['summary']['has_scheduler']:
        print("产出链无调度: 发布侧与创建侧都没有 cron/launchd 条目 —— "
              "卡片不会自己更新，主环的燃料只能靠人手触发", file=sys.stderr)
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
