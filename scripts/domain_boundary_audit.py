#!/usr/bin/env python3
"""**两域边界对账** —— ⚠ §3.1 第 ② 条「单位域事实不自动进家庭域管道」（只读 · 非探针）

⚠⚠⚥⚠▣ **这一波问的是「两域真的分开了吗」** ——
⚠ **家庭域**（⚠ `home` ＋ `cloud`）与 ⚠ **单位域**（⚠ `work_lab`）**各归各的 L1 台账，不做自动同步**
⇒ ⇒ ⚠ 而这件事此前**只有一句声明**（⚠ `config/assets.json` 的 `coverage.reconciliation`）
⇒ ⇒ ⚠ **声明 ≠ 执行** ⇒ ⇒ **⇒ 「不可判」不许折成「没破」**

⚠ **四个面（⚠ 四态 ＋ 漂，不许折成一个数）** ——
  ⚠ **① `authorization`**（⚠ 仓内 · 确定性）：⚠ **越域资产不得带采集授权**（⚠ **引 `fleet_observe` 那把尺子** ⇒ ⚠ 不复制它的判据）
  ⚠ **② `scope`**（⚠ 仓内 · 确定性）：⚠ `coverage` 段**自洽**（⚠ 两域集合不交 · 每条资产的域在集合里 · ⚠ 越域台账已声明且 ≠ 注册表自己）
  ⚠ **③ `receipt`**（⚠ 仓内 · 确定性）：⚠ **每条越域资产都带回执**（⚠ `observed_at` 在且可解析 · ⚠ `authority_path` 在、可解析、≠ 注册表自己）
  ⚠ **④ `arbitration`**（⚠ 跨仓 · 机器相关）：⚠ **各归各的 L1 台账**（⚠ 两域的权威指针不交 · ⚠ 台账逐条点名自己的资产 · ⚠ 域级越域台账覆盖全部越域资产）
     ⇒ ⇒ ⚠ **跨仓读不到 ⇒ ⇒ 报【不可判】并逐条点名** ⇒ ⇒ ⚠ **并给出【真机跑】那条路**（⚠ `--repo-root 名字=路径`）
     ⇒ ⇒ ⚠ **CI 拿不到不是缺陷，是设计**

⚠⚠⚥⚠▣ **纪律** ——
  ⚠ **只读**：⚠ 不跑任何探针 · ⚠ 不写任何文件 · ⚠ 不改任何判据 · ⚠ 不改 CI 的任何一步
  ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）⇒ ⇒ **不声明任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**
  ⚠ **四态不许折**：`INTACT` / `BROKEN` / `UNJUDGEABLE` / `DRIFT` ⇒ ⇒ **不可判 ≠ 没破 ≠ 守住 · 漂 ≠ 破**
  ⚠ **唯一实现不许复制**：⚠ **既有守卫**引 `fleet_observe.registry_errors`（⚠ 不重写它的判据）· ⚠ **读数出处**引 `_provenance`
  ⚠ **不许写死任何 Python 源文件路径字面量**（⚠ 路径一律【推导】）
  ⚠ **不许出现 POSIX 陷阱形状**（⚠ §5.115：⚠ 不用 `subprocess` 任何入口）

用法：
    python3 scripts/domain_boundary_audit.py
    python3 scripts/domain_boundary_audit.py --json
    python3 scripts/domain_boundary_audit.py --repo-root local-ops=/path/to/local-ops
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fleet_observe as _fo  # noqa: E402  —— 家庭域管道那一侧【既有】的尺子（引它，不复制）
from _provenance import measured_from, provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **家庭域资产注册表**（⚠ 相对路径分段 ⇒ ⇒ **不是 Python 源文件路径字面量**）
REGISTRY_REL = ('config', 'assets.json')

#: ⚠ **三态**
STATE_INTACT = 'INTACT'
STATE_BROKEN = 'BROKEN'
STATE_UNJUDGEABLE = 'UNJUDGEABLE'
#: ⚠ **面级状态里另有一个：漂**（⚠ 指针缺了 / 声明与实物对不上 ⇒ ⇒ **不是「破了」**）
STATE_DRIFT = 'DRIFT'

#: ⚠ **桶**
BUCKET_REPO = 'REPO'
BUCKET_CROSS_REPO = 'CROSS_REPO'

#: ⚠ **面名**
FACE_AUTHORIZATION = 'authorization'
FACE_SCOPE = 'scope'
FACE_RECEIPT = 'receipt'
FACE_ARBITRATION = 'arbitration'


def load_registry(root):
    """⚠ **读家庭域资产注册表** ⇒ ⇒ 返回 `(内容 或 None, 原因)`。

    ⚠⚠⚥ **⚠ 读不到 ⇒ `None` + 原因** ⇒ ⇒ **不许折成「注册表是空的」**
    ⇒ ⇒ **空注册表会让「越域资产 0 条」变成假绿**
    """
    path = os.path.join(str(root), *REGISTRY_REL)
    try:
        with io.open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return None, 'REGISTRY_MISSING'
    except (OSError, UnicodeDecodeError):
        return None, 'REGISTRY_UNREADABLE'
    except ValueError:
        return None, 'REGISTRY_UNPARSABLE'
    if not isinstance(data, dict):
        return None, 'REGISTRY_NOT_OBJECT'
    return data, 'OK'


def coverage_of(data):
    """`coverage` 段 ⇒ ⇒ **形状不对 ⇒ 空字典**（⚠ 由面 `scope` 去判它坏没坏）。"""
    cov = (data or {}).get('coverage')
    return cov if isinstance(cov, dict) else {}


def domain_sets(cov):
    """⚠ `(在域, 越域)` —— ⚠ **不是列表 ⇒ 空列表**（⚠ 空列表 ⇒ 「没有越域」⇒ ⇒ 假绿风险 ⇒ 由面 `scope` 兜住）。"""
    def _names(value):
        if not isinstance(value, list):
            return []
        return [v for v in value if isinstance(v, str)]
    return _names(cov.get('in_scope_domains')), _names(cov.get('out_of_scope_domains'))


def assets_of(data):
    """资产列表 ⇒ ⇒ **不是列表 ⇒ 空列表**（⚠ 同上）。"""
    assets = (data or {}).get('assets')
    return assets if isinstance(assets, list) else []


def out_of_scope_assets(data):
    """⚠ **越域资产**（⚠ 按 `coverage` 的声明挑出来）⇒ ⇒ **域不在越域集合里的一律不算**。"""
    _, out = domain_sets(coverage_of(data))
    out_set = set(out)
    return [a for a in assets_of(data)
            if isinstance(a, dict) and a.get('domain') in out_set]


def authority_roots(data):
    """⚠ **声明的【跨仓权威根】** ⇒ ⇒ `{根名: 说明}`（⚠ 不是字典 ⇒ 空）。"""
    roots = (data or {}).get('authority_roots')
    return roots if isinstance(roots, dict) else {}


#: ⚠ **面级优先序**（⚠ 破了 > 不可判 > 漂 > 守住 ⇒ ⇒ **不许折成一个数**）
STATE_PRIORITY = (STATE_BROKEN, STATE_UNJUDGEABLE, STATE_DRIFT, STATE_INTACT)


def worst_state(states):
    """⚠ **取最坏的一个**（⚠ 顺序写死在 `STATE_PRIORITY` ⇒ ⇒ 不是「随便挑一个」）。"""
    for state in STATE_PRIORITY:
        if state in states:
            return state
    return STATE_INTACT


def asset_id_of(asset):
    """资产 id ⇒ ⇒ **不是非空字符串 ⇒ `None`**（⚠ 读不到 ≠ 空）。"""
    aid = (asset or {}).get('asset_id')
    return aid if isinstance(aid, str) and aid else None


def in_scope_assets(data):
    """⚠ **在域资产**（⚠ 按 `coverage` 的声明挑出来）。"""
    in_set = set(domain_sets(coverage_of(data))[0])
    return [a for a in assets_of(data)
            if isinstance(a, dict) and a.get('domain') in in_set]


def registry_rel_string():
    """⚠ 注册表自己的相对路径（⚠ 用来判「权威指针不许指向注册表自己」）。"""
    return '/'.join(REGISTRY_REL)


def norm_pointer(pointer):
    """⚠ **指针归一**（⚠ 只归一，不解析 ⇒ ⇒ 精确比较 ⇒ ⇒ 不靠文本搜索 ⇒ ⇒ 无假红）。"""
    if not isinstance(pointer, str):
        return None
    parts = [p for p in pointer.replace('\\', '/').split('/') if p not in ('', '.')]
    return '/'.join(parts) if parts else None


#: ⚠ **token 匹配的边界**（⚠ 邻着字母/数字/下划线/连字符的**不算**命中）
#: ⚠ **大小写不敏感**（⚠ 台账写 `NAS` 而注册表写 `nas` ⇒ ⇒ 不许判成漂）
_TOKEN_RE_CACHE = {}


def token_pattern(token):
    pat = _TOKEN_RE_CACHE.get(token)
    if pat is None:
        pat = re.compile(r'(?<![0-9A-Za-z_-])' + re.escape(token) + r'(?![0-9A-Za-z_-])',
                         re.IGNORECASE)
        _TOKEN_RE_CACHE[token] = pat
    return pat


def token_present(text, token):
    """⚠ **台账里有没有【逐字】提到这个资产 id**（⚠ 空文本 ⇒ `False` ⇒ ≠ 「台账为空也没事」）。"""
    if not text or not token:
        return False
    return bool(token_pattern(token).search(text))


def read_ledger(path):
    """⚠ 读台账 ⇒ ⇒ `(文本 或 None, 原因)`（⚠ **读不到 ≠ 空**）。"""
    if not path:
        return None, 'NO_PATH'
    try:
        with io.open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read(), 'OK'
    except FileNotFoundError:
        return None, 'FILE_MISSING'
    except IsADirectoryError:
        return None, 'NOT_A_FILE'
    except OSError:
        return None, 'UNREADABLE'


def repo_root_for(name, roots, repo_roots, root):
    """⚠ **仓库型根的落点** ⇒ ⇒ **三级来源**（⚠ 注入 > 声明 > 不可解析）。

    ⚠ **声明级**只认两种写法（⚠ 不猜）：
      · 说明**恰好**是 `repository root` ⇒ ⇒ 就是当前这个仓
      · 说明**以 `~/` 或 `/` 开头** ⇒ ⇒ 就是那个路径
    ⇒ ⇒ **别的写法 ⇒ ⇒ 不可解析**（⚠ 不许瞎猜一个目录）
    """
    for candidate in _repo_root_candidates(name, roots, repo_roots, root):
        if candidate and os.path.isdir(candidate):
            return os.path.abspath(candidate)
    return None


def _repo_root_candidates(name, roots, repo_roots, root):
    '''⚠ **仓根的候选落点**（⚠ 注入 > 声明 ⇒ ⇒ 第一个存在的就是它）。'''
    injected = (repo_roots or {}).get(name)
    if isinstance(injected, str) and injected.strip():
        yield os.path.abspath(os.path.expanduser(injected.strip()))
    desc = (roots or {}).get(name)
    if not isinstance(desc, str):
        return
    desc = desc.strip()
    if desc == 'repository root':
        yield os.path.abspath(str(root))
        return
    if desc.startswith('~/') or desc.startswith('/'):
        yield os.path.abspath(os.path.expanduser(desc))


def resolve_authority(pointer, roots, repo_roots, root):
    """⚠ **解析一条权威指针** ⇒ ⇒ 返回 `{类别, 路径, 根名, 原因}`。

    ⚠⚠⚥ **指针形态有三类（⚠ 全部由声明驱动 ⇒ ⇒ 不写死任何仓名/路径）** ——
      ① **仓内相对路径**（⚠ 第一段不在 `authority_roots` 里）⇒ ⇒ 落在本仓根下
      ② **仓库型根指针**（⚠ 第一段命中 `authority_roots` 里某个**不带冒号**的根）⇒ ⇒ 落在那个仓根下
      ③ **寻址型根指针**（⚠ 第一段命中的根名**带冒号**）⇒ ⇒ ⚠ **那是「本机寻址条目」不是台账**
         ⇒ ⇒ ⚠ 本面**不判它**（⚠ 寻址锚点归不变量 ④ 管 ⇒ ⇒ 不许在这里重复判）
    """
    norm = norm_pointer(pointer)
    if norm is None:
        return {'kind': 'invalid', 'path': None, 'repo': None, 'reason': 'POINTER_EMPTY'}
    head, _, rest = norm.partition('/')
    if head in (roots or {}):
        if ':' in head:
            return {'kind': 'addressing', 'path': None, 'repo': head,
                    'reason': 'ADDRESSING_ENTRY'}
        base = repo_root_for(head, roots, repo_roots, root)
        if base is None:
            return {'kind': 'cross_repo_unresolved', 'path': None, 'repo': head,
                    'reason': 'REPO_ROOT_UNRESOLVED'}
        return {'kind': 'cross_repo', 'path': os.path.join(base, *rest.split('/')),
                'repo': head, 'reason': 'OK'}
    return {'kind': 'repo', 'path': os.path.join(str(root), *norm.split('/')),
            'repo': None, 'reason': 'OK'}


#: ⚠ **行为探针用的假资产 id**（⚠ 形状故意不对 ⇒ ⇒ 尺子若走到逐条裁决，必然为它否决一次）
PROBE_ASSET_ID = '__probe__'


def ruler_reaches_assets(data):
    """⚠ **尺子到底走没走到【逐条裁决】** ⇒ ⇒ **行为探针**（⚠ 不写死尺子的任何消息）。

    ⚠⚠⚥ **为什么不能问「尺子有没有报错」** ——
      ⚠ 尺子**早退**时**也**返回一条错误 ⇒ ⇒ 而那条错误**不是**关于资产的 ⇒ ⇒
      ⚠ **拿它当「越域资产都没带授权」就是假绿** ⇒ ⇒ ⚠ 所以先问「尺子够不够得着」。
    ⚠ **办法**：往注册表**副本**里塞一条**形状故意不对**的资产 ⇒ ⇒ 尺子若走到了逐条裁决
    ⇒ ⇒ 必然为它产出一条**以它 id 开头**的否决 ⇒ ⇒ 有没有这条，就是「够不够得着」。
    """
    probe = copy.deepcopy(data)
    assets = probe.get('assets')
    if not isinstance(assets, list):
        return False
    assets.append({
        'asset_id': PROBE_ASSET_ID,
        'kind': PROBE_ASSET_ID,
        'domain': PROBE_ASSET_ID,
        'role': PROBE_ASSET_ID,
        'authority_path': PROBE_ASSET_ID,
        'reachability': PROBE_ASSET_ID,
        'observed_specs': {},
        'control': 'UNKNOWN',
        'billing': 'UNKNOWN',
        'backup': 'UNKNOWN',
        'allowed_actions': [],
        'collection_policy': 'skip_pending_authorization',
    })
    errors = _fo.registry_errors(probe)
    prefix = PROBE_ASSET_ID + ':'
    return any(e.startswith(prefix) for e in errors)


def join_names(items, sep=', '):
    """\u26a0 **\u628a\u540d\u5b57\u62fc\u6210\u4e00\u53e5\u8bdd**\uff08\u26a0 \u540d\u5b57\u53ef\u80fd\u4e0d\u662f\u5b57\u7b26\u4e32 \u21d2 \u21d2 \u4e0d\u8bb8\u8ba9\u5224\u636e\u81ea\u5df1\u5d29**\u3002

    \u26a0\u26a0\u26a5 **\u4e3a\u4ec0\u4e48\u9700\u8981\u8fd9\u4e00\u884c** \u2014\u2014
      \u26a0 \u6ce8\u518c\u8868\u91cc\u7684\u201c\u57df\u540d\u201d\u672c\u6765\u5c31\u53ef\u80fd\u4e0d\u662f\u5b57\u7b26\u4e32\uff08\u26a0 \u6ce8\u518c\u8868\u662f\u5916\u90e8\u8f93\u5165\uff09
      \u21d2 \u21d2 \u26a0 **\u5224\u636e\u5d29\u4e86\u5c31\u6ca1\u8bfb\u6570\u4e86** \u21d2 \u21d2 \u8fdd\u53cd\u4e86\u5224\u636e\u7684\u804c\u8d23\uff08\u26a0 \u62a5\u8bfb\u6570\uff0c\u4e0d\u662f\u5d29\uff09
    """
    return sep.join(str(item) for item in items)


def condition(name, state, detail, assets=None):
    """⚠ **一条判定**（⚠ 形状统一 ⇒ ⇒ 每个面都能被同样的读法消费）。"""
    return {'name': name, 'state': state, 'detail': detail,
            'assets': list(assets or [])}


def face_block(face, bucket, conditions):
    """⚠ **一个面**（⚠ 面状态 = 各条判定的最坏者 ⇒ ⇒ **不许折成一个数**）。"""
    return {'face': face, 'state': worst_state([c['state'] for c in conditions]),
            'bucket': bucket, 'conditions': conditions}


def face_authorization(data, out_assets):
    """⚠ **面 ①：越域资产不得带采集授权**（⚠ **引 `fleet_observe` 那把尺子** ⇒ ⚠ 不复制它的判据）。

    ⚠ **为什么引尺子而不是自己写判据** ——
      ⚠ 采集授权的**期望值**（哪些资产许被采、许采什么）本来就归那把尺子管
      ⇒ ⇒ ⚠ 在这里重写一份 ⇒ ⇒ 两份会漂 ⇒ ⇒ ⚠ 判据要改两处 ⇒ ⇒ ⚠ **唯一实现不许复制**。
    """
    conds = []
    if not out_assets:
        conds.append(condition('AUTHORIZATION_NO_OUT_OF_SCOPE_ASSET', STATE_UNJUDGEABLE,
                                '越域域集合为空 ⇒ 本面无从判定（⚠ 不可判 ≠ 没破）'))
        return face_block(FACE_AUTHORIZATION, BUCKET_REPO, conds)
    if not ruler_reaches_assets(data):
        conds.append(condition('AUTHORIZATION_RULER_UNREACHABLE', STATE_UNJUDGEABLE,
                                '尺子够不到逐条裁决（⚠ 它早退了）⇒ 拿不到越域资产的授权裁决'))
        return face_block(FACE_AUTHORIZATION, BUCKET_REPO, conds)
    errors = _fo.registry_errors(data)
    flagged = []
    for asset in out_assets:
        aid = asset_id_of(asset)
        prefix = (aid or '') + ':'
        hits = [e for e in errors if e.startswith(prefix)]
        if hits:
            flagged.append({'asset_id': aid, 'errors': hits})
    if flagged:
        conds.append(condition('AUTHORIZATION_OUT_OF_SCOPE_CLEAN', STATE_BROKEN,
                                '越域资产被尺子否决 ⇒ 它带了采集授权（或别的越权）',
                                [f['asset_id'] for f in flagged]))
        conds.append({'name': 'AUTHORIZATION_VERDICTS', 'state': STATE_BROKEN,
                      'detail': '尺子对这些越域资产的原话',
                      'assets': [f['asset_id'] for f in flagged],
                      'errors': [e for f in flagged for e in f['errors']]})
    else:
        conds.append(condition('AUTHORIZATION_OUT_OF_SCOPE_CLEAN', STATE_INTACT,
                                '越域资产在尺子眼里全部干净（⚠ 授权态与登记态本来就是两个字段）'))
    return face_block(FACE_AUTHORIZATION, BUCKET_REPO, conds)


def face_scope(data, root, roots, repo_roots):
    """⚠ **面 ②：`coverage` 段自洽**（⚠ 两域集合不交 · 每条资产的域在集合里 · 越域台账已声明且 ≠ 注册表自己）。"""
    conds = []
    in_dom, out_dom = domain_sets(coverage_of(data))
    overlap = sorted(set(in_dom) & set(out_dom))
    conds.append(condition(
        'SCOPE_DOMAIN_SETS_DISJOINT',
        STATE_BROKEN if overlap else STATE_INTACT,
        '两域集合相交：%s' % join_names(overlap) if overlap
        else '在域 %s ／ 越域 %s（不交）' % (join_names(in_dom, '/'), join_names(out_dom, '/'))))
    conds.append(condition(
        'SCOPE_OUT_OF_SCOPE_DOMAIN_DECLARED',
        STATE_BROKEN if not out_dom else STATE_INTACT,
        '越域域集合为空 ⇒ 两域边界没有被声明 ⇒ 家庭域事实上接管了全部资产'
        if not out_dom else '越域域已声明：%s' % join_names(out_dom, '/')))
    declared = set(in_dom) | set(out_dom)
    undeclared = []
    for asset in assets_of(data):
        dom = (asset or {}).get('domain')
        if not isinstance(dom, str) or not dom or dom not in declared:
            undeclared.append(asset_id_of(asset) or '<no-id>')
    conds.append(condition(
        'SCOPE_ASSET_DOMAIN_DECLARED',
        STATE_BROKEN if undeclared else STATE_INTACT,
        '这些资产的域不在两域集合里：%s' % ', '.join(undeclared) if undeclared
        else '每条资产的域都在两域集合里（%d 条）' % len(assets_of(data)),
        undeclared))
    registry = coverage_of(data).get('out_of_scope_registry')
    if not isinstance(registry, str) or not registry.strip():
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_DECLARED', STATE_BROKEN,
                                '越域台账没有声明（⚠ 没有声明 ⇒ 两域各归各的就无从对账）'))
        return face_block(FACE_SCOPE, BUCKET_REPO, conds)
    conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_DECLARED', STATE_INTACT,
                            '越域台账已声明：%s' % registry))
    self_rel = registry_rel_string()
    if registry.strip() == self_rel:
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_NOT_SELF', STATE_BROKEN,
                                '越域台账指向注册表自己 ⇒ 两域共用一份台账 ⇒ 各归各的没了'))
    else:
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_NOT_SELF', STATE_INTACT,
                                '越域台账 ≠ 注册表自己（%s）' % self_rel))
    resolved = resolve_authority(registry, roots, repo_roots, root)
    bucket = BUCKET_REPO
    if resolved['kind'] == 'addressing':
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES', STATE_UNJUDGEABLE,
                                '越域台账指向寻址条目 ⇒ 那不是台账'))
    elif resolved['kind'] in ('cross_repo', 'cross_repo_unresolved'):
        bucket = BUCKET_CROSS_REPO
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES', STATE_UNJUDGEABLE,
                                '越域台账落在仓外 ⇒ 本机读不到 ⇒ 不可判（⚠ 跨仓读数）'))
    elif not resolved['path'] or not os.path.isfile(resolved['path']):
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES', STATE_BROKEN,
                                '越域台账解析不到一个存在的文件：%s' % registry))
    else:
        conds.append(condition('SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES', STATE_INTACT,
                                '越域台账解析得到：%s' % resolved['path']))
    return face_block(FACE_SCOPE, bucket, conds)


def parse_moment_value(value):
    """⚠ **回执时刻可解析** ⇒ ⇒ `True` / `False`（⚠ 坏时刻不许被静默接受）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        _dt.datetime.fromisoformat(text)
        return True
    except ValueError:
        pass
    try:
        _dt.date.fromisoformat(text)
        return True
    except ValueError:
        return False


def face_receipt(data, out_assets, root, roots, repo_roots):
    """⚠ **面 ③：每条越域资产都带回执**。

    ⚠ **回执 = 观测时刻 ＋ 权威出处**（⚠ §3.1 第 ② 条原文：「保留 `observed_at` 与来源」）
    ⇒ ⇒ ⚠ 少一样 ⇒ ⇒ 这条越域记录是**没有回执的传闻** ⇒ ⇒ **不许当成已裁决的事实**。
    """
    conds = []
    if not out_assets:
        conds.append(condition('RECEIPT_NO_OUT_OF_SCOPE_ASSET', STATE_UNJUDGEABLE,
                                '越域域集合为空 ⇒ 本面无从判定（⚠ 不可判 ≠ 没破）'))
        return face_block(FACE_RECEIPT, BUCKET_REPO, conds)
    bucket = BUCKET_REPO
    no_obs, bad_obs, no_auth, self_auth, unresolved, no_file = [], [], [], [], [], []
    for asset in out_assets:
        aid = asset_id_of(asset)
        observed = asset.get('observed_at')
        if not isinstance(observed, str) or not observed.strip():
            no_obs.append(aid)
        elif not parse_moment_value(observed):
            bad_obs.append(aid)
        pointer = asset.get('authority_path')
        if not isinstance(pointer, str) or not pointer.strip():
            no_auth.append(aid)
            continue
        if pointer.strip() == registry_rel_string():
            self_auth.append(aid)
            continue
        resolved = resolve_authority(pointer, roots, repo_roots, root)
        kind = resolved['kind']
        if kind == 'cross_repo':
            bucket = BUCKET_CROSS_REPO
        if kind in ('invalid', 'addressing', 'cross_repo_unresolved'):
            if kind == 'cross_repo_unresolved':
                bucket = BUCKET_CROSS_REPO
            unresolved.append(aid)
            continue
        if not resolved['path'] or not os.path.isfile(resolved['path']):
            no_file.append(aid)
    conds.append(condition('RECEIPT_OBSERVED_AT_PRESENT',
                            STATE_BROKEN if no_obs else STATE_INTACT,
                            '这些越域资产没有观测时刻：%s' % join_names(no_obs) if no_obs
                            else '每条越域资产都带 `observed_at`（%d 条）' % len(out_assets),
                            no_obs))
    conds.append(condition('RECEIPT_OBSERVED_AT_PARSEABLE',
                            STATE_BROKEN if bad_obs else STATE_INTACT,
                            '这些越域资产的观测时刻解析不了：%s' % join_names(bad_obs) if bad_obs
                            else '每条观测时刻都解析得了', bad_obs))
    conds.append(condition('RECEIPT_AUTHORITY_PRESENT',
                            STATE_BROKEN if no_auth else STATE_INTACT,
                            '这些越域资产没有权威出处：%s' % join_names(no_auth) if no_auth
                            else '每条越域资产都带 `authority_path`', no_auth))
    conds.append(condition('RECEIPT_AUTHORITY_NOT_SELF',
                            STATE_BROKEN if self_auth else STATE_INTACT,
                            '这些越域资产把注册表自己当权威：%s' % join_names(self_auth) if self_auth
                            else '没有越域资产指向注册表自己', self_auth))
    conds.append(condition('RECEIPT_AUTHORITY_RESOLVES',
                            STATE_BROKEN if no_file else (STATE_UNJUDGEABLE if unresolved else STATE_INTACT),
                            '这些越域资产的权威文件不存在：%s' % join_names(no_file) if no_file
                            else ('这些越域资产的权威解析不到：%s' % join_names(unresolved)
                                  if unresolved else '每条越域资产的权威都解析得到'),
                            no_file + unresolved))
    return face_block(FACE_RECEIPT, bucket, conds)


def face_arbitration(data, out_assets, in_assets, root, roots, repo_roots):
    """⚠ **面 ④：各归各的 L1 台账**。

    ⚠⚠⚥ **这一面就是【跨仓】的那一半** ——
      ⚠ 家庭域资产的权威台账**大部分落在别的仓**（⚠ `local-ops/…`）⇒ ⇒
      ⚠ **CI 上读不到 ⇒ ⇒ 本面报【不可判】并逐条点名** ⇒ ⇒ ⚠ **CI 拿不到不是缺陷，是设计**
      ⇒ ⇒ ⚠ 真机跑那条路 = `--repo-root 名字=路径`。
    ⚠ **三条子判定** ——
      ① **两域的权威指针不交**（⚠ 精确比较 ⇒ ⇒ 不靠文本搜索 ⇒ ⇒ 无假红）
      ② **台账逐条点名自己的资产**（⚠ 点不到 ⇒ ⇒ **漂**，⚠ 漂 ≠ 破）
      ③ **域级越域台账覆盖全部越域资产**（⚠ 点不到 ⇒ ⇒ **漂**：⚠ 指针太粗）
    """
    conds = []
    out_ptrs, in_ptrs = {}, {}
    for asset in out_assets:
        pointer = norm_pointer(asset.get('authority_path'))
        if pointer:
            out_ptrs.setdefault(pointer, []).append(asset_id_of(asset))
    for asset in in_assets:
        pointer = norm_pointer(asset.get('authority_path'))
        if pointer:
            in_ptrs.setdefault(pointer, []).append(asset_id_of(asset))
    shared = sorted(set(out_ptrs) & set(in_ptrs))
    conds.append(condition(
        'ARBITRATION_DOMAIN_SEPARATION',
        STATE_BROKEN if shared else STATE_INTACT,
        '两域共用同一份权威台账：%s' % '、'.join(shared) if shared
        else '两域的权威指针不交（越域 %d 份 ／ 在域 %d 份）' % (len(out_ptrs), len(in_ptrs)),
        [a for pointer in shared for a in out_ptrs.get(pointer, [])]))
    bucket = BUCKET_REPO
    broken_ledger, unreadable, unnamed, skipped = [], [], [], []
    for asset in list(out_assets) + list(in_assets):
        aid = asset_id_of(asset)
        resolved = resolve_authority(asset.get('authority_path'), roots, repo_roots, root)
        kind = resolved['kind']
        if kind == 'addressing':
            skipped.append(aid)
            continue
        if kind == 'invalid':
            broken_ledger.append(aid)
            continue
        if kind == 'cross_repo_unresolved':
            bucket = BUCKET_CROSS_REPO
            unreadable.append(aid)
            continue
        if kind == 'cross_repo':
            bucket = BUCKET_CROSS_REPO
        text, _reason = read_ledger(resolved['path'])
        if text is None:
            broken_ledger.append(aid)
            continue
        if not token_present(text, aid):
            unnamed.append(aid)
    conds.append(condition(
        'ARBITRATION_LEDGER_READABLE',
        STATE_BROKEN if broken_ledger else (STATE_UNJUDGEABLE if unreadable else STATE_INTACT),
        '这些资产的权威台账读不到（⚠ 声明了却不在）：%s' % join_names(broken_ledger) if broken_ledger
        else ('这些资产的权威台账在本机读不到（⚠ 跨仓 ⇒ 要 `--repo-root`）：%s'
              % join_names(unreadable) if unreadable
              else '参与本面的权威台账都读到了（⚠ 寻址型指针 %d 条不参与）' % len(skipped)),
        broken_ledger + unreadable))
    conds.append(condition(
        'ARBITRATION_LEDGER_NAMES_ASSET',
        STATE_DRIFT if unnamed else STATE_INTACT,
        '这些资产的台账没逐条点名它（⚠ 漂 ≠ 破）：%s' % join_names(unnamed) if unnamed
        else '每条资产的台账都点名了它', unnamed))
    registry = coverage_of(data).get('out_of_scope_registry')
    coverage_missing, coverage_unreadable = [], False
    if isinstance(registry, str) and registry.strip():
        resolved = resolve_authority(registry, roots, repo_roots, root)
        kind = resolved['kind']
        if kind == 'cross_repo':
            bucket = BUCKET_CROSS_REPO
        if kind in ('invalid', 'addressing', 'cross_repo_unresolved'):
            coverage_unreadable = True
        else:
            text, _reason = read_ledger(resolved['path'])
            if text is None:
                coverage_unreadable = True
            else:
                for asset in out_assets:
                    aid = asset_id_of(asset)
                    if not token_present(text, aid):
                        coverage_missing.append(aid)
    conds.append(condition(
        'ARBITRATION_UNIT_LEDGER_COVERAGE',
        STATE_UNJUDGEABLE if coverage_unreadable else (STATE_DRIFT if coverage_missing else STATE_INTACT),
        '域级越域台账读不到 ⇒ 不可判' if coverage_unreadable
        else ('域级越域台账没覆盖全部越域资产（⚠ 指针太粗 ⇒ 漂）：%s' % join_names(coverage_missing)
              if coverage_missing else '域级越域台账覆盖了全部越域资产'),
        coverage_missing))
    return face_block(FACE_ARBITRATION, bucket, conds)


def unresolved_repo_names(data, roots, repo_roots, root):
    """⚠ **哪些仓根本机解析不了** ⇒ ⇒ 就是【真机跑那条路】要注入的东西。"""
    needed = set()
    for asset in list(out_of_scope_assets(data)) + list(in_scope_assets(data)):
        pointer = norm_pointer(asset.get('authority_path'))
        if not pointer:
            continue
        head = pointer.partition('/')[0]
        if head in (roots or {}) and ':' not in head:
            if repo_root_for(head, roots, repo_roots, root) is None:
                needed.add(head)
    return sorted(needed)


def audit(root, repo_roots=None):
    """⚠ **一次对账** ⇒ ⇒ 返回完整读数（⚠ 带出处 ⇒ ⇒ 谁在什么时刻读的）。"""
    root = str(root)
    data, reason = load_registry(root)
    base = {'schema': 'work-agent.domain-boundary/v1', 'provenance': provenance()}
    if data is None:
        base['verdict'] = STATE_UNJUDGEABLE
        base['registry'] = {'path': registry_rel_string(), 'state': reason}
        base['faces'] = []
        base['summary'] = {'faces': {}, 'states': {STATE_INTACT: 0, STATE_BROKEN: 0,
                                                 STATE_UNJUDGEABLE: 1, STATE_DRIFT: 0}}
        base['repo_roots_needed'] = []
        return base
    roots = authority_roots(data)
    out_assets = out_of_scope_assets(data)
    in_assets = in_scope_assets(data)
    faces = [
        face_authorization(data, out_assets),
        face_scope(data, root, roots, repo_roots),
        face_receipt(data, out_assets, root, roots, repo_roots),
        face_arbitration(data, out_assets, in_assets, root, roots, repo_roots),
    ]
    states = {STATE_INTACT: 0, STATE_BROKEN: 0, STATE_UNJUDGEABLE: 0, STATE_DRIFT: 0}
    for face in faces:
        states[face['state']] = states.get(face['state'], 0) + 1
    base['verdict'] = worst_state([f['state'] for f in faces])
    base['registry'] = {'path': registry_rel_string(), 'state': reason,
                        'assets': len(assets_of(data)),
                        'out_of_scope_assets': len(out_assets),
                        'in_scope_assets': len(in_assets)}
    base['faces'] = faces
    base['summary'] = {'faces': dict((f['face'], f['state']) for f in faces),
                       'states': states}
    base['repo_roots_needed'] = unresolved_repo_names(data, roots, repo_roots, root)
    base['repo_roots_injected'] = sorted((repo_roots or {}).keys())
    return base


def parse_repo_roots(values):
    """⚠ `--repo-root 名字=路径` ⇒ ⇒ `{名字: 路径}`（⚠ 形状不对 ⇒ ⇒ 报错，不许静默忽略）。"""
    parsed = {}
    for raw in values or []:
        name, sep, path = str(raw).partition('=')
        if not sep or not name.strip() or not path.strip():
            raise ValueError('⚠ `--repo-root` 的形状是 `名字=路径`：%r' % (raw,))
        parsed[name.strip()] = path.strip()
    return parsed


def text_report(result):
    """⚠ 人读的摘要（⚠ 只报读数 ⇒ ⇒ **不判红**）。"""
    prov = result.get('provenance') or {}
    lines = ['两域边界对账（只读 · 只产读数 · 不判红）']
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('裁决：%s（⚠ 不可判 ≠ 没破 · 漂 ≠ 破）' % result.get('verdict'))
    reg = result.get('registry') or {}
    lines.append('注册表：%s（%s 条资产 · 越域 %s · 在域 %s）'
                 % (reg.get('path'), reg.get('assets'), reg.get('out_of_scope_assets'),
                    reg.get('in_scope_assets')))
    for face in result.get('faces') or []:
        lines.append('面 %s [%s]：%s' % (face['face'], face['bucket'], face['state']))
        for cond in face['conditions']:
            lines.append('   %s %s — %s' % (cond['state'], cond['name'], cond['detail']))
            for err in cond.get('errors') or []:
                lines.append('      · %s' % err)
    needed = result.get('repo_roots_needed') or []
    if needed:
        lines.append('真机跑那条路：本机还读不到这些仓根 ⇒ 注入它们再跑一次：%s'
                     % ' '.join('--repo-root %s=路径' % name for name in needed))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='两域边界对账（只读 · 不判红）')
    parser.add_argument('--repo-root', action='append', default=[],
                        help='注入别的仓的落点：名字=路径（⚠ 可重复）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args(argv)
    try:
        repo_roots = parse_repo_roots(args.repo_root)
    except ValueError as exc:
        print(str(exc))
        return 2
    result = audit(ROOT, repo_roots)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(text_report(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
