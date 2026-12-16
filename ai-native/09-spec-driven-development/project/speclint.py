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
    # TODO(1): Split the text on level-2 headings. Ignore headings inside code fences. Return name -> stripped body.
    raise NotImplementedError


def missing_sections(sections: dict[str, str]) -> list[str]:
    # TODO(2): Return the required sections that are absent or have an empty body, in REQUIRED_SECTIONS order.
    raise NotImplementedError


def find_vague(text: str) -> list[Finding]:
    # TODO(3): Find whole-word matches of VAGUE_WORDS. Skip code fences and inline code. Sort by line.
    raise NotImplementedError


def parse_checks(body: str) -> list[Check]:
    # TODO(4): Read each bullet with a backtick command. The text after '->' is the expected result.
    raise NotImplementedError


def lint(text: str) -> Report:
    # TODO(5): Build a Report: errors for missing sections and checks, warnings for vague words.
    raise NotImplementedError


def file_entries(body: str) -> list[tuple[str, str]]:
    # TODO(6): Return (path, note) for each bullet of the form - `path`: note.
    raise NotImplementedError


def task_checklist(text: str) -> str:
    # TODO(7): Build the Markdown checklist. The tests show the exact text.
    raise NotImplementedError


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
