#!/usr/bin/env python3
"""**「号归属台账」** —— 一个 `§N` 在全仓【有几份文档定义它】、一处引用【落不落得下】（只读 · §5.134）

⚠⚠⚥⚠▣ **这一波问的是「§5.103 那条『章节号唯一』在全仓到底是什么」**

⚠ §5.103 查的是【**单份文档内部**】的章节号重复 ⇒ ⇒ **它管不到「两份文档各有自己的 §2.1」**
⇒ ⇒ ⇒ **⇒⇒⇒ 而读者按号找节，⚠ 根本不知道是哪一份文档的**
⇒ ⇒ ⇒ ⇒ ⇒ **⇒⇒⇒⇒⇒ 「同名不同物」在全仓级不是【边缘 case】，是【常态】**

⚠⚠⚥⚠▣ **⚠ 两个面，⚠ 不许折成一个** ——
  ⇒ ⇒ ⚠ **结构面** = 「一个号有几份文档定义它」（⇒ ⇒ **同名不同物的规模**）
  ⇒ ⇒ ⚠ **危害面** = 「**这一处引用**落不落得下」（⇒ ⇒ **读者会不会找错**）
  ⚠ ⇒ ⇒ ⚠ **结构面的数 ≠ 危害面的数**（⚠ 一个号有 28 个主人，⚠ 不代表 28 个主人都是危害）
    ⇒ ⇒ ⇒ **⇒⇒⇒ 危害要单独验，⚠ 别拿形态当危害**（⚠ 同 §5.133 的教训）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

⚠⚠⚥ **⚠ 唯一实现不许复制** ——
  ⚠ **「一份文档拥有哪些号」** ⇒ ⇒ **引 §5.133 那份判据的 `own_numbers()`**
  ⚠ **「哪个来源 token 紧邻这个号」** ⇒ ⇒ **引同一份判据的 `nearest_source_token()`**
  ⚠ ⇒ ⇒ ⚠ **本判据【不自己算标题行】**（⚠ 复制它 = 第二个真相）
  ⚠ ⇒ ⇒ ⚠ **「来源名在哪」不引守卫那份硬编码清单**（⚠ 那份清单落后于现实 ⇒ ⇒ **假红的根因**）
    ⇒ ⇒ ⇒ **⇒⇒⇒ 而是从【仓里】解析**：⚠ 指名的那个文件是不是这个号的主人

⚠⚠⚥ **⚠ 危害面的七类，⚠ 一类都不许折** ——
  ⇒ ⇒ ✅ `self_local` —— **本文件自己定义的号**（⇒ ⇒ 上下文清楚）
  ⇒ ⇒ ✅ `resolved` —— **指名了，⚠ 而且那份文件就是这个号的主人**（⇒ ⇒ 清楚）
  ⇒ ⇒ ⚠⚠ `misnamed` —— **指名了【路径限定】的一份文件，⚠ 而它【不定义】这个号**
    ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒ 【已证洞】**（⚠ 那份文件确实存在 ＋ 确实没有这一号
      ⇒ ⇒ ⇒ **按名找过去 ⇒ ⇒ 落空** ⇒ ⇒ ⇒ **机检即成立，⚠ 不需要人裁决**）
  ⇒ ⇒ ⚠ `named_unresolved` —— **指名了，⚠ 但本仓判不了那是谁**（⇒ ⇒ **不可判 ≠ 有害**）
  ⇒ ⇒ ✅ `bare_unique` —— **没指名，⚠ 但全仓只有一份文档定义它**（⇒ ⇒ **找得到**）
  ⇒ ⇒ ⚠ `bare_shared` —— **没指名，⚠ 且有 ≥2 份文档定义它**（⇒ ⇒ **⚠ 同名不同物**）
    ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒ 【待裁形状】**（⚠ 真洞？还是「上下文自带」？⇒ ⇒ 机器判不了）
  ⇒ ⇒ ⚠ `no_owner_in_repo` —— **本仓没有任何文档定义它**（⇒ ⇒ **本仓按号找节 ⇒ 落空**）
    ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒ 【待裁形状】**（⚠ 是不是【仓外文档】的号？⇒ ⇒ 机器判不了）

⚠⚠⚥⚠▣ **⚠【已证】与【待裁】不许混** ——
  ⇒ ⇒ ⚠ **`misnamed` 是唯一一类【机检即成立】的洞**
  ⇒ ⇒ ⚠ 其余两类可疑形状 ⇒ ⇒ ⚠ **机器不下「是洞」的结论** ⇒ ⇒ **裁决留在文档里**
  ⚠ ⇒ ⇒ ⚠ **⚠ 别把「本仓没有主人」说成「读者落空」**（⚠ 仓外文档的号 ⇒ ⇒ 落空的是【本仓】）

⚠⚠⚥ **⚠ 机器不猜语义** ⇒ ⇒ ⚠ **「反例句」「占位号」本判据分不出来**
  ⇒ ⇒ ⇒ **⇒⇒⇒ 所以危害面只报【形状 ＋ 位置 ＋ 原文】，⚠ 裁决留在文档里**

⚠⚠⚥ **⚠ 反引号里的 `§N` 是【字面量】** ⇒ ⇒ ⚠ 掩掉，⚠ 不进号空间
  ⚠ ⇒ ⇒ ⚠ **⚠ 但【裸写的】占位号本判据分不出来**
    ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒ 例如 `AGENTS.md` 里那句「测试夹具改用 §5.900」**
    ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒ 它会落在【本仓无主】桶里 ⇒ ⇒ ⇒ 裁决在文档里**

用法：
    python3 scripts/section_number_registry.py
    python3 scripts/section_number_registry.py --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ 守卫模块的**名字**（⚠ 不是路径 ⇒ 路径由脚本自身位置推导）
GUARD_MODULE = 'plan_coverage_probe'

#: ⚠ §5.133 那份判据的模块名（⚠ 同上 ⇒ 路径由脚本自身位置推导）
AUDIT_MODULE = 'section_pointer_audit'

#: ⚠ 扫描时跳过的目录（⚠ 产物/依赖 ⇒ 不是人读的东西）
SKIP_DIRS = frozenset([
    '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'reports',
    'dist', 'build', '.mypy_cache', '.pytest_cache',
])

#: ⚠ 归档目录的**目录段名**（⚠ 整段相等才算 ⇒ ⚠ 「archival-说明.md」这种不算）
ARCHIVE_SEGMENT = 'archive'

#: ⚠ 历史件的文件名标记
HISTORICAL_MARKER = '-HISTORICAL'

# ── 危害面的七类（⚠ 一类都不许折）────────────────────────────────
CLASS_SELF = 'self_local'
CLASS_RESOLVED = 'resolved'
CLASS_MISNAMED = 'misnamed'
CLASS_UNRESOLVED = 'named_unresolved'
CLASS_BARE_UNIQUE = 'bare_unique'
CLASS_BARE_SHARED = 'bare_shared'
CLASS_NO_OWNER = 'no_owner_in_repo'

ALL_CLASSES = (CLASS_SELF, CLASS_RESOLVED, CLASS_MISNAMED,
               CLASS_UNRESOLVED, CLASS_BARE_UNIQUE, CLASS_BARE_SHARED,
               CLASS_NO_OWNER)

#: ⚠⚠⚥ **⚠【已证形状】**（⚠ 机检即成立 ⇒ ⇒ **不需要人裁决**）
#:   ⚠ `misnamed` = ⚠ 指名了【**路径限定**】的一份文件，⚠ 而那份文件【没有】这个号
#:     ⇒ ⇒ **按名找过去 ⇒ ⇒ 落空** ⇒ ⇒ **这是唯一一类机检即成立的洞**
PROVEN_DEFECTS = (CLASS_MISNAMED,)

#: ⚠⚠⚥ **⚠【待裁形状】**（⚠ 机器【不下】「是洞」的结论 ⇒ ⇒ **裁决留在文档里**）
#:   ⚠ `bare_shared` —— ⚠ 多个主人 ＋ 没指名 ⇒ ⇒ **真洞？还是「上下文自带」？**
#:   ⚠ `no_owner_in_repo` —— ⚠ **本仓**没有主人 ⇒ ⇒ **是不是仓外文档的号？**
#:   ⚠ `named_unresolved` —— ⚠ 指名的那个名字本仓判不了
NEEDS_ADJUDICATION = (CLASS_BARE_SHARED, CLASS_NO_OWNER, CLASS_UNRESOLVED)

#: ⚠ 结构面的三个桶（⚠ 桶名说的是【号空间】）
BUCKET_ONE_OWNER = 'one_owner'
BUCKET_MANY_OWNERS = 'many_owners'
BUCKET_NO_OWNER = 'no_owner'

#: ⚠ 样例上限（⚠ 报数不限，⚠ 只限【样例条数】⇒ ⇒ 不掩盖规模）
SAMPLE_LIMIT = 12


def load_module(name):
    """把一份实现【引】进来（⚠ **一个字都不复制**）。"""
    path = Path(__file__).resolve().parent / (name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read(path):
    try:
        with io.open(str(path), encoding='utf-8') as fh:
            return fh.read(), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except (OSError, UnicodeDecodeError):
        return None, 'FAILED'


def markdown_files(root):
    """仓里所有 markdown（⚠ **按【内容】列**，⚠ 不靠 git ⇒ ⇒ CI hermetic）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not name.endswith('.md'):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, str(root))
            out.append(rel.replace(os.sep, '/'))
    out.sort()
    return out


def is_archived(rel):
    """归档/历史件。

    ⚠ **目录段**要**整段相等**才算（⚠ `my-archive-notes` 这种**不算**）。
    ⚠ **文件名**只认 `-HISTORICAL` 标记（⚠ `ARCHIVE-INDEX.md` 不算）。
    """
    parts = rel.split('/')
    for part in parts[:-1]:
        if part.lower() == ARCHIVE_SEGMENT:
            return True
    return HISTORICAL_MARKER in parts[-1].upper()


def build_source_index(rels):
    """来源 token → 仓里的文件（⚠ **只认 markdown** ⇒ ⇒ 章节只存在于 markdown）。"""
    by_rel = {}
    by_base = {}
    for rel in rels:
        if not rel.endswith('.md'):
            continue
        by_rel[rel] = rel
        by_base.setdefault(rel.split('/')[-1], []).append(rel)
    return by_rel, by_base


def resolve_source(token, by_rel, by_base):
    """token → 仓里的 rel ＋ **它是不是【路径限定】的**。

    ⚠ **返回** `(rel, qualified)`；⚠ `rel` 解析不出来 ⇒ ⇒ `None` ⇒ ⇒ **本仓判不了**。

    ⚠ **基名不唯一 ⇒ ⇒ 判不了**（⚠ 那就是「同名不同物」又一层 ⇒ ⇒ 不许瞎猜）。

    ⚠⚠⚥⚠▣ **⚠⚠ `qualified` 是判「指错了」的【必要条件】** ——
      ⚠ **裸文件名（`AGENTS.md`）可能是【别的仓】的同名文件**
      ⇒ ⇒ ⚠ 实测（§5.134 取证）：`tasks/PROGRESS.md` 第 379 行那句
      ⇒ ⇒ ⚠ 「其 `AGENTS.md` §0」指的是 `~/Workspace` 那个仓的 AGENTS.md
      ⇒ ⇒ ⚠ **不是本仓的** ⇒ ⇒ ⇒ **⇒⇒⇒ 所以裸文件名 ⇒ ⇒ 不许判「指错了」**
      ⚠ ⇒ ⇒ **只有带 `/` 的路径限定名才能钉死「就是这一份文件」**
    """
    if not token:
        return None, False
    qualified = '/' in token
    if token in by_rel:
        return token, qualified
    hits = by_base.get(token, [])
    if len(hits) == 1:
        return hits[0], qualified
    return None, False


def _masked_lines(guard, text):
    """逐行掩掉反引号里的 `§N`（⚠ **等长** ⇒ ⇒ 行号与位置都不漂）。"""
    out = []
    for line in text.split('\n'):
        out.append(guard._mask_backtick_section_refs(line))
    return out


def audit(root=ROOT, now=None):
    """**号归属台账** ⇒ 读数。"""
    guard = load_module(GUARD_MODULE)
    audit_mod = load_module(AUDIT_MODULE)
    own_numbers = audit_mod.own_numbers          # ⚠ **引它，⚠ 不复制**
    nearest_source_token = audit_mod.nearest_source_token  # ⚠ 同上

    rels = markdown_files(root)
    texts = {}
    unreadable = []
    for rel in rels:
        text, status = _read(Path(root) / rel)
        if text is None:
            unreadable.append(rel)
            continue
        texts[rel] = text

    live = [rel for rel in sorted(texts) if not is_archived(rel)]
    archived = [rel for rel in sorted(texts) if is_archived(rel)]
    by_rel, by_base = build_source_index(texts.keys())

    # ── ① 号空间（⚠ 只收【现行文档】里被【引用过】的号）
    #   ⚠ ⚠ **反引号里的号是字面量** ⇒ ⇒ 掩掉 ⇒ ⇒ 不进号空间
    all_numbers = []
    seen = set()
    for rel in live:
        for masked in _masked_lines(guard, texts[rel]):
            for match in guard.FOREIGN_SECTION_REF_RE.finditer(masked):
                number = match.group(1)
                if number not in seen:
                    seen.add(number)
                    all_numbers.append(number)

    # ── ② 每份文档【自己定义】哪些号（⚠ 引 §5.133 那份 `own_numbers`）
    owners = {}
    own_sets = {}
    undecidable = []
    for rel in sorted(texts):
        own = own_numbers(guard, texts[rel], all_numbers)
        if own is None:
            undecidable.append(rel)
            own = set()
        own_sets[rel] = own
        for number in own:
            owners.setdefault(number, []).append(rel)

    # ── ③ 逐处引用分级（⚠ 七类，⚠ 一类都不许折）
    counts = dict((name, 0) for name in ALL_CLASSES)
    samples = dict((name, []) for name in ALL_CLASSES)
    by_number = {}
    shared_elsewhere = 0
    bare_name_resolved = 0
    for rel in live:
        masked_lines = _masked_lines(guard, texts[rel])
        for lineno, masked in enumerate(masked_lines, 1):
            for match in guard.FOREIGN_SECTION_REF_RE.finditer(masked):
                number = match.group(1)
                owner_list = sorted(owners.get(number, []))
                owner_archived = [r for r in owner_list if is_archived(r)]
                found = nearest_source_token(masked, match.start(), guard)
                token = found[1] if found else None
                resolved, qualified = resolve_source(token, by_rel, by_base)
                if number in own_sets[rel]:
                    cls = CLASS_SELF
                elif resolved is not None and qualified:
                    # ⚠⚠⚥⚠▣ **⚠ 判【指错了】要【先】判【本仓无主】** ——
                    #   ⚠ 「指名的那份文件**确实存在** ＋ **确实没有**这一号」
                    #   ⚠ ⇒ ⇒ **机检即成立**（⚠ 按名找过去 ⇒ ⇒ 落空）
                    #   ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 所以哪怕全仓都没人定义这个号，**
                    #   ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 它仍然是一个【已证洞】**
                    #   ⚠ ⇒ ⇒ **顺序不能反**（⚠ 反了就丢掉「已证」这个信号）
                    if resolved in owner_list:
                        cls = CLASS_RESOLVED
                    else:
                        cls = CLASS_MISNAMED
                elif resolved is not None and resolved in owner_list:
                    cls = CLASS_RESOLVED
                    if not qualified:
                        # ⚠ **诚实附注**：⚠ 指名的是【裸文件名】
                        #   ⇒ ⇒ 可能是【别的仓】的同名文件 ⇒ ⇒ 本仓判不了
                        bare_name_resolved += 1
                elif not owner_list:
                    cls = CLASS_NO_OWNER
                elif token is not None:
                    cls = CLASS_UNRESOLVED
                elif len(owner_list) == 1:
                    cls = CLASS_BARE_UNIQUE
                else:
                    cls = CLASS_BARE_SHARED
                    if audit_mod.SOURCE_TOKEN_RE.search(masked):
                        # ⚠ **诚实附注**：⚠ 整行别处【其实写了来源形状的 token】，
                        # ⚠ 但它在号【后面】⇒ ⇒ 守卫口径（同款）下仍算「没指名」
                        shared_elsewhere += 1
                counts[cls] += 1
                entry = {'file': rel, 'line': lineno, 'number': number,
                         'owners': len(owner_list),
                         'archived_owners': len(owner_archived),
                         'token': token, 'text': masked.strip()[:160]}
                by_number.setdefault(number, []).append(cls)
                if len(samples[cls]) < SAMPLE_LIMIT:
                    samples[cls].append(entry)

    # ── ④ 结构面：号空间三个桶（⚠ 不许折成一个）
    buckets = {BUCKET_ONE_OWNER: 0, BUCKET_MANY_OWNERS: 0, BUCKET_NO_OWNER: 0}
    one = []
    many = []
    no_owner = []
    for number in sorted(all_numbers):
        owner_list = sorted(owners.get(number, []))
        if not owner_list:
            buckets[BUCKET_NO_OWNER] += 1
            no_owner.append({'number': number, 'bare_refs': 0})
        elif len(owner_list) == 1:
            buckets[BUCKET_ONE_OWNER] += 1
            one.append({'number': number, 'owner': owner_list[0],
                        'archived': is_archived(owner_list[0])})
        else:
            buckets[BUCKET_MANY_OWNERS] += 1
            many.append({'number': number, 'owners': owner_list,
                         'archived_owners': len([r for r in owner_list
                                                 if is_archived(r)])})

    # ⚠ **逐号的两面**（⚠ 结构面：这个号几个主人 ＋ 危害面：它身上挂了几处可疑引用）
    #   ⚠⚠⚥ **⚠ 别把这两面折成一个数**（⚠ 「结构面」是规模，⚠「危害面」是可疑形状）
    number_faces = {}
    for number, classes in by_number.items():
        tally = {}
        for cls in classes:
            tally[cls] = tally.get(cls, 0) + 1
        number_faces[number] = {
            'owners': len(owners.get(number, [])),
            'classes': tally,
            'suspect_refs': sum(1 for c in classes
                                if c in PROVEN_DEFECTS + NEEDS_ADJUDICATION),
        }

    out = {
        'counts': {
            'documents_total': len(rels),
            'documents_readable': len(texts),
            'documents_unreadable': len(unreadable),
            'documents_archived': len(archived),
            'documents_undecidable': len(undecidable),
            'documents_live_scanned': len(live),
            'distinct_numbers': len(all_numbers),
            'references_scanned': sum(counts.values()),
        },
        'buckets': buckets,
        'reference_classes': counts,
        'proven_defects': list(PROVEN_DEFECTS),
        'needs_adjudication': list(NEEDS_ADJUDICATION),
        'shared_with_token_elsewhere_on_line': shared_elsewhere,
        'resolved_by_bare_basename': bare_name_resolved,
        'number_faces': number_faces,
        'many_owners': many,
        'no_owner': no_owner,
        'one_owner_sample': one[:SAMPLE_LIMIT],
        'samples': samples,
        'unreadable': unreadable,
        'undecidable': undecidable,
        'archived': archived,
    }
    out['stable'] = {
        # ⚠⚠⚥ **稳定数**：⚠ 「这个形态存在」是结构事实，⚠ 规模是会变的数
        'same_number_multiple_owners_exists': buckets[BUCKET_MANY_OWNERS] > 0,
        'ambiguous_reference_exists': counts[CLASS_BARE_SHARED] > 0,
        'misnamed_reference_exists': counts[CLASS_MISNAMED] > 0,
        'no_owner_in_repo_reference_exists': counts[CLASS_NO_OWNER] > 0,
    }
    out['volatile'] = {
        'many_owners': buckets[BUCKET_MANY_OWNERS],
        'one_owner': buckets[BUCKET_ONE_OWNER],
        'no_owner': buckets[BUCKET_NO_OWNER],
        'references_scanned': sum(counts.values()),
        'proven_defect_total': sum(counts[c] for c in PROVEN_DEFECTS),
        'needs_adjudication_total': sum(counts[c] for c in NEEDS_ADJUDICATION),
    }
    out['verdict'] = 'READ' if texts else 'UNVERIFIABLE'
    out['detail'] = (
        '全仓 %d 份 markdown（⚠ 读得到 %d · ⚠ 现行 %d · ⚠ 归档 %d · ⚠ 不可判 %d）'
        '· 号空间 %d 个 · 一个主人 %d · ⚠ 多个主人 %d · ⚠ 没有主人 %d '
        '· 引用 %d 处 · ⚠ 已证洞 %d 处 · ⚠ 待裁形状 %d 处'
        % (len(rels), len(texts), len(live), len(archived), len(undecidable),
           len(all_numbers), buckets[BUCKET_ONE_OWNER],
           buckets[BUCKET_MANY_OWNERS], buckets[BUCKET_NO_OWNER],
           sum(counts.values()), out['volatile']['proven_defect_total'],
           out['volatile']['needs_adjudication_total'])
    )
    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「号归属台账」 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'), prov.get('machine_node')))
    if data.get('verdict') == 'UNVERIFIABLE':
        lines.append('⚠ %s' % data.get('detail'))
        return '\n'.join(lines)
    lines.append(data.get('detail'))

    buckets = data.get('buckets') or {}
    lines.append('')
    lines.append('--- 结构面：一个号有几份文档定义它（⚠ 三桶不许折）---')
    lines.append('  只有一个主人        = %s' % buckets.get(BUCKET_ONE_OWNER))
    lines.append('  ⚠ 多个主人（同名不同物）= %s' % buckets.get(BUCKET_MANY_OWNERS))
    lines.append('  ⚠ 没有主人（无主引用） = %s' % buckets.get(BUCKET_NO_OWNER))

    many = data.get('many_owners') or []
    if many:
        lines.append('')
        lines.append('  ⚠「一个号几个主人」前 %d（⚠ 读者按号找节 ⇒ ⇒ 落哪？）---'
                     % SAMPLE_LIMIT)
        for item in many[:SAMPLE_LIMIT]:
            lines.append('    §%-8s 主人 %-2d 份  ← %s' % (
                item['number'], len(item['owners']),
                ', '.join(item['owners'][:3])))

    counts = data.get('reference_classes') or {}
    lines.append('')
    lines.append('--- 危害面：逐处引用（⚠ 七类，⚠ 一类都不许折）---')
    lines.append('  ✅ 本文件自己的号        = %s' % counts.get(CLASS_SELF))
    lines.append('  ✅ 指名且指对了          = %s' % counts.get(CLASS_RESOLVED))
    lines.append('  ⚠⚠ 指名了却指不到【已证洞】= %s' % counts.get(CLASS_MISNAMED))
    lines.append('  ⚠ 指名但仓里判不了（不可判）= %s' % counts.get(CLASS_UNRESOLVED))
    lines.append('  ✅ 没指名但唯一主人      = %s' % counts.get(CLASS_BARE_UNIQUE))
    lines.append('  ⚠ 没指名且多个主人【待裁】= %s' % counts.get(CLASS_BARE_SHARED))
    lines.append('  ⚠ 本仓没有主人【待裁】   = %s' % counts.get(CLASS_NO_OWNER))
    shared_elsewhere = data.get('shared_with_token_elsewhere_on_line') or 0
    if shared_elsewhere:
        lines.append('  ⚠ 附注：其中 %d 处的整行【别处】写了来源形状的 token，'
                     '⚠ 但它在号【后面】⇒ ⇒ 守卫口径下仍算没指名' % shared_elsewhere)
    bare_name = data.get('resolved_by_bare_basename') or 0
    if bare_name:
        lines.append('  ⚠ 附注：其中 %d 处是指名了一个【裸文件名】，'
                     '⚠ 它可能是【别的仓】的同名文件 ⇒ ⇒ 本仓判不了' % bare_name)

    samples = data.get('samples') or {}
    for cls in PROVEN_DEFECTS + NEEDS_ADJUDICATION:
        rows = samples.get(cls) or []
        if not rows:
            continue
        tag = '已证洞' if cls in PROVEN_DEFECTS else '待裁形状'
        lines.append('')
        lines.append('--- ⚠ %s样例 · %s（⚠ 机器不猜语义 ⇒ ⇒ 裁决在文档里）---'
                     % (tag, cls))
        for item in rows:
            lines.append('    %s:%s  §%s（主人 %d 份）  %s' % (
                item['file'], item['line'], item['number'],
                item['owners'], item['text'][:110]))

    lines.append('')
    lines.append('--- ⚠ 稳定数（⚠ 结论只许挂在这些上）---')
    stable = data.get('stable') or {}
    for key in sorted(stable):
        lines.append('  %s = %s' % (key, stable[key]))
    return '\n'.join(lines)


def _parse_now(text):
    if not text:
        return None
    value = text.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「号归属台账」（只读 · §5.134）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
