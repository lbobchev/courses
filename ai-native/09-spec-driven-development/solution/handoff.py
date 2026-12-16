import json
import re
import sys

REQUIRED_KEYS = ("title", "date", "summary", "done", "remaining", "verification")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_status(data: dict) -> list[str]:
    errors = []
    for key in REQUIRED_KEYS:
        if key not in data:
            errors.append(f"missing key: {key}")
    if "date" in data and not DATE_PATTERN.match(str(data["date"])):
        errors.append("date: expected YYYY-MM-DD")
    for index, entry in enumerate(data.get("done", [])):
        if not entry.get("item"):
            errors.append(f"done[{index}]: missing item")
        if not entry.get("evidence"):
            errors.append(f"done[{index}]: missing evidence")
    for index, entry in enumerate(data.get("remaining", [])):
        if not entry.get("item"):
            errors.append(f"remaining[{index}]: missing item")
    for index, entry in enumerate(data.get("verification", [])):
        if not entry.get("command"):
            errors.append(f"verification[{index}]: missing command")
        if not entry.get("result"):
            errors.append(f"verification[{index}]: missing result")
    return errors


def _section(title: str, lines: list[str]) -> str:
    body = "\n".join(lines) if lines else "None."
    return f"## {title}\n\n{body}\n"


def render_handoff(data: dict) -> str:
    errors = validate_status(data)
    if errors:
        raise ValueError("; ".join(errors))
    done = [f"- {e['item']} (evidence: {e['evidence']})" for e in data["done"]]
    remaining = []
    for number, entry in enumerate(data["remaining"], start=1):
        line = f"{number}. {entry['item']}"
        if entry.get("blocked_by"):
            line += f" (blocked by: {entry['blocked_by']})"
        remaining.append(line)
    decisions = [f"- {d}" for d in data.get("decisions", [])]
    verification = [
        f"- `{e['command']}` -> {e['result']}" for e in data["verification"]
    ]
    protected = [f"- `{p}`" for p in data.get("do_not_touch", [])]
    parts = [
        f"# Handoff: {data['title']}\n\nDate: {data['date']}\n",
        _section("Summary", [data["summary"]]),
        _section("Done", done),
        _section("Remaining", remaining),
        _section("Decisions", decisions),
        _section("Verification", verification),
        _section("Do not touch", protected),
    ]
    return "\n".join(parts)


def handoff_filename(date: str, title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-")
    return f"{date}-{slug}.md"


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
