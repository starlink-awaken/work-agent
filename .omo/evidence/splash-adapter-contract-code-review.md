# Splash adapter contract review

Scope: read-only review of the additions at `docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:285-289` and `docs/architecture/infrastructure-landscape/PHASE4_STATUS.md:204-208`.

## Evidence checked

- The dirty OMLXC checkout remains detached and has pre-existing changes; it was not modified.
- `src/omlxc/daemon/composition.py:1612-1657` passes `backend.credential_ref` to `OmlxAppAdapter` only, and does not pass it to `LmStudioAdapter`.
- `src/omlxc/adapters/lmstudio.py:556-645` and `:880-935` show LM Studio's inventory and load-state logic querying `/api/v1/models` in addition to `/v1/models`.
- `src/omlxc/adapters/omlx_app.py:271-415` requires `/api/status` with an accepted oMLX version before compatibility, and consults `/v1/models/status` when reading model state.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None.

## Assessment

The two new notes accurately distinguish protocol-compatible inference endpoints from the adapters' broader discovery, state, and credential contracts. They do not claim that Splash lacks the untested endpoints; they state that current evidence does not prove those contracts, which is supported by the cited source and field evidence. The recommendation to select a generic OpenAI-compatible or Splash-specific adapter is framed as future work after native admission, not as an implemented design.

No tests or production code were added by these notes. The requested `remove-ai-slops` and `programming` skill perspectives were unavailable in the current skill catalog, so their criteria were applied directly: the text adds no tautological or prompt-mirroring tests, parsing logic, abstraction, untyped escape hatch, or needless production complexity. No violation found.

codeQualityStatus: CLEAR

recommendation: APPROVE

blockers: []
