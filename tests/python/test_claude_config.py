
import subprocess
import sys
from pathlib import Path


def test_claude_config_validator_passes():
    result = subprocess.run(
        [sys.executable, "-m", "src.orchestration.validate_claude_config"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "OK" in result.stdout


def test_main_claude_file_exists():
    assert Path("CLAUDE.md").is_file()


def test_read_only_skill_exists():
    skill = Path(".claude/skills/read-only-review/SKILL.md")

    assert skill.is_file()
    assert "read-only" in skill.read_text().lower()


def test_project_slash_command_exists():
    command = Path(".claude/commands/review-check.md")

    assert command.is_file()
    assert "Review" in command.read_text()


def test_skill_uses_forked_explore_context():
    skill = Path(".claude/skills/read-only-review/SKILL.md")
    content = skill.read_text()

    assert content.startswith("---\n")
    frontmatter = content.split("\n---\n", 1)[0]

    assert "context: fork" in frontmatter
    assert "agent: Explore" in frontmatter


def test_skill_enforces_read_only_restrictions():
    skill = Path(".claude/skills/read-only-review/SKILL.md")
    content = skill.read_text().lower()

    assert "do not edit source files" in content
    assert "do not delete or overwrite files" in content
    assert "do not execute destructive commands" in content



def test_claude_file_imports_modular_rules():
    content = Path("CLAUDE.md").read_text()
    assert "@.claude/rules/typescript.md" in content
    assert "@.claude/rules/testing.md" in content


def test_typescript_rule_has_correct_path_scope():
    content = Path(".claude/rules/typescript.md").read_text()
    frontmatter = content.split("\n---\n", 1)[0]
    assert "src/**/*.ts" in frontmatter


def test_testing_rule_has_correct_path_scope():
    content = Path(".claude/rules/testing.md").read_text()
    frontmatter = content.split("\n---\n", 1)[0]
    assert "tests/**/*" in frontmatter


def test_skill_declares_read_only_tools():
    content = Path(".claude/skills/read-only-review/SKILL.md").read_text()
    frontmatter = content.split("\n---\n", 1)[0]
    assert "allowed-tools: Read, Grep, Glob" in frontmatter


def test_javascript_best_practices_skill_exists():
    skill = Path(".claude/skills/javascript-best-practices/SKILL.md")
    assert skill.is_file()
    assert "best practices" in skill.read_text().lower()
