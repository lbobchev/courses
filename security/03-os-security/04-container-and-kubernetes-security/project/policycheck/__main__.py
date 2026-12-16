import argparse
import sys
from dataclasses import replace
from pathlib import Path

import yaml

from .dockerfile import check_dockerfile
from .finding import SEVERITIES
from .pods import check_manifests
from .report import build_report, exit_code, render_json


def check_path(path):
    text = Path(path).read_text(encoding="utf-8")
    findings = check_dockerfile(text) if Path(path).name.startswith("Dockerfile") else check_manifests(text)
    return [replace(f, location=f"{path}: {f.location}") for f in findings]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="policycheck")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--fail-on", choices=SEVERITIES, default="high")
    args = parser.parse_args(argv)
    findings = []
    try:
        for path in args.files:
            findings.extend(check_path(path))
    except (OSError, yaml.YAMLError) as error:
        print(f"policycheck: {error}", file=sys.stderr)
        return 2
    print(render_json(build_report(findings)))
    return exit_code(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
