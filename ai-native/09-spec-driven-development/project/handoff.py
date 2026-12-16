import json
import re
import sys

REQUIRED_KEYS = ("title", "date", "summary", "done", "remaining", "verification")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_status(data: dict) -> list[str]:
    # TODO(8): Return error strings. Every done item needs evidence.
    raise NotImplementedError


def _section(title: str, lines: list[str]) -> str:
    body = "\n".join(lines) if lines else "None."
    return f"## {title}\n\n{body}\n"


def render_handoff(data: dict) -> str:
    # TODO(9): Render the sections in fixed order. Raise ValueError for an invalid status.
    raise NotImplementedError


def handoff_filename(date: str, title: str) -> str:
    # TODO(10): Build DATE-slug.md. The slug has at most 40 characters.
    raise NotImplementedError


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: handoff.py STATUS.json")
        return 2
    with open(argv[0], encoding="utf-8") as handle:
        data = json.load(handle)
    errors = validate_status(data)
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        return 1
    print(f"<!-- {handoff_filename(data['date'], data['title'])} -->")
    print(render_handoff(data), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
