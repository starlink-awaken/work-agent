# 新增运维工具登记面 Checklist（探针级 vs 审计级）

> **为什么有这份文档**（2026-12-09 治理波次实测）：本仓新增一个带读数的工具，表面是"写脚本 + 写测试"，实际要过**最多七层登记面**。当日 closeout 立项实测：漏任何一层 ⇒ 定向测试可能全绿但全量/远端 CI 红，且失败清单分散在多个套件里极难定位。本清单把当日踩出的全部登记面固化成地图——**新增工具前先数层，写完逐层勾**。

## 第零层：命名定位（决定后面要过几层）

`scripts/X_probe.py`（探针级，7 层全过）vs `scripts/X_audit.py` 或其他（审计级，第 1-5 层 + 认领）。
判据：工具的断言是否值得配**变异验证**（探针的血统要求：mutation harness 变异点 + 真跑 N/N 登记）。超龄报告、汇总类工具用 `_audit.py`；带门禁退出码且被 CI 依赖的核心读数用 `_probe.py`。**拿不准就降级 audit**——升级探针随时可以，漏七层返工是一整天。

## 第 1-5 层（两种定位都要过）

| 层 | 改动面 | 验证 |
|---|---|---|
| **1. 面数断言** | 若工具是探针（`*_probe.py`）：探针计数声明全仓联动——`grep -rln 'probes), 1[0-9]' tests/` 的全部套件断言 + `tests/test_attribution_readiness_audit.py` 与 `tests/test_probe_provenance_contract.py` 的计数 + `AGENTS.md` 与 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 口径区（§0.1/§7/§10）的"N 个（只读）探针"声明 | `python3 -B -m unittest discover -s tests -p 'test_*probe*count*' -v` + `scripts/plan_coverage_probe.py` |
| **2. 运行契约登记表** | `AGENTS.md` 契约表加行（路径 \| 双机/mini \| 读写 \| 描述含**只读红线**、退出码语义、不可判条款）；正文中出现 `~/` 路径的 ⇒ 同表补**路径归属行** | `tests.test_agents_md_contracts`（15 项） |
| **3. 常用命令 bullet** | `AGENTS.md` 常用命令段加 `- ` 顶层 bullet（**探针登记的解析口径是 bullet 不是表格**——`block_probe()` 只认 bullet 块里的 `scripts/X_probe.py`）；探针级另需 `**登记**`行含"变异 N/N"（真跑 mutation_harness，禁虚写禁 0/0） | `tests.test_agents_md_contracts` + `scripts/plan_coverage_probe.py`（登记完整性） |
| **4. CI workflow 登记** | 新测试文件必须加进 `.github/workflows/project-check.yml` 定向步骤 | `tests.test_ci_contract` |
| **5. 认领与纪律** | `scripts/daily_readings.py` 的 `AUDIT_REGISTRY`：进每日链（skip_reason=None）或 `COVERED_SKIPPED`（带原因）；测试文件禁裸 `subprocess.run(timeout=)` ⇒ 用 `scripts/_bounded_read.py` 的 `run_bounded`；`age/elapsed` 类每次跑必变的字段登记 `scripts/_provenance.py` 的 `VOLATILE_FIELDS` | `tests.test_daily_reading_coverage_audit` + `tests.test_bounded_subprocess_contract` + `tests.test_readings_receipt_audit` |

## 第 6-7 层（探针级专属）

| 层 | 改动面 | 验证 |
|---|---|---|
| **6. 变异验证** | `scripts/mutation_harness.py` 加变异点层（源码逐字锚点恰好 1 次 + GUARDS 判据 + 等价变异甄别）→ 真跑 `python3 scripts/mutation_harness.py <repo> <target>` 拿 N/N → AGENTS.md bullet `**登记**` 行写"变异 N/N" | `tests.test_mutation_harness` + 真跑 |
| **7. 零 skip 面** | 测试文件不写任何 `skipUnless`/`skipIf`——`KNOWN_SKIP_SURFACE`（`tests/test_skip_surface_audit.py`）按模块登记面数，新增面必须先登记；**通过不产生面来回避登记** | `tests.test_skip_surface_audit` |

## 收尾验证（提交前必过，盯结论行）

```bash
python3 -B -m unittest discover -s tests 2>&1 | grep -E '^Ran|^OK|^FAILED'
# 结论只认 Ran/OK/FAILED 行——管道尾码（tail 的 exit 0）会撒谎
```

当日实测参照：closeout 审计（audit 级）从立项到全绿踩了第 1（误用 probe 命名）、3、4、5 层与零 skip 面，返工全程见 git log `70785b2 → a4b21fb` 的 commit message。
