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
    # TODO(1): MC001 (no policy), MC002 (script sources allow unsafe-inline, unsafe-eval, *, http:, https:, data:,
    #          or the policy has no script-src and no default-src), MC003 (no frame-ancestors and no X-Frame-Options).
    #          'unsafe-inline' is harmless when the same source list has a nonce or a hash.
    return []


def check_headers(response):
    # TODO(2): MC004 and MC005 (HSTS, only for HTTPS), MC006 (nosniff), MC007 (Referrer-Policy), MC008 (Permissions-Policy).
    return []


def parse_set_cookie(value):
    parts = [part.strip() for part in value.split(";")]
    name, _, _ = parts[0].partition("=")
    attributes = {}
    for part in parts[1:]:
        key, _, setting = part.partition("=")
        attributes[key.strip().lower()] = setting.strip()
    return name.strip(), attributes


def check_cookies(response):
    # TODO(3): MC010 to MC014 for every Set-Cookie header. Use parse_set_cookie.
    return []


def check_disclosure(response):
    # TODO(4): MC009 (Server with a version, X-Powered-By), MC017 (stack trace in the body), MC018 (directory listing).
    return []


def check_cors_and_cache(response):
    # TODO(5): MC015 (wildcard origin with credentials, null origin), MC016 (cookie without Cache-Control: no-store).
    return []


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
