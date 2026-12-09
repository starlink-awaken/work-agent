#!/usr/bin/env python3
"""Offline tests for Mac03 rollback generation proof and EXIT status."""
from __future__ import annotations

import os
import re
import subprocess
import unittest
from pathlib import Path

CANDIDATE = Path.home() / ".local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh"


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
    ):
        body = body.replace(old, new)
    return body


def run_exit(*, initial_loaded: bool, bootout_fail: bool, bootstrap_fail: bool, tailnet_online: bool) -> subprocess.CompletedProcess[str]:
    shell = r'''#!/bin/bash
set -euo pipefail
backup_dir=/fixture/backup
plist=/fixture/com.tailscale.tailscaled.plist
label=system/com.tailscale.tailscaled
changed=1
tmp=/fixture/nonexistent.tmp
LOADED=${INITIAL_LOADED}
ditto_cmd(){ return 0; }
plutil_cmd(){ return 0; }
cmp_cmd(){ return 0; }
launchctl_cmd(){
  case "$1" in
    print)
      if [[ "$LOADED" == 1 ]]; then
        printf 'state = running\nprogram = /opt/homebrew/bin/tailscaled\n'
        return 0
      fi
      echo 'Could not find service "system/com.tailscale.tailscaled"' >&2
      return 113
      ;;
    bootout)
      if [[ "${BOOTOUT_FAIL}" == 1 ]]; then return 5; fi
      LOADED=0
      return 0
      ;;
    bootstrap)
      if [[ "${BOOTSTRAP_FAIL}" == 1 ]]; then return 5; fi
      LOADED=1
      return 0
      ;;
  esac
  return 9
}
tailscale_cmd(){
  if [[ "${TAILNET_ONLINE}" == 1 ]]; then echo '{"BackendState":"Running","Self":{"Online":true}}';
  else echo '{"BackendState":"NeedsLogin","Self":{"Online":false}}'; fi
}
python_cmd(){
  local line
  while IFS= read -r line; do :; done
  [[ "${TAILNET_ONLINE}" == 1 ]]
}
'''
    shell += function_source("restore") + function_source("on_exit")
    shell += "trap on_exit EXIT\nexit 23\n"
    env = os.environ.copy()
    env.update({
        "INITIAL_LOADED": "1" if initial_loaded else "0",
        "BOOTOUT_FAIL": "1" if bootout_fail else "0",
        "BOOTSTRAP_FAIL": "1" if bootstrap_fail else "0",
        "TAILNET_ONLINE": "1" if tailnet_online else "0",
    })
    return subprocess.run(["/bin/bash", "-c", shell], text=True, capture_output=True, env=env, check=False)


class RollbackContract(unittest.TestCase):
    def test_original_errexit_suppression_is_reproducible(self) -> None:
        result = subprocess.run(
            ["/bin/bash", "-c", "set -e; restore(){ false; echo TAILSCALE_CONFIG_ROLLED_BACK; }; if restore; then echo BUG_FALSE_SUCCESS; fi"],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("BUG_FALSE_SUCCESS", result.stdout)

    def test_bootout_failure_with_old_online_daemon_fails_closed(self) -> None:
        result = run_exit(initial_loaded=True, bootout_fail=True, bootstrap_fail=True, tailnet_online=True)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_OLD_LAUNCHD_GENERATION_STILL_LOADED", result.stdout)
        self.assertIn("ROLLBACK_REQUIRES_LOCAL_RECOVERY", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_bootstrap_failure_returns_distinct_recovery_status(self) -> None:
        result = run_exit(initial_loaded=True, bootout_fail=False, bootstrap_fail=True, tailnet_online=False)
        self.assertEqual(result.returncode, 70)
        self.assertIn("ROLLBACK_BOOTSTRAP_FAILED exit=5", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_tailnet_failure_after_reloaded_launchd_is_distinct(self) -> None:
        result = run_exit(initial_loaded=True, bootout_fail=False, bootstrap_fail=False, tailnet_online=False)
        self.assertEqual(result.returncode, 72)
        self.assertIn("ROLLBACK_LAUNCHD_RELOADED_TAILNET_UNVERIFIED", result.stdout)
        self.assertNotIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)

    def test_full_exit_trap_proves_reloaded_generation_and_preserves_primary_rc(self) -> None:
        result = run_exit(initial_loaded=True, bootout_fail=False, bootstrap_fail=False, tailnet_online=True)
        self.assertEqual(result.returncode, 23)
        self.assertIn("TAILSCALE_ROLLBACK_VERIFIED", result.stdout)
        self.assertIn("ROLLBACK_COMPLETE primary_exit=23", result.stdout)

    def test_unexpected_print_error_is_not_treated_as_unloaded(self) -> None:
        source = function_source("restore")
        self.assertIn("ROLLBACK_LAUNCHD_STATE_UNKNOWN", source)
        self.assertIn("Could not find service", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
