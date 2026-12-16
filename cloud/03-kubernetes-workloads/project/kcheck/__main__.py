import sys

from .check import check, exit_code, format_finding
from .loader import ManifestError, load_path


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) != 1:
        print("usage: python -m kcheck [--strict] FILE_OR_DIRECTORY", file=sys.stderr)
        return 2
    try:
        manifests = load_path(paths[0])
    except (ManifestError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    findings = check(manifests)
    for finding in findings:
        print(format_finding(finding))
    print(f"{len(findings)} finding(s) in {len(manifests)} object(s)")
    return exit_code(findings, strict)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
