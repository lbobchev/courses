import argparse
import sys

from .compare import diff
from .loader import load_json, validate_baseline, validate_export
from .model import SEVERITIES, BaselineError
from .report import exit_code, render_json, render_text, summarize


def main(argv=None):
    parser = argparse.ArgumentParser(prog="baselinediff")
    parser.add_argument("baseline")
    parser.add_argument("export")
    parser.add_argument("--format", choices=("json", "text"), default="json")
    parser.add_argument("--fail-on", choices=SEVERITIES, default="high")
    args = parser.parse_args(argv)
    try:
        baseline = validate_baseline(load_json(args.baseline))
        export = validate_export(load_json(args.export))
        results = diff(baseline, export)
    except (OSError, BaselineError) as error:
        print(f"baselinediff: {error}", file=sys.stderr)
        return 2
    report = summarize(export["host"], baseline["name"], results)
    print(render_text(report) if args.format == "text" else render_json(report))
    return exit_code(results, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
