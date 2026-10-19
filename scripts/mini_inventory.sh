#!/bin/bash
# 在目标 Mac mini 上执行（macOS），输出只读盘点信息
echo "### $(hostname)"
system_profiler SPHardwareDataType 2>/dev/null | grep -E "Model Name|Model Identifier|Chip|Processor|Cores|Memory|Serial"
sw_vers | tr '\n' ' '; echo
diskutil list | grep -E "^/dev|TOKEN" | head -6
df -h / | tail -1
echo "SSH_READY: $(systemsetup -getremotelogin 2>/dev/null || echo unknown)"
