import argparse
import sys

from .scanner import DEFAULT_THRESHOLD, parse_allowlist, scan_paths


def main(argv=None, out=None):
    out = out or sys.stdout
    parser = argparse.ArgumentParser(prog="secretscan", description="Find secrets in files.")
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--allowlist")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    allow = None
    if args.allowlist:
        try:
            with open(args.allowlist, encoding="utf-8") as handle:
                allow = parse_allowlist(handle.read())
        except (OSError, ValueError) as exc:
            print(f"secretscan: {exc}", file=sys.stderr)
            return 2
    findings = scan_paths(args.paths, allow, args.threshold)
    for finding in findings:
        print(finding.format(), file=out)
    print(f"{len(findings)} finding(s)", file=out)
    return 1 if findings else 0
