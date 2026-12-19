# System 1: Stop-Reason-Driven Agentic Loop

## Implementation

Implemented a claims-processing loop in `src/agentic-loop/claims-loop.ts`.

The loop supports:
- Accepting verified claims.
- Rejecting invalid claims.
- Escalating uncertain claims for human review.
- Executing requested tools when the evaluator returns `tool_use`.
- Continuing evaluation after tool execution.
- Terminating claim processing when the evaluator returns `end_turn`.
- Escalating when the maximum turn limit is reached.

## Termination and Continuation Logic

The termination and continuation logic is implemented in `ClaimsLoop.run()` in `src/agentic-loop/claims-loop.ts`.

When the evaluator returns `tool_use`, the loop:
1. Validates that a tool request exists.
2. Executes the requested tool through the tool executor.
3. Stores the tool result.
4. Records the tool-use event in the trace.
5. Continues to the next evaluation turn.

When the evaluator returns `end_turn`, the loop:
1. Validates that a final claim result exists.
2. Converts the result into an accept, reject, or escalate decision.
3. Records the end-turn event.
4. Marks the claim as finished.

If the maximum number of turns is reached without `end_turn`, the claim is escalated.

## Anti-Pattern Avoided

The implementation avoids treating every evaluator response as a final answer. A tool-use response is not mistaken for a completed claim.

It also avoids relying only on a fixed number of turns to decide when processing should stop. The stop reason controls whether the loop executes another tool cycle or terminates.

## Execution Evidence

Run ID: `claims-2026-12-19T06-00-05-030Z`

Three claims were processed through the deterministic runner.

| Claim | Turn 1 | Turn 2 | Routing decision |
|---|---|---|---|
| C1 | tool_use | end_turn | accept |
| C2 | tool_use | end_turn | reject |
| C3 | tool_use | end_turn | escalate |

The trace contains six events:
- Three `tool_use` events.
- Three `end_turn` events.

Evidence:
- `run_artifact.jsonl`
- `trace_stop_reason.jsonl`
- `test_output.txt`

## Test Evidence

- Claims loop TypeScript tests: 7 passed.
- Python System 1 evidence tests: 7 passed.
- Complete TypeScript suite: 34 passed, 1 skipped.
- TypeScript build: successful.

## Limitation

The runner uses a deterministic evaluator and the default simulated tool executor. It demonstrates the stop-reason-driven loop mechanics, tool execution, continuation, and termination, but does not demonstrate live Claude Agent SDK stop-reason integration.
