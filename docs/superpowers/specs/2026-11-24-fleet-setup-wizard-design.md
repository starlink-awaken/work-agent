# Fleet 安装后初始化向导设计

日期：2026-11-24。用户已对“运行一次→识别系统→选角色→预览→安装适用工具/备份应用配置→验收报告”回复“弄吧”，沿用该设计批准，不重复审批、不commit/push。

## 目标与交付

在官方交互装完系统后，从FLEET-SETUP运行 `sudo bash setup.sh`。中文向导先校验包、识别Linux系统、展示本机身份/角色、列变更、一次确认再执行。`--plan`只读预览、`--check`实际验收、默认TTY交互；非TTY不能静默apply。每步显示进行/完成/失败与具体下一步，重复运行跳过已满足项。

官方Ubuntu/PVE镜像原字节不变。现有33文件包和三支已验介质保持为v1，不覆盖原资料；新增v2目录/新清单打包，待目标U盘重新出现时仅新增该目录。构建物不是实机部署验收。

## 功能

- 支持Ubuntu 24.04/26.04（amd64/arm64）与PVE9(Debian13, amd64)。其它系统或识别冲突拒绝写入；macOS只能显示help/拒绝apply。
- 角色：235h-A/infra-ops-01为Ubuntu管理；285h-01、285h-03为新独立PVE；285h-02、UM870、235h-B-角色未定只读。选角色是操作者本机确认，不是原资产身份已绑定证明。
- 新PVE出现corosync/ceph配置或任一现有VM/CT配置拒绝初始化写入，保留原系统/主机名/hosts/证书/SSH入口/平台源。不执行远端storage探测。
- Ubuntu有旧lab-egress-guard或开启转发时仅检查并给精确隔离提示，不自动停守护、改NAT或网关。读不到是阻塞，不折成不存在。实际apply前再次读取身份与关键条件，拒绝漂移。
- 按分支安装固定轻量CLI白名单。Ubuntu沿用v1 ubuntu-ops.txt；PVE独立清单ca-certificates/curl/jq/tmux/smartmontools/nvme-cli，不套Ubuntu专用配置。
- APT只用现有配置，显示联网索引刷新与包维护脚本可能影响服务，先模拟，拒绝移除/发行版或PVE关键包变更；禁止upgrade/dist-upgrade/autoremove、禁签名校验、删enterprise/Ceph源。企业源401报告可操作原因，不自动改订阅。默认只补缺包，依赖升级若出现须明示并单独接受或停止，绝不静默升级。NEEDRESTART_SUSPEND=1作用限本次APT，不承诺阻止所有postinst服务动作。
- Ubuntu备份/原子应用v1两个drop-in：journald预算512M/64M/14day与禁止unattended自动reboot；验证有效配置，必要时重启journald并验active（明确列在预览），不只写文件便报生效。PVE不套此APT策略。时区Asia/Shanghai为预览中的明确可选动作，两分支适用。
- SSH首版保持现有配置、账号、密钥/hostkeys和端口，检查sshd语法与service/socket，缺入口给安装器选项/具体命令，不把socket激活的service inactive误判失败。Ubuntu已有active socket关联loaded/inactive service时，apply预览明确列出必要启动动作，只start既有service让systemd建RuntimeDirectory，再严格验证；不enable新入口、不改配置；plan/check保持只读。hostname保持原值，PVE不自动重命名。候选MBP公钥不默认授权。
- 可选Tailscale分独立步骤：仅明确同意后从pkgs.tailscale.com已核官方Signed-By源安装，对Ubuntu noble/resolute和Debian trixie固定映射；不运行curl|sh。已安装/已连接保留，不reset/re-auth。新安装可另选浏览器登录，`tailscale up --accept-dns=false --accept-routes=false --ssh=false`，无authkey。登录会新增覆盖接口/路由/netfilter，预览如实说明；不接管DNS/默认出口、不发布/接受子网路由。authURL只在终端显示，不进报告。离线/超时应可跳过并记PARTIAL，不假报REGISTERED。
- 不配置生产Agent/Runner、模型、数据库、集群/HA/Ceph、VM、交换机/路由、系统盘或开机seed；不清machine-id或克隆活身份。

## 执行与回执

命令参数数组，不shell拼接；复用仓库scripts/_bounded_read.py（打包时按原字节复制到运行依赖目录），不得第二份手抄超时实现。子进程与文件读都在进程硬边界内，native包操作超时必须UNKNOWN/PARTIAL并给恢复指引，不能超时后继续写。APT输出终端可见，不保存潜在含凭据的原始输出；Tailscale认证不记录URL/token。只记录固定动作、返回码、包版本、配置摘要、身份摘要、错误分类与下一步。

apply需要root、Linux、明确预览确认、单实例锁。输出私有root0700批次目录下report.json(0600)和配置备份；来源SHA/角色/当前hostname/machine-id SHA/步骤result分别记录，PASS/PARTIAL/BLOCKED不折叠。不声称HOME_READY/UNIT_ACCEPTED。配置路径/父目录软链拒绝；已有配置保存字节、mode/uid/gid后原子替换，只改固定drop-in。再次运行无差异不覆写/不重启；失败保留首错与部分操作，下次可重新核验接续。提供针对本工具配置文件的回退说明，包安装不伪称可自动卸载回退。

## 验收

独立fixture覆盖：Ubuntu/PVE/unsupported识别、旧guard/转发/unknown保护、UM/02/235B只读、PVE VM/集群保护、身份漂移、APT移除/关键升级/缺包/失败/超时、配置备份/原子写/软链/重复执行、正确SSH socket语义、Tailscale保留和认证不落盘、非TTY不可apply、bundle篡改拒绝。入口bash-n；候选代码独立审阅。

争取专用Linux测试环境实跑help/plan/check和基线安装，不复用既有Podman工作负载或家目录共享；PVE实机/六台现场验收不能由fixture代替。无可用Linux环境就明确限制，不伪报实机通过。USB交付另取实际文件读回，原资料路径不写。
