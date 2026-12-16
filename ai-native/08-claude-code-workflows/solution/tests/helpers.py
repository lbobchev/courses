import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "sample-repo")
CLAUDE_DIR = os.path.join(REPO, ".claude")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def parse_scalar(text):
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [parse_scalar(part) for part in inner.split(",")] if inner else []
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    if text in ("true", "false"):
        return text == "true"
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return text


def split_front_matter(text):
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("the file must start with --- on the first line")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("the closing --- is missing") from None
    fields = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):\s*(.*)", line)
        if match is None:
            raise ValueError(f"cannot read the front matter line: {line!r}")
        fields[match.group(1)] = parse_scalar(match.group(2))
    return fields, "\n".join(lines[end + 1 :])


KNOWN_TOOLS = {"Bash", "Read", "Edit", "Write", "WebFetch", "WebSearch", "Glob", "Grep", "Agent", "NotebookEdit"}
PATH_ONLY_ALIASES = {"Write": "Edit", "NotebookEdit": "Edit", "Glob": "Read", "Grep": "Read"}


def rule_problems(rule):
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\((.+)\))?", rule)
    if match is None:
        return ["cannot parse the rule"]
    tool, spec = match.group(1), match.group(2)
    if tool.startswith("mcp__"):
        return ["an mcp__ rule must not have parentheses"] if spec else []
    if tool not in KNOWN_TOOLS:
        return [f"unknown tool {tool}"]
    problems = []
    if spec and tool in PATH_ONLY_ALIASES:
        problems.append(f"use {PATH_ONLY_ALIASES[tool]}(path) instead of {tool}(path)")
    if spec and tool == "Bash":
        if ":*" in spec and not spec.endswith(":*"):
            problems.append(":* is allowed only at the end of a pattern")
        if spec.startswith("command:"):
            problems.append("Bash(command:...) is ignored")
    return problems
