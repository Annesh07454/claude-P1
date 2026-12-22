# Reflection Brief — Harness Engineering Capstone

**Name:**
**Date:** 2026-12-20

## Environment

- **Model(s):** System 1: claude-haiku-5-5. System 2: model not recorded in saved evidence. Systems 3 and 4: local validation and offline recorded-response workflows.
- **OS / Python:** Ubuntu 20.04.6 LTS / Python 3.10.14.
- **Approx. API spend:** System 1: $0.0233 across eight claims. System 2 dollar cost is not recorded, so total project spend is unavailable.

---

## Part 1 — Per-system

### System 1 — Agentic loop

**1. Loop control.**

The water-damage claim trace recorded `tool_use → tool_use → tool_use → tool_use → end_turn`. The function `run()` in `claims_intake/loop.py` continues when the API stop reason is `tool_use` and stops when it is `end_turn`. This allows the model to decide dynamically when another tool call is needed. Evidence: `evidence/claim_03_water_damage.jsonl`.

**2. Anti-pattern.**

One anti-pattern checked in `tests/test_antipatterns.py` is using a fixed integer iteration cap in the agent loop. This could stop processing before the model gathers facts, requests clarification, and routes the claim. The implementation instead uses `stop_reason` for loop control. All 30 official tests passed. Evidence: `evidence/pytest-output.txt`.

**3. Tool design.**

The `classify_claim` and `assess_severity` tools both contribute to claim assessment, but have distinct responsibilities. Classification determines the claim type, while severity assessment determines the damage or injury severity. Their schemas also use different fields and allowed values. Structured errors include `is_error`, `error_category`, `is_retryable`, and `message`, helping the agent distinguish permanent errors from transient ones. Evidence: `claims_intake/tools.py`.

**4. Your numbers.**

The `claim_03_water_damage` run completed in 5 turns at an estimated cost of $0.0031. The full run processed eight fixtures: 7 routed and 1 escalated, at an estimated total cost of $0.0233. This is consistent with the README's expectation of eight fixtures and a cost of a few cents. The README does not specify an exact turn count or individual claim cost. Evidence: `evidence/run-output.txt`, `evidence/summary.md`, and `evidence/claim_03_water_damage.jsonl`.

### System 2 — Context strategy

**5. The reduction.**

The baseline transcript contained 52,347 tokens, while the assembled context contained 22,886 tokens, a 56.28% reduction. The active section accounts for 21,374 tokens because it contains the ongoing customer issue and details needed to answer current questions. I kept this section intact to avoid losing exact current-issue details. Evidence: `evidence/budget.json`, run `20261220-120719`.

**6. Summarize vs preserve.**

My rule is to summarize resolved historical conversation segments while preserving important structured facts and the active issue accurately. The assembled context contained 270 tokens of case facts, 645 tokens of resolved refund information, 618 tokens of resolved subscription information, and 21,374 tokens of active conversation. This reduces token usage while retaining exact values such as payment status and identifiers. Evidence: `evidence/budget.json`.

**7. Facts block.**

In `evidence/eval.jsonl`, all six questions passed with the case-facts block included. In `evidence/eval_control.jsonl`, Q1 passed after removing that block, but Q6 failed. Q6 expected the exact status `in_progress`, but the control model returned an empty answer. This demonstrates that important structured facts cannot always be recovered from compressed conversation history and must be deliberately preserved.

### System 3 — Claude Code config

**8. Path-scoped rules.**

The frontmatter in `.claude/rules/react.md` scopes the rule to `src/components/**/*` and `src/pages/**/*`. This means React conventions are applied to relevant components and pages rather than being loaded as broad instructions for every task. It keeps guidance targeted to the files where it is useful. Evidence: `.claude/rules/react.md` and `evidence/config-structure.txt`.

**9. Fork and allowlist.**

The deploy-check skill uses `context: fork` and an allowlist containing read-only tools such as `Read`, `Grep`, `Glob`, and restricted Git and GitHub inspection commands. Forking keeps verbose investigation output out of the main conversation context. The allowlist prevents the review skill from modifying files, pushing changes, or deploying. Evidence: `.claude/skills/deploy-check/SKILL.md`.

**10. Validation.**

The configuration validator printed `OK`, and the official test suite passed 35 tests. The project-level configuration includes the root `CLAUDE.md`, `.claude/rules/react.md`, and `.claude/skills/deploy-check/SKILL.md`. No user-level configuration file is included in the submitted project tree. Evidence: `evidence/validator-output.txt` and `evidence/config-structure.txt`.

### System 4 — Shift monitoring

**11. Warm store.**

The warm SQLite database contained 40 defects, and the shift run selected 17 defects after the specified timestamp. The query in `shift_monitor/warm.py` filters by timestamp, sorts by newest first, and applies a limit directly in SQL. The database also defines indexes on `(shift, ts)` and `ts`. This ensures that only relevant records are retrieved for analysis. Evidence: `shift_monitor/warm.py` and `evidence/shift-output.txt`.

**12. Recovery.**

The recovery threshold is 30 minutes. A run with no steps or a completed run starts fresh; an incomplete run resumes when its last step is within 30 minutes, while an older run starts fresh. Starting fresh with the existing findings injected as a manifest summary avoids relying on stale partial state while retaining useful previous work. Tests cover 1, 29, 30, and 31-minute cases. Fork isolation is implemented in `shift_monitor/fork.py`: `fork_for_hypothesis()` copies the main hot state into a separate folder for each hypothesis, and each fork writes only to its own `scratchpad.jsonl`. The `merge_findings()` function appends fork findings to the main scratchpad without replacing existing findings. The test `test_fork_for_hypothesis_copies_state_without_mutating_base` proves the original hot state remains unchanged; `test_two_forks_produce_independent_scratchpads` proves the forks do not contaminate each other; and `test_merge_findings_appends_without_rewriting_existing` verifies that existing main findings are preserved while fork findings are appended. Evidence: `shift_monitor/recovery.py`, `shift_monitor/fork.py`, `tests/test_us04_fork_scratchpad.py`, and `evidence/pytest-output.txt`.

**13. Hot state.**

The saved hot-state file measured 965 bytes. Keeping hot state compact matters because repeated shifts can otherwise accumulate old details and consume more context over time. A bounded state file makes recovery practical while the warm database retains historical records. Evidence: `evidence/hot-state-size.txt`.

## Part 2 — Synthesis

**14. Model, harness, orchestration.**

In System 1, the model uses the claim facts and system prompt to decide which action is appropriate. The harness in `claims_intake/loop.py` and `claims_intake/tools.py` executes tool calls and handles their results. In System 4, orchestration in `shift_monitor/recovery.py` and `shift_monitor/warm.py` manages persistent state, filtering, and recovery across shifts. Each layer has a separate responsibility.

**15. Deterministic vs prompt-guided.**

I would enforce deterministic requirements such as tool permissions, read-only access, and loop termination in code. For example, the deploy-check skill allowlist restricts available tools, while the claims loop follows explicit stop reasons. Prompt guidance is more suitable for context-sensitive judgment, such as deciding when a claim needs clarification. Deterministic safety boundaries should not depend only on instructions in a prompt. Evidence: `.claude/skills/deploy-check/SKILL.md` and `claims_intake/loop.py`.

**16. Context across time.**

System 2 reduced a 52,347-token transcript to 22,886 tokens, a 56.28% reduction, by assembling relevant context. System 4 retained 40 warm-store defects but selected 17 relevant records and maintained a 965-byte hot-state file. Both systems minimize unnecessary context while preserving useful information. System 2 uses summarization and structured facts, while System 4 uses database filtering and compact persistent state. Evidence: `evidence/budget.json`, `evidence/hot-state-size.txt`, and `shift_monitor/warm.py`.

**17. Testing recovery.**

The recovery tests cover boundary cases: 1, 29, and 30 minutes resume, while 31 minutes starts fresh. A successful single run would not prove that restart behavior works correctly at the threshold. Testing these boundaries is important because incorrect recovery could duplicate work or rely on stale findings. The official System 4 test suite passed 33 tests. Evidence: `shift_monitor/recovery.py` and `evidence/pytest-output.txt`.

**18. Kill switch.**

In the claims system, low confidence or unresolved issues can be escalated to a human instead of being automatically routed. The confidence threshold is 0.6, and `escalate_to_human` provides a human-review path. Tool validation and structured errors also reduce the chance of silently accepting invalid results. Human escalation is an important safety mechanism when automated decisions are uncertain. Evidence: `claims_intake/tools.py`, `claims_intake/loop.py`, and `evidence/summary.md`.

## Part 3 — Reflection

**19. What went wrong during the work?**

My first attempt to inspect the System 1 README failed because I ran the command from the solution directory, where that README did not exist. I used `find` from the parent exercise directory to locate the correct README under `exercises/03-dynamic-decomposition/README.md`. I then inspected the correct file and confirmed the expected behavior for `claim_03`, the eight fixtures, and the approximate cost. This was a directory-location issue rather than an implementation failure. Evidence: `exercises/03-dynamic-decomposition/README.md` and `evidence/run-output.txt`.

**20. What you'd change.**

I would add an explicit token-budget warning or compression strategy for the active conversation section in System 2. The active section occupied 21,374 of the 22,886 assembled tokens, so it dominated the final context even after compression. I would investigate whether older parts of the active history can be safely summarized while retaining exact current issue facts and identifiers. The Q6 control failure shows why this change must be supported by regression tests to ensure important structured facts remain available. Evidence: `evidence/budget.json`, `evidence/eval.jsonl`, and `evidence/eval_control.jsonl`.
