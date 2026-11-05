# 跨平面顺序契约

版本：顺序契约 v1｜测量时刻：2026-11-05T15:09:59+08:00｜交付性质：顺序与读序，不是实施任务，也不是新台账。

四套坐标已经存在。本文件只规定先读哪一面、谁可以写、未知停在哪里。产品改动仍走 Workspace 的 OMO 准入。舰队改动仍留在本仓 L1（`tasks/PROGRESS.md`、`tasks/USER-ACTIONS.md`、`scripts/`、根 `AGENTS.md`）。十五中心只做分类视图。`~/.local` 里的运行副本只作对照，不并进源码树。

本文件放在景观目录旁边，不在 Workspace 再开一条路线图。它不授权提交、推送、清理脏工作树、改写启动项或新建门禁。

## 读序

1. Workspace `docs/architecture/os-operating-pattern-v1.md`：九个槽位。S 只有一个，是 `COMP-WS-omo`。单脊由 `python3 bin/gac/check-sfop-slots.py` 的 CR-SFOP-02 阻断。
2. Workspace `docs/architecture/dao-fa-shu-qi.md`：禁止第二 dispatcher 和第五套本体。十五中心不是第五套。
3. Workspace `docs/generated/project-layer-index.md`：产品落层。该文件由生成器写出，不手改。
4. 本仓 `docs/ROADMAP.md`：七个域的完成度。八层交接表和十五中心都不替换它。单位业务域不计入这七域。
5. 本目录 `CENTERS.md`、`AUTHORITY.md`、`DEPLOYMENT.md`、`EVIDENCE_AND_SCENARIOS.md`：分类、写者、候选部署和缺口。
6. 本文件：上面几份怎么按顺序用。

## 槽位挂接

挂接只说明视图落在哪一槽，不新增槽。

| 中心 | 落在已有槽或已有仓 |
|---|---|
| C13 | H，人入口仍是 Cockpit |
| C14 | K，法仍是 ECOS / GaC |
| C06 | S 与 B；Agora 同时是 F，负责路由，不编排 |
| C02 | B，AetherForge / omlxc，不接收正式工作状态 |
| C09 | C，MOS / KOS / gbrain；原件仍归 C01 |
| C08、C15 | J 与 O。投影不派活，计量不批准执行 |
| C05、C03、C04、C07 | 本仓舰队运维、各仓 Git/CI、既有身份来源 |
| C12 | Home Assistant 自己的生命周期 |

同一事实只保留一个写者。两个写者、缺跨域授权，或把未知写成已运行，都停。这与 `EVIDENCE_AND_SCENARIOS.md` 里「先补实例卡和 U 项，再在目标仓提任务」是同一条。

## 2026-11-05T15:09:59+08:00 本机对象

未重新 fetch。左/右计数来自 `git rev-list --left-right --count origin/main...HEAD`：左是 `origin/main` 有而 HEAD 没有的提交数，右是 HEAD 有而 `origin/main` 没有的提交数。

| 面 | 读数 |
|---|---|
| Workspace 检出 | `main` @ `0b67fac45451201a70847de7c2dda0f85885ddbe`。本地 `origin/main` 为 `1e931886a808cd99c97c2933f7562a72998fdcdc`。落后 8，超前 0。脏 21 行：14 份 resident retro，以及 agora、cockpit、kairon、metaos、omlxc、omo、runtime 七个指针 |
| 发布位 `~/.local/opt/omostation-publisher` | detached @ `1e931886a808cd99c97c2933f7562a72998fdcdc`，与其 `origin/main` 相同，工作树干净 |
| 安装位 `~/.local/opt/omostation` | detached @ `3b85250d175988b47f36836d7f11935c11fce897`。它记录的 `origin/main` 仍是 `454f951b32a5fc21edb09710924963f5ad46f579`。脏 12 行：9 个子模块指针，以及未跟踪的个人检索视图三件 |
| 本仓 | `feat/compute-i9-01-onboarding` @ `4952a6d649fffdf6122da6668f7fcc73e5371519`。落后 20，超前 11。景观五文档与本文件当时未跟踪 |

U01–U10 的定义以 `EVIDENCE_AND_SCENARIOS.md` 为准，这里不把它们补成健康。景观文档在 2026-11-05 的读者审阅和 `scripts/project_check.py` 只覆盖文档与离线结构。网络、HA、部署、派工和恢复另计。

## 仍待单独批准

下面两项一次只做一件，而且先只读。本文件不批准它们。

1. 三套根的 SHA 差。43 份常驻 plist 仍指向检出。把入口改到安装位属于既有 B4b，不在这里执行。
2. U02：未发布的单位实验树不对着冻结基线当成已部署。

2026-11-05 已单独决定的只有文档这一轮：景观目录、根 `AGENTS.md` 的一条读序、`docs/START_HERE.md` 的景观段，从测量之后的 `origin/main` 另开文档分支。`feat/compute-i9-01-onboarding` 上相对测量时 `origin/main` 超前的 11 个提交，以及测量时已经脏的配置、脚本和测试，不在这一轮。上表的落后/超前计数停在 2026-11-05T15:09:59+08:00；其后 `origin/main` 又前进过，不以那两个数字当现网。

S-A、S-B、S-C 仍是文档覆盖，不排在这三项前面。

## 治理落点

治理不新建产品、密钥库、集群、调度器或生产目录，也不新增软件门禁。

- 槽位说明写在 Workspace 的 SFOP 与道法术器文档：十五中心只挂已有槽，CR-SFOP-02 继续是单脊阻断。
- 本仓读序写在根 `AGENTS.md` 的「开始工作」，并在 `docs/START_HERE.md` 的景观段指向本文件。
- 分类视图不得升成台账或第二调度器。
