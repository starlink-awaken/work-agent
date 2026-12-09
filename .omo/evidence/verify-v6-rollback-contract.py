#!/usr/bin/env python3
"""Offline tests for Mac03 daemon process-generation rollback proof."""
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
        ("/usr/bin/ditto", "ditto_cmd"),
        ("/usr/bin/plutil", "plutil_cmd"),
        ("/usr/bin/cmp", "cmp_cmd"),
        ("/bin/launchctl", "launchctl_cmd"),
        ("/opt/homebrew/bin/tailscale ", "tailscale_cmd "),
        ("/usr/bin/python3", "python_cmd"),
        ("/usr/bin/pgrep", "pgrep_cmd"),
        ("/bin/ps", "ps_cmd"),
        ("/bin/kill", "kill_cmd"),
        ("/bin/sleep", "sleep_cmd"),
    ):
        body = body.replace(old, new)
    return body


def run_exit(*, initial_loaded: bool, bootout_fail: bool = False, bootstrap_fail: bool = False,
             tailnet_online: bool = True, print_unknown: bool = False,
             orphan_pid: str = "", old_survives_bootout: bool = False,
             new_pid: str = "502") -> subprocess.CompletedProcess[str]:
    shell = r'''#!/bin/bash
set -euo pipefail
backup_dir=/fixture/backup
plist=/fixture/com.tailscale.tailscaled.plist
label=system/com.tailscale.tailscaled
changed=1
tmp=/fixture/nonexistent.tmp
OLD_PID=501
NEW_PID=${NEW_PID_VALUE}
LOADED=${INITIAL_LOADED}
CURRENT_PID=''
OLD_RUNNING=${INITIAL_LOADED}
[[ "$LOADED" == 1 ]] && CURRENT_PID="$OLD_PID"
BOOTSTRAP_CALLED=0
ditto_cmd(){ return 0; }
plutil_cmd(){ return 0; }
cmp_cmd(){ return 0; }
launchctl_cmd(){
  case "$1" in
    print)
      if [[ "${PRINT_UNKNOWN}" == 1 ]]; then echo 'launchctl I/O error'; return 5; fi
      if [[ "$LOADED" == 1 ]]; then
        printf 'state = running\npid = %s\nprogram = /opt/homebrew/bin/tailscaled\n/var/run/tailscale.brew.sock\n' "$CURRENT_PID"
        return 0
      fi
      echo 'Could not find service "system/com.tailscale.tailscaled"' >&2
      return 113
      ;;
    bootout)
      if [[ "${BOOTOUT_FAIL}" == 1 ]]; then return 5; fi
      LOADED=0
      CURRENT_PID=''
      if [[ "${OLD_SURVIVES_BOOTOUT}" != 1 ]]; then OLD_RUNNING=0; fi
      return 0
      ;;
    bootstrap)
      BOOTSTRAP_CALLED=1
      if [[ "${BOOTSTRAP_FAIL}" == 1 ]]; then return 5; fi
      LOADED=1
      CURRENT_PID="$NEW_PID"
      return 0
      ;;
  esac
  return 9
}
pgrep_cmd(){
  if [[ "$LOADED" == 1 ]]; then echo "$CURRENT_PID"; return 0; fi
  if [[ "$OLD_RUNNING" == 1 ]]; then echo "$OLD_PID"; return 0; fi
  if [[ -n "${ORPHAN_PID}" ]]; then echo "$ORPHAN_PID"; return 0; fi
  return 1
}
kill_cmd(){
  if [[ "$2" == "$OLD_PID" && "$OLD_RUNNING" == 1 ]]; then return 0; fi
  if [[ "$2" == "$CURRENT_PID" && "$LOADED" == 1 ]]; then return 0; fi
  return 1
}
ps_cmd(){
  if [[ "$2" == "$OLD_PID" && "$OLD_RUNNING" == 1 ]]; then echo '/opt/homebrew/bin/tailscaled --old'; return 0; fi
  if [[ "$2" == "$CURRENT_PID" && "$LOADED" == 1 ]]; then echo '/opt/homebrew/bin/tailscaled --new'; return 0; fi
  return 1
}
sleep_cmd(){ :; }
tailscale_cmd(){
  if [[ "${TAILNET_ONLINE}" == 1 ]]; then echo '{"BackendState":"Running","Self":{"Online":true}}';
  else echo '{"BackendState":"NeedsLogin","Self":{"Online":false}}'; fi
}
python_cmd(){ local line; while IFS= read -r line; do :; done; [[ "${TAILNET_ONLINE}" == 1 ]]; }
'''
    shell += function_source("verify_running_generation")
    shell += function_source("restore") + function_source("on_exit")
    shell += "trap on_exit EXIT\nexit 23\n"
    env = os.environ.copy()
    env.update({
        "INITIAL_LOADED": "1" if initial_loaded else "0",
        "BOOTOUT_FAIL": "1" if bootout_fail else "0",
        "BOOTSTRAP_FAIL": "1" if bootstrap_fail else "0",
        "TAILNET_ONLINE": "1" if tailnet_online else "0",
        "PRINT_UNKNOWN": "1" if print_unknown else "0",
        "ORPHAN_PID": orphan_pid,
        "OLD_SURVIVES_BOOTOUT": "1" if old_survives_bootout else "0",
        "NEW_PID_VALUE": new_pid,
    })
    return subprocess.run(["/bin/bash", "-c", shell], text=True, capture_output=True, env=env, check=False)


class RollbackContract(unittest.TestCase):
    def test_bootout_failure_with_old_online_daemon_fails_closed(self) -> None:
        result = run_exit(initial_loaded=True, bootout_fail=True, bootstrap_fail=True)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_OLD_LAUNCHD_GENERATION_STILL_LOADED", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_orphan_process_when_launchd_is_unloaded_blocks_bootstrap(self) -> None:
        result = run_exit(initial_loaded=False, orphan_pid="490")
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_UNOWNED_TAILSCALED_PRESENT pid=490", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_old_process_must_exit_after_bootout(self) -> None:
        result = run_exit(initial_loaded=True, old_survives_bootout=True)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_OLD_PROCESS_STILL_RUNNING pid=501", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_unexpected_launchctl_print_error_is_not_unloaded(self) -> None:
        result = run_exit(initial_loaded=False, print_unknown=True)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_LAUNCHD_STATE_UNKNOWN", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_bootstrap_failure_returns_recovery_failure_code(self) -> None:
        result = run_exit(initial_loaded=True, bootstrap_fail=True)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_BOOTSTRAP_FAILED exit=5", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_tailnet_failure_after_new_pid_is_distinct(self) -> None:
        result = run_exit(initial_loaded=True, tailnet_online=False)
        self.assertEqual(result.returncode, 72)
        self.assertIn("ROLLBACK_RELOADED_PROCESS_TAILNET_UNVERIFIED pid=502", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_full_exit_trap_requires_new_pid_and_preserves_primary_rc(self) -> None:
        result = run_exit(initial_loaded=True)
        self.assertEqual(result.returncode, 23)
        self.assertIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)
        self.assertIn("old_pid=501 new_pid=502 generation=reloaded", result.stdout)
        self.assertIn("ROLLBACK_COMPLETE primary_exit=23", result.stdout)

    def test_unloaded_launchd_can_start_cleanly(self) -> None:
        result = run_exit(initial_loaded=False)
        self.assertEqual(result.returncode, 23)
        self.assertIn("old_pid=none new_pid=502 generation=reloaded", result.stdout)

    def test_pid_must_change(self) -> None:
        result = run_exit(initial_loaded=True, new_pid="501")
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_RELOADED_GENERATION_UNVERIFIED", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
