#!/usr/bin/env python3
"""**候选链的基线归属审计** —— 只读（§5.121）。

⚠⚠⚥⚠▣ **这一波问的是「候选」这两个字到底保证了什么** ——

⚠ **仓里的判据（`scripts/project_check.py`）验的是【包的自洽】**：
⚠ 「包内副本的 sha == manifest 钉的 `candidate_sha256`」
⚠ 「manifest 的字段 == 判据里写死的那份」
⇒ ⇒ ✅ **包里没被偷换**，⚠ **这是真的**

⚠ **但「候选」这两个字还该意味着另一件事**：
⚠ **它改的是【哪一份活文件】？**
⚠ **⇒ 而 manifest 里那个 `base_sha256` 就是这句话的答案**

⚠⚠⚥⚠▣ **⚠ 实测（2026-10-27）—— 答案有三种，而其中两种不对** ——

⚠ **① `SIBLING_CANDIDATE`（基线其实是【同一条链里别的阶段的候选】）**
⚠ ⚠ **⇒ ⇒ 「基线」这条链是自我引用的**（⚠ N2 候选 → N3 依赖 → N4 基线 → N4-C2 候选）
⚠ ⚠ **⇒ ⇒ 它指的不是任何一份【部署过的活文件】**

⚠ **② `LIVE_FILE`（基线确实是活文件）** ⇒ ✅ **这才是「基线」该有的样子**
⚠ ⚠ **⇒ ⚠ 实测只有 N3 的 2 个 `.sh` 属于这一类**

⚠ **③ `UNRESOLVED`（基线失联）** ⇒ ⇒ **它声称自己「改的是哪一份」，而那份找不到了**

⚠⚠⚥⚠▣ **⚠ 而最后一级（N4-C2）把 9 个文件全写成 `base_sha256: null`** ——
⚠ **⚠ null 的语义是「源仓没有这个文件 ⇒ 这是纯新增」**
⚠ ⚠ **⚠ 实测：那 9 个目标路径里有 6 个【现在确实存在】**
⚠ **⇒ ⇒ ⇒ 「纯新增」是假的 ⇒ ⇒ 部署会【静默覆盖 6 份活文件】**
⚠ **⇒ ⇒ ⇒ 而 manifest 没有记下【被覆盖的那份是什么】**

⚠⚠⚥⚠▣ **⚠ 所以这一波要问的不是「包被偷换了吗」**（⇒ **没有**）
⚠ **⚠ 而是：「这个候选会覆盖什么，而被覆盖的那份有没有被记下来」**

⚠⚠⚥⚠▣ **⚠ 危害要单独说（推广规则第三百零二版）** ——
⚠ **⚠ 三个阶段的 `deployment_enabled` 全是 `false` ⇒ ⇒ 【现在没有任何东西被破坏】**
⚠ **⚠ 风险是【下一次部署】⇒ ⇒ 而 #48（发布器/pin 链）正要动那一层**

**只读**：只读本仓的 manifest 与包内副本 ＋ 只读【可注入的】源树
（⚠ 默认不猜路径 ⇒ ⚠ **给不出源树就报「不可判」，不是「没有」**）。
**不写任何文件、不改任何 manifest、不部署、不执行候选脚本。**

用法：
    python3 scripts/candidate_source_audit.py
    python3 scripts/candidate_source_audit.py --json
    python3 scripts/candidate_source_audit.py --source-root ~/dotfiles
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _bounded_read as _br  # noqa: E402  —— §5.115：子进程边界的唯一真源（⚠ `subprocess.run(timeout=)` 是 POSIX 陷阱）

#: ⚠ **候选目录的相对路径**（⚠ 只列【顶层】，⚠ 阶段由 manifest 自己声明）
NATIVE_DIR = 'ops/native-fleet'

#: ⚠ **基线归属的四种分类**（⚠ `UNRESOLVED` 与 `NULL_DECLARED` 分开：
#: ⚠ **「声明为无」与「找不到」是两件事** ⇒ ⇒ **不许混**）
CLASS_LIVE = 'LIVE_FILE'
CLASS_SIBLING = 'SIBLING_CANDIDATE'
CLASS_UNRESOLVED = 'UNRESOLVED'
CLASS_NULL = 'NULL_DECLARED_ABSENT'
#: ⚠ **查不了**（⚠ 没有源树 ⇒ ⚠ 「它是不是活文件」问不了）
#: ⚠⚠⚥ **⚠ 它必须和「失联」分开**（⚠ 「失联」＝查过了·对不上；
#: ⚠ **「查不了」＝没查**）⇒ ⇒ **不许把「查不了」说成「不是活文件」**
CLASS_UNDETERMINED = 'UNDETERMINED'


def _sha256(path):
    """⇒ 文件的 sha256（⚠ 读不到就是 None ⇒ **不可判**，⚠ 不是「空」）。"""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def discover_stages(root):
    """⇒ 候选阶段清单（⚠ **自动发现**，⚠ 不手抄一份 ⇒ 免得漏了新阶段）。

    ⚠⚠⚥ **⚠ 为什么要自动发现**：⚠ #69 立的规矩是「清单不许复制一份」
    ⇒ ⇒ **手抄的清单必然漏** ⇒ ⇒ **⇒ 这里从目录里把 manifest 找出来**
    """
    base = Path(root) / NATIVE_DIR
    found = []
    if not base.is_dir():
        return found
    for path in sorted(base.rglob('candidate-manifest.json')):
        rel = path.relative_to(Path(root)).as_posix()
        stage_dir = path.parent
        found.append({
            'manifest_path': rel,
            'stage_dir': stage_dir.relative_to(Path(root)).as_posix(),
            'manifest': path,
        })
    return found


def _stage_label(manifest, stage_dir):
    """⇒ 阶段的标签（⚠ manifest 自己说的优先 ⇒ ⚠ 目录名只是兜底）。"""
    return (manifest.get('stage')
            or manifest.get('schema', '').rsplit('/', 1)[-1]
            or stage_dir)


def _candidates_index(stages):
    """⇒ 整条链上的 `candidate_sha256` → 出处清单（⚠ 用来认「基线其实是候选」）。"""
    index = {}
    for st in stages:
        manifest = st['manifest_obj']
        label = st['label']
        for item in manifest.get('files') or []:
            digest = item.get('candidate_sha256')
            if digest:
                index.setdefault(digest, []).append(
                    '%s:%s' % (label, item.get('path')))
    return index


def audit(root=ROOT, source_root=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 路径都可注入 ⇒ 可测）。"""
    root = Path(root)
    stages = []
    for found in discover_stages(root):
        try:
            manifest = json.loads(found['manifest'].read_text(encoding='utf-8'))
        except (OSError, ValueError):
            manifest = None
        if manifest is None:
            stages.append({'label': found['stage_dir'], 'manifest_obj': {},
                           'stage_dir': found['stage_dir'],
                           'manifest_path': found['manifest_path'],
                           'unreadable': True})
            continue
        stages.append({
            'label': _stage_label(manifest, found['stage_dir']),
            'manifest_obj': manifest,
            'stage_dir': found['stage_dir'],
            'manifest_path': found['manifest_path'],
            'unreadable': False,
        })
    index = _candidates_index(stages)

    source_root = Path(source_root).expanduser() if source_root else None
    source_present = bool(source_root and source_root.is_dir())

    entries = []
    for st in stages:
        manifest = st['manifest_obj']
        stage_dir = root / st['stage_dir']
        declared_absent = []
        for item in manifest.get('files') or []:
            bundle_rel = item.get('bundle_path')
            bundle_sha = _sha256(stage_dir / bundle_rel) if bundle_rel else None
            pin = item.get('candidate_sha256')
            # ⚠⚠⚥ **⚠ patch 型阶段没有 `bundle_path`**（⚠ N1/N2 是「补丁」，
            # ⚠ N3/N4/N4-C2 是「整文件包」）⇒ ⇒ **没有包内副本可比**
            # ⇒ ⇒ **那是「不适用」，⚠ 不是「不自洽」**（⚠ 不许把不适用折成假）
            bundle_applicable = bool(bundle_rel)
            base = item.get('base_sha256')
            path = item.get('path')

            # ── ① 包内副本自洽 ──
            bundle_ok = (bundle_sha == pin) if bundle_applicable else None

            # ── ② 基线归属 ──
            if base is None:
                baseline_class = CLASS_NULL
                baseline_why = 'manifest 说「源仓没有这个文件」（= 纯新增）'
            elif base in index:
                baseline_class = CLASS_SIBLING
                baseline_why = '基线就是同一条链里别的阶段的候选：%s' % (
                    ', '.join(index[base]))
            elif source_present and _sha256(source_root / path) == base:
                baseline_class = CLASS_LIVE
                baseline_why = '基线就是源树里那份活文件'
            elif source_present:
                baseline_class = CLASS_UNRESOLVED
                baseline_why = '这份基线在源树里对不上（⇒ 失联）'
            else:
                baseline_class = CLASS_UNDETERMINED
                baseline_why = '⚠ 没有源树 ⇒ 「它是不是活文件」查不了'

            # ── ③ 目标路径现在有没有东西 ──
            target_state = 'UNDETERMINED'
            target_sha = None
            if source_present:
                target_sha = _sha256(source_root / path)
                target_state = ('EXISTS' if target_sha is not None
                                else 'ABSENT')

            # ── ④ 「纯新增」的声明是不是假的 ＋ 会覆盖什么 ──
            # ⚠⚠⚥ **⚠ 「会不会覆盖」只取决于【目标路径现在有没有东西】** ——
            # ⚠ **⚠ 别拿基线分类去推它**（⚠ 目标不存在 ⇒ ⇒ 那是【新建】⇒ ⇒ 不是覆盖）
            if target_state == 'EXISTS':
                overwrite_risk = True
            elif target_state == 'ABSENT':
                overwrite_risk = False
            else:
                overwrite_risk = None      # ⚠ 不可判（⚠ 没有源树）
            # ⚠⚠⚥⚠▣ **⚠ 最尖锐的那一条** ——
            # ⚠ **会覆盖一份活文件，而 manifest 没有记下那份活文件是什么**
            # ⚠ **⇒ ⇒ 部署之后没法回答「我刚才覆盖掉了什么」**
            # ⚠⚠⚥⚠▣ **⚠ 这条的定义**：⚠「会覆盖一份活文件，
            # ⚠ 而 manifest【没有记下那份活文件的内容】」
            # ⚠⚠⚥ **⚠ 「查不了」不许算成「没记下」** ——
            # ⚠ **查不了 ⇒ 我们根本不知道有没有记下 ⇒ ⇒ 那也是「不可判」**
            # ⚠⚠⚥ **⚠ 而「声明为无（null）」恰恰是最坏的一种** ——
            # ⚠ **⚠ 它说的是「源仓没有这个文件」⇒ ⇒ 活文件的内容没被记下**
            # ⚠ **⚠ 而目标路径今天确实有东西 ⇒ ⇒ 部署就是静默覆盖**
            if overwrite_risk is None or baseline_class == CLASS_UNDETERMINED:
                overwrite_without_live_baseline = None
            elif overwrite_risk is True and baseline_class != CLASS_LIVE:
                overwrite_without_live_baseline = True
            else:
                overwrite_without_live_baseline = False

            entries.append({
                'stage': st['label'],
                'stage_dir': st['stage_dir'],
                'path': path,
                'bundle_path': bundle_rel,
                'bundle_self_consistent': bundle_ok,
                'bundle_applicable': bundle_applicable,
                'candidate_sha256': pin,
                'base_sha256': base,
                'baseline_class': baseline_class,
                'baseline_why': baseline_why,
                'target_state': target_state,
                'target_sha256': target_sha,
                'overwrite_risk': overwrite_risk,
                'overwrite_without_live_baseline':
                    overwrite_without_live_baseline,
                'declared_absent_but_exists': (
                    baseline_class == CLASS_NULL and target_state == 'EXISTS'),
            })

    # ── `source_base_sha` 的归属（⚠ 同名不同义的检查）──
    base_shas = []
    for st in stages:
        manifest = st['manifest_obj']
        sha = manifest.get('source_base_sha')
        if not sha:
            continue
        resolvable = []
        if source_present:
            if _git_has_commit(source_root, sha):
                resolvable.append('source_tree')
        if _git_has_commit(root, sha):
            resolvable.append('this_repo')
        base_shas.append({
            'stage': st['label'],
            'source_base_sha': sha,
            'resolvable_in': resolvable,
            'ambiguous': len(resolvable) > 1,
            'unresolvable': not resolvable,
        })

    # ⚠⚠⚥⚠▣ **⚠ 「同名不同义」要【跨阶段】判，不能按 sha 判** ——
    # ⚠ **同一个【字段名】在不同阶段解析到【不同的仓】⇒ ⇒ 那就是同名不同义**
    # ⚠ **⇒ ⇒ 而「同一个 sha 在两个仓都能解析」是另一回事（歧义）**
    resolved_sets = sorted({tuple(b['resolvable_in']) for b in base_shas})
    field_means_different_repos = len(resolved_sets) > 1
    for b in base_shas:
        b['field_resolves_to_different_repos'] = field_means_different_repos

    summary = {
        'stages': len([s for s in stages if not s['unreadable']]),
        'entries': len(entries),
        'bundle_applicable': len([e for e in entries if e['bundle_applicable']]),
        'bundle_inconsistent': len([e for e in entries
                                    if e['bundle_applicable']
                                    and not e['bundle_self_consistent']]),
        'baseline_live': len([e for e in entries
                              if e['baseline_class'] == CLASS_LIVE]),
        'baseline_sibling_candidate': len(
            [e for e in entries if e['baseline_class'] == CLASS_SIBLING]),
        'baseline_unresolved': len([e for e in entries
                                    if e['baseline_class'] == CLASS_UNRESOLVED]),
        'baseline_undetermined': len([e for e in entries
                                      if e['baseline_class'] == CLASS_UNDETERMINED]),
        'declared_absent_but_exists': len(
            [e for e in entries if e['declared_absent_but_exists']]),
        'overwrite_without_live_baseline': len(
            [e for e in entries if e['overwrite_without_live_baseline'] is True]),
        'overwrite_without_live_baseline_undetermined': len(
            [e for e in entries
             if e['overwrite_without_live_baseline'] is None]),
        'overwrites_live_file': len(
            [e for e in entries if e['overwrite_risk'] is True]),
        'source_tree_present': source_present,
        'source_base_sha_ambiguous': len([b for b in base_shas if b['ambiguous']]),
        'source_base_sha_field_means_different_repos': field_means_different_repos,
        'source_base_sha_resolved_sets': [list(x) for x in resolved_sets],
        'source_base_sha_unresolvable': len(
            [b for b in base_shas if b['unresolvable']]),
    }
    # ⚠⚠⚥ **⚠ 不可判不许算进「不是活文件」**（⚠ 推广规则：不可判要一路传下去）
    summary['baseline_is_not_live_file'] = (
        summary['baseline_sibling_candidate'] + summary['baseline_unresolved'])

    return {
        'provenance': provenance(),
        'audit': 'candidate_source_audit',
        'root': str(root),
        'source_root': str(source_root) if source_root else None,
        'source_tree_present': source_present,
        'stages': [{
            'label': st['label'],
            'stage_dir': st['stage_dir'],
            'manifest_path': st['manifest_path'],
            'status': st['manifest_obj'].get('status'),
            'deployment_enabled': st['manifest_obj'].get('deployment_enabled'),
            'independent_review': st['manifest_obj'].get('independent_review'),
            'schema': st['manifest_obj'].get('schema'),
        } for st in stages],
        'entries': entries,
        'source_base_sha': base_shas,
        'summary': summary,
    }


def _git_has_commit(repo, sha):
    """⇒ 这个 commit 在这个仓里吗（⚠ 读不到仓 ⇒ **不可判**，⚠ 不是「没有」）。

    ⚠⚠⚥⚠▣ **⚠ 这里不许用 `subprocess.run(timeout=)`**（§5.115）——
    ⚠ **那在 POSIX 上是陷阱形状**：⚠ 超时后调 `process.wait()`（无限等）
    ⇒ ⇒ **⇒ 父进程跟着一起挂死**（⚠ 实测：⚠ 巡检器挂过 17 分钟）
    ⇒ ⇒ ✅ **⇒ 一律走共享实现 `scripts/_bounded_read.py::run_compat`**
    """
    try:
        res = _br.run_compat(
            ['git', '-C', str(repo), 'cat-file', '-e', '%s^{commit}' % sha],
            capture_output=True, text=True, check=False, timeout=15)
    except Exception:
        return None
    return res.returncode == 0


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('候选链基线归属审计（§5.121）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'],
                                             prov['machine_node']))
    lines.append('  源树：%s' % (data['source_root'] if data['source_tree_present']
                                else '⚠ 未提供 ⇒ 与源树有关的判定一律「不可判」'))
    lines.append('')
    lines.append('【阶段】%d 个 ｜ 条目 %d ｜ 包内副本不自洽 %d 个' % (
        s['stages'], s['entries'], s['bundle_inconsistent']))
    for st in data['stages']:
        lines.append('  %-10s %-28s deployment_enabled=%s review=%s' % (
            st['label'], st['status'], st['deployment_enabled'],
            st['independent_review']))
    lines.append('')
    lines.append('【基线归属】')
    lines.append('  ✅ 活文件          %d' % s['baseline_live'])
    lines.append('  ⚠ 别的阶段的候选   %d' % s['baseline_sibling_candidate'])
    lines.append('  ❓ 失联（哪都对不上）%d' % s['baseline_unresolved'])
    lines.append('  ⚠ 声明为无（null） %d' % (
        s['entries'] - s['baseline_live'] - s['baseline_sibling_candidate']
        - s['baseline_unresolved'] - s['baseline_undetermined']))
    lines.append('  ⚪ 查不了（没源树） %d' % s['baseline_undetermined'])
    lines.append('')
    if s['source_tree_present']:
        lines.append('【会覆盖活文件】%d 个 ｜ 其中【没记下被覆盖的是什么】%d 个' % (
            s['overwrites_live_file'], s['overwrite_without_live_baseline']))
        for e in data['entries']:
            if e['declared_absent_but_exists']:
                lines.append('  ⚠ %-8s %-46s 声明「纯新增」但目标已存在' % (
                    e['stage'], e['path'].replace('sharedconf/ClashConfig/', '')))
    else:
        lines.append('【会覆盖活文件】⚠ 不可判（⚠ 没有源树 ⇒ '
                     '⚠ 「目标路径存不存在」问不了）')
    lines.append('')
    lines.append('【source_base_sha 归属】同一字段解析到不同仓：%s · '
                 '同名不同义 %d 个 · 完全不可解析 %d 个' % (
                     '⚠ 是' if s['source_base_sha_field_means_different_repos']
                     else '否',
                     s['source_base_sha_ambiguous'],
                     s['source_base_sha_unresolvable']))
    for b in data['source_base_sha']:
        lines.append('  %-8s %s ⇒ 可解析于 %s' % (
            b['stage'], b['source_base_sha'][:12],
            ', '.join(b['resolvable_in']) or '⚠ 无'))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='候选链基线归属审计（只读，§5.121）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--source-root', default=None,
                        help='源树根（⚠ manifest 的 path 相对于它）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, source_root=args.source_root)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
