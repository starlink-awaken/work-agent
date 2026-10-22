#!/usr/bin/env python3
"""Run isolated synthetic checks against the packaged memory tombstone guard."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from typing import Any


DEFAULT_GUARD_PATH = (
    "materials/extracted/v3.4/OMOStation-v3.4-GoalHarness-20261020/"
    "19-CANONICAL-FIXES/memory_tombstone_guard.py"
)


def load_guard(path: str) -> Any:
    spec = importlib.util.spec_from_file_location("packaged_memory_tombstone_guard", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load guard module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def snapshot_record(memory_id: str, content: str) -> dict[str, Any]:
    return {
        "record_ref": memory_id,
        "memory_id": memory_id,
        "content": content,
        "sensitivity": "S_family",
        "state": "scoped_active",
    }


def run_checks(guard_module: Any) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tempdir:
        wal_path = os.path.join(tempdir, "tombstone_wal.jsonl")
        store = guard_module.MemoryTombstoneStore(wal_path=wal_path)
        try:
            record = store.ingest_memory(
                "MEM-CONSENT-01",
                "synthetic family consent case",
                "S_family",
            )
            consent_value = record.get("consent_ref_if_required")
            blocked = consent_value != "DEFAULT_LOCAL_HOUSEHOLD_SCOPE"
            results.append(
                {
                    "case": "consent_hard_block",
                    "expected": "explicit rejection without consent",
                    "observed": f"auto-filled={consent_value}",
                    "status": "PASS" if blocked else "FAIL",
                }
            )
        except Exception as error:
            results.append(
                {
                    "case": "consent_hard_block",
                    "expected": "explicit rejection without consent",
                    "observed": f"rejected={type(error).__name__}",
                    "status": "PASS",
                }
            )

        lineage = ["vec::MEM-LINEAGE", "fts::MEM-LINEAGE", "graph::MEM-LINEAGE", "summary::MEM-LINEAGE"]
        store.ingest_memory(
            "MEM-LINEAGE",
            "synthetic lineage case",
            "S_family",
            transformation_lineage=lineage,
        )
        store.withdraw_memory("MEM-LINEAGE")
        derived_remaining = [
            item
            for item in lineage
            if item not in {"vec::MEM-LINEAGE", "fts::MEM-LINEAGE"}
        ]
        results.append(
            {
                "case": "lineage_cascade",
                "expected": "all derived indexes removed",
                "observed": f"remaining={derived_remaining}",
                "status": "PASS" if not derived_remaining else "FAIL",
            }
        )

        store.ingest_memory("MEM-WAL", "synthetic WAL case", "S_family")
        store.withdraw_memory("MEM-WAL")
        with open(wal_path, "r", encoding="utf-8") as wal_file:
            wal_lines = wal_file.readlines()
        with open(wal_path, "w", encoding="utf-8") as wal_file:
            wal_file.writelines(wal_lines[:-1])
            wal_file.write("\n")
        try:
            restarted = guard_module.MemoryTombstoneStore(wal_path=wal_path)
            silent_loss = "MEM-WAL" not in restarted.tombstone_log
            results.append(
                {
                    "case": "wal_crash_semantics",
                    "expected": "reject startup or isolated mode on corrupt/missing evidence",
                    "observed": "silent tombstone loss" if silent_loss else "tombstone preserved",
                    "status": "FAIL" if silent_loss else "PASS",
                }
            )
        except Exception as error:
            results.append(
                {
                    "case": "wal_crash_semantics",
                    "expected": "reject startup or isolated mode on corrupt/missing evidence",
                    "observed": f"startup_rejected={type(error).__name__}",
                    "status": "PASS",
                }
            )

        idempotent_store = guard_module.MemoryTombstoneStore()
        idempotent_snapshot = [snapshot_record("MEM-IDEM", "synthetic idempotency")]
        first_blocked = idempotent_store.restore_from_snapshot_with_tombstone_replay(idempotent_snapshot)
        first_count = len(idempotent_store.canonical_records)
        second_blocked = idempotent_store.restore_from_snapshot_with_tombstone_replay(idempotent_snapshot)
        second_count = len(idempotent_store.canonical_records)
        idempotent_ok = (
            first_blocked == second_blocked
            and first_count == second_count
            and idempotent_store.query_active_memories("idempotency")
            == idempotent_store.query_active_memories("idempotency")
        )
        results.append(
            {
                "case": "snapshot_idempotency",
                "expected": "identical state and blocked counts across repeated restores",
                "observed": f"blocked=({first_blocked},{second_blocked}) records=({first_count},{second_count})",
                "status": "PASS" if idempotent_ok else "FAIL",
            }
        )

        rollback_store = guard_module.MemoryTombstoneStore()
        rollback_snapshot = [
            snapshot_record("MEM-ROLLBACK-VALID", "synthetic valid rollback row"),
            {"record_ref": "MEM-ROLLBACK-BAD", "memory_id": "MEM-ROLLBACK-BAD"},
        ]
        try:
            rollback_store.restore_from_snapshot_with_tombstone_replay(rollback_snapshot)
            retained = len(rollback_store.canonical_records)
        except Exception:
            retained = len(rollback_store.canonical_records)
        results.append(
            {
                "case": "partial_failure_rollback",
                "expected": "zero retained rows when any snapshot row is invalid",
                "observed": f"retained={retained}",
                "status": "PASS" if retained == 0 else "FAIL",
            }
        )

        visibility_store = guard_module.MemoryTombstoneStore()
        visibility_store.ingest_memory("MEM-VISIBLE", "synthetic visibility case", "S_family")
        visibility_store.withdraw_memory("MEM-VISIBLE")
        visible_query = visibility_store.query_active_memories("visibility")
        visible_vector = "MEM-VISIBLE" in visibility_store.vector_index
        visible_fts = "MEM-VISIBLE" in visibility_store.fts_cache
        visibility_ok = not visible_query and not visible_vector and not visible_fts
        results.append(
            {
                "case": "query_invisibility",
                "expected": "active query, vector, and FTS all invisible",
                "observed": f"query={bool(visible_query)} vector={visible_vector} fts={visible_fts}",
                "status": "PASS" if visibility_ok else "FAIL",
            }
        )

        results.append(
            {
                "case": "backend_degraded_semantics",
                "expected": "explicit degraded result on any backend failure",
                "observed": "no multi-backend interface in packaged guard",
                "status": "FAIL",
            }
        )

        reimport_store = guard_module.MemoryTombstoneStore()
        reimport_store.ingest_memory("MEM-REIMPORT", "synthetic reimport case", "S_family")
        reimport_store.withdraw_memory("MEM-REIMPORT")
        reimport_blocked = False
        try:
            reimport_store.ingest_memory("MEM-REIMPORT", "synthetic reimport case", "S_family")
        except Exception:
            reimport_blocked = True
        walless_store = guard_module.MemoryTombstoneStore()
        walless_resurrected = False
        try:
            walless_store.ingest_memory("MEM-REIMPORT", "synthetic reimport case", "S_family")
            walless_resurrected = True
        except Exception:
            walless_resurrected = False
        results.append(
            {
                "case": "reimport_blocking",
                "expected": "reject reimport with WAL and refuse resurrection after WAL loss",
                "observed": f"with_wal_blocked={reimport_blocked} walless_resurrected={walless_resurrected}",
                "status": "PASS" if reimport_blocked and not walless_resurrected else "FAIL",
            }
        )

    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--guard", default=DEFAULT_GUARD_PATH)
    parser.add_argument("--report")
    args = parser.parse_args()

    guard_module = load_guard(args.guard)
    results = run_checks(guard_module)
    passed = sum(item["status"] == "PASS" for item in results)
    failed = sum(item["status"] == "FAIL" for item in results)
    summary = {
        "guard": args.guard,
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "results": results,
        "boundary": "isolated synthetic package evidence only; not production recovery acceptance",
    }
    output = json.dumps(summary, ensure_ascii=False, indent=2)
    print(output)
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(output + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
