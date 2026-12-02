# Fleet 安装后初始化向导 Implementation Plan

> **For agentic workers:** 使用subagent-driven-development逐任务实施，作者与独立review分离。不commit/push，不覆盖共享主树已修改文件。

**Goal:** 官方系统安装后单命令启动、有限选择与一次预览确认，自动完成通用基线并给真实验收结果。
**Architecture:** Bash入口启动stdlib Python；检测/计划/执行分离，Ubuntu/PVE独立分支。固定资源与SHA清单可携打包，原bounded_read按字节复用。
**Tech Stack:** Bash、Python3.9+ stdlib、APT/systemd、可选Tailscale官方APT；unittest隔离fixture。

## Global Constraints

规范取../specs/2026-11-24-fleet-setup-wizard-design.md。用户已批准设计；无新审批/自动commit。源工作树/Users/xiamingxing/Project/work-agent大量既有改动保留。实现仅新ops/fleet-setup/**与tests/test_fleet_setup*.py；包装/文档独立任务。

### Task 1: 向导、内核、资源与合同

**Files:** Create ops/fleet-setup/setup.sh, fleet_setup.py, setup_core.py, resources/*; tests/test_fleet_setup.py。
**Consumes:** 设计全部约束，v1资源路径/Users/xiamingxing/.local/state/work-agent/closeouts/20261123-usb-preparation/payload/{packages/ubuntu-ops.txt,configs/*}。
**Produces:** `sudo bash setup.sh`交互；`bash setup.sh --plan`只读中文/JSON预览；`bash setup.sh --check`只读验收；报告与退出码区分PASS/PARTIAL/BLOCKED。实现文件分责明确，不把所有代码放一个巨型main。

- [ ] 先写负面合同：角色/系统冲突与UM/02只读、现有PVE工作负载拒绝、旧NAT/guard/unknown拒绝、非TTY不可apply、包清单篡改拒绝、APT危险模拟拒绝。使用TemporaryDirectory与注入命令runner，不能触碰真实/etc或真实包管理器。
- [ ] 运行 `python3 -B -m unittest discover -s tests -p 'test_fleet_setup*.py' -v`，确认缺实现时失败，再实现侦测→计划→预览→确认→执行→验收。
- [ ] shell入口先定位自身目录，不执行USB内source/eval，不自动修改Mac或默默sudo。Python缺失给明确引导；不能把未运行包安装记PASS。
- [ ] 资源复制v1原字节并生成profile差异。APT、配置和Tailscale子步骤分开，失败保留首错。bounded runner依赖加载在仓库可定位scripts/_bounded_read.py；USB包由Task2放依赖原字节，不抄实现。
- [ ] 正向合同覆盖模拟明确后APT固定argv、两Ubuntu配置实际字节和备份、journald实际重启验收、socket SSH语义、Tailscale默认跳过/已有保留/新安装登录flag、partial结果、重复运行无重复改动。
- [ ] 运行上述合同与 `bash -n ops/fleet-setup/setup.sh`，形成报告，不commit。

### Task 2: 可携包与操作文档

**Files:** Create ops/fleet-setup/build_bundle.py, README.md；更新根仓介质handoff与prompt/taskbook的较晚接续说明。
**Consumes:** Task1文件布局与命令接口。**Produces:** 仓外FLEET-SETUP-20261124目录，setup.sh同目录入口与SHA256SUMS；保持v1材料，并新增v2向导，原包不覆盖。

- [ ] builder从显式source root读取已审文件，依赖从scripts/_bounded_read.py按SHA原字节复制；拒绝软链、逃逸、输出覆盖，manifest涵盖新增入口/模块/配置/依赖，不带secrets、authkey、活身份。
- [ ] 新README给三个动作：完成官方交互安装→进入新USB目录执行`sudo bash setup.sh`→查看结果/可选Tailnet登录。说明联网包源前提、只读机型、仍需人工选系统盘、官方ISO不改。
- [ ] 实际构建到仓外临时目录，逐项manifest校验；篡改副本验证入口拒绝，原包副本不动。
- [ ] 更新交接入口准确写代码/fixture通过与真实Linux/USB验证的各自状态；不把新代码存在写成目标系统已初始化。

### Task 3: 独立审阅、Linux冒烟、USB发布

**Files:** review/QA证据仅仓外；修复只改Task1/2自有文件。
**Consumes:** 完整diff、design、tests与build；**Produces:** 独立spec/code verdict、Linux实际运行证据、USB新目录实际读回或精确待插盘状态。

- [ ] 独立review覆盖root写入/身份/路径/APT/认证边界，实际复跑合同；所有阻断修复再审。
- [ ] 若Podman可用，建立专用测试VM/连接，不改变既有默认connection/工作负载，不共享整个HOME。容器仅挂载新包只读，使用Ubuntu24.04/26.04验证入口/plan/check/适用基线；systemd/PVE宿主能力无法用容器证明时明确NOT_PROVEN。
- [ ] 跑 `python3 scripts/project_check.py` 与涉及文档链接/语法检查、git diff --check，已知全仓8项旧失败不伪报全仓绿；无需重跑与改动无关4418测试。
- [ ] 确认用户资料U盘同UUID、原文件保留，仅新增FLEET-SETUP-20261124目录并逐文件SHA，旧三支官方盘/v1不重写。不在U盘尚未重新出现时宣称已拷入。
