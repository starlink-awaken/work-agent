#!/usr/bin/env bash
# User must have explicit workplace permission. No service changes, no scans.
set -u
printf '=== OS ===\n'; cat /etc/os-release
printf '=== ARCH ===\n'; uname -m
printf '=== CPU ===\n'; command -v lscpu >/dev/null && lscpu | head -24 || true
printf '=== RAM ===\n'; free -h
printf '=== ROOT DISK SPACE ===\n'; df -h /
printf '=== TOOL VERSIONS ===\n'; python3 --version 2>/dev/null || true; node --version 2>/dev/null || true; docker --version 2>/dev/null || true
printf '\n[NOTE] No remote connection, privilege change or package installation is performed.\n'
