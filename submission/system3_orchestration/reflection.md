# System 3: Layer 3 Orchestration Reflection

## Implementation

The orchestration layer uses a SQLite-backed `TieredStateStore` to persist defect state across executions.

The implementation is located in:

- `src/orchestration/state_store.py` — SQLite persistence, run registration, resume/fresh decisions, SQL filtering, recovery, and tiered state export.
- `src/orchestration/run_orchestration.py` — orchestration runner, run selection, defect processing, evidence generation, and fork demonstration.
- `tests/python/test_state_store.py` — state persistence, filtering, tiering, fork isolation, and staleness tests.

## Resume Versus Fresh Run

The runner calls `choose_run()` before processing defects.

- If no previous run exists, it starts a fresh run.
- If the most recent run is no more than 3,600 seconds old, it resumes that run.
- If the previous run is older than 3,600 seconds, it starts a fresh run.

The staleness threshold is one hour (3,600 seconds). The decision and age are recorded in `run_artifact.jsonl`.

The latest execution demonstrated both paths:

| Execution | Decision | Run ID |
|---|---|---|
| First execution | fresh | `orchestration-20261219T064134714623Z` |
| Second execution | resume | `orchestration-20261219T064134714623Z` |

Both executions used the same run ID, confirming that the second execution resumed the existing run.

## Tiered State Management

Defects are separated by severity:

- **Hot state:** critical defects.
- **Warm state:** high-severity defects.
- **Cold state:** all remaining defects.

The state store exports these tiers into separate files. The runner measures the generated hot-state file.

Latest measured hot-state size: **185 bytes**, below the approximately 5 KB target.

The runner also retrieves open defects using SQL filtering rather than loading unrelated runs.

Latest execution results:

- SQL-filtered open defects: 2.
- Recovered parent defects: 3.
- Parent defect IDs: D001, D002, D003.

## Crash Recovery

The state is stored in SQLite, so it remains available when a new `TieredStateStore` instance opens the same database.

The tests verify that persisted defects can be recovered after reopening the database. This demonstrates persistence and recovery behavior, although it is a local SQLite demonstration rather than a simulation of a real machine failure or distributed recovery system.

## Session Forking and Isolation

The runner creates a separate fork run ID by appending `-fork` to the parent run ID.

The fork contains defect F001. Parent defects are stored under the parent run ID, while fork defects are stored under the fork run ID.

SQL filtering by `run_id` keeps the two sets isolated.

Latest evidence:

- Parent defects: D001, D002, D003.
- Fork defects: F001.

## Test Evidence

Latest targeted state-store test run:

- **8 passed**.
- Evidence log: `evidence_test_output_latest.txt`.

The tests cover:

1. Adding and filtering defects.
2. Persistence after reopening the database.
3. Hot, warm, and cold state exports.
4. Fork isolation.
5. Fresh run when no previous run exists.
6. Resume when a run is recent.
7. Fresh run when a run is stale.
8. Resume at the exact staleness boundary.

The runner was executed twice. The first execution selected `fresh`; the second selected `resume` with the same run ID.

## Limitations

This implementation is a local orchestration demonstrator using SQLite. It does not claim distributed coordination, multi-process locking, or recovery from an actual machine crash. The resume decision uses the most recently registered run and a configurable staleness threshold. Fork isolation is demonstrated through separate run IDs in the same database.
