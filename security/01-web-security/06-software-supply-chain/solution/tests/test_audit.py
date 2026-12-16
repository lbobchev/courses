import io
import json
import os
import unittest
from datetime import datetime, timezone

import audit

HERE = os.path.dirname(os.path.abspath(__file__))
NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


def fixture(name):
    return os.path.join(HERE, "fixtures", name)


def read(name):
    with open(fixture(name), encoding="utf-8") as handle:
        return handle.read()


def load(name):
    return json.loads(read(name))


def rules(findings):
    return sorted((f.rule, f.subject) for f in findings)


class RequirementsTest(unittest.TestCase):
    def test_parser_joins_continuation_lines(self):
        reqs = audit.parse_requirements(read("requirements-good.txt"))
        self.assertEqual([r.name for r in reqs], ["tinyjson", "gridparse"])
        self.assertEqual(len(reqs[0].hashes), 2)
        self.assertEqual(reqs[1].line, 5)

    def test_good_file_has_no_findings(self):
        self.assertEqual(audit.audit_requirements(read("requirements-good.txt")), [])

    def test_unpinned_entries(self):
        found = rules(audit.audit_requirements(read("requirements-bad.txt")))
        self.assertIn(("unpinned", "tinyjson (line 2)"), found)
        self.assertIn(("unpinned", "wildcard (line 9)"), found)

    def test_missing_hash(self):
        found = rules(audit.audit_requirements(read("requirements-bad.txt")))
        self.assertIn(("missing-hash", "gridparse (line 3)"), found)
        self.assertIn(("missing-hash", "tinyjson (line 2)"), found)

    def test_weak_hash_algorithm(self):
        found = rules(audit.audit_requirements(read("requirements-bad.txt")))
        self.assertIn(("bad-hash", "quickcsv (line 4)"), found)

    def test_direct_url(self):
        found = rules(audit.audit_requirements(read("requirements-bad.txt")))
        self.assertIn(("direct-url", "acme-http (line 6)"), found)

    def test_pinned_with_valid_hash_is_clean(self):
        found = rules(audit.audit_requirements(read("requirements-bad.txt")))
        self.assertNotIn("tinyjsom (line 7)", [subject for _, subject in found])

    def test_all_findings_are_errors(self):
        findings = audit.audit_requirements(read("requirements-bad.txt"))
        self.assertTrue(findings)
        self.assertTrue(all(f.severity == "error" for f in findings))


class PackageLockTest(unittest.TestCase):
    def setUp(self):
        self.found = rules(audit.audit_package_lock(load("package-lock-bad.json")))

    def test_good_lock_has_no_findings(self):
        self.assertEqual(audit.audit_package_lock(load("package-lock-good.json")), [])

    def test_lockfile_version(self):
        self.assertIn(("lockfile-version", "package-lock.json"), self.found)

    def test_missing_integrity(self):
        self.assertIn(("missing-integrity", "gridparse@0.9.3"), self.found)

    def test_plain_http(self):
        self.assertIn(("insecure-transport", "quickcsv@1.2.0"), self.found)

    def test_git_and_mirror_sources(self):
        self.assertIn(("non-registry-source", "acme-fetch@1.0.0"), self.found)
        self.assertIn(("non-registry-source", "mirrorpkg@3.0.0"), self.found)

    def test_mirror_is_allowed_when_configured(self):
        findings = audit.audit_package_lock(load("package-lock-bad.json"), registry="mirror.example.invalid")
        subjects = [f.subject for f in findings if f.rule == "non-registry-source"]
        self.assertNotIn("mirrorpkg@3.0.0", subjects)
        self.assertIn("tinyjson@2.4.1", subjects)

    def test_weak_integrity(self):
        self.assertIn(("weak-integrity", "oldhash@0.1.0"), self.found)

    def test_install_script_is_a_warning(self):
        findings = audit.audit_package_lock(load("package-lock-bad.json"))
        scripts = [f for f in findings if f.rule == "install-script"]
        self.assertEqual([f.subject for f in scripts], ["postinst@1.0.0"])
        self.assertEqual(scripts[0].severity, "warning")

    def test_links_and_workspace_folders_are_skipped(self):
        subjects = [subject for _, subject in self.found]
        self.assertFalse(any("local-lib" in s for s in subjects))

    def test_nested_package_name_is_the_last_path_segment(self):
        names = audit.lock_names(load("package-lock-bad.json"))
        self.assertIn("tinyjsom", names)
        self.assertNotIn("gridparse/node_modules/tinyjsom", names)


class EditDistanceTest(unittest.TestCase):
    def test_known_distances(self):
        self.assertEqual(audit.edit_distance("kitten", "sitting"), 3)
        self.assertEqual(audit.edit_distance("", "abc"), 3)
        self.assertEqual(audit.edit_distance("same", "same"), 0)

    def test_transposition_counts_as_one(self):
        self.assertEqual(audit.edit_distance("ab", "ba"), 1)
        self.assertEqual(audit.edit_distance("tinyjson", "tinyjsno"), 1)

    def test_normalize_name(self):
        self.assertEqual(audit.normalize_name("Tiny_JSON.Parser"), "tiny-json-parser")
        self.assertEqual(audit.normalize_name("a--b"), "a-b")


class LookalikeTest(unittest.TestCase):
    POPULAR = ["tinyjson", "gridparse", "ab"]

    def test_close_name_is_reported(self):
        findings = audit.find_lookalikes(["tinyjsom"], self.POPULAR)
        self.assertEqual([(f.rule, f.subject) for f in findings], [("lookalike", "tinyjsom")])
        self.assertIn("tinyjson", findings[0].detail)

    def test_exact_and_normalized_match_is_not_reported(self):
        self.assertEqual(audit.find_lookalikes(["tinyjson", "TinyJSON"], self.POPULAR), [])

    def test_separator_trick(self):
        self.assertEqual(len(audit.find_lookalikes(["grid-parse"], self.POPULAR)), 1)
        self.assertEqual(len(audit.find_lookalikes(["gridparsee"], self.POPULAR)), 1)

    def test_far_name_is_not_reported(self):
        self.assertEqual(audit.find_lookalikes(["unrelated-tool"], self.POPULAR), [])

    def test_short_popular_names_are_ignored(self):
        self.assertEqual(audit.find_lookalikes(["ac"], self.POPULAR), [])

    def test_max_distance_is_a_parameter(self):
        self.assertEqual(audit.find_lookalikes(["tinyjsxx"], self.POPULAR), [])
        self.assertEqual(len(audit.find_lookalikes(["tinyjsxx"], self.POPULAR, max_distance=2)), 1)


class SbomTest(unittest.TestCase):
    def setUp(self):
        self.deny = load("denylist.json")

    def test_good_sbom(self):
        self.assertEqual(audit.check_sbom(load("sbom-good.cdx.json"), self.deny), [])

    def test_denied_components(self):
        found = rules(audit.check_sbom(load("sbom-bad.cdx.json"), self.deny))
        self.assertIn(("denied", "badpkg-example@1.0.0"), found)
        self.assertIn(("denied", "evil-fixture@7.7.7"), found)

    def test_nested_component_is_checked(self):
        found = rules(audit.check_sbom(load("sbom-bad.cdx.json"), self.deny))
        self.assertIn(("missing-version", "quickcsv@None"), found)

    def test_missing_purl_is_a_warning(self):
        findings = audit.check_sbom(load("sbom-bad.cdx.json"), self.deny)
        purl = [f for f in findings if f.rule == "missing-purl"]
        self.assertEqual([f.subject for f in purl], ["nopurl@1.0.0"])
        self.assertEqual(purl[0].severity, "warning")

    def test_other_version_is_not_denied(self):
        sbom = load("sbom-good.cdx.json")
        sbom["components"].append(
            {"type": "library", "name": "badpkg-example", "version": "2.0.0", "purl": "pkg:pypi/badpkg-example@2.0.0"}
        )
        self.assertEqual(audit.check_sbom(sbom, self.deny), [])

    def test_wrong_format(self):
        findings = audit.check_sbom({"bomFormat": "SPDX"}, self.deny)
        self.assertEqual([f.rule for f in findings], ["bad-format"])

    def test_unsupported_spec_version(self):
        sbom = load("sbom-good.cdx.json")
        sbom["specVersion"] = "1.1"
        self.assertEqual([f.rule for f in audit.check_sbom(sbom, self.deny)], ["bad-spec-version"])


class CooldownTest(unittest.TestCase):
    def test_recent_release_is_blocked(self):
        findings = audit.check_cooldown(load("releases.json"), NOW, 7)
        found = rules(findings)
        self.assertIn(("too-new", "tinyjson@2.4.2"), found)
        self.assertNotIn(("too-new", "gridparse@0.9.3"), found)

    def test_bad_date(self):
        found = rules(audit.check_cooldown(load("releases.json"), NOW, 7))
        self.assertIn(("bad-date", "quickcsv@1.2.1"), found)

    def test_future_date(self):
        entry = [{"name": "x", "version": "1", "published": "2027-01-01T00:00:00Z"}]
        self.assertEqual([f.rule for f in audit.check_cooldown(entry, NOW, 7)], ["bad-date"])

    def test_zero_days_allows_everything_valid(self):
        findings = audit.check_cooldown(load("releases.json")[:2], NOW, 0)
        self.assertEqual(findings, [])


class CliTest(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        code = audit.main(list(argv), out)
        return code, out.getvalue()

    def test_clean_input_exits_zero(self):
        code, text = self.run_cli("--requirements", fixture("requirements-good.txt"), "--lock", fixture("package-lock-good.json"))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(text)["errors"], 0)

    def test_bad_input_exits_one_with_json(self):
        code, text = self.run_cli(
            "--requirements", fixture("requirements-bad.txt"),
            "--lock", fixture("package-lock-bad.json"),
            "--popular", fixture("popular.txt"),
        )
        report = json.loads(text)
        self.assertEqual(code, 1)
        self.assertGreater(report["errors"], 5)
        self.assertGreaterEqual(report["warnings"], 2)
        self.assertIn("lookalike", {f["rule"] for f in report["findings"]})

    def test_sbom_with_denylist(self):
        code, text = self.run_cli("--sbom", fixture("sbom-bad.cdx.json"), "--denylist", fixture("denylist.json"))
        self.assertEqual(code, 1)
        self.assertIn("denied", {f["rule"] for f in json.loads(text)["findings"]})

    def test_cooldown_with_fixed_clock(self):
        code, text = self.run_cli(
            "--releases", fixture("releases.json"), "--min-age-days", "7", "--now", "2026-12-16T00:00:00Z"
        )
        self.assertEqual(code, 1)
        self.assertIn("too-new", {f["rule"] for f in json.loads(text)["findings"]})

    def test_no_input_is_a_usage_error(self):
        code, _ = self.run_cli()
        self.assertEqual(code, 2)

    def test_missing_file_is_a_usage_error(self):
        code, _ = self.run_cli("--lock", fixture("does-not-exist.json"))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
