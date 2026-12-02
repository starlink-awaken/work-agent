# 家庭/单位 Linux 到货验机候选工具

仅供 HOP3/T01 的 Linux 目标只读采证，不连接 SSH、不提权、不安装、不写设备配置或任务台账。`--role` 是逻辑标签，不验证身份或授予执行权。JSON只到stdout；采集成功不代表硬件健康、服务、备份或运行准入通过。

在已核实身份且已授权的 Linux 目标、完整仓库树中运行：

```sh
python3 -B ops/home-office/collect_host.py --role app-hv-01 > /受控证据目录/app-hv-01.audit.json
```

目标机必须同时具备本文件及 `scripts/_bounded_read.py`，保持仓库相对路径。不能仅复制collector单文件。该工具尚未做目标机部署；不把`git pull`当发布，不改变原清单/collector授权。正式下发前由原发布方校验两个文件的源版本与摘要，证据目录由执行者事先确认。

默认不读取网络地址/路由，不执行PVE命令。`--include-network`会披露IP/MAC；`--include-pve`读取PVE/VM/LVM，其中`pvesm status`的存储插件可能访问远端。两者需要对应范围许可。没有sudo自动提升，不用于macOS、HAOS、NAS或网络设备。

文件读、命令定位和磁盘读复用本仓有界子进程；固定命令采用合并stdout/stderr 36KiB捕获上限，超时或超量会终止私有进程组。`MISSING`、`FAILED`、`TIMEOUT`、`OUTPUT_LIMIT`和成功空值分别保留；读取失败不会变成CPU不支持或零内存。`machine_id_sha256`只是原身份锚点关联线索，不是验证/授权证明，也不输出raw machine-id。

包renderer兼容字段保留schema_version=1、read_only_inventory、logical_role、actual_hostname、os_release与commands.virtualization_context。包renderer本身的身份/时效/主机密钥不足问题仍未解决，不得用本报告自动批准Ansible。

离线合同：`python3 -B -m unittest tests.test_home_office_collect_host tests.test_bounded_subprocess_contract`。测试使用临时文件、FIFO、合成子进程和注入runner，不接触真实Linux目标或网络。

## 本仓离线候选清单生成器

`render_inventory.py` 只读本次采证与原权威文件，向stdout一次性输出JSON，不提供`--output`、不写文件、不执行SSH/Ansible。仅允许显式选择`prod-core`、`prod-services`、`staging-01`（Ubuntu guest）及`ops-01`；未选PVE/Bot记录可用于地址冲突检查，但不能成为配置目标。新主机/VM尚未到货或原身份未登记时，拒绝生成是预期行为。

沿用来源observed的`schema_version=2`及`nodes`字段；这是临时采证输入，不是新台账。每个选中节点还需要：

- `anchor_id`：原`config/machine-anchors.json`中已由owner建立的身份，`identity.kind=machine_id`，不是复制一个新权威文件来绕过准入。
- `audit_file`：相对`--evidence-root`的正规报告文件，不接受绝对路径、`..`、软链或目录。读取在有界子进程内，单文件上限2MiB；摘要绑定原二进制字节，CRLF不归一化。
- `audit_sha256`：报告原字节SHA256。报告须为本仓collector的schema1、相同role/hostname/Ubuntu版本，OS和machine-id读取成功且未截断；machine-id摘要须与原锚点value.strip()的摘要一致。guest还须取得`systemd-detect-virt`成功的kvm/qemu结果；PVE内核或成功PVE版本证据拒绝。
- `ssh_host_key_sha256`：已有`known_hosts`记录中目标地址/端口的`SHA256:`公钥指纹；同时检查wire key type一致。支持exact/hashed host记录；匹配的revoked/CA、冲突密钥、无法证明的通配信任均拒绝。

observed顶层需`anchors_sha256`、`known_hosts_sha256`绑定本次读到的原文件。`identity_verified`或`ssh_host_key_verified`布尔值不代替上述证据。节点内`ansible_*`注入字段拒绝，输出只使用固定白名单变量。选择重复、ID重复、与任何已登记地址碰撞、选中节点重复使用同一anchor或同一machine-id摘要、报告/原清单摘要不符、缺失/超限/不可读及过期/未来/无时区时间都不会输出部分清单；克隆VM的相同machine-id不能因地址不同而作为两个独立身份通过。

证据最大年龄必须通过`--max-age-seconds`显式传入正有限秒数，取值由责任owner按现有策略确定，工具不创建默认业务TTL。报告时间来自采集器；当前时间来自本地时钟，CLI没有伪造now参数。

命令形式（原owner先确认参数，证据路径不应含秘密）：

```sh
python3 -B ops/home-office/render_inventory.py \
  --observed /受控采证目录/observed.json --node staging-01 \
  --evidence-root /受控采证目录 \
  --anchors config/machine-anchors.json \
  --known-hosts "$HOME/.ssh/known_hosts" \
  --max-age-seconds "${HOP3_MAX_AGE_SECONDS:?由owner确认证据最大年龄秒数}"
```

stdout可由原执行器保存到专用临时staging，保存方负责不覆盖已有文件。这里不创建目录或接管生成物生命周期。SSH trust文件路径目前只接受绝对ASCII字母/数字及`_./-`，拒绝空格、引号、反斜线和`%`等可能被SSH配置语法再次拆分/展开的路径；这使一个固定文件不能被解释为多个信任文件。

输出SSH参数固定`StrictHostKeyChecking=yes`、`UpdateHostKeys=no`，`UserKnownHostsFile`指向本次校验的原文件，同时`GlobalKnownHostsFile=/dev/null`避免额外系统信任。`-F /dev/null`关闭用户SSH配置（包括原IdentityFile、ProxyJump等）；原执行器若需凭据或代理，须单独受控提供，不能覆盖上述信任限制。DNS解析、真实SSH认证和实际machine-id均未在本工具中验证。

这是离线一致性候选。生成后文件仍可能变化；执行前必须重查报告、anchors和known_hosts摘要以及目标真实machine-id/主机密钥，不能把旧候选当作长期授权。输出`inventory_machine_id_sha256`/各来源摘要供该执行前门使用；原包playbook只校验hostname/OS，不核machine-id，当前不能把renderer PASS直接作为部署批准。collector与renderer均须保持原仓相对路径并依赖`scripts/_bounded_read.py`。

离线合同：`python3 -B -m unittest tests.test_home_office_inventory`，只用临时fixture/原始字节/合成SSH公钥，正反用例不访问真实网络或设备。

## 到货前 Ubuntu 最小基线候选（HOP3）

本节接续上述清单生成器，保持既有网络域、资源池、中心及各原权威归属。新增工具只准备既定 `ubuntu_managed` 目标的最小基线。当前新主机未到货；两台 Studio 已迁至单位是用户报告的物理位置，不能作为本基线的 Ubuntu 身份证据。家庭 Mini 与 HA 保持原位置与服务，本工具不覆盖它们。

完整依赖：控制端具备受控 Ansible、Python 3.10+、本仓 `render_inventory.py`、`verify_baseline_candidate.py`、`target_preflight.py`、`ubuntu-baseline.yml` 及相对位置不变的 `scripts/_bounded_read.py`；目标端必须**事先具备** `/usr/bin/python3`、GNU coreutils 的 `/usr/bin/timeout` 以及 `/usr/bin/systemd-detect-virt`。缺失时只拒绝，raw 不负责安装引导。原 owner 负责提供 sudo/become 凭据、已有原身份锚点、已核 SSH 信任及未过期采证，不得填占位值冒充现场记录。`ops-01` 还须在原报告中明确证明 `none`/退出码 1 的裸机虚拟化状态。

`verify_baseline_candidate.py` 重读原 observed、报告、anchors、known_hosts 并复用 renderer 重算完整候选；候选结构与每个 hostvar 固定白名单且必须全量一致。单独核对的形式：

```sh
python3 -B ops/home-office/verify_baseline_candidate.py \
  --candidate "${HOP3_CANDIDATE_PATH:?原执行器保存的候选JSON}" \
  --observed "${HOP3_OBSERVED_PATH:?本次observed}" \
  --evidence-root "${HOP3_EVIDENCE_ROOT:?本次报告根}" \
  --anchors "${HOP3_ANCHORS_PATH:?原身份锚点文件}" \
  --known-hosts "${HOP3_KNOWN_HOSTS_PATH:?原SSH信任文件}" \
  --max-age-seconds "${HOP3_MAX_AGE_SECONDS:?原owner确认证据年龄}" \
  --node staging-01
```

该命令只打印已复核节点参数，不连接目标、不授予执行权。Playbook 先在控制端以自身 Python 执行这个验证器，并比较本次 Ansible 连接、地址、用户、端口及 SSH common args；拒绝额外 SSH 参数和提权变量覆盖。然后不提权运行固定 raw 只读探测，重新核对 machine-id 摘要、hostname、Linux/Ubuntu 版本、PVE 排除、虚拟化、应用目录类型及 guest-agent 通道。探测本身不输出 raw machine-id，QGA 通道须由 `/dev/virtio-ports` 的实际字符设备与 sysfs 名称共同证明。所有目标文件读取处于 10 秒 GNU timeout 中，虚拟化命令另有 5 秒边界。原文件与 SSH 信任由执行者保护，校验后的并发替换或恶意修改 Ansible/plugins/config 不属于工具可阻止的安全边界。

原 owner 已明确批准现场操作后，才可使用以下命令形式。所有路径与 TTL 都须显式提供，不自动生成第二份清单；以下只展示调用方式，本阶段未执行：

```sh
ansible-playbook -i "$HOP3_CANDIDATE_PATH" ops/home-office/ubuntu-baseline.yml \
  --limit staging-01 --check \
  -e "baseline_candidate_path=$HOP3_CANDIDATE_PATH" \
  -e "baseline_observed_path=$HOP3_OBSERVED_PATH" \
  -e "baseline_evidence_root=$HOP3_EVIDENCE_ROOT" \
  -e "baseline_anchors_path=$HOP3_ANCHORS_PATH" \
  -e "baseline_known_hosts_path=$HOP3_KNOWN_HOSTS_PATH" \
  -e "baseline_max_age_seconds=$HOP3_MAX_AGE_SECONDS"
```

`--check` 仍会连接目标并读取现场身份，需原授权；它不安装包、不建立目录或启动服务，不能作为安装成功证明。真实执行沿用同一组参数，由原执行者在原授权内去掉 `--check`，并再次核对证据和目标；前一次检查后时间、文件与目标都可能变化。若路径含空格，原执行器应使用受控 JSON/YAML vars 文件传参。控制 Ansible 配置、插件、inventory/extra-vars、SSH 可执行程序与凭据，不允许覆盖 `hop3_*` 及注册结果等内部变量来绕过执行顺序；此工具不是针对恶意控制端的沙箱。

通过门后，正常模式仅安装 `ca-certificates`、`curl`、`python3`；`/srv/apps` 不存在时建 `root:root 0750`，已有目录保留内容及 owner/mode，文件、软链与不可读状态拒绝（父 `/srv` 也检查）。只有原候选及现场都证明为 KVM/QEMU guest 且 QGA virtio 通道完整，才安装和启动 `qemu-guest-agent`；`ops-01` 不启用 guest agent。没有磁盘、网络、SSH、防火墙或重启操作。收尾读取版本、目录元数据和 guest 服务状态，实际部署仍需保留原发布链的源版本、摘要及现场回执。

依据官方说明：[raw](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/raw_module.html) 默认不支持 check mode；因此只读 raw 任务显式 `check_mode: false`、`changed_when: false`。[check mode](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_checkmode.html) 的模拟不证明应用完成；[become](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_privilege_escalation.html) 仅放在全部身份门之后的 mutation block，play 不全局提权，也不预先 gather facts。

离线合同：`python3 -B -m unittest tests.test_home_office_inventory tests.test_home_office_baseline`。fixtures 使用临时原文件、合成 SSH 公钥及注入 live 读数；不执行 SSH、真实 raw/Linux 采集或远端 Ansible。语法检查只验证本地加载；尚未取得任何目标实机安装验收。

`systemd-detect-virt` 在裸机上以非零退出表达未检测到虚拟化（[systemd 官方手册](https://www.freedesktop.org/software/systemd/man/latest/systemd-detect-virt.html)）。collector 仅对这个固定命令、确实执行完成且未超量/超时、`rc=1`、stdout 去空白恰为 `none`、stderr 严格为空的合取，记录 `status=nonzero`、`read_status=OK` 并保留退出码与输出；其它非零、布尔退出码、不完整或带告警读数不扩展为成功。合同测试使用真实 collector→renderer→baseline 生产者/消费者链，不用手写 `OK` 绕过这一层。
