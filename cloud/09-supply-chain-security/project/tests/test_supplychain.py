import copy
import os
import shutil
import tempfile
import unittest

import supplychain as sc

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def fixture(name):
    return sc.load_json(os.path.join(FIX, name))


class ProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.artifact = os.path.join(self.tmp, "example-app.tar.gz")
        with open(self.artifact, "wb") as handle:
            handle.write(b"artifact bytes\n" * 10000)
        self.sha = sc.sha256_file(self.artifact)
        self.statement = fixture("provenance.json")
        self.statement["subject"][0]["digest"]["sha256"] = self.sha
        self.policy = fixture("policy.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_sha256_matches_hashlib(self):
        import hashlib

        with open(self.artifact, "rb") as handle:
            self.assertEqual(self.sha, hashlib.sha256(handle.read()).hexdigest())

    def test_valid_statement_passes(self):
        self.assertEqual(sc.verify_provenance(self.statement, self.artifact, self.policy), [])

    def test_wrong_statement_type(self):
        self.statement["_type"] = "https://in-toto.io/Statement/v0.1"
        self.assertEqual(sc.check_statement(self.statement), ["wrong _type"])

    def test_wrong_predicate_type_and_missing_subject(self):
        self.statement["predicateType"] = "https://example.com/other"
        self.statement["subject"] = []
        self.assertEqual(sc.check_statement(self.statement), ["wrong predicateType", "no subject"])

    def test_missing_predicate(self):
        del self.statement["predicate"]
        self.assertEqual(sc.check_statement(self.statement), ["no predicate"])

    def test_subject_digest_must_equal_artifact_hash(self):
        self.statement["subject"][0]["digest"]["sha256"] = "0" * 64
        problems = sc.verify_provenance(self.statement, self.artifact, self.policy)
        self.assertEqual(problems, ["no subject has the artifact sha256"])

    def test_changed_artifact_fails(self):
        with open(self.artifact, "ab") as handle:
            handle.write(b"x")
        problems = sc.verify_provenance(self.statement, self.artifact, self.policy)
        self.assertEqual(problems, ["no subject has the artifact sha256"])

    def test_second_subject_can_match(self):
        other = copy.deepcopy(self.statement["subject"][0])
        other["digest"]["sha256"] = "1" * 64
        self.statement["subject"].insert(0, other)
        self.assertEqual(sc.check_subject(self.statement, self.sha), [])

    def test_untrusted_builder(self):
        self.statement["predicate"]["runDetails"]["builder"]["id"] = "https://evil.example/builder"
        problems = sc.check_builder(self.statement, self.policy)
        self.assertEqual(len(problems), 1)
        self.assertIn("evil.example", problems[0])

    def test_wrong_source_repository(self):
        params = self.statement["predicate"]["buildDefinition"]["externalParameters"]
        params["repository"] = "https://github.com/fork-org/example-repo"
        problems = sc.verify_provenance(self.statement, self.artifact, self.policy)
        self.assertEqual(len(problems), 1)
        self.assertIn("fork-org", problems[0])

    def test_problems_add_up(self):
        self.statement["subject"][0]["digest"]["sha256"] = "0" * 64
        self.statement["predicate"]["runDetails"]["builder"]["id"] = "x"
        params = self.statement["predicate"]["buildDefinition"]["externalParameters"]
        params["repository"] = "y"
        self.assertEqual(len(sc.verify_provenance(self.statement, self.artifact, self.policy)), 3)


class SbomDiffTest(unittest.TestCase):
    def test_component_key_uses_purl_without_version(self):
        self.assertEqual(sc.component_key({"name": "a", "purl": "pkg:pypi/a@1.0"}), "pkg:pypi/a")

    def test_component_key_falls_back_to_group_and_name(self):
        self.assertEqual(sc.component_key({"name": "core", "group": "org.example"}), "org.example/core")
        self.assertEqual(sc.component_key({"name": "solo"}), "/solo")

    def test_diff(self):
        result = sc.diff_sboms(fixture("bom_v1.json"), fixture("bom_v2.json"))
        self.assertEqual(result["added"], ["pkg:pypi/certifi"])
        self.assertEqual(result["removed"], ["pkg:npm/left-pad"])
        self.assertEqual(
            result["changed"],
            [("org.example/core", "1.0.0", "1.1.0"), ("pkg:pypi/requests", "2.31.0", "2.32.3")],
        )

    def test_same_document_has_no_difference(self):
        bom = fixture("bom_v1.json")
        self.assertEqual(sc.diff_sboms(bom, bom), {"added": [], "removed": [], "changed": []})

    def test_rejects_other_formats(self):
        with self.assertRaises(ValueError):
            sc.diff_sboms(fixture("bom_v1.json"), fixture("not_cyclonedx.json"))


if __name__ == "__main__":
    unittest.main()
