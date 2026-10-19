# N4-C1 固定启动器

这是单次启动原生 helper 的源码；MBP非活跃安装的实际回执见[安装切换计划](../../../docs/NATIVE_FLEET_RELEASE_PLAN.md)，当前周期入口尚未切换。无参数或单独 `--help` 只打印帮助并返回0，不读取文件。唯一调用格式：

```text
python3 native_fleet_launch.py --manifest /absolute/private/launch.json <mode>
```

mode 精确为 `plan-watch`、`plan-metrics`、`plan-cmd`、`cache-dashboard`、`cache-inventory`、`cache-swiftbar`、`collect-watch`、`collect-metrics`。坏参数返回2且不读文件。不接受其他 flags、任意 argv、command execute。collect 必须两个准备标记均为 true；本次安装准备两个标记均保持 false，不执行 collect。

## 私有 launch.json schema

顶层必须恰好以下字段；重复 JSON 键、NaN/Infinity、错误类型均拒绝。所有 SHA 是64位小写十六进制字符串。文件普通、owner为501或root、无组他人任何权限，所有路径为绝对路径。`home` 用 `pwd.getpwuid(501)` 获取，忽略环境 HOME。

| 字段 | 类型与约束 |
|---|---|
| schema | `work-agent.native-fleet-launch/v1` |
| activation_enabled, migration_ready | 精确 bool，当前均 false；任何一个 false 都禁止 collect |
| expected_uid, expected_model | 精确 int 501、字符串 `Mac17,6`；另有代码 ceiling 与真实 UID/eUID/hw.model 核验 |
| launcher_sha256 | 安装后启动器源码摘要，自校验 |
| release_id | release inputs 的 `sha256(json.dumps(inputs,sort_keys=True).encode())` |
| release_root | `home/.local/share/native-fleet/releases/<release_id>` |
| installation_manifest_sha256 | release 内 `installation-manifest.json` 原字节摘要 |
| runtime_root | `home/.local/share/native-fleet/runtimes/<name>`；name单层，1–128字符，首字符字母数字，其余字母数字点下划线连字符 |
| interpreter_sha256 | 实际固定 Cellar 二进制摘要，同时匹配安装 inputs |
| pyvenv_cfg_sha256 | runtime 内 `pyvenv.cfg` 原字节摘要（旧安装 receipt 无此字段，由新 launch manifest 单独提供） |
| pyyaml_files | 按 name 排序的17项 `{name,sha256}` 数组；canonical JSON `json.dumps(value,sort_keys=True).encode()` 摘要必须为代码常量 `a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221` |
| policy_sha256 | `release/ClashConfig/fleet.yaml` JSON 原字节摘要，同时匹配安装 inputs |
| state_root | `home/.local/log` |
| ssh_config, known_hosts | inactive 可为 null；否则精确 `{path,sha256}`，绝对规范路径。collect 两项必须提供、文件普通且匹配摘要。不开私钥 |

安装 metadata 使用现有 `n4-stage-driver.py` 的 receipt 结构（无 schema 键）：status必须 `STAGED_INACTIVE`，activation_enabled必须 false；uid/model/release/runtime/release_id 匹配；inputs 的 code_manifest_sha256、code_sha256、policy_sha256、interpreter_sha256、pyyaml_files 读回核对，且 inputs canonical JSON 摘要等于 release_id。启动器的 activation 标记是独立记录，不修改旧安装 receipt 来伪造部署。

## 固定文件与执行边界

启动器相邻 `code-manifest.json` 必须是冻结 `ops/native-fleet/n4/candidate-manifest.json` 的逐字节副本，摘要独立常量 `6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868`。九代码摘要/执行位从该固定副本解出，映射 `files/...` 到 `release/ClashConfig/...`。**此副本由后续 MBP 非活跃安装阶段提供，本次公共 source 目录不新增它**。未安装源码目录带 mode 调用因副本缺失失败关闭是预期行为。

runtime python固定为 `runtime_root/bin/python`，允许下述经核验的解释器 symlink 链；realpath必须等于 `/opt/homebrew/Cellar/python@3.15/3.15.0/Frameworks/Python.framework/Versions/3.15/bin/python3.15`，核二进制摘要。runtime `lib/python3.15/site-packages` 只能有 yaml，yaml只能有固定17个普通 .py；拒绝 .pth、pycache、其他包与symlink。

runtime 目录形状固定：根目录恰为 `.gitignore`、`bin`、`include`、`lib`、`pyvenv.cfg`；bin 恰为 `Activate.ps1`、`activate`、`activate.csh`、`activate.fish`、`python`、`python3`、`python3.15`；lib 恰为 `python3.15`；lib/python3.15 恰为 `site-packages`。四处均通过稳定目录快照核对精确集合，任何额外或缺失名称均拒绝，包括可覆盖根配置的 `bin/pyvenv.cfg`、`pybuilddir.txt` 及未知启动输入。激活脚本不执行，其内容不参与本次 helper 启动；这仅支持上述固定 runtime 形状。

在任何 child 前，runtime 根目录及 bin 目录通过无跟随的稳定目录快照拒绝所有以 `._pth` 结尾的名称（大小写均拒绝），不读取其内容；普通文件、目录、符号链接及悬空链接一律拒绝。这同时覆盖 `python._pth`、`python3._pth`、`python3.15._pth` 与共享库名称变体。`bin/python` 的 symlink 链逐跳用 lstat/readlink 核验 owner 与稳定性；相对 target 只允许一个裸文件名，拒绝 `/`、`.`、`..` 及目录路径；绝对 target 必须与上述固定 Cellar 路径逐字节相同，不接受规范化后的等价拼写。循环及其他外部中间路径拒绝。允许直接链接固定 Cellar，以及 `python -> python3 -> python3.15 -> 固定Cellar`。最终再用 `resolve(strict=True)` 核对实际终点等于固定 Cellar，并复核此前目录及链接快照稳定。Cellar 标准库、动态库及系统加载器仍为外部依赖，本启动器没有逐文件打包或 pin 这些依赖。

所有读取有1MiB上限、NOFOLLOW/NONBLOCK、稳定 fstat/lstat、owner501/root、禁止组他人写；父目录逐层拒绝symlink并检查稳定性。policy必须JSON、schema `native-fleet.policy/v2`、14唯一固定ID/alias，字段限于N4生成器白名单加 allowed_actions/inventory_only。aly维护且空动作；y7000p/embp2014/gcp/studio inventory-only且空动作；embp2014 optional；其余9个动作精确 watch/metrics，无command。

所有模式直接用同一固定venv的 `python -I -B`，保留已有SSH认证环境，不打印env：plan/collect运行固定 fleet_native.py，显式 policy、SSH data、known_hosts、state_root、`/usr/bin/ssh`、timeout15。plan只 lstat 确认 manifest 父目录 `absent-ssh-config`、`absent-known-hosts` 不存在，不读取SSH data；native plan本身无SSH/写入。cache直接运行固定 fleet_view.py `--format`、四固定cache路径与policy；inventory另固定追加 `--inventory-yaml <同一已pin policy>` 以保留登记元数据，不运行 shell/SwiftBar/API入口。无shell、stdin DEVNULL，不增加整批超时，不落日志/缓存或安装timer；collect的原生helper可能写其授权state。启动器错误仅短原因码/exit2；child exit原样保留，signal返回128+signal。

合成验证只能证明门禁及command builder；实际MBP runtime、私有policy和非活跃入口已单独验收，不能将其视为真实周期切换或生产准入。
