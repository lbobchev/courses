import http.client
import json
import re
import sys
import urllib.parse
from dataclasses import dataclass

HSTS_MIN_SECONDS = 31536000
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
SAFE_REFERRER = {"no-referrer", "same-origin", "strict-origin", "strict-origin-when-cross-origin", "origin", "origin-when-cross-origin"}
TRACE_PATTERNS = (
    re.compile(r"Traceback \(most recent call last\)"),
    re.compile(r'File "[^"]+", line \d+'),
    re.compile(r"Exception in thread"),
    re.compile(r"\n\s+at [\w$.]+\([\w.]+:\d+\)"),
)
LISTING_PATTERNS = (re.compile(r"<title>\s*Index of /", re.I), re.compile(r"Directory listing for", re.I))


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str


@dataclass
class Response:
    status: int
    headers: list
    body: str = ""
    https: bool = False

    def values(self, name):
        wanted = name.lower()
        return [value for key, value in self.headers if key.lower() == wanted]

    def first(self, name):
        found = self.values(name)
        return found[0] if found else None


def parse_csp(value):
    directives = {}
    for part in value.split(";"):
        tokens = part.split()
        if tokens and tokens[0].lower() not in directives:
            directives[tokens[0].lower()] = tokens[1:]
    return directives


def check_csp(response):
    policies = response.values("Content-Security-Policy")
    if not policies:
        return [Finding("MC001", "high", "Content-Security-Policy is missing")]
    findings = []
    for policy in policies:
        directives = parse_csp(policy)
        sources = directives.get("script-src", directives.get("default-src"))
        if sources is None:
            findings.append(Finding("MC002", "high", "the policy sets neither script-src nor default-src"))
            continue
        lowered = [source.lower() for source in sources]
        has_nonce_or_hash = any(source.startswith(("'nonce-", "'sha256-", "'sha384-", "'sha512-")) for source in lowered)
        for source in lowered:
            if source == "'unsafe-inline'" and has_nonce_or_hash:
                continue
            if source in ("'unsafe-inline'", "'unsafe-eval'", "*", "http:", "https:", "data:"):
                findings.append(Finding("MC002", "high", "the script sources allow " + source))
    framed = any("frame-ancestors" in parse_csp(policy) for policy in policies)
    if not framed and response.first("X-Frame-Options") is None:
        findings.append(Finding("MC003", "medium", "no frame control: set frame-ancestors or X-Frame-Options"))
    return findings


def check_headers(response):
    findings = []
    if response.https:
        hsts = response.first("Strict-Transport-Security")
        if hsts is None:
            findings.append(Finding("MC004", "medium", "Strict-Transport-Security is missing on an HTTPS response"))
        else:
            match = re.search(r"max-age\s*=\s*(\d+)", hsts, re.I)
            if match is None or int(match.group(1)) < HSTS_MIN_SECONDS:
                findings.append(Finding("MC005", "medium", "the HSTS max-age is missing or below one year"))
    nosniff = response.first("X-Content-Type-Options")
    if nosniff is None or nosniff.strip().lower() != "nosniff":
        findings.append(Finding("MC006", "medium", "X-Content-Type-Options must be nosniff"))
    referrer = response.first("Referrer-Policy")
    if referrer is None:
        findings.append(Finding("MC007", "low", "Referrer-Policy is missing"))
    elif referrer.strip().lower() not in SAFE_REFERRER:
        findings.append(Finding("MC007", "low", "Referrer-Policy leaks the full URL: " + referrer.strip()))
    if response.first("Permissions-Policy") is None:
        findings.append(Finding("MC008", "low", "Permissions-Policy is missing"))
    return findings


def parse_set_cookie(value):
    parts = [part.strip() for part in value.split(";")]
    name, _, _ = parts[0].partition("=")
    attributes = {}
    for part in parts[1:]:
        key, _, setting = part.partition("=")
        attributes[key.strip().lower()] = setting.strip()
    return name.strip(), attributes


def check_cookies(response):
    findings = []
    for raw in response.values("Set-Cookie"):
        name, attributes = parse_set_cookie(raw)
        if "httponly" not in attributes:
            findings.append(Finding("MC010", "high", f"cookie {name} has no HttpOnly attribute"))
        samesite = attributes.get("samesite")
        if samesite is None:
            findings.append(Finding("MC011", "medium", f"cookie {name} has no SameSite attribute"))
        if response.https and "secure" not in attributes:
            findings.append(Finding("MC012", "high", f"cookie {name} has no Secure attribute on HTTPS"))
        if samesite is not None and samesite.lower() == "none" and "secure" not in attributes:
            findings.append(Finding("MC013", "high", f"cookie {name} uses SameSite=None without Secure"))
        if name.startswith("__Host-") and ("secure" not in attributes or attributes.get("path") != "/" or "domain" in attributes):
            findings.append(Finding("MC014", "medium", f"cookie {name} breaks the rules of the __Host- prefix"))
        if name.startswith("__Secure-") and "secure" not in attributes:
            findings.append(Finding("MC014", "medium", f"cookie {name} breaks the rules of the __Secure- prefix"))
    return findings


def check_disclosure(response):
    findings = []
    server = response.first("Server")
    if server is not None and re.search(r"\d+\.\d+|/\d", server):
        findings.append(Finding("MC009", "low", "the Server header shows a version: " + server))
    if response.first("X-Powered-By") is not None:
        findings.append(Finding("MC009", "low", "the X-Powered-By header is present"))
    if any(pattern.search(response.body) for pattern in TRACE_PATTERNS):
        findings.append(Finding("MC017", "high", "the response body shows a stack trace"))
    if any(pattern.search(response.body) for pattern in LISTING_PATTERNS):
        findings.append(Finding("MC018", "medium", "the response body is a directory listing"))
    return findings


def check_cors_and_cache(response):
    findings = []
    origin = response.first("Access-Control-Allow-Origin")
    credentials = (response.first("Access-Control-Allow-Credentials") or "").strip().lower() == "true"
    if origin is not None and origin.strip() == "*" and credentials:
        findings.append(Finding("MC015", "high", "CORS allows every origin together with credentials"))
    if origin is not None and origin.strip().lower() == "null":
        findings.append(Finding("MC015", "high", "CORS allows the null origin"))
    if response.values("Set-Cookie"):
        cache = (response.first("Cache-Control") or "").lower()
        if "no-store" not in [token.strip() for token in cache.split(",")]:
            findings.append(Finding("MC016", "medium", "a response that sets a cookie needs Cache-Control: no-store"))
    return findings


def audit(response):
    findings = []
    for check in (check_csp, check_headers, check_cookies, check_disclosure, check_cors_and_cache):
        findings.extend(check(response))
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f.severity], f.rule, f.message))


def fetch(url, timeout=5):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("the URL must start with http:// or https://")
    cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    connection = cls(parts.hostname, parts.port, timeout=timeout)
    try:
        target = (parts.path or "/") + ("?" + parts.query if parts.query else "")
        connection.request("GET", target, headers={"User-Agent": "header-auditor"})
        reply = connection.getresponse()
        body = reply.read(65536).decode("utf-8", "replace")
        return Response(reply.status, reply.getheaders(), body, parts.scheme == "https")
    finally:
        connection.close()


def format_report(findings):
    return "\n".join(f"{f.severity.upper():<6} {f.rule} {f.message}" for f in findings)


def main(argv):
    args = [arg for arg in argv[1:] if arg != "--json"]
    if len(args) != 1:
        print("usage: auditor.py URL [--json]", file=sys.stderr)
        return 2
    try:
        findings = audit(fetch(args[0]))
    except (OSError, ValueError, http.client.HTTPException) as error:
        print("error: " + str(error), file=sys.stderr)
        return 2
    if "--json" in argv:
        print(json.dumps([f.__dict__ for f in findings], indent=2))
    elif findings:
        print(format_report(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
