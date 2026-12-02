#!/usr/bin/env python3
"""采集两台 studio 的**只读事实**（身份 / 监听 / 监管 / 三仓 HEAD）⇒ JSON。

⚠⚠⚥⚠▣ **⚠ 四态纪律**（⚠ 本仓的一贯口径）—— ⚠ **每一项都必须四态**：
  ⚠ **不可达 ≠ 不存在**（⚠ 机器关机了 ⇒ 读不到，⚠ **不是**「它没有这个服务」）
  ⚠ **读不到 ≠ 坏了**（⚠ 读文件失败 ⇒ **不可判**，⚠ **不是**「坏了」）
  ⚠ **读到 ≠ 生效**（⚠ 作业在盘上 ⇒ ⚠ **不代表它被加载了**）
  ⚠ **脚本在位 ≠ 起得来**（⚠ 有启动脚本 ⇒ ⚠ **不代表它能起来**）

⚠⚠⚥⚠▣ **⚠ 凭据边界**（⚠ **本脚本永不回显任何凭据值**）：
  ⚠ 远端脚本**只**采集「存在性 ＋ 权限 ＋ 长度/指纹」⇒ ⇒ **绝不 cat 任何 secret 文件**
  ⚠ ⚠ **尤其是**：⚠ `~/.config/mihomo/config.yaml` 的 `secret:`、⚠
  ⚠ `~/.config/code-server/config.yaml` 的 `password`、⚠ `~/.omlx/admin_api_key`、⚠
  ⚠ `~/.config/clash.meta/webdav.creds` ⇒ ⇒ **一个都不许读**

⚠⚠⚥⚠▣ **⚠ 只读**：⚠ 只跑远端只读命令（⚠ `hostname` / `sysctl` / `netstat` /
  ⚠ `launchctl list` / `ls` / `git rev-parse`）⇒ ⇒ **不改远端任何状态**
⚠ ⚠ **⚠ 远端脚本走【stdin】**（⚠ 不走 argv）⇒ ⇒ **不落在任何进程的命令行里**

⚠ **用法**：
  `python3 scripts/studio_facts_collect.py --json`
  `python3 scripts/studio_facts_collect.py --host studio-01 --json`

⚠ **退出码恒 0**（⚠ 判定写在 payload 里）—— ⚠ **不许用退出码表达「探到了什么」**。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bounded_read as _br  # noqa: E402 —— §5.113 的唯一真源

#: ⚠ **默认要采的两台**（⚠ 别名来自 fleet-ops 的 `hosts.toml`）
DEFAULT_HOSTS = ('studio-01', 'unit-studio-01')

#: ⚠ **每台机要问的仓**（⚠ 相对 home）
REPOS = ('Project/work-agent', 'dotfiles', 'Project/fleet-ops')

#: ⚠⚠⚥⚠▣ **⚠ 远端脚本**（⚠ 走 stdin ⇒ 不进 argv）
#:
#: ⚠ **每段输出都带一个前缀标签**（⚠ `@@KEY@@`）⇒ ⇒ **解析不靠行序、靠标签**
#: ⚠ **⚠ 绝不 cat 任何凭据文件**（⚠ 只 `ls -l` 看存在性与权限 ⇒ ⚠ 权限是安全信息）
REMOTE_SCRIPT = r'''
set -u
echo "@@HOSTNAME@@$(hostname 2>/dev/null)"
echo "@@OS@@$(sw_vers -productVersion 2>/dev/null || uname -sr 2>/dev/null)"
echo "@@MODEL@@$(sysctl -n hw.model 2>/dev/null || echo unknown)"
echo "@@MEM@@$(sysctl -n hw.memsize 2>/dev/null || echo unknown)"
echo "@@UPTIME@@$(sysctl -n kern.boottime 2>/dev/null | sed -E 's/^\{ sec = ([0-9]+).*/\1/' || echo unknown)"
echo "@@IOUUID@@$(ioreg -rd1 -c IOPlatformExpertDevice 2>/dev/null | awk -F'"' '/"IOPlatformUUID"/{print $4}' | head -1)"
echo "@@TS@@$(ifconfig 2>/dev/null | awk '/inet /{print $2}' | grep -v '^127\.' | tr '\n' ' ')"
echo "@@LAUNCHD_THIRD_PARTY@@"
launchctl list 2>/dev/null | awk 'NR>1 && ($1 ~ /^com\./ || $1 ~ /^ai\./) {print $1}' | sort
echo "@@LAUNCHD_COUNT@@$(launchctl list 2>/dev/null | wc -l | tr -d ' ')"
echo "@@LISTEN@@"
netstat -an -p tcp 2>/dev/null | awk '$6 ~ /LISTEN/ {print $4}' | sort -u
echo "@@PLISTS@@"
ls -1 "$HOME/Library/LaunchAgents" 2>/dev/null | sort
echo "@@CRON@@"
crontab -l 2>/dev/null | grep -v '^#' | grep -v '^$'
echo "@@REPOS@@"
for r in Project/work-agent dotfiles Project/fleet-ops; do
  if [ -d "$HOME/$r" ]; then
    head=$(git -C "$HOME/$r" rev-parse HEAD 2>/dev/null || echo NOT_A_REPO)
    dirty=$(git -C "$HOME/$r" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
    echo "@@REPO@@$r|$head|$dirty"
  else
    echo "@@REPO@@$r|ABSENT|0"
  fi
done
# ⚠⚠⚥ **监管面（T-A30）—— 【成功痕迹】而不是【端口在不在】**
# ⚠ **判据的由来**：⚠ 「端口现在在听」**证明不了**「它是被监管者拉起来的」
#   ⇒ ⇒ 改取【监管者的成功痕迹】：⚠ daemon 作业状态 ＋ omlx 自己的启动痕迹 ＋ 哨兵痕迹 ＋ 哨兵观测日志
# ⚠ **只读**：⚠ 全部是 launchctl print / grep / stat / wc ⇒ ⇒ 不改远端任何状态
echo "@@SUPERVISOR@@"
BOOT_EPOCH=$(sysctl -n kern.boottime 2>/dev/null | sed -E 's/^\{ sec = ([0-9]+).*/\1/')
BOOT_ISO=$(date -r "$BOOT_EPOCH" '+%F %T' 2>/dev/null)
echo "@@SUP_BOOT_ISO@@$BOOT_ISO"
DP=$(launchctl print system/com.local.work-agent.studio-omlx 2>/dev/null)
D_STATE=$(printf '%s' "$DP" | sed -n 's/^[[:space:]]*state = //p' | head -1)
D_RUNS=$(printf '%s' "$DP" | sed -n 's/^[[:space:]]*runs = //p' | head -1)
D_EXIT=$(printf '%s' "$DP" | sed -n 's/^[[:space:]]*last exit code = //p' | head -1)
D_PID=$(printf '%s' "$DP" | sed -n 's/^[[:space:]]*pid = //p' | head -1)
echo "@@SUP_DAEMON@@${D_STATE:-ABSENT}|${D_RUNS:--}|${D_EXIT:--}|${D_PID:--}"
MLXLOG="$HOME/Library/Logs/WorkAgent/mlx.log"
TRACE=$(grep -h -E "Application startup complete|Uvicorn running on" "$MLXLOG" 2>/dev/null | tail -1 | cut -c1-160 | tr -d '\r' | tr '|' '/')
echo "@@SUP_TRACE@@$TRACE"
STRACE=$(grep -h "Starting oMLX on" "$MLXLOG" 2>/dev/null | tail -1 | cut -c1-160 | tr -d '\r' | tr '|' '/')
echo "@@SUP_SENTINEL_TRACE@@$STRACE"
SLOG="$HOME/Library/Logs/WorkAgent/sentinel.log"
if [ -f "$SLOG" ]; then
  SSIZE=$(wc -c < "$SLOG" 2>/dev/null | tr -d ' ')
  SLAST=$(tail -1 "$SLOG" 2>/dev/null | cut -c1-200 | tr -d '\r' | tr '|' '/')
  echo "@@SUP_SENTINEL_LOG@@present|$SSIZE|$SLAST"
else
  echo "@@SUP_SENTINEL_LOG@@absent|0|-"
fi
AFTER=0
if [ -f "$MLXLOG" ]; then
  MMTIME=$(stat -f %m "$MLXLOG" 2>/dev/null)
  if [ -n "$MMTIME" ] && [ -n "$BOOT_EPOCH" ] && [ "$MMTIME" -gt "$BOOT_EPOCH" ]; then AFTER=1; fi
fi
echo "@@SUP_AFTER_BOOT@@$AFTER"
echo "@@SECRET_FILES@@"
for f in .omlx/admin_api_key .config/mihomo/config.yaml .config/code-server/config.yaml .config/clash.meta/webdav.creds .local/share/work-agent/node-id; do
  if [ -e "$HOME/$f" ]; then
    mode=$(ls -ld "$HOME/$f" 2>/dev/null | awk '{print $1}')
    size=$(wc -c < "$HOME/$f" 2>/dev/null | tr -d ' ')
    echo "@@SECRET@@$f|present|$mode|$size"
  else
    echo "@@SECRET@@$f|absent|-|-"
  fi
done
echo "@@DONE@@"
'''

#: ⚠ **块标签**（⚠ 标签之后的原始行属于这个块 ⇒ ⇒ 解析不靠行序、靠标签）
_BLOCK_KEYS = ('LISTEN', 'PLISTS', 'CRON', 'LAUNCHD_THIRD_PARTY')


def _parse_listen(value):
    """⚠ **一行监听记录 ⇒ (bind, port)**（⚠ 解析不出来就返回 None ⇒ 不许瞎猜）。

    ⚠ **形态**（⚠ macOS 的 `netstat -an -p tcp`）：⚠ `<proto> <rq> <sq> <local> <foreign> <state>`
    ⇒ ⇒ **本地地址那一列是「地址.端口」合在一起的**（⚠ 例：`*.8000` / `127.0.0.1.3437`）
    ⇒ ⇒ **⚠ 按【最后一个点】切**（⚠ 不是第一个 —— ⚠ IPv4 地址里也有点）
    """
    text = (value or '').strip()
    if not text:
        return None
    address, _, port_text = text.rpartition('.')
    if not address or not port_text:
        return None
    try:
        return address, int(port_text)
    except (TypeError, ValueError):
        return None


def parse_host_output(text):
    """⚠ **把远端输出解析成结构** ⇒ **纯函数**（⚠ 不碰网络 ⇒ 好测）。

    ⚠⚠⚥ **⚠ 解析不出来的东西一律【留空】，不许猜**（⚠ §5.60 的三态不许折）。
    """
    facts = {
        'identity': {},
        'listening': [],
        'launchd': {},
        'crontab': [],
        'repos': {},
        'credential_files': {},
        'supervisor': {},
        'state': 'READ',
        'detail': '',
    }
    if not text:
        facts['state'] = 'UNREADABLE'
        facts['detail'] = '远端输出为空'
        return facts
    listen_lines = []
    block = None            # ⚠ 当前块标签（⚠ 原始行归它）
    block_lines = {}        # ⚠ 块 → 行列表
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('@@'):
            body = line[2:]
            key, _, value = body.partition('@@')
            key = key.strip()
            value = value.strip()
            block = key if key in _BLOCK_KEYS else None
            if block is not None:
                block_lines.setdefault(block, [])
            if key == 'HOSTNAME':
                facts['identity']['hostname'] = value
            elif key == 'OS':
                facts['identity']['os'] = value
            elif key == 'MODEL':
                facts['identity']['model'] = value
            elif key == 'MEM':
                facts['identity']['memory_bytes'] = value
            elif key == 'UPTIME':
                facts['identity']['boot_time'] = value
            elif key == 'IOUUID':
                facts['identity']['io_platform_uuid'] = value
            elif key == 'TS':
                facts['identity']['addresses'] = [a for a in value.split() if a]
            elif key == 'LAUNCHD_COUNT':
                facts['launchd']['total'] = value
            elif key == 'REPO':
                parts = value.split('|')
                if len(parts) == 3:
                    facts['repos'][parts[0]] = {'head': parts[1], 'dirty': parts[2]}
            elif key == 'SECRET':
                parts = value.split('|')
                if len(parts) == 4:
                    facts['credential_files'][parts[0]] = {
                        'state': parts[1], 'mode': parts[2], 'size': parts[3]}
            elif key == 'SUP_BOOT_ISO':
                facts['supervisor']['boot_iso'] = value
            elif key == 'SUP_DAEMON':
                # ⚠⚠⚥ **四态**：⚠ 读不到 ⇒ ⇒ 【留空/标 ABSENT】⇒ ⇒ **不许当成「没有监管者」的证据**
                parts = value.split('|')
                if len(parts) == 4:
                    facts['supervisor']['daemon'] = {
                        'state': parts[0], 'runs': parts[1],
                        'last_exit': parts[2], 'pid': parts[3]}
                else:
                    facts['supervisor']['daemon'] = {
                        'state': 'UNREADABLE', 'runs': '', 'last_exit': '', 'pid': ''}
            elif key == 'SUP_TRACE':
                facts['supervisor']['mlx_trace'] = value
            elif key == 'SUP_SENTINEL_TRACE':
                facts['supervisor']['sentinel_trace'] = value
            elif key == 'SUP_SENTINEL_LOG':
                parts = value.split('|', 2)
                if len(parts) == 3:
                    facts['supervisor']['sentinel_log'] = {
                        'state': parts[0], 'size': parts[1], 'last_line': parts[2]}
                else:
                    facts['supervisor']['sentinel_log'] = {
                        'state': 'UNREADABLE', 'size': '', 'last_line': ''}
            elif key == 'SUP_AFTER_BOOT':
                # ⚠ **只在读到明确的 0/1 时才给布尔值**（⚠ 空 ⇒ ⇒ 不可判 ⇒ 不许填 False）
                if value == '1':
                    facts['supervisor']['mlx_log_written_after_boot'] = True
                elif value == '0':
                    facts['supervisor']['mlx_log_written_after_boot'] = False
                else:
                    facts['supervisor']['mlx_log_written_after_boot'] = None
            elif key == 'DONE':
                facts['detail'] = '远端脚本跑完了'
            continue
        # ⚠⚠⚥ **⚠ 原始行 ⇒ 归当前块**（⚠ 没有块的原始行 ⇒ **丢掉**）
        #   ⚠ **不靠行序**（⚠ 靠标签）⇒ ⇒ **远端输出顺序变了也照样解析得对**
        if block is None:
            continue
        block_lines.setdefault(block, []).append(line)
    facts['launchd']['third_party'] = block_lines.get('LAUNCHD_THIRD_PARTY', [])
    facts['launchd']['plist_names'] = block_lines.get('PLISTS', [])
    facts['crontab'] = block_lines.get('CRON', [])
    for address_text in block_lines.get('LISTEN', []):
        parsed = _parse_listen(address_text)
        if parsed is None:
            continue
        address, port = parsed
        facts['listening'].append({'bind': address, 'port': port})
    facts['listening'].sort(key=lambda item: item['port'])
    if not facts['detail']:
        facts['detail'] = '远端脚本没有报完成标记（⚠ 可能被中途截断）'
    return facts


def collect_host(host, timeout=25, runner=None):
    """⚠ **采一台机** ⇒ **结果字典**。

    ⚠⚠⚥⚠▣ **⚠ 不可达不许折成「没有」**：
      ⚠ 连不上 ⇒ `state='UNREACHABLE'` ＋ **空的其余部分** ⇒ ⇒ **不许说「它没有这些服务」**
    """
    run = runner or _default_runner
    # ⚠⚠⚥⚠▣ **⚠⚠⚥ 远端解释器【必须是 `sh`】—— 不许换 bash（2026-11-09 实测的假阴性）** ——
    # ⚠ **实测（mini + 两台 studio 三机全中）**：⚠ **父进程是 bash 时，macOS 的
    # `netstat -an -p tcp` 会【静默返回空的 TCP 表】**（⚠ 表头照打、stderr 照空、退出码 0
    # ⇒ ⇒ **一个字节的报错都没有**）⇒ ⇒ **端口面直接读成「0 个端口在听」**
    # ⇒ ⇒ **而 `sh` / `zsh` 跑同一条命令 ⇒ 90+ 行**（⚠ `sh -s` 90 · ⚠ `zsh -c` 90 · ⚠ `bash -c` 0 · ⚠ `bash -lc` 0）
    # ⚠⇒⇒ **这不是「服务没跑」，是【读不出来】**（⚠ 四态：⚠ 读不到 ≠ 没有）⇒ ⇒ **凡是靠 bash 跑 netstat 的探针都在报假阴性**。
    # ⚠ **为什么仓内没事**：⚠ 本脚本用 `sh -s` ⇒ ⇒ **这条链路的端口面是真的**；
    # ⚠ **但也正因为它没事 ⇒ ⇒ 它【看不出自己差点瞎了】** ⇒ ⇒ **必须把这条钉死成合同**（⚠ 见
    # `tests/test_studio_facts_collect.py::RemoteShellChoiceContract`）。
    # ⚠ **判据**：⚠ 远端脚本里【任何一个】用到 netstat/端口面的调用 ⇒ ⇒ 解释器不许是 bash。
    argv = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
            host, 'sh', '-s']
    # ⚠ **脚本走 stdin**（⚠ 不进 argv ⇒ 不会出现在任何进程的命令行里）
    outcome = run(argv, input=REMOTE_SCRIPT, timeout=timeout)
    status = outcome.get('status')
    if status != _br.STATUS_OK:
        return {'state': 'UNREACHABLE',
                'detail': 'SSH 不可达或超时（status=%s）' % status,
                'identity': {}, 'listening': [], 'launchd': {},
                'crontab': [], 'repos': {}, 'credential_files': {},
                'supervisor': {}}
    if not outcome.get('ran'):
        return {'state': 'UNREACHABLE', 'detail': 'SSH 没有真的跑起来',
                'identity': {}, 'listening': [], 'launchd': {},
                'crontab': [], 'repos': {}, 'credential_files': {},
                'supervisor': {}}
    facts = parse_host_output(outcome.get('stdout') or '')
    if not facts.get('identity', {}).get('hostname'):
        facts['state'] = 'UNREADABLE'
        facts['detail'] = 'SSH 跑通了但没读到身份（⚠ 不可判 ≠ 没有）'
    return facts


def _default_runner(argv, input=None, timeout=None):
    """⚠ **默认的 SSH 跑法**（⚠ 有界 ⇒ 挂住也不拖死巡检）。"""
    return _br.run_bounded(argv, timeout=timeout or 25, input=input)


def collect(hosts=DEFAULT_HOSTS, timeout=25, runner=None):
    """⚠ **采多台机** ⇒ **读数包**。"""
    hosts_payload = {}
    for host in hosts:
        try:
            hosts_payload[host] = collect_host(host, timeout=timeout, runner=runner)
        except Exception as exc:  # ⚠ 一台机出问题不许拖垮其余的
            hosts_payload[host] = {
                'state': 'UNREACHABLE',
                'detail': '采集异常：%s' % type(exc).__name__,
                'identity': {}, 'listening': [], 'launchd': {},
                'crontab': [], 'repos': {}, 'credential_files': {},
                'supervisor': {}}
    reachable = sum(1 for v in hosts_payload.values() if v.get('state') == 'READ')
    return {
        'schema': 'work-agent.studio-facts/v1',
        'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'hosts': hosts_payload,
        'summary': {'requested': len(hosts_payload), 'reachable': reachable,
                    'unreachable': len(hosts_payload) - reachable},
        'credential_policy': '只采存在性/权限/大小 ⇒ 永不回显任何凭据值',
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', action='append', dest='hosts',
                        help='要采的机（可重复；默认两台 studio）')
    parser.add_argument('--timeout', type=int, default=25)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    payload = collect(tuple(args.hosts) if args.hosts else DEFAULT_HOSTS,
                      timeout=args.timeout)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for host, facts in sorted(payload['hosts'].items()):
            print('%-18s %-12s %s' % (host, facts.get('state'), facts.get('detail', '')))
    # ⚠ **退出码恒 0**（⚠ 判定在 payload 里 ⇒ 不许用退出码表达「探到了什么」）
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
