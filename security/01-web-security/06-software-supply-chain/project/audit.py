import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

SBOM_SPEC_VERSIONS = {"1.4", "1.5", "1.6", "1.7"}
SHA256_HASH = re.compile(r"sha256:[0-9a-f]{64}")
INTEGRITY = re.compile(r"(sha512|sha384|sha256)-[A-Za-z0-9+/]+={0,2}")
REQUIREMENT = re.compile(
    r"(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*"
    r"(?P<op>===|==|~=|>=|<=|!=|>|<)?\s*(?P<version>[^\s;\\]+)?"
)
DIRECT_URL = re.compile(r"(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)\s*@\s*(?P<url>\S+)")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    subject: str
    detail: str

    def as_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class Requirement:
    name: str
    operator: str
    version: str
    hashes: tuple
    line: int


def parse_requirements(text):
    logical = []
    buffer = ""
    start = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not buffer:
            start = number
        if line.endswith("\\"):
            buffer += line[:-1] + " "
            continue
        buffer += line
        logical.append((start, buffer))
        buffer = ""
    if buffer:
        logical.append((start, buffer))

    requirements = []
    for number, line in logical:
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        line = line.split(" #")[0]
        hashes = tuple(re.findall(r"--hash=(\S+)", line))
        core = line.split(" --")[0].split(";")[0].strip()
        direct = DIRECT_URL.fullmatch(core)
        if direct:
            requirements.append(Requirement(direct["name"], "@", direct["url"], hashes, number))
            continue
        match = REQUIREMENT.fullmatch(core)
        if match:
            requirements.append(
                Requirement(match["name"], match["op"] or "", match["version"] or "", hashes, number)
            )
    return requirements


def audit_requirements(text):
    # TODO(1): report unpinned, missing-hash, bad-hash, and direct-url findings (all severity "error")
    return []


def audit_package_lock(lock, registry="registry.npmjs.org"):
    # TODO(2): report lockfile-version, no-packages, insecure-transport, non-registry-source,
    # missing-integrity, weak-integrity, and install-script findings
    return []


def normalize_name(name):
    # TODO(3): lower-case the name and replace each run of "-", "_", "." with one "-"
    return name


def edit_distance(a, b):
    # TODO(3): optimal string alignment distance (insert, delete, replace, swap of neighbors)
    return 0


def find_lookalikes(names, popular, max_distance=1, min_length=5):
    # TODO(4): a "lookalike" warning for each name that is not popular but is near a popular name
    return []


def walk_components(components):
    for component in components or []:
        yield component
        yield from walk_components(component.get("components"))


def check_sbom(sbom, denylist):
    # TODO(5): check a CycloneDX JSON document, nested components included
    return []


def parse_time(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def check_cooldown(entries, now, min_age_days):
    # TODO(6): "too-new" for releases younger than min_age_days, "bad-date" for bad or future dates
    return []


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def lock_names(lock):
    names = []
    for key in lock.get("packages", {}):
        if "node_modules/" in key:
            names.append(key.rsplit("node_modules/", 1)[-1])
    return names


def main(argv, out=sys.stdout):
    # TODO(7): parse the options, run the checks, write the JSON report to out, return the exit code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
