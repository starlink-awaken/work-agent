#!/usr/bin/env python3
"""Offline checks for the Mac03 apply-path generation gate."""
from __future__ import annotations

import os
import re
import subprocess
import unittest
from pathlib import Path

CANDIDATE = Path.home() / ".local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh"


def function_source(name: str) -> str:
    source = CANDIDATE.read_text()
    match = re.search(rf"(?ms)^{re.escape(name)}\(\) \{{\n.*?^\}}\n", source)
    if not match:
        raise AssertionError(f"{name}() not found")
    body = match.group(0)
    for old, new in (
        ("/bin/launchctl", "launchctl_cmd"),
        ("/usr/bin/printf", "printf_cmd"),
        ("/usr/bin/grep", "grep_cmd"),
        ("/usr/bin/sed", "sed_cmd"),
        ("/usr/bin/head", "head_cmd"),
        ("/bin/kill", "kill_cmd"),
        ("/bin/ps", "ps_cmd"),
        ("/usr/bin/pgrep", "pgrep_cmd"),
        ("/opt/homebrew/bin/tailscale ", "tailscale_cmd "),
        ("/usr/bin/python3", "python_cmd"),
    ):
        body = body.replace(old, new)
    return body


def run_gate(*, current_pid: str, old_pid: str, online: bool, extra_pid: str = "") -> subprocess.CompletedProcess[str]:
    shell = r'''#!/bin/bash
set -euo pipefail
label=system/com.tailscale.tailscaled
VERIFIED_PID=''
CURRENT_PID=${CURRENT_PID_VALUE}
ONLINE=${ONLINE_VALUE}
EXTRA_PID=${EXTRA_PID_VALUE}
launchctl_cmd(){ printf 'state = running\npid = %s\nprogram = /opt/homebrew/bin/tailscaled\n/var/run/tailscale.brew.sock\n' "$CURRENT_PID"; }
printf_cmd(){ /usr/bin/printf "$@"; }
grep_cmd(){ /usr/bin/grep "$@"; }
sed_cmd(){ /usr/bin/sed "$@"; }
head_cmd(){ /usr/bin/head "$@"; }
kill_cmd(){ [[ "$2" == "$CURRENT_PID" ]]; }
ps_cmd(){ [[ "$2" == "$CURRENT_PID" ]] && echo '/opt/homebrew/bin/tailscaled --new'; }
pgrep_cmd(){ echo "$CURRENT_PID"; [[ -z "$EXTRA_PID" ]] || echo "$EXTRA_PID"; }
tailscale_cmd(){ [[ "$ONLINE" == 1 ]] && echo '{"BackendState":"Running","Self":{"Online":true}}' || echo '{"BackendState":"NeedsLogin","Self":{"Online":false}}'; }
python_cmd(){ local line; while IFS= read -r line; do :; done; [[ "$ONLINE" == 1 ]]; }
'''
    shell += function_source("verify_running_generation")
    shell += function_source("apply_success_gate")
    shell += 'if apply_success_gate "' + old_pid + '"; then echo GATE_PASS; else rc=$?; echo "GATE_FAIL=$rc"; fi\n'
    env = os.environ.copy()
    env.update({
        "CURRENT_PID_VALUE": current_pid,
        "ONLINE_VALUE": "1" if online else "0",
        "EXTRA_PID_VALUE": extra_pid,
    })
    return subprocess.run(["/bin/bash", "-c", shell], text=True, capture_output=True, env=env, check=False)


class ApplyGenerationGate(unittest.TestCase):
    def test_old_online_socket_cannot_claim_apply_success(self) -> None:
        result = run_gate(current_pid="501", old_pid="501", online=True)
        self.assertIn("GATE_FAIL=1", result.stdout)
        self.assertNotIn("TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED", result.stdout)

    def test_new_process_and_online_tailnet_pass(self) -> None:
        result = run_gate(current_pid="502", old_pid="501", online=True)
        self.assertIn("GATE_PASS", result.stdout)
        self.assertIn("TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED pid=502", result.stdout)

    def test_orphan_old_process_blocks_new_generation(self) -> None:
        result = run_gate(current_pid="502", old_pid="501", online=True, extra_pid="501")
        self.assertIn("GATE_FAIL=1", result.stdout)
        self.assertNotIn("TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED", result.stdout)

    def test_new_process_without_online_tailnet_is_not_success(self) -> None:
        result = run_gate(current_pid="502", old_pid="501", online=False)
        self.assertIn("GATE_FAIL=2", result.stdout)
        self.assertNotIn("TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED", result.stdout)

    def test_actual_apply_loop_uses_gate_before_clearing_rollback_flag(self) -> None:
        source = CANDIDATE.read_text()
        gate = source.index('if apply_success_gate "$initial_pid"; then')
        clear_rollback = source.index('changed=0', gate)
        self.assertLess(gate, clear_rollback)
        self.assertIn('initial_pid=$CAPTURED_PID', source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
