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
    # TODO(1): read the JSON file. Raise ValueError if the major part of format_version is not "1".
    return {}


def _after(change):
    return change.get("change", {}).get("after") or {}


def check_public_bucket(change):
    # TODO(2): for type aws_s3_bucket, return a Violation("public-bucket", ...) when the acl is in PUBLIC_ACLS.
    return []


def check_open_admin_port(change):
    # TODO(3): for type aws_security_group, check each ingress rule. cidr_blocks and ipv6_cidr_blocks
    # may contain an entry of OPEN_CIDRS. Report each port of ADMIN_PORTS inside from_port..to_port.
    return []


def check_required_tags(change, required):
    # TODO(4): skip a resource whose "after" has no "tags" key. A null tags value counts as no tags.
    # Message: "missing tags: " plus the missing keys in the order of `required`.
    return []


def check_unencrypted_volume(change):
    # TODO(5): for type aws_ebs_volume, report a volume whose "encrypted" value is not True.
    return []


def check_destroy(change):
    # TODO(6): report a change whose actions contain "delete". This includes both replace forms.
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
