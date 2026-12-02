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

挂接只说明中心能力如何引用已有槽位或原写方，不新增槽。中心是跨项目的能力分类，不要求每个中心独占一个 SFOP 槽，也不构成十五中心与七域的一对一映射；具体可执行组件仍按现有枚举在项目注册表登记 `sfop_slot` 与 `dao_layer`。

| 中心 | 落在已有槽或已有仓 |
|---|---|
| C13 | H，人入口仍是 Cockpit |
| C14 | K，法仍是 ECOS / GaC |
| C06 | S 与 B；Agora 同时是 F，负责路由，不编排 |
| C02 | B，AetherForge / omlxc，不接收正式工作状态 |
| C09 | C，MOS / KOS / gbrain；原件仍归 C01 |
| C08 | J，仅作观测投影与证据关联；原始观测仍由各来源写方产生 |
| C15 | O，呈现评价与结果；不批准或推进正式执行 |
| C05、C03、C04、C07 | 本仓舰队运维、各仓 Git/CI、既有身份来源 |
| C12 | Home Assistant 自己的生命周期 |
| C01、C10、C11 | 跨层能力分类，无单一 SFOP 槽位：C01 沿用各域文件/数据/备份写方；C10 沿用原搜索与研究组件，正式工作仍由 C06/OMO 接纳；C11 沿用原创作工具与项目，素材、模型和交付分别归 C01、C02、C07 |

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

## 2026-11-05T15:54:34+08:00 只读复核

这一节补在上面 15:09 的表之后。15:40 读过的三套根，在这一时刻又对了一次指针。没有 fetch 共享检出，没有改启动项，没有把未提交登记写进主树。

| 面 | 读数 |
|---|---|
| Workspace 检出 | `main` @ `0b67fac45451201a70847de7c2dda0f85885ddbe`。GitHub `main` 为 `689e347736481ce0bf86d5602e7b4b4fe9f04ed3`（#5056）。检出落后 10，超前 0，脏 21 行，都是已跟踪修改。15:40 时它记下的 `origin/main` 还是 `48aec00866a662ba6dba7119a46029162139705d`；15:54 这个指针已是 `689e347736481ce0bf86d5602e7b4b4fe9f04ed3`，与 GitHub 相同。检出 HEAD 没有动 |
| 发布位 `~/.local/opt/omostation-publisher` | detached @ `689e347736481ce0bf86d5602e7b4b4fe9f04ed3`，与其 `origin/main` 和 GitHub 相同，工作树干净 |
| 安装位 `~/.local/opt/omostation` | detached @ `3b85250d175988b47f36836d7f11935c11fce897`。它记录的 `origin/main` 仍是 `454f951b32a5fc21edb09710924963f5ad46f579`。脏 12 行。GitHub 比它超前 84。这个差数来自 15:40 的 compare：两头的 SHA 到 15:54 都没有变 |

15:40 还扫过用户 LaunchAgents 以及系统 LaunchAgents / LaunchDaemons。47 份提到 omostation 的文件正文里没有 `/Users/xiamingxing/Workspace`。15:09 那句「43 份常驻 plist 仍指向检出」对这批文件不成立。角色 tick 用安装位的 `lib/resident-role-tick.sh`，按脚本自身路径取根，跑的是安装位这棵 2026-10-29 的树。知行 `live_server.py` 与 `sampler.py` 仍把状态路径写在检出上。15:54 没有重扫 plist，也没有读 launchctl 里已经加载的作业。

### U02

对照的是本仓 `origin/main` `a1400f6e556457806a0b3b3f9649b99fbffb1900`，以及本机检出 `feat/compute-i9-01-onboarding` @ `4952a6d649fffdf6122da6668f7fcc73e5371519`。两处已提交的 `config/`、`scripts/`、`tests/` 都不含 `unit-studio`。节点登记只在该检出的未提交 diff 里，涉及 `config/assets.json`、`config/machine-anchors.json`、`config/ports.json`、`scripts/fleet_observe.py`、`scripts/ops_engine/config/ops_config.json` 和两份测试。owner 文本写用户本人，`allowed_actions` 为空，`collection_policy` 为 `skip_pending_authorization`。同一份 diff 里，角色文本写推理栈未部署，端口登记把转发和 code-server 写成 active。

15:54 经 LAN 的 SSH Host 做了一次只读连接。主机名是 `unit-studio-01`，平台 UUID 与 2026-11-02 的锚点一致。当场系统版本是 macOS 27.2，登记文本写的是 27.0。SSH 配置里 Host `unit-studio` 的地址和锚点里的 tailscale 端点不是同一个。这次没有改配置。

安装 SHA 没有核对上。远端 `~/Project/work-agent` 目录在，但没有 `.git`。`~/.local/opt/omostation` 和 `~/Workspace` 不在。健康检查脚本在 `~/.local/share/work-agent/releases/ededb1300e66/ops/studio/health.py`。本机对象库有同前缀提交 `ededb1300e66113d8d06c2fa126517c8f07f7d88`（2026-10-19，`feat(studio): 补齐日常软件终端与按需容器环境`）。它不是 `origin/main` 的祖先，也没有任何分支包含它。release 目录没有修订标记，所以目录名不能当成已核对的安装 SHA。

启动路径有三条。本机 LaunchAgent `com.local.unit-studio-tunnel` 运行 `/Users/xiamingxing/local-ops/bin/unit-studio-tunnel`，把 `127.0.0.1:18081` 转到远端 `127.0.0.1:8000`。远端 LaunchAgent `com.local.work-agent.studio-omlx` 运行 `/Users/xiamingxing/Applications/oMLX.app/Contents/MacOS/omlx-cli serve`，端口 8000，模型目录是 `~/.local/share/work-agent/models`。远端 `com.local.work-agent.studio-health` 运行上面那个 health.py。

功能边界停在这里：15:54 本机 18081 在监听，经隧道请求 `/v1/models` 得到 HTTP 401。远端 8000 和 3000 在回环上开着。没有获准的推理成功回执。U02 仍然打开。未发布登记不对着冻结基线当成已部署。这次不吸收那份未提交 diff。

## 2026-11-05T16:34:21+08:00 入口对照与 spine 一文件

这一节补在 15:54 之后。没有重测三套根的指针，没有快进共享检出，没有改启动项，没有把安装位整树挪到 GitHub `689e347736481ce0bf86d5602e7b4b4fe9f04ed3`。

安装位自己的对象库里没有 `689e347`。对照用 Workspace 检出对象库里已经有的 `3b85250d175988b47f36836d7f11935c11fce897` 与 `689e347736481ce0bf86d5602e7b4b4fe9f04ed3`。`git rev-list --count 3b85250..689e347` 为 84。

点名入口里，这 84 个提交只改了 `scripts/tools/spine-daily-ingress.py`，差在 `0b67fac45451201a70847de7c2dda0f85885ddbe`。`lib/resident-role-tick.sh` 与 `bin/lib/repo_root.py` 在安装位磁盘、安装位 HEAD 和 GitHub 上是同一份字节。tick 从脚本自身目录推出仓库根，跑的是安装树。

知行 `~/.local/share/zhixing-dashboard/current/live_server.py` 与 `bin/panorama/assets/host/live_server.py.asset` 在这两个提交上相同。检出路径仍写在 GitHub 的这份 asset 里。把安装位快进不会去掉这些路径。

正在跑的 `~/.local/share/zhixing-dashboard/claims-observation/sampler.py` 是 4219 字节，里面写死 `WS = Path("/Users/xiamingxing/Workspace")`。仓库 asset `bin/claims-observation/sampler.py.asset` 在两个提交上相同，41661 字节，解析顺序是 `OMOSTATION_ROOT`、向上找父目录、再到 `~/Workspace`。正在跑的这份文件不是该 asset。更新安装位 git 树不会换掉 share 副本。

随后只替换了安装位的 `scripts/tools/spine-daily-ingress.py`，字节来自 GitHub `689e347` 的 blob `f462f03406ca00980b29899fe08ae2a6b2a11da4`。模式 `0755`，11294 字节，sha256 `dcce05ed061f69b93f0874ae92403b00a34078b14081308ae3dd692f912efc89`。安装位 HEAD 仍是 `3b85250d175988b47f36836d7f11935c11fce897`。该路径在安装位工作区是未提交修改，`git diff --stat` 为 5 行新增、8 行删除。没有在安装位做提交。

导入检查按 plist `com.omostation.spine-daily-ingress` 的 `OMOSTATION_STATE_ROOT=/Users/xiamingxing/.local/state/omostation/prod` 做了一次，没有执行 `--ingress`。`bin/lib` 可达。`code_root()` 解析到安装树 `~/.local/opt/omostation`。`state_root()` 解析到该 prod 状态目录。每天 08:00 的任务参数只有 `--ingress`，下次从安装树读信号。署名写入只在显式 `--sign` 时发生。这份修改挂在游离 HEAD 上。对安装位执行 checkout 或 reset 会回到旧的检出兜底。不要把它当成误脏清掉。

## 仍待单独批准

下面留下的动作一次只做一件。本文件不批准它们。

1. 三套根的运行对齐。上面只记录了差。安装位 HEAD 仍是 2026-10-29 的 `3b85250`。`scripts/tools/spine-daily-ingress.py` 这一处已按 16:34 那一节换成 GitHub 字节，并留在工作区，不在这里扩大。其余入口或码面仍属既有 B4b，不在这里执行。共享检出的快进也不在这里执行。
2. U02 的处置。只读结论写在上面。要认作已部署，还要有核对过的安装 SHA 和一次获准的功能回执，并走原清单的治理流程。

2026-11-05 已经落在主树上的文档是景观目录和读序（#206）。15:54 那一节只追加上面的复核。`feat/compute-i9-01-onboarding` 上多出来的提交，以及测量时已经脏的配置、脚本和测试，仍然不在这些轮次里。15:09 表里的落后/超前计数停在那个时刻。指针与 U02 以 15:54 那一节为准。入口对照与 spine 一文件以 16:34 那一节为准。

S-A、S-B、S-C 仍是文档覆盖，不排在这些未批准动作前面。

## 治理落点

治理不新建产品、密钥库、集群、调度器或生产目录，也不新增软件门禁。

- 槽位说明写在 Workspace 的 SFOP 与道法术器文档：十五中心只挂已有槽，CR-SFOP-02 继续是单脊阻断。
- 本仓读序写在根 `AGENTS.md` 的「开始工作」，并在 `docs/START_HERE.md` 的景观段指向本文件。
- 分类视图不得升成台账或第二调度器。
