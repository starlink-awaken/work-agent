#!/bin/bash
# Tailscale 的官方已签名 PKG 需要 macOS 管理员安装。
set -euo pipefail
[[ ${EUID} -eq 0 ]] || { echo '需要 macOS 管理员认证'; exit 1; }
[[ $(/usr/sbin/sysctl -n hw.model) == Mac17,14 ]] || exit 1
package=/Users/xiamingxing/Library/Caches/Homebrew/downloads/db0f020883fadc23f920c143b12ba2e10447fc0705f133eb992e2ba69f9b57db--Tailscale-1.104.1-macos.pkg
expected=67ec55f18ee2afac0a8fb57f7811977f4ad6df1debd4a187fa0db3dbb5d401d5
[[ -f $package ]] || { echo '已核验的安装包不存在'; exit 1; }
actual=$(/usr/bin/shasum -a 256 "$package")
[[ ${actual%% *} == "$expected" ]] || { echo '安装包摘要不符'; exit 1; }
/usr/sbin/pkgutil --check-signature "$package"
/usr/sbin/installer -pkg "$package" -target /
echo 'TAILSCALE_PACKAGE_INSTALLED: 后续本机系统扩展许可与账号登录由 macOS 界面完成'
