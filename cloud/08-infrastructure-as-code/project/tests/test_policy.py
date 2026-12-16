import os
import unittest

import policycheck as pc

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def fixture(name):
    return pc.load_plan(os.path.join(FIX, name))


def change(plan, address):
    return next(c for c in plan["resource_changes"] if c["address"] == address)


class LoadPlanTest(unittest.TestCase):
    def test_reads_a_plan(self):
        plan = fixture("plan_good.json")
        self.assertEqual(len(plan["resource_changes"]), 4)

    def test_rejects_unknown_major_version(self):
        with self.assertRaises(ValueError):
            fixture("plan_v2.json")


class RuleTest(unittest.TestCase):
    def setUp(self):
        self.bad = fixture("plan_bad.json")
        self.good = fixture("plan_good.json")

    def test_public_bucket(self):
        found = pc.check_public_bucket(change(self.bad, "aws_s3_bucket.assets"))
        self.assertEqual([v.rule for v in found], ["public-bucket"])
        self.assertEqual(pc.check_public_bucket(change(self.good, "aws_s3_bucket.logs")), [])

    def test_open_admin_port_in_a_range_and_in_ipv6(self):
        found = pc.check_open_admin_port(change(self.bad, "aws_security_group.admin"))
        messages = sorted(v.message for v in found)
        self.assertEqual(
            messages,
            ["port 22 is open to the internet", "port 3389 is open to the internet"],
        )

    def test_open_https_and_closed_ssh_are_allowed(self):
        self.assertEqual(pc.check_open_admin_port(change(self.good, "aws_security_group.web")), [])

    def test_missing_tags(self):
        required = ("owner", "cost-center")
        found = pc.check_required_tags(change(self.bad, "aws_security_group.admin"), required)
        self.assertEqual(found[0].message, "missing tags: cost-center")
        null_tags = pc.check_required_tags(change(self.bad, "aws_ebs_volume.scratch"), required)
        self.assertEqual(null_tags[0].message, "missing tags: owner, cost-center")

    def test_resource_without_a_tags_attribute_is_skipped(self):
        item = {"address": "x.y", "type": "x", "change": {"actions": ["create"], "after": {"a": 1}}}
        self.assertEqual(pc.check_required_tags(item, ("owner",)), [])

    def test_unencrypted_volume(self):
        found = pc.check_unencrypted_volume(change(self.bad, "aws_ebs_volume.scratch"))
        self.assertEqual([v.rule for v in found], ["unencrypted-volume"])
        self.assertEqual(pc.check_unencrypted_volume(change(self.good, "aws_ebs_volume.data")), [])

    def test_destroy_detects_delete_and_replace(self):
        self.assertEqual(len(pc.check_destroy(change(self.bad, "aws_instance.old"))), 1)
        self.assertEqual(len(pc.check_destroy(change(self.bad, "aws_db_instance.main"))), 1)
        self.assertEqual(pc.check_destroy(change(self.bad, "aws_s3_bucket.assets")), [])


class CheckPlanTest(unittest.TestCase):
    def test_good_plan_has_no_violation(self):
        self.assertEqual(pc.check_plan(fixture("plan_good.json")), [])

    def test_bad_plan_violations(self):
        found = pc.check_plan(fixture("plan_bad.json"))
        pairs = [(v.rule, v.address) for v in found]
        self.assertEqual(
            pairs,
            [
                ("destroy", "aws_db_instance.main"),
                ("destroy", "aws_instance.old"),
                ("missing-tags", "aws_ebs_volume.scratch"),
                ("missing-tags", "aws_security_group.admin"),
                ("open-admin-port", "aws_security_group.admin"),
                ("open-admin-port", "aws_security_group.admin"),
                ("public-bucket", "aws_s3_bucket.assets"),
                ("unencrypted-volume", "aws_ebs_volume.scratch"),
            ],
        )

    def test_deleted_resource_gets_only_the_destroy_rule(self):
        found = pc.check_plan(fixture("plan_bad.json"))
        self.assertEqual([v.rule for v in found if v.address == "aws_instance.old"], ["destroy"])

    def test_data_sources_are_ignored(self):
        plan = {"format_version": "1.0", "resource_changes": [
            {"address": "data.x.y", "mode": "data", "type": "x", "change": {"actions": ["read"], "after": {"tags": None}}}]}
        self.assertEqual(pc.check_plan(plan), [])


if __name__ == "__main__":
    unittest.main()
