#!/usr/bin/env bash
# Mac node inventory only. No scans, no changes, no user file reads.
set -u
printf '=== system / architecture ===\n'; sw_vers; uname -m
printf '=== host hardware (basic) ===\n'; sysctl -n machdep.cpu.brand_string 2>/dev/null || true
printf '=== RAM bytes ===\n'; sysctl -n hw.memsize
printf '=== network interfaces (names only) ===\n'; networksetup -listallhardwareports
printf '=== disks (summary) ===\n'; diskutil list
printf '\n[NOTE] Sanitize account names, volume names and other personal data before sharing.\n'
