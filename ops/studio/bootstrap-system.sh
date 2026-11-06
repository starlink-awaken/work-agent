#!/bin/bash
# 仅由 Studio 本机的 macOS 管理员认证执行；不配置免密 sudo。
set -euo pipefail
[[ ${EUID} -eq 0 ]] || { echo '需要通过 macOS 管理员认证运行'; exit 1; }
[[ $(/usr/sbin/sysctl -n hw.model) == Mac17,14 ]] || { echo '目标机型不符，停止'; exit 1; }
[[ $(/usr/bin/id -u xiamingxing) == 501 ]] || { echo '目标用户不符，停止'; exit 1; }
target_home=/Users/xiamingxing
stamp=$(/bin/date +%Y%m%d-%H%M%S)
backup_dir="$target_home/Library/Application Support/WorkAgent/backups/$stamp"
/usr/bin/install -d -m 700 -o xiamingxing -g staff "$backup_dir"
/usr/bin/pmset -g custom > "$backup_dir/pmset-before.txt"
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate > "$backup_dir/firewall-before.txt"
/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode >> "$backup_dir/firewall-before.txt"
/usr/sbin/systemsetup -gettimezone > "$backup_dir/timezone-before.txt"
/usr/sbin/chown xiamingxing:staff "$backup_dir"/*

# 防火墙允许当前 SSH 系统服务，然后启用；保留 FileVault、SIP 和 Gatekeeper。
/usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/libexec/sshd-keygen-wrapper
/usr/libexec/ApplicationFirewall/socketfilterfw --unblockapp /usr/libexec/sshd-keygen-wrapper
/usr/libexec/ApplicationFirewall/socketfilterfw --setallowsigned on
/usr/libexec/ApplicationFirewall/socketfilterfw --setallowsignedapp on
/usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate on
/usr/libexec/ApplicationFirewall/socketfilterfw --setstealthmode on
/usr/bin/pmset -a sleep 0 autorestart 1
/usr/sbin/systemsetup -settimezone Asia/Shanghai

if ! /usr/bin/xcode-select -p >/dev/null 2>&1; then
  /usr/bin/touch /tmp/.com.apple.dt.CommandLineTools.installondemand.in-progress
  clt_label=$(/usr/sbin/softwareupdate --list 2>&1 | grep -i "Label: Command Line Tools" | sed 's/^[ *]*Label: //' | head -n 1)
  if [[ -n "$clt_label" ]]; then
    /usr/sbin/softwareupdate --install "$clt_label"
  else
    /usr/sbin/softwareupdate --install 'Command Line Tools for Xcode 27.0-27.0' || /usr/bin/xcode-select --install
  fi
fi
/usr/bin/xcode-select -p
/usr/bin/xcrun --find clang

# 标准 Apple Silicon Homebrew 前缀，软件安装由普通用户继续。
if [[ ! -e /opt/homebrew ]]; then
  /usr/bin/install -d -m 775 -o xiamingxing -g admin /opt/homebrew
fi
[[ $(/usr/bin/stat -f %Su /opt/homebrew) == xiamingxing ]] || { echo 'Homebrew 目录属主不符'; exit 1; }
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
/usr/bin/pmset -g custom
echo "SYSTEM_BOOTSTRAP_OK backups=$backup_dir"
