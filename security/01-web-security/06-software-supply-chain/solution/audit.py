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
    findings = []
    for req in parse_requirements(text):
        subject = f"{req.name} (line {req.line})"
        if req.operator == "@":
            findings.append(
                Finding("direct-url", "error", subject, "dependency comes from a URL, not from a pinned release")
            )
        else:
            pinned = req.operator in ("==", "===") and "*" not in req.version
            if not pinned:
                findings.append(Finding("unpinned", "error", subject, "pin one exact version with =="))
        if not req.hashes:
            findings.append(Finding("missing-hash", "error", subject, "add one --hash=sha256:<digest> per file"))
            continue
        for value in req.hashes:
            if not SHA256_HASH.fullmatch(value):
                findings.append(
                    Finding("bad-hash", "error", subject, "hash must be sha256: followed by 64 hex digits")
                )
    return findings


def audit_package_lock(lock, registry="registry.npmjs.org"):
    findings = []
    version = lock.get("lockfileVersion")
    if version != 3:
        findings.append(Finding("lockfile-version", "warning", "package-lock.json", f"lockfileVersion is {version}; use 3"))
    packages = lock.get("packages")
    if not isinstance(packages, dict):
        findings.append(Finding("no-packages", "error", "package-lock.json", "the packages map is missing"))
        return findings
    for key, entry in packages.items():
        if key == "" or "node_modules/" not in key or entry.get("link"):
            continue
        name = key.rsplit("node_modules/", 1)[-1]
        subject = f"{name}@{entry.get('version', '?')}"
        resolved = entry.get("resolved", "")
        parts = urlparse(resolved)
        if parts.scheme == "http":
            findings.append(Finding("insecure-transport", "error", subject, "package is fetched over plain http"))
        elif parts.scheme != "https" or parts.hostname != registry:
            findings.append(Finding("non-registry-source", "error", subject, f"resolved outside {registry}"))
        integrity = entry.get("integrity")
        if not integrity:
            findings.append(Finding("missing-integrity", "error", subject, "no integrity value"))
        elif not INTEGRITY.fullmatch(integrity):
            findings.append(Finding("weak-integrity", "error", subject, "integrity must use sha256, sha384, or sha512"))
        if entry.get("hasInstallScript") is True:
            findings.append(Finding("install-script", "warning", subject, "runs code at install time; review it"))
    return findings


def normalize_name(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def edit_distance(a, b):
    rows = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        rows[i][0] = i
    for j in range(len(b) + 1):
        rows[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            rows[i][j] = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                rows[i][j] = min(rows[i][j], rows[i - 2][j - 2] + 1)
    return rows[len(a)][len(b)]


def find_lookalikes(names, popular, max_distance=1, min_length=5):
    known = {normalize_name(p) for p in popular}
    findings = []
    for name in names:
        candidate = normalize_name(name)
        if candidate in known:
            continue
        best = None
        for target in sorted(known):
            if len(target) < min_length:
                continue
            distance = edit_distance(candidate, target)
            if distance <= max_distance and (best is None or distance < best[0]):
                best = (distance, target)
        if best:
            findings.append(
                Finding(
                    "lookalike",
                    "warning",
                    name,
                    f"close to popular package {best[1]} (distance {best[0]}); check the spelling",
                )
            )
    return findings


def walk_components(components):
    for component in components or []:
        yield component
        yield from walk_components(component.get("components"))


def check_sbom(sbom, denylist):
    if sbom.get("bomFormat") != "CycloneDX":
        return [Finding("bad-format", "error", "sbom", "bomFormat must be CycloneDX")]
    findings = []
    if sbom.get("specVersion") not in SBOM_SPEC_VERSIONS:
        findings.append(Finding("bad-spec-version", "error", "sbom", f"specVersion {sbom.get('specVersion')} is not supported"))
    for component in walk_components(sbom.get("components")):
        name = component.get("name")
        version = component.get("version")
        purl = component.get("purl")
        subject = f"{name}@{version}"
        if not name:
            findings.append(Finding("missing-name", "error", "component", "component has no name"))
            continue
        if not version:
            findings.append(Finding("missing-version", "error", subject, "component has no version"))
        if not purl:
            findings.append(Finding("missing-purl", "warning", subject, "component has no purl"))
            continue
        base = purl.split("@")[0].split("?")[0].lower()
        for rule in denylist:
            if rule["purl"].lower() != base:
                continue
            if "*" in rule["versions"] or version in rule["versions"]:
                findings.append(Finding("denied", "error", subject, rule.get("reason", "on the deny list")))
    return findings


def parse_time(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def check_cooldown(entries, now, min_age_days):
    findings = []
    minimum = timedelta(days=min_age_days)
    for entry in entries:
        subject = f"{entry['name']}@{entry['version']}"
        try:
            published = parse_time(entry["published"])
        except (ValueError, TypeError, AttributeError):
            findings.append(Finding("bad-date", "error", subject, "published is not an ISO 8601 time"))
            continue
        age = now - published
        if age < timedelta(0):
            findings.append(Finding("bad-date", "error", subject, "published is in the future"))
        elif age < minimum:
            findings.append(
                Finding("too-new", "error", subject, f"published {age.days} days ago; wait {min_age_days} days")
            )
    return findings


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
    parser = argparse.ArgumentParser(prog="audit")
    parser.add_argument("--requirements")
    parser.add_argument("--lock")
    parser.add_argument("--sbom")
    parser.add_argument("--denylist")
    parser.add_argument("--popular")
    parser.add_argument("--releases")
    parser.add_argument("--min-age-days", type=int, default=7)
    parser.add_argument("--now")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return exit_.code or 0
    if not any([args.requirements, args.lock, args.sbom, args.releases]):
        print("nothing to audit", file=sys.stderr)
        return 2
    try:
        findings = []
        names = []
        if args.requirements:
            with open(args.requirements, encoding="utf-8") as handle:
                text = handle.read()
            findings += audit_requirements(text)
            names += [r.name for r in parse_requirements(text)]
        if args.lock:
            lock = read_json(args.lock)
            findings += audit_package_lock(lock)
            names += lock_names(lock)
        if args.popular:
            with open(args.popular, encoding="utf-8") as handle:
                popular = [line.strip() for line in handle if line.strip()]
            findings += find_lookalikes(names, popular)
        if args.sbom:
            denylist = read_json(args.denylist) if args.denylist else []
            findings += check_sbom(read_json(args.sbom), denylist)
        if args.releases:
            now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
            findings += check_cooldown(read_json(args.releases), now, args.min_age_days)
    except (OSError, ValueError) as error:
        print(f"cannot read input: {error}", file=sys.stderr)
        return 2
    errors = sum(1 for f in findings if f.severity == "error")
    report = {
        "findings": [f.as_dict() for f in findings],
        "errors": errors,
        "warnings": len(findings) - errors,
    }
    json.dump(report, out, indent=2)
    out.write("\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
