import re
import sys
from dataclasses import dataclass, field

REQUIRED_SECTIONS = ("goal", "files", "signatures", "do not touch", "verification")

VAGUE_WORDS = (
    "appropriate",
    "appropriately",
    "as needed",
    "as required",
    "etc",
    "properly",
    "somehow",
    "robust",
    "user-friendly",
    "fast",
    "clean",
    "simple",
    "and so on",
    "if possible",
    "should work",
    "handle errors",
    "improve",
)

CHECK_LINE = re.compile(r"^\s*[-*]\s+`(?P<cmd>[^`]+)`(?P<rest>.*)$")
FILE_LINE = re.compile(r"^\s*[-*]\s+`(?P<path>[^`]+)`\s*(?::\s*(?P<note>.*))?$")
INLINE_CODE = re.compile(r"`[^`]*`")


@dataclass(frozen=True)
class Finding:
    line: int
    word: str


@dataclass(frozen=True)
class Check:
    command: str
    expected: str | None


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = None
    in_fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and line.startswith("## "):
            current = line[3:].strip().lower().rstrip(":")
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def missing_sections(sections: dict[str, str]) -> list[str]:
    missing = []
    for required in REQUIRED_SECTIONS:
        found = any(
            name.startswith(required) and body
            for name, body in sections.items()
        )
        if not found:
            missing.append(required)
    return missing


def find_vague(text: str) -> list[Finding]:
    patterns = [
        (word, re.compile(rf"(?<![\w-]){re.escape(word)}(?![\w-])", re.IGNORECASE))
        for word in VAGUE_WORDS
    ]
    found: list[tuple[int, int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        visible = INLINE_CODE.sub("", line)
        for word, pattern in patterns:
            for match in pattern.finditer(visible):
                found.append((number, match.start(), word))
    found.sort()
    return [Finding(line, word) for line, _, word in found]


def parse_checks(body: str) -> list[Check]:
    checks = []
    for line in body.splitlines():
        match = CHECK_LINE.match(line)
        if not match:
            continue
        expected = None
        rest = match.group("rest")
        if "->" in rest:
            expected = rest.split("->", 1)[1].strip().strip("`").strip() or None
        checks.append(Check(match.group("cmd"), expected))
    return checks


def lint(text: str) -> Report:
    report = Report()
    sections = parse_sections(text)
    for name in missing_sections(sections):
        report.errors.append(f"missing section: {name}")
    body = next(
        (b for n, b in sections.items() if n.startswith("verification")), ""
    )
    if body:
        checks = parse_checks(body)
        if not checks:
            report.errors.append("verification: no command found")
        for check in checks:
            if check.expected is None:
                report.errors.append(
                    f"verification: no expected result for `{check.command}`"
                )
    for finding in find_vague(text):
        report.warnings.append(f"line {finding.line}: vague word '{finding.word}'")
    return report


def file_entries(body: str) -> list[tuple[str, str]]:
    entries = []
    for line in body.splitlines():
        match = FILE_LINE.match(line)
        if match:
            entries.append((match.group("path"), (match.group("note") or "").strip()))
    return entries


def task_checklist(text: str) -> str:
    sections = parse_sections(text)
    files_body = next((b for n, b in sections.items() if n.startswith("files")), "")
    verify_body = next(
        (b for n, b in sections.items() if n.startswith("verification")), ""
    )
    lines = ["# Tasks", ""]
    for index, (path, note) in enumerate(file_entries(files_body), start=1):
        suffix = f": {note}" if note else ""
        lines.append(f"- [ ] {index}. Change `{path}`{suffix}")
    for check in parse_checks(verify_body):
        expected = f" and expect `{check.expected}`" if check.expected else ""
        lines.append(f"- [ ] Run `{check.command}`{expected}")
    lines.append("- [ ] Review the diff against the do-not-touch list")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) != 1:
        print("usage: speclint.py SPEC.md [--checklist]")
        return 2
    with open(paths[0], encoding="utf-8") as handle:
        text = handle.read()
    report = lint(text)
    for error in report.errors:
        print(f"ERROR {error}")
    for warning in report.warnings:
        print(f"WARN  {warning}")
    if "--checklist" in argv and report.ok:
        print(task_checklist(text), end="")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
