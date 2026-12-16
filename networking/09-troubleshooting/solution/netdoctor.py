import argparse
import http.client
import json
import math
import socket
import ssl
import sys
import time


def classify_error(exc):
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "certificate"
    if isinstance(exc, ssl.SSLError):
        return "tls"
    if isinstance(exc, ConnectionRefusedError):
        return "refused"
    if isinstance(exc, ConnectionResetError):
        return "reset"
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, socket.gaierror):
        return "dns"
    return "other"


def result(name, ok, state, detail, **extra):
    return {"name": name, "ok": ok, "state": state, "detail": detail, **extra}


def check_port(host, port, timeout=3.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except OSError as exc:
        return result("port", False, classify_error(exc), str(exc))
    return result("port", True, "open", f"{host}:{port} accepts connections")


def check_http(host, port, path="/", timeout=3.0):
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("GET", path)
        status = conn.getresponse().status
    except (OSError, http.client.HTTPException) as exc:
        return result("http", False, classify_error(exc), str(exc))
    finally:
        conn.close()
    ok = 200 <= status < 400
    return result("http", ok, "ok" if ok else "http_error", f"status {status}", status=status)


def days_left(not_after, now):
    return math.floor((ssl.cert_time_to_seconds(not_after) - now) / 86400)


def check_tls(host, port, cafile=None, timeout=3.0, warn_days=14, now=None):
    now = time.time() if now is None else now
    context = ssl.create_default_context(cafile=cafile)
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                version = tls.version()
                left = days_left(tls.getpeercert()["notAfter"], now)
    except OSError as exc:
        return result("tls", False, classify_error(exc), str(exc))
    if left < warn_days:
        return result("tls", False, "expiring", f"certificate has {left} days left",
                      version=version, days_left=left)
    return result("tls", True, "ok", f"{version}, {left} days left",
                  version=version, days_left=left)


def build_report(target, checks):
    return {"target": target, "ok": all(check["ok"] for check in checks), "checks": checks}


def run_checks(host, port, tls_port=None, cafile=None, path="/"):
    checks = [check_port(host, port), check_http(host, port, path)]
    if tls_port is not None:
        checks.append(check_tls(host, tls_port, cafile=cafile))
    return build_report(f"{host}:{port}", checks)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check one network target.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--tls-port", type=int)
    parser.add_argument("--cafile")
    parser.add_argument("--path", default="/")
    args = parser.parse_args(argv)
    report = run_checks(args.host, args.port, args.tls_port, args.cafile, args.path)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
