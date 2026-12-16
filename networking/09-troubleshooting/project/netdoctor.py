import argparse
import http.client
import json
import math
import socket
import ssl
import sys
import time


def classify_error(exc):
    # TODO(1): return "certificate", "tls", "refused", "reset", "timeout", "dns", or "other".
    # ssl.SSLCertVerificationError is a subclass of ssl.SSLError. Test the subclass first.
    raise NotImplementedError("TODO(1)")


def result(name, ok, state, detail, **extra):
    return {"name": name, "ok": ok, "state": state, "detail": detail, **extra}


def check_port(host, port, timeout=3.0):
    # TODO(2): open a TCP connection with socket.create_connection.
    # Success: result("port", True, "open", ...). Error: state is classify_error(exc).
    raise NotImplementedError("TODO(2)")


def check_http(host, port, path="/", timeout=3.0):
    # TODO(3): send GET with http.client. ok is True for status 200 to 399.
    # Include status=<int> in the result. A bad status has state "http_error".
    # A network error gives ok False and state classify_error(exc). Close the connection.
    raise NotImplementedError("TODO(3)")


def days_left(not_after, now):
    # TODO(4): whole days from now (Unix time) to not_after (the format of getpeercert()["notAfter"]).
    # Round down. A date in the past gives a negative number. See ssl.cert_time_to_seconds.
    raise NotImplementedError("TODO(4)")


def check_tls(host, port, cafile=None, timeout=3.0, warn_days=14, now=None):
    # TODO(5): connect with ssl.create_default_context(cafile=cafile) and server_hostname=host.
    # Read tls.version() and days_left(tls.getpeercert()["notAfter"], now).
    # Fewer than warn_days days left: ok False, state "expiring". Else ok True, state "ok".
    # Include version=... and days_left=... in both results. An OSError gives classify_error(exc).
    raise NotImplementedError("TODO(5)")


def build_report(target, checks):
    # TODO(6): return {"target": target, "ok": <all checks ok>, "checks": checks}.
    raise NotImplementedError("TODO(6)")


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
