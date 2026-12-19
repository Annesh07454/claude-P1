from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]

required_files = [
    "CLAUDE.md",
    ".claude/rules/typescript.md",
    ".claude/rules/testing.md",
    ".claude/commands/review-check.md",
    ".claude/skills/read-only-review/SKILL.md",
    ".claude/skills/javascript-best-practices/SKILL.md",
]

errors = []


def read_file(relative_path):
    path = ROOT / relative_path
    if not path.is_file():
        errors.append(f"Missing file: {relative_path}")
        return ""
    return path.read_text()


for filename in required_files:
    read_file(filename)

claude_content = read_file("CLAUDE.md")
for imported_file in [
    ".claude/rules/typescript.md",
    ".claude/rules/testing.md",
]:
    if f"@{imported_file}" not in claude_content:
        errors.append(f"Missing import: {imported_file}")

expected_paths = {
    ".claude/rules/typescript.md": "src/**/*.ts",
    ".claude/rules/testing.md": "tests/**/*",
}

for filename, expected_path in expected_paths.items():
    content = read_file(filename)
    if not content.startswith("---\n") or "\n---\n" not in content[4:]:
        errors.append(f"Invalid YAML frontmatter: {filename}")
        continue

    frontmatter = content.split("\n---\n", 1)[0]
    if "paths:" not in frontmatter:
        errors.append(f"Missing paths field: {filename}")
    if expected_path not in frontmatter:
        errors.append(f"Missing path scope {expected_path}: {filename}")

command = read_file(".claude/commands/review-check.md")
if not command.startswith("---\n") or "description:" not in command:
    errors.append("Slash command missing YAML description frontmatter")
if "Review" not in command:
    errors.append("Slash command missing review instructions")

skill = read_file(".claude/skills/read-only-review/SKILL.md")
if not skill.startswith("---\n") or "\n---\n" not in skill[4:]:
    errors.append("Skill has invalid YAML frontmatter")
else:
    frontmatter = skill.split("\n---\n", 1)[0]
    for required in [
        "context: fork",
        "agent: Explore",
        "allowed-tools: Read, Grep, Glob",
    ]:
        if required not in frontmatter:
            errors.append(f"Skill frontmatter missing: {required}")

for required_text in [
    "Do not edit source files",
    "Do not delete or overwrite files",
    "Do not execute destructive commands",
]:
    if required_text.lower() not in skill.lower():
        errors.append(f"Skill missing restriction: {required_text}")

if errors:
    print("VALIDATION FAILED")
    for error in errors:
        print("-", error)
    sys.exit(1)

print("OK")
sys.exit(0)
