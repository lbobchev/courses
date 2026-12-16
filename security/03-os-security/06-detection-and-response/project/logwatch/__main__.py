import argparse
import sys

from .detectors import run_all
from .models import SEVERITY_RANK, Config
from .parsers import load_events
from .report import build_report, exit_code, render_json, render_text


def main(argv=None):
    parser = argparse.ArgumentParser(prog="logwatch")
    parser.add_argument("--auth")
    parser.add_argument("--audit")
    parser.add_argument("--format", choices=("json", "text"), default="json")
    parser.add_argument("--fail-on", choices=tuple(SEVERITY_RANK), default="medium")
    parser.add_argument("--threshold", type=int, default=Config.failed_threshold)
    parser.add_argument("--window", type=int, default=Config.window_seconds)
    args = parser.parse_args(argv)
    if not (args.auth or args.audit):
        parser.error("give --auth, --audit, or both")
    try:
        events = load_events(args.auth, args.audit)
    except OSError as error:
        print(f"logwatch: {error}", file=sys.stderr)
        return 2
    findings = run_all(events, Config(failed_threshold=args.threshold, window_seconds=args.window))
    report = build_report(findings)
    print(render_text(report) if args.format == "text" else render_json(report))
    return exit_code(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
