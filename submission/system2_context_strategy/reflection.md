# System 2: Context Strategy

## Implementation

Implemented priority-based context assembly in `src/context/context-manager.ts`.

The context manager:
- Estimates token usage using `Math.ceil(text.length / 4)`.
- Sorts context items by descending priority.
- Selects existing context items while they fit within the configured token budget.
- Excludes items that would exceed the budget.
- Records raw and assembled context sizes.

This implementation performs priority-based selection, not automatic summarization. It retains selected evidence items verbatim rather than rewriting or summarizing their contents.

## Evaluation Results

Run ID: `context-2026-12-19T06-16-13-324Z`

| Metric | Result |
|---|---:|
| Raw estimated tokens | 1566 |
| Assembled estimated tokens | 96 |
| Context reduction | 94% |
| Maximum token budget | 300 |
| Selected context items | 6 |
| Normal evaluation | 6/6 |
| Control evaluation | 3/6 |

The normal evaluation assigned priority 100 to verified evidence items and priority 1 to unrelated noise items. All six questions passed.

The control evaluation reversed those priorities, assigning priority 100 to noise and priority 1 to verified evidence. Q1-Q3 passed, while Q4-Q6 returned `Insufficient evidence`. This demonstrates a regression when relevant Case Facts are excluded from the selected context.

## Context Selection Strategy

The implementation prioritizes relevant verified evidence over unrelated background information. Selected evidence is retained verbatim. Lower-priority noise is omitted when it does not fit within the budget.

The control experiment demonstrates why relevant Case Facts must be preserved: removing them causes three of the six evaluation questions to fail.

## Evidence Files

- `runs/context-2026-12-19T06-16-13-324Z/budget.json`
- `eval.jsonl`
- `eval_control.jsonl`
- `test_output.txt`

## Test Evidence

- Python System 2 evidence tests: 3 passed (latest run saved in evidence_test_output_latest.txt).

## Limitations

Token counts use a character-based estimate (`ceil(text.length / 4)`), not the actual Claude tokenizer. The evaluation uses synthetic test data and deterministic answer checks, not live Claude model responses. The measured reduction therefore represents this implementation's estimated context selection, not a measured reduction in actual model tokens.
