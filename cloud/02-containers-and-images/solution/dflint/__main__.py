import sys

from .lint import exit_code, format_finding, lint


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) != 1:
        print("usage: python -m dflint [--strict] Dockerfile", file=sys.stderr)
        return 2
    with open(paths[0], encoding="utf-8") as handle:
        findings = lint(handle.read())
    for finding in findings:
        print(format_finding(paths[0], finding))
    print(f"{len(findings)} finding(s)")
    return exit_code(findings, strict)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
