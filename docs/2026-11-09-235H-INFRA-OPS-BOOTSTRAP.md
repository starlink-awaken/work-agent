# 235H · infra-ops-01 启动清单（2026-11-09 前期工作）

> 机器: Intel Core Ultra 5 235H (Arrow Lake-H, 14C/14T 无超线程) / 12GB LPDDR5 / 512GB NVMe / 双网口小主机
> 定位: **单位基础设施运营节点**（观测/健康检查/服务目录/告警诊断/配置审计/备份协调）——fleet-ops 体系内, 非 Bot 非推理非 PVE。
> 规划溯源: fleet-ops `docs/ARCHITECTURE-V6.md`（Fleet-Ops 独立观测节点）+ 2026-11-06 COMPUTE-FABRIC 计划 + 用户 2026-11-09 定版方案。
> 台账: fleet-ops `inventory/hosts.toml` 已预登记 `infra-ops-01`（status=proposed, 上线后转 active）。
> 介质: `~/Downloads/ubuntu-26.04.1-live-server-amd64.iso`（SHA256 见下, 校验后刻 U 盘）。

## 0 · 装机前验机（★ 商品页 155U/235H 多 SKU 混图, 以实机为准）

```bash
# 任何 Linux live 环境或装机后的第一时间跑:
lscpu | grep -E 'Model name|CPU\(s\)|Core|Thread'   # 应见 Ultra 5 235H, 14C/14T(P/E/LPE 拆分以实机 lscpu 为准)
sudo dmidecode -t baseboard -t memory                # 主板/内存槽/是否板载 LPDDR5(不可升)
lsblk -o NAME,SIZE,MODEL                              # NVMe 型号容量
ip -br address                                        # 双网口型号(2.5G?)
```
**若实机是 155U（12C/14T）**: 停下, 先改台账再继续——155H 定位结论不同（性能弱一档, 只做轻观测, 内存上限也异）。

## 1 · BIOS 设置（装机前）

- [ ] 来电恢复 = Last Power State（或 Power On, 常驻节点必须）
- [ ] 禁用自动休眠/睡眠（S states）
- [ ] UEFI 启动 + Secure Boot 开（Ubuntu 兼容）
- [ ] 记录 BIOS 版本（尔英类准系统后续微码更新靠它）

## 2 · 安装（Ubuntu Server 26.04.1 LTS, 最小化）

> **预装机制（2026-11-09 用户定版, 承 bot 池 seed 模式）**: 制作 autoinstall U 盘(ISO + CIDATA 卷 user-data), late-commands 移植 bot.seed 七要素——networkd 静态网(77.31/24 ★网关 .1=随身WiFi, 实验网全员实走 .1; 勿用 bot.seed 的 .2 尸体 DNS 223/119)/hostname infra-ops-01/root 双公钥(id_ed25519_um870+主力)/prohibit-password/chrony server .11 iburst/清 ifupdown 残留; 工具包基线: openssh-server ca-certificates git curl jq htop tmux smartmontools lm-sensors ufw python3-venv nvme-cli。母本: DEBIAN13 U 盘 + work-agent/preseed/bot.seed。

- [ ] ISO 校验: `shasum -a 256 ubuntu-26.04.1-live-server-amd64.iso` == `cc8a95cde20f6ced61a322420de00f10cc3c90ced545daa46cb9c1a117f1d927`
- [ ] 刻 U 盘（balenaEtcher/`diskutil`+dd, ≥8GB）
- [ ] 最小 Server 安装, **无桌面**
- [ ] hostname = `infra-ops-01`（已核与 fleet 注册表无冲突）
- [ ] 独立运维用户（非 root 常用）+ SSH 密钥; 装 openssh-server
- [ ] 有线接**实验网**（192.168.77.0/24）, DHCP 先用, 稳定后路由器侧做保留（避免双重静态）
- [ ] 分区: GPT+LVM+ext4 —— EFI 1G / `/` 100G / `/srv` 150G / VG 余量 ~220G 留扩展（不一次划完）
- [ ] 时区 Asia/Shanghai, 时间同步启用

## 3 · 装后基础（当天）

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl jq htop tmux smartmontools lm-sensors ufw python3-venv
# 防火墙: 先放行管理网段+再启用, 别锁死自己
sudo ufw allow from 192.168.77.0/24 to any port 22 proto tcp   # 或仅 tailnet 网段
sudo ufw enable
# SSH 加固: 密钥验证通过后再关密码
sudo sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config && sudo systemctl restart ssh
# 硬件健康基线
sudo sensors detect && sensors ; sudo smartctl -a /dev/nvme0n1 | head -30
```

## 4 · fleet-ops 接入（第二天, 台账转正）

1. `hosts.toml`: infra-ops-01 改 `status="active"` + 填 `tailnet_ip`/`lan_ip` + `role_deployed=true`
2. 装 Tailscale（**只入网, 不做子网路由/出口节点**——未经批准不开）
3. `tools/inventory_gen.py --write` 生成 ssh/清单; 验证 `ssh infra-ops-01` 通
4. Linux 基线 `--check --diff` 先跑只读
5. 装本地采集探针（fleet collect 远端执行, 零部署）; lm-sensors 有值后 temp 指标自动进
6. **观测以只读接入**——不开第二条告警链, 不写 state.json 权威（单写者: mini 仍是 Hub）

## 5 · 红线（COMPUTE-FABRIC 计划 + 2026-11-09 方案约束）

- 不装 PVE / 不当 Bot / 不跑模型推理 / Docker 第二阶段按需再说（若装, 注意容器端口绕 UFW 的暴露面审查）
- 不覆盖重装未经确认的系统; 不动 bot-01 网关 / bot-05 PBS / 实验网默认路由
- 不创建第二份 fleet-ops SSOT; 不自动获得全节点 root（只读账号/最小 API 优先）
- Hub 迁移只走 Shadow → Canary → Cutover → Rollback 路线（第三阶段条件满足后再议）

## 6 · 第三阶段验收条件（观测转正/接管评估的门槛）

- 重启后 SSH/网络/观测自动恢复; mini 离线时 235H 仍能观测单位本地网
- TS 中断时跨域服务标 UNKNOWN（不误报）; 云看门狗能发现 235H 自身失联
- 告警无双写重复; 监控数据可恢复且不覆盖生产权威状态

---
*2026-11-09 老王前期落地: ISO 下载+校验值、hosts.toml 预登记（proposed）、本清单。装机由用户执行, 接入步骤喊 fleet-ops 会话。*
