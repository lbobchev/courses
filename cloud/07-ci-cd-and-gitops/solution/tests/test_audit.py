import contextlib
import io
import unittest
from pathlib import Path

from pipekit import audit_workflow, load_workflow
from pipekit.audit import exit_code, main

ROOT = Path(__file__).resolve().parent.parent
SHA = "0123456789abcdef0123456789abcdef01234567"


def audit(text):
    return audit_workflow(load_workflow(text))


def rules(text):
    return [finding.rule for finding in audit(text)]


class LoadTests(unittest.TestCase):
    def test_on_key_is_kept_as_on(self):
        document = load_workflow("on: push\njobs: {}\n")
        self.assertIn("on", document)
        self.assertNotIn(True, document)
        self.assertEqual(document["on"], "push")

    def test_a_workflow_must_be_a_mapping(self):
        for text in ("- a\n- b\n", "just text\n", ""):
            with self.assertRaises(ValueError):
                load_workflow(text)


class PinningTests(unittest.TestCase):
    def wrap(self, uses):
        return f"on: push\npermissions: {{}}\njobs:\n  a:\n    runs-on: x\n    steps:\n      - uses: {uses}\n"

    def test_tag_and_branch_refs_are_findings(self):
        for uses in ("actions/checkout@v4", "actions/checkout@main", "actions/checkout", "actions/checkout@" + SHA[:39]):
            with self.subTest(uses=uses):
                self.assertEqual(rules(self.wrap(uses)), ["GHA-PIN-001"])

    def test_full_sha_is_fine(self):
        self.assertEqual(rules(self.wrap("actions/checkout@" + SHA)), [])

    def test_uppercase_sha_is_not_accepted(self):
        self.assertEqual(rules(self.wrap("actions/checkout@" + SHA.upper())), ["GHA-PIN-001"])

    def test_local_actions_are_fine(self):
        self.assertEqual(rules(self.wrap("./.github/actions/deploy")), [])

    def test_docker_images_need_a_digest(self):
        self.assertEqual(rules(self.wrap("docker://alpine:3.20")), ["GHA-PIN-001"])
        self.assertEqual(rules(self.wrap("docker://alpine@sha256:" + "ab" * 32)), [])

    def test_reusable_workflow_call_is_checked(self):
        text = "on: push\npermissions: {}\njobs:\n  call:\n    uses: org/repo/.github/workflows/x.yml@main\n"
        (finding,) = audit(text)
        self.assertEqual((finding.rule, finding.location), ("GHA-PIN-001", "jobs.call"))

    def test_finding_location_names_the_step(self):
        (finding,) = audit(self.wrap("actions/checkout@v4"))
        self.assertEqual(finding.location, "jobs.a.steps[0]")
        self.assertEqual(finding.severity, "medium")


class PermissionTests(unittest.TestCase):
    def test_no_permissions_anywhere(self):
        text = "on: push\njobs:\n  a:\n    runs-on: x\n  b:\n    runs-on: x\n"
        self.assertEqual([(f.rule, f.location) for f in audit(text)], [("GHA-PERM-001", "jobs.a"), ("GHA-PERM-001", "jobs.b")])

    def test_workflow_level_permissions_cover_all_jobs(self):
        text = "on: push\npermissions:\n  contents: read\njobs:\n  a:\n    runs-on: x\n"
        self.assertEqual(rules(text), [])

    def test_job_level_permissions_are_enough_for_that_job(self):
        text = "on: push\njobs:\n  a:\n    runs-on: x\n    permissions: {}\n  b:\n    runs-on: x\n"
        self.assertEqual([f.location for f in audit(text)], ["jobs.b"])

    def test_write_all_is_high(self):
        text = "on: push\npermissions: write-all\njobs:\n  a:\n    runs-on: x\n"
        (finding,) = audit(text)
        self.assertEqual((finding.rule, finding.severity, finding.location), ("GHA-PERM-002", "high", "workflow"))
        text = "on: push\njobs:\n  a:\n    runs-on: x\n    permissions: write-all\n"
        (finding,) = audit(text)
        self.assertEqual((finding.rule, finding.location), ("GHA-PERM-002", "jobs.a"))

    def test_workflow_level_write_scope(self):
        text = "on: push\npermissions:\n  contents: write\n  packages: write\n  issues: read\njobs:\n  a:\n    runs-on: x\n"
        (finding,) = audit(text)
        self.assertEqual(finding.rule, "GHA-PERM-003")
        self.assertIn("contents, packages", finding.message)

    def test_empty_permissions_is_the_safest(self):
        text = "on: push\npermissions: {}\njobs:\n  a:\n    runs-on: x\n"
        self.assertEqual(rules(text), [])


class CredentialTests(unittest.TestCase):
    def wrap(self, body):
        return f"on: push\npermissions: {{}}\njobs:\n  a:\n    runs-on: x\n    steps:\n{body}"

    def test_long_lived_cloud_secrets_are_found(self):
        for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AZURE_CLIENT_SECRET", "GCP_SERVICE_ACCOUNT_KEY", "GOOGLE_CREDENTIALS"):
            with self.subTest(name=name):
                body = f"      - run: deploy\n        env:\n          X: ${{{{ secrets.{name} }}}}\n"
                (finding,) = audit(self.wrap(body))
                self.assertEqual(finding.rule, "GHA-OIDC-001")
                self.assertIn(name, finding.message)

    def test_other_secrets_are_fine(self):
        body = "      - run: deploy\n        env:\n          X: ${{ secrets.SLACK_WEBHOOK }}\n"
        self.assertEqual(rules(self.wrap(body)), [])

    def test_job_and_workflow_env_are_scanned(self):
        text = (
            "on: push\npermissions: {}\nenv:\n  A: ${{ secrets.AWS_ACCESS_KEY_ID }}\n"
            "jobs:\n  a:\n    runs-on: x\n    env:\n      B: ${{ secrets.AZURE_CREDENTIALS }}\n"
        )
        self.assertEqual([(f.location) for f in audit(text)], ["jobs.a", "workflow"])

    def test_oidc_setup_has_no_finding(self):
        text = (
            "on: push\njobs:\n  a:\n    runs-on: x\n    permissions:\n      id-token: write\n"
            "      contents: read\n    steps:\n      - uses: ./login\n        with:\n          role-to-assume: arn:aws:iam::123456789012:role/example\n"
        )
        self.assertEqual(rules(text), [])


class InjectionTests(unittest.TestCase):
    def wrap(self, step, extra="on: pull_request\n"):
        return f"{extra}permissions: {{}}\njobs:\n  a:\n    runs-on: x\n    steps:\n{step}"

    def test_untrusted_expression_in_run(self):
        for expression in (
            "github.event.pull_request.title",
            "github.event.issue.body",
            "github.head_ref",
            "github.event.comment.body",
            "github.event.head_commit.message",
            "github.event.pull_request.head.ref",
            "github.event.commits[0].message",
        ):
            with self.subTest(expression=expression):
                step = f"      - run: echo '${{{{ {expression} }}}}'\n"
                (finding,) = audit(self.wrap(step))
                self.assertEqual((finding.rule, finding.severity), ("GHA-INJ-001", "high"))

    def test_trusted_expressions_are_fine(self):
        for expression in ("github.sha", "github.repository", "runner.os", "secrets.SLACK_WEBHOOK"):
            step = f"      - run: echo '${{{{ {expression} }}}}'\n"
            self.assertEqual(rules(self.wrap(step)), [], expression)

    def test_env_indirection_is_the_fix(self):
        step = "      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        run: echo \"$TITLE\"\n"
        self.assertEqual(rules(self.wrap(step)), [])

    def test_github_script_body_is_checked(self):
        step = "      - uses: actions/github-script@" + SHA + "\n        with:\n          script: |\n            core.info('${{ github.event.issue.title }}')\n"
        self.assertEqual(rules(self.wrap(step)), ["GHA-INJ-001"])

    def test_two_expressions_in_one_step_give_two_findings(self):
        step = "      - run: echo ${{ github.head_ref }} ${{ github.event.issue.title }}\n"
        self.assertEqual(rules(self.wrap(step)), ["GHA-INJ-001", "GHA-INJ-001"])

    def test_pull_request_target_with_head_checkout(self):
        checkout = "      - uses: actions/checkout@" + SHA + "\n        with:\n          ref: ${{ github.event.pull_request.head.sha }}\n"
        self.assertEqual(rules(self.wrap(checkout, "on: pull_request_target\n")), ["GHA-INJ-002"])
        self.assertEqual(rules(self.wrap(checkout, "on:\n  pull_request_target:\n    types: [opened]\n")), ["GHA-INJ-002"])
        self.assertEqual(rules(self.wrap(checkout, "on: [push, pull_request_target]\n")), ["GHA-INJ-002"])

    def test_same_checkout_on_pull_request_is_fine(self):
        checkout = "      - uses: actions/checkout@" + SHA + "\n        with:\n          ref: ${{ github.event.pull_request.head.sha }}\n"
        self.assertEqual(rules(self.wrap(checkout, "on: pull_request\n")), [])

    def test_pull_request_target_with_default_checkout_is_fine(self):
        checkout = "      - uses: actions/checkout@" + SHA + "\n"
        self.assertEqual(rules(self.wrap(checkout, "on: pull_request_target\n")), [])


class FixtureTests(unittest.TestCase):
    def audit_file(self, name):
        return audit((ROOT / name).read_text(encoding="utf-8"))

    def test_good_fixture_has_no_findings(self):
        self.assertEqual(self.audit_file("fixtures/good.yml"), [])

    def test_bad_fixture_covers_every_rule(self):
        findings = self.audit_file("fixtures/bad.yml")
        self.assertEqual(
            sorted({f.rule for f in findings}),
            ["GHA-INJ-001", "GHA-INJ-002", "GHA-OIDC-001", "GHA-PERM-001", "GHA-PERM-002", "GHA-PIN-001"],
        )
        self.assertEqual(len(findings), 10)

    def test_findings_are_sorted_by_location(self):
        findings = self.audit_file("fixtures/bad.yml")
        locations = [f.location for f in findings]
        self.assertEqual(locations, sorted(locations))

    def test_the_deploy_workflow_passes_the_audit(self):
        self.assertEqual(self.audit_file("workflows/deploy.yml"), [])
        self.assertGreaterEqual(len(self.audit_file("fixtures/bad.yml")), 6)


class CliTests(unittest.TestCase):
    def test_exit_code_follows_the_severity_limit(self):
        findings = audit((ROOT / "fixtures/bad.yml").read_text(encoding="utf-8"))
        self.assertEqual(exit_code(findings, "high"), 1)
        self.assertEqual(exit_code([], "low"), 0)
        low_only = [f for f in findings if f.severity == "medium"][:1]
        self.assertEqual(exit_code(low_only, "high"), 0)
        self.assertEqual(exit_code(low_only, "medium"), 1)

    def test_main_returns_the_status(self):
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            self.assertEqual(main([str(ROOT / "fixtures/good.yml")]), 0)
            self.assertEqual(main([str(ROOT / "fixtures/bad.yml")]), 1)
            self.assertEqual(main([]), 2)
        self.assertIn("GHA-PERM-002", sink.getvalue())


if __name__ == "__main__":
    unittest.main()
