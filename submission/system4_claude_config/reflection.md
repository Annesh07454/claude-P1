# System 4: Claude Code Harness Engineering Reflection

## 1. Overview

This system configures a modular Claude Code harness for a multi-agent code review project. It separates general project instructions, path-specific rules, reusable skills, and project-scoped commands.

The goal is to make code reviews consistent, evidence-based, and read-only.

## 2. Harness Structure

### Main project instructions

File: `CLAUDE.md`

The main instruction file provides the project overview and general review requirements. It imports two modular rule files:

- `.claude/rules/typescript.md`
- `.claude/rules/testing.md`

This avoids placing every instruction in one large file.

### Path-scoped rules

File: `.claude/rules/typescript.md`

The YAML frontmatter scopes TypeScript guidance to:

`src/**/*.ts`

The rules encourage explicit types, descriptive names, error handling, and focused functions.

File: `.claude/rules/testing.md`

The YAML frontmatter scopes testing guidance to:

`tests/**/*`

The rules require deterministic tests, success and failure coverage, and accurate recording of test results.

### Project-scoped slash command

File: `.claude/commands/review-check.md`

The `/review-check` command guides a review of the implementation, supporting evidence, uncertain claims, and available test output.

It instructs the reviewer not to modify project files unless explicitly requested.

### Forked read-only skill

File: `.claude/skills/read-only-review/SKILL.md`

The skill uses:

- `context: fork`
- `agent: Explore`
- `allowed-tools: Read, Grep, Glob`

The forked Explore context supports independent inspection. The allowed-tools declaration restricts the skill to read-oriented inspection tools.

The skill also explicitly prohibits editing, deleting, overwriting, or executing destructive commands.

### Additional reusable skill

File: `.claude/skills/javascript-best-practices/SKILL.md`

This skill provides guidance on modern JavaScript syntax, asynchronous programming, common pitfalls, performance, and security.

## 3. Deterministic Enforcement vs Prompt Guidance

The harness combines configuration-level restrictions with written instructions.

| Mechanism | Purpose |
|---|---|
| `allowed-tools` | Restricts the tools available to the read-only skill |
| Path-scoped YAML frontmatter | Limits when modular rules apply |
| `context: fork` | Runs the skill in a forked context |
| `agent: Explore` | Selects the Explore agent |
| Written restrictions | Explain expected safe review behavior |
| Slash command instructions | Provide a repeatable review workflow |

Tool permissions and configuration checks provide stronger enforcement than natural-language instructions alone. Written guidance still matters because it explains how the reviewer should use the permitted capabilities.

## 4. Validation and Test Evidence

Validator:

`src/orchestration/validate_claude_config.py`

The validator checks:

- Required harness files exist.
- `CLAUDE.md` imports both modular rule files.
- Both rules have YAML frontmatter and expected path scopes.
- The slash command has description metadata and review instructions.
- The read-only skill has forked Explore configuration.
- The skill declares explicit read-only tools.
- Required read-only restrictions are present.

Latest validation result:

`OK`

Latest System 4 test command:

`python -m pytest tests/python/test_claude_config.py -v`

Result:

**11 passed**

Saved evidence:

`submission/system4_claude_config/evidence_test_output_latest.txt`

The original test log is preserved as:

`submission/system4_claude_config/test_output.txt`

## 5. Limitations

- The validator performs structural and text-based checks; it does not launch Claude Code to test every instruction at runtime.
- The tests verify configuration declarations, not the behavior of an actual autonomous code review session.
- Written restrictions are guidance and should not be treated as a replacement for tool permissions.
- The JavaScript best-practices skill is guidance for review rather than an automatic static-analysis engine.

## 6. Conclusion

The harness provides a modular and maintainable Claude Code configuration for evidence-based code review.

Project instructions are separated from path-specific standards, reusable skills, and slash commands. The forked read-only skill combines an independent review context with explicit inspection-only tool permissions.

The validator and 11 passing tests provide evidence that the required configuration structure is present.
