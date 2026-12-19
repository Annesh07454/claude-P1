# Project Reflection — Harness Engineering

## Project Overview

This project implements four engineering systems for a multi-agent code review workflow:

1. System 1: Stop-reason-driven agentic claim processing.
2. System 2: Priority-based context selection and evaluation.
3. System 3: SQLite-backed orchestration, tiered state, recovery, and session forking.
4. System 4: Claude Code project configuration and read-only review guidance.

The project separates deterministic application logic, context management, orchestration, and agent-facing instructions.

## System 1: Agentic Loop

Implementation:
- `src/agentic-loop/claims-loop.ts`
- `src/agentic-loop/run-claims-loop.ts`

The claims loop uses `stop_reason` to decide whether to continue or finish:
- `tool_use`: validate the tool request, execute the tool, record the result, and continue.
- `end_turn`: accept the completed result and make a routing decision.
- Maximum-turn exhaustion: escalate rather than silently treating an incomplete claim as finished.

The latest recorded run contains three claims and six stop-reason trace entries. Each claim has a `tool_use` turn followed by an `end_turn` turn.

Observed outcomes:
- C1: verified and accepted.
- C2: rejected.
- C3: uncertain and escalated for review.

Evidence:
- `submission/system1_agentic_loop/run_artifact.jsonl`
- `submission/system1_agentic_loop/trace_stop_reason.jsonl`
- `submission/system1_agentic_loop/evidence_test_output_latest.txt`
- `submission/system1_agentic_loop/reflection.md`

The evaluator and tool executor are deterministic local implementations. Live Claude Agent SDK integration has not been demonstrated.

## System 2: Context Strategy

Implementation:
- `src/context/context-manager.ts`
- `src/context/run-context-evaluation.ts`

The context manager estimates token usage using a character-based approximation and selects items according to priority while respecting a configured budget.

Latest recorded results:

| Metric | Result |
|---|---:|
| Raw estimated tokens | 1,566 |
| Assembled estimated tokens | 96 |
| Context reduction | 94% |
| Configured maximum budget | 300 |
| Selected items | 6 |
| Normal evaluation | 6/6 |
| Control evaluation | 3/6 |

The control experiment reverses the priorities so that low-value noise is selected ahead of relevant evidence. The normal evaluation passes all six questions, while the control passes three and fails three because required evidence is missing.

Evidence:
- `submission/system2_context_strategy/eval.jsonl`
- `submission/system2_context_strategy/eval_control.jsonl`
- `submission/system2_context_strategy/evidence_test_output_latest.txt`
- `submission/system2_context_strategy/reflection.md`

This implementation performs priority-based selection; it does not automatically summarize selected evidence. Selected items remain verbatim. The token estimate is not an actual Claude tokenizer measurement, and the evaluation uses synthetic data and deterministic logic rather than live model responses.

## System 3: Orchestration and Tiered State

Implementation:
- `src/orchestration/state_store.py`
- `src/orchestration/run_orchestration.py`

The orchestration layer stores run and defect information in SQLite. It supports SQL filtering, persistent state recovery, hot/warm/cold state exports, and fork isolation.

The runner uses a one-hour staleness threshold:
- A recent run is resumed.
- A missing or stale run starts fresh.

The latest execution demonstrated both decisions: the first execution started a fresh run, and the next execution resumed the same run.

Observed results:
- SQL-filtered open defects: 2.
- Recovered parent defects: 3.
- Hot-state file size: 185 bytes.
- Parent defect IDs: D001, D002, D003.
- Fork defect ID: F001.

The fork uses a separate run ID, keeping its defect state isolated from the parent run.

Evidence:
- `submission/system3_orchestration/run_artifact.json`
- `submission/system3_orchestration/hot_state_size.txt`
- `submission/system3_orchestration/fork_evidence.md`
- `submission/system3_orchestration/evidence_test_output_latest.txt`
- `submission/system3_orchestration/reflection.md`

Recovery is demonstrated by reopening persistent SQLite state. This is not a demonstration of recovery from an actual machine failure or distributed process failure. The implementation is a local SQLite example and does not establish production multi-process coordination.

## System 4: Claude Code Configuration

Configuration files:
- `CLAUDE.md`
- `.claude/rules/typescript.md`
- `.claude/rules/testing.md`
- `.claude/commands/review-check.md`
- `.claude/skills/read-only-review/SKILL.md`
- `.claude/skills/javascript-best-practices/SKILL.md`

The main project instructions import modular TypeScript and testing standards using `@path` references.

The rules use path-scoped frontmatter:
- TypeScript guidance applies to `src/**/*.ts`.
- Testing guidance applies to `tests/**/*`.

The project includes a review slash command and a read-only review skill configured with:
- `context: fork`
- `agent: Explore`
- `allowed-tools: Read, Grep, Glob`

The validator checks required files, imports, path scopes, command metadata, skill configuration, and read-only restrictions.

Validation result: `OK`.

Evidence:
- `submission/system4_claude_config/validator_output.txt`
- `submission/system4_claude_config/evidence_test_output_latest.txt`
- `submission/system4_claude_config/reflection.md`

The validator checks configuration content. It does not prove that a live Claude Code session executed the skill or that written restrictions alone enforce runtime permissions.

## Cross-System Architecture: Model, Harness, and Orchestration

The project separates three important responsibilities:

### Model and agentic behavior

System 1 defines how claim processing responds to tool-use and end-turn signals. Its evaluator and tool executor are currently deterministic local implementations rather than a live language-model integration.

### Harness

System 4 provides the instructions and configuration surrounding the coding agent: project guidance, path-scoped rules, a review command, and a forked read-only skill.

### Orchestration

System 3 manages durable workflow state, run selection, defect retrieval, recovery, and isolated forks. It provides the persistence layer around the workflow.

Together, these layers separate agent decision flow, agent operating instructions, and workflow state management.

## Deterministic Enforcement Versus Prompt Guidance

Deterministic enforcement is implemented in executable code and tests:
- System 1 checks stop reasons and controls loop continuation or termination.
- System 2 selects context items using priorities and a token budget.
- System 3 filters defects with SQL and separates parent and fork state using run IDs.
- System 4's validator checks required configuration structure and metadata.

Prompt-based guidance is provided through `CLAUDE.md`, path-scoped rules, the review command, and skill instructions. These communicate expectations to an agent, but text instructions are not equivalent to executable enforcement.

For example, a read-only skill can describe which operations are prohibited, while its `allowed-tools` configuration provides an explicit tool restriction. The validator verifies that the expected configuration is present; it does not simulate every runtime permission decision.

## Context Management Comparison: System 2 and System 3

System 2 manages the context sent into a processing step. It reduces an estimated raw context of 1,566 tokens to 96 tokens, a 94% reduction, by selecting six high-priority evidence items within a 300-token budget. Its control experiment demonstrates the cost of selecting low-value information: evaluation falls from 6/6 to 3/6.

System 3 manages workflow state over time rather than selecting prompt context. It separates data into hot, warm, and cold tiers, uses SQL to retrieve the two open defects, and recovers three parent defects from SQLite. Its hot-state evidence is 185 bytes, and its run-selection logic demonstrates resume for recent state and fresh execution for stale or missing state.

Therefore, System 2 optimizes what information is included in the current context, while System 3 controls what workflow state is persisted, retrieved, and resumed across executions. They solve related but different context-management problems.

## Automated Testing Results

Latest complete verification:

| Test suite | Result |
|---|---:|
| Python tests | 29 passed |
| TypeScript tests | 34 passed, 1 skipped |
| Combined | 63 passed, 1 skipped |
| TypeScript build | Successful |

The Python suite includes evidence tests for Systems 1 and 2, state-store tests for System 3, and configuration tests for System 4.

The TypeScript suite includes the agentic loop, context manager, and other project tests.

Build verification:
- `npm run build` completed successfully using TypeScript compilation.

Detailed evidence logs are stored in the individual system submission folders and in:
- `submission/python_test_output.txt`
- `submission/typescript_test_output.txt`
- `submission/build_output.txt`

These are the actual latest test results. They should not be confused with the larger rubric target counts; this report claims only the tests that were actually executed.

## Limitations and Future Improvements

- Integrate System 1 with a live Claude Agent SDK workflow and real tool execution.
- Replace the character-based token estimate in System 2 with the target model's tokenizer.
- Evaluate context selection with live model responses and a larger representative dataset.
- Test System 3 under actual process termination and recovery, and add stronger concurrency handling.
- Exercise System 4 in a live Claude Code session to validate configuration behavior and runtime permissions.

## Conclusion

The project implements four complementary systems for agentic code review: a stop-reason-driven loop, priority-based context selection, persistent orchestration, and a configurable Claude Code harness.

The recorded artifacts, reflections, automated tests, and successful TypeScript build provide repeatable evidence for the implemented local behavior. The limitations distinguish what has been demonstrated from what would require live model integration or production-level testing.
