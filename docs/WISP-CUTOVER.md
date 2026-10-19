# WISP 独立出口切换预案（360 P1 到货日执行）

**前置：** 本预案替代 MBP 临时 NAT（风险1 收口）。全程不触碰单位业务网。

## 0. 到货核验（只读）

```sh
# 拿到 360 P1 后确认型号/固件（机身标签 + 管理页关于页）
# 确认支持 WISP/无线中继；不支持则改用随身 WiFi USB 共享或退货换支持中继的路由
```

## 1. 路由器配置（离线操作，未接交换机前）

| 项 | 值 | 原因 |
|---|---|---|
| 工作模式 | WISP / 无线中继 | 上联随身 WiFi，不引入新 NAT 层 |
| LAN IP | `192.168.77.1/24` | 兑现规划网关 |
| DHCP 池 | `.100–.199` | 不覆盖静态段 `.2–.12`、`.254` |
| DNS（下发给客户端） | `223.5.5.5, 119.29.29.29` | 独立解析 |
| Wi-Fi 上联 | 随身 WiFi SSID | 上游网段必须 ≠ `192.168.77.0/24`（先看随身 WiFi 分配的段，常见 192.168.43/172.20.10） |

## 2. 接入与验证（接腾达口1）

```sh
# MBP（77.2）上验证，不换任何本机配置：
ping -c3 192.168.77.1                       # 网关活
ping -c3 223.5.5.5                          # 经 WISP 出网
dig +short @192.168.77.1 debian.org         # 路由器 DNS 转发正常
# 记录上行实测：curl -o /dev/null -sw '%{speed_download}\n' https://deb.debian.org/ -m 30
```

**不重叠校验失败 → 停：** 随身 WiFi 若占用 `192.168.77.0/24`，改路由器 LAN 为 `192.168.78.0/24` 并同步 PVE/VM 全套 IP 规划（涉及变更，重新走审批）。

## 3. PVE/VM 切换（逐项，切换前先快照）

```sh
ssh um870 'vzdump 101 --storage backup-staging --mode snapshot --compress zstd --notes "pre-wisp-cutover"'
ssh um870 'qm set 101 --ipconfig0 ip=192.168.77.11/24,gw=192.168.77.1 --nameserver "192.168.77.1,223.5.5.5"'
ssh um870 'qm set 102 --ipconfig0 ip=192.168.77.12/24,gw=192.168.77.1 --nameserver "192.168.77.1,223.5.5.5"'
ssh um870 'qm reboot 101 && qm reboot 102'
# 验证（每台）：
curl -s -o /dev/null -w '%{http_code}\n' https://deb.debian.org/   # 期望 200
timedatectl show -p NTPSynchronized --value                        # 期望 yes
```

## 4. 撤除 MBP NAT（出口收口）

```sh
sudo sysctl -w net.inet.ip.forwarding=0
sudo pfctl -F nat -d
sudo rm /etc/pf.anchors/mbp-nat
# 验证 VM 仍可上网（现在走 77.1），MBP 自身不受影响
```

## 5. 回滚

任何一步验证失败 → `qm set ... gw=192.168.77.2` + 重启 VM，恢复 MBP NAT（若已撤则重跑 NAT 两行）。
