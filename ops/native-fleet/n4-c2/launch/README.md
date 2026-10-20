# C2 固定启动器源码候选

状态：`C2_PATH_SOURCE_REVIEWED_NOT_INSTALLED`。方案C的launcher文件访问修订已通过常规Spec/Quality独立复核，两种Python各27组合成验收及2条LOG祖先补充用例通过。测试的host/UID、解释器与输入均为合成数据，零真实helper child；不证明同UID写入隔离或验证后child路径交接稳定性。installer/readback保护合同尚待同步。本目录交付源码；Task2B的现场身份、新路径安装和独立读回另行验收。

入口是独立 stdlib 程序，不 import C1 或 helper 验证输入。仅接受：

```text
/usr/bin/python3 -I -B D/native_fleet_launch.py --manifest D/launch.json MODE
```

无参或单独 `--help` 返回 0，在 host 检查和显式文件读取前输出帮助。任何坏 argv、未知模式、多余参数、相对路径、非规范路径（包括 `..`、重复分隔符、双斜杠、尾斜杠、NUL）在 host/显式读取/child 前返回 2。没有任意 argv、环境变量、命令、政策路径或激活绕过入口。可能另行安装的 `run` wrapper 只接受一个模式，无参应返回 `ARGUMENTS/2`；Task2A 不创建或安装 wrapper。

## 固定路径与执行边界

真实 host 必须 UID/eUID 501、`hw.model=Mac17,6`，通过 ctypes/sysctl 查询，不运行 sysctl child。home 取 `pwd.getpwuid(501).pw_dir`。静态凭据的 `computer_name=mbp`；真实 ComputerName 属于安装前独立 preflight，本入口不冒充该现场核对。

令 H 为 home，B=`H/.local/share/native-fleet`，I 为下述 inputs 的 canonical SHA256：

|符号|固定值|
|---|---|
|R|`B/releases/I`|
|V|`B/runtimes/n4-c2-<name>`，单层名称整体符合 `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`|
|D|`B/launchers/n4-c2-I`|
|P|`R/ClashConfig/fleet.yaml`|
|C|`R/ClashConfig/fleet-c2.json`，由 R 推导，不接受输入路径|
|S|`H/.local/log`|
|Y|`V/bin/python`|
|N|`R/ClashConfig/scripts/fleet_native.py`|
|F|`R/ClashConfig/scripts/fleet_view.py`|
|A / K|`D/absent-ssh-config` / `D/absent-known-hosts`|

实际 launcher、`code-manifest.json` 和 `launch.json` 必须同处 D。新目录 owner501、0700；九代码 shell0500/Python0400；P/C/code-manifest/installation-manifest0400；launcher0500；launch.json0600；cfg0600；17 yaml 文件0400。系统父目录可 root 所有，但不可组写/其他写；新安装子目录须私有。读取继承 1MiB 上限、NOFOLLOW/NONBLOCK、普通文件、owner/mode 与原字节 SHA。每次访问从 `/` 逐组件以 O_DIRECTORY/O_NOFOLLOW 打开并保留祖先目录 FD；普通 metadata、basename 读取、目录枚举与固定 runtime 链接读取均使用相对目录 FD。访问前后核对目录 FD 及父目录中命名映射，文件另核完整 fstat 与命名 stamp；错误即拒绝并关闭全部 FD。悬空软链、FIFO、目录软链、权限异常或读取漂移拒绝。

祖先完整观察保留 dev/ino/mode（含 type）/uid/gid/size/mtime_ns/ctime_ns 八字段。仅在 host_home 的固定 UID/model 校验成功后，精确 H 与 H/.local/log 允许 size/mtime/ctime 变化；它们仍核对 dev/ino/type/mode/uid/gid 与安全权限。`/`、`/Users`、H/.local 和其他目录保持八字段严格，不能配置额外例外。目录枚举始终返回名称集合，runtime 精确集合不跳过。FD 锚定不是同 UID 写入隔离或跨文件事务，本次静态设计和普通合成验收也未证明可对抗同 UID 任意修改。验证结束后 child 仍通过绝对路径启动并读取依赖；这段交接存在重新解析与跨文件变化的剩余限制，待单独审议。

固定 CODE_PIN 为 `2204efa97854bbdfa3bf0b0ddd55e5d7a39e3a296e7be9899490afec2f195bbc`，读取 C2 Task1 manifest 原字节后检查 exact 顶层、schema=`work-agent.native-fleet-release-candidate/v2`、stage=`N4-C2`、父 pin=`6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868`、审核 APPROVED、deployment_enabled=false、migration_ready=false 及其余冻结元数据。`files` exact 九项，每项 exact `{path,bundle_path,source_stage,source_sha256,candidate_sha256,executable}`，其中 executable 严格 bool；合法集合为 `files/scripts/{fleet-watch.sh,fleet-metrics.sh,fleet-cmd.sh,fleet_native.py,fleet_cache.py,fleet_view.py,clash-dashboard.sh,clash-inventory.sh}` 与 `files/swiftbar/proxy-fleet.30s.sh`。实际九文件摘要和执行位必须一致。新 launcher 不加入已冻结 manifest。

## strict JSON 与 launch v2

全部 JSON 拒重复键、NaN/Infinity/溢出浮点、未知 key、bool 代 int；所有 pin 是64位小写 hex。以下表是 launch.json 的 exact 18 字段，未列字段一律拒绝。

|字段|类型及约束|
|---|---|
|schema|string，`work-agent.native-fleet-launch/v2`|
|activation_enabled|bool，本 profile false|
|migration_ready|bool，本 profile false|
|expected_uid|int，501|
|expected_model|string，`Mac17,6`|
|launcher_sha256|SHA，新 launcher 原字节，与 inputs 同值|
|release_root|string，精确 R|
|release_id|SHA，I|
|installation_manifest_sha256|SHA，静态 receipt 原字节|
|runtime_root|string，精确 V|
|interpreter_sha256|SHA，固定 Cellar 二进制|
|pyvenv_cfg_sha256|SHA，`V/pyvenv.cfg` 原字节|
|pyyaml_files|按 name 排序且唯一的17项 exact `{name:string,sha256:SHA}`；name 符合 `[a-z_]+\.py`|
|policy_sha256|SHA，P 原字节|
|c2_policy_sha256|SHA，C 原字节|
|state_root|string，精确 S|
|ssh_config|null，或 exact `{path:string,sha256:SHA}`，path 为规范绝对路径；本 profile 只接受 null|
|known_hosts|与 ssh_config 同类型，本 profile 只接受 null|

collect 在真实 host 与私有 manifest 严格字段/类型检查后，只要任一准备 flag 为 false 就立即 `INACTIVE/2`、stdout 空，零 policy/SSH/cache/runtime/helper/child。true/true 仍被本 `STAGED_INACTIVE` profile 拒绝，不能靠改 flag 采集。plan/cache 必须完整验证下述全部凭据与文件；launch 和 receipt 两 flag 一致且均 false。

## inputs、静态 receipt 与摘要顺序

`canon(x)=json.dumps(x,sort_keys=True).encode()`，使用 Python 默认 ensure_ascii 和默认分隔符；`sha(x)=SHA256(x).hexdigest()`，不替换 compact serializer。

inputs exact 12 字段：

|字段|类型及约束|
|---|---|
|schema|string，`work-agent.native-fleet-install-inputs/v2`|
|stage|string，`N4-C2`|
|source_head|string，40位小写 hex，实际已审新 launcher 源 commit，由安装准备冻结|
|code_manifest_sha256|SHA，固定 CODE_PIN|
|code_sha256|exact 九个 bundle_path→SHA 的对象，与已验证 manifest 相同|
|policy_sha256|SHA，与 launch/P 相同|
|c2_policy_sha256|SHA，与 launch/C 相同|
|launcher_sha256|SHA，与 launch/实际入口相同|
|interpreter_sha256|SHA，与 launch/实际 Cellar 相同|
|pyvenv_cfg_sha256|SHA，与 launch/实际 cfg 相同|
|pyyaml_files|与 launch 同一17项列表及摘要|
|runtime_content_sha256|`sha(canon({interpreter_sha256,pyvenv_cfg_sha256,pyyaml_files}))`|

I=`sha(canon(inputs))`。inputs 不包含 I/R/D、时间、静态 receipt hash、launch hash、动态 receipt hash 或安装脚本摘要。V 先独立定名，cfg 若含 V，其字节变化自然改变 I。

`R/installation-manifest.json` 是静态准备凭据，exact 15 字段：

|字段|类型及约束|
|---|---|
|schema|string，`work-agent.native-fleet-installation/v2`|
|stage|string，`N4-C2`|
|status|string，`STAGED_INACTIVE`|
|activation_enabled|bool，false|
|migration_ready|bool，false|
|uid|int，501|
|model|string，`Mac17,6`|
|computer_name|string，`mbp`|
|created_at|string，有效 UTC RFC3339 `YYYY-MM-DDTHH:MM:SS[.fraction]Z`|
|source_head|string，与 inputs.source_head 相同|
|release_id|SHA，I|
|release|string，R|
|runtime|string，V|
|inputs|上述 exact 对象|
|preparation_boundary|string，`STATIC_PREPARATION_ONLY_MODES_NOT_YET_RUN`|

构造 DAG：冻结 launcher/九代码 manifest → P/disabled C → 新 V/cfg/17依赖 → inputs → I/R/D → 静态 receipt → launch.json → 八模式检查 → 独立动态运行回执。launch 引用静态 receipt hash，静态 receipt 不引用 launch 或自身 hash。旧无 schema receipt、只补 schema 的旧 receipt、v1、缺字段、任一交叉 pin/路径/host 不符均拒绝。静态 status 不证明模式已运行。Task2A 不实现安装器或动态安装回执，Task2B 不得用本离线报告替代现场读回。

## P/C 与 runtime

P 必须是 JSON 编码的 `native-fleet.policy/v2`（作为合法 YAML 子集），保留 C1 的14 ID/alias：mbp、mac-mini→mini、y7000p、embp2014、tencent-sh、tencent-sv、aly、bj-aly、bd-bj、bwg2、bwg3、hk-vm、gcp、studio。aly maintenance，embp2014 optional，y7000p/embp2014/gcp/studio inventory_only；这些5节点 allowed_actions=[]，其他9节点仅 `['watch','metrics']`；不新增 command 许可，不从 services 推导授权。

C exact disabled profile，fleet_sha256 必须是 P 实际 pin：

```json
{"schema":"native-fleet.c2-policy/v1","fleet_sha256":"<P SHA256>","ports_enabled":false,"port_grants":[],"notifications":{"mode":"disabled","decision":"PENDING_RECIPIENT"}}
```

C 的原字节摘要进入 inputs 和 launch；布尔类型、空 grants、通知 exact 字段均校验，未来启用需独立合同与审查。

Cellar 精确为 `/opt/homebrew/Cellar/python@3.15/3.15.0/Frameworks/Python.framework/Versions/3.15/bin/python3.15`。V 根 exact `{.gitignore,bin,include,lib,pyvenv.cfg}`；bin exact `{Activate.ps1,activate,activate.csh,activate.fish,python,python3,python3.15}`；lib exact `{python3.15}`；lib/python3.15 exact `{site-packages}`。这四处任意大小写 `._pth` 在读内容前拒绝；三个 python 链接均以相对目录 FD 读取，核对 owner、完整 stamp 与精确绝对 Cellar 目标，必须直接指向该 Cellar；不接受相对目标或多跳链。site-packages 只有 yaml，yaml 只有17普通 .py，无额外包/.pth/pycache/链接。17项 canon SHA 固定 `a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221`。cfg 的 home 精确 Cellar.parent、include-system-site-packages=false，并核原字节 pin。runtime_content 只是已列输入的聚合，系统标准库与 dylib 仍是外部依赖。

## 八模式精确 child argv

HP 为已验证 manifest 的 fleet_native.py SHA：`1fbe17b2ade992a7abb6f3b44404e3902aec4e928dc3cde0901dd050f334934c`；CP 为已核 C 的 SHA。SC/KH 表示 builder 接收的已核 SSH path，仅描述未来合同，本 profile 为 null 且禁止运行 collect。数组元素按以下顺序，无 shell 拼接：

```text
plan-watch:
[Y,-I,-B,N,watch,--plan,--fleet,P,--ssh-config,A,--known-hosts,K,--state-root,S,--ssh-binary,/usr/bin/ssh,--timeout-seconds,15,--c2-policy,C]
plan-metrics:
[Y,-I,-B,N,metrics,--plan,--fleet,P,--ssh-config,A,--known-hosts,K,--state-root,S,--ssh-binary,/usr/bin/ssh,--timeout-seconds,15]
plan-cmd:
[Y,-I,-B,N,cmd,--plan,--fleet,P,--ssh-config,A,--known-hosts,K,--state-root,S,--ssh-binary,/usr/bin/ssh,--timeout-seconds,15]
cache-dashboard:
[Y,-I,-B,F,--format,dashboard,--states,S/fleet-states,--states-reason,S/fleet-states.reasons.json,--metrics,S/fleet-metrics,--metrics-reason,S/fleet-metrics.reasons.json,--policy-file,P,--expected-helper-sha256,HP,--expected-c2-policy-sha256,CP]
cache-inventory:
[Y,-I,-B,F,--format,inventory,--states,S/fleet-states,--states-reason,S/fleet-states.reasons.json,--metrics,S/fleet-metrics,--metrics-reason,S/fleet-metrics.reasons.json,--policy-file,P,--expected-helper-sha256,HP,--expected-c2-policy-sha256,CP,--inventory-yaml,P]
cache-swiftbar:
[Y,-I,-B,F,--format,swiftbar,--states,S/fleet-states,--states-reason,S/fleet-states.reasons.json,--metrics,S/fleet-metrics,--metrics-reason,S/fleet-metrics.reasons.json,--policy-file,P,--expected-helper-sha256,HP,--expected-c2-policy-sha256,CP]
collect-watch (builder only):
[Y,-I,-B,N,watch,--collect,--fleet,P,--ssh-config,SC,--known-hosts,KH,--state-root,S,--ssh-binary,/usr/bin/ssh,--timeout-seconds,15,--c2-policy,C]
collect-metrics (builder only):
[Y,-I,-B,N,metrics,--collect,--fleet,P,--ssh-config,SC,--known-hosts,KH,--state-root,S,--ssh-binary,/usr/bin/ssh,--timeout-seconds,15]
```

只有 watch 加 C；三 cache 都加 HP/CP；只有 inventory 另加固定 P 元数据。plan 仅通过相对目录 FD 的 no-follow metadata 确认 A/K 不存在，连悬空 symlink 也拒绝，绝不读取 SSH data。执行使用 `subprocess.run(shell=False,stdin=DEVNULL,check=False)`，child 非负返回码原样返回，信号返回 `128+signal`。输入/验证/非活跃拒绝为2且只输出固定公开原因；child 的 UNKNOWN/2、NOT_MIGRATED、future/stale/recovery 不改绿、不写基线。旧无扩展 cache 可为 NOT_MIGRATED/0，应保留真实返回值。输出可能含登记元数据，安装验证时 stdout/stderr 仅保存在私有0600日志，公开记录摘要、状态和计数。

本目录不 SSH、不安装依赖、不编译、不发送通知、不配置周期、不写四 cache。project_check 只检查源码存在/语法/schema/CODE_PIN 静态一致性，不 import 或执行本入口，不读取现场。
