import json
from typing import NamedTuple

ADMIN_PORTS = (22, 3389)
PUBLIC_ACLS = ("public-read", "public-read-write", "authenticated-read")
OPEN_CIDRS = ("0.0.0.0/0", "::/0")


class Violation(NamedTuple):
    rule: str
    address: str
    message: str


def load_plan(path):
    with open(path, encoding="utf-8") as handle:
        plan = json.load(handle)
    version = str(plan.get("format_version", ""))
    if version.split(".")[0] != "1":
        raise ValueError(f"unsupported plan format_version: {version!r}")
    return plan


def _after(change):
    return change.get("change", {}).get("after") or {}


def check_public_bucket(change):
    if change["type"] != "aws_s3_bucket":
        return []
    acl = _after(change).get("acl")
    if acl in PUBLIC_ACLS:
        return [Violation("public-bucket", change["address"], f"bucket ACL is {acl}")]
    return []


def check_open_admin_port(change):
    if change["type"] != "aws_security_group":
        return []
    found = []
    for rule in _after(change).get("ingress") or []:
        cidrs = (rule.get("cidr_blocks") or []) + (rule.get("ipv6_cidr_blocks") or [])
        if not any(cidr in OPEN_CIDRS for cidr in cidrs):
            continue
        low, high = rule.get("from_port", 0), rule.get("to_port", 0)
        for port in ADMIN_PORTS:
            if low <= port <= high:
                message = f"port {port} is open to the internet"
                found.append(Violation("open-admin-port", change["address"], message))
    return found


def check_required_tags(change, required):
    after = _after(change)
    if "tags" not in after:
        return []
    tags = after["tags"] or {}
    missing = [key for key in required if key not in tags]
    if missing:
        message = "missing tags: " + ", ".join(missing)
        return [Violation("missing-tags", change["address"], message)]
    return []


def check_unencrypted_volume(change):
    if change["type"] != "aws_ebs_volume":
        return []
    if _after(change).get("encrypted") is not True:
        return [Violation("unencrypted-volume", change["address"], "volume is not encrypted")]
    return []


def check_destroy(change):
    if "delete" in change.get("change", {}).get("actions", []):
        return [Violation("destroy", change["address"], "plan deletes this resource")]
    return []


def check_plan(plan, required_tags=("owner", "cost-center")):
    violations = []
    for change in plan.get("resource_changes", []):
        if change.get("mode") != "managed":
            continue
        violations += check_destroy(change)
        if change["change"]["actions"] in (["delete"], ["no-op"]):
            continue
        violations += check_public_bucket(change)
        violations += check_open_admin_port(change)
        violations += check_required_tags(change, required_tags)
        violations += check_unencrypted_volume(change)
    return sorted(violations)
