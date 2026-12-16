import unittest
from pathlib import Path

from policycheck.dockerfile import check_dockerfile, parse_instructions

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
DIGEST = "@sha256:" + "0" * 64


def ids(text):
    return sorted(f.rule_id for f in check_dockerfile(text))


class ParseTests(unittest.TestCase):
    def test_joins_continuation_lines(self):
        text = "FROM alpine:3.20\nRUN apk add \\\n    curl \\\n    jq\n"
        self.assertEqual(
            parse_instructions(text),
            [(1, "FROM", "alpine:3.20"), (2, "RUN", "apk add curl jq")],
        )

    def test_skips_comments_and_blank_lines(self):
        text = "# base\n\nfrom alpine:3.20\n  # note\nuser 1000\n"
        self.assertEqual(
            parse_instructions(text),
            [(3, "FROM", "alpine:3.20"), (5, "USER", "1000")],
        )

    def test_comment_inside_continuation_is_skipped(self):
        text = "RUN echo a \\\n# remark\n && echo b\n"
        self.assertEqual(parse_instructions(text), [(1, "RUN", "echo a && echo b")])


class BaseImageTests(unittest.TestCase):
    def test_latest_tag_is_flagged(self):
        self.assertIn("DF001", ids("FROM ubuntu:latest\nUSER 1000\n"))

    def test_missing_tag_is_flagged(self):
        self.assertIn("DF001", ids("FROM ubuntu\nUSER 1000\n"))

    def test_fixed_tag_is_not_df001_but_lacks_digest(self):
        found = ids("FROM ubuntu:24.04\nUSER 1000\n")
        self.assertNotIn("DF001", found)
        self.assertIn("DF002", found)

    def test_digest_satisfies_both_rules(self):
        self.assertEqual(ids(f"FROM ubuntu:24.04{DIGEST}\nUSER 1000\n"), [])

    def test_registry_port_is_not_a_tag(self):
        self.assertIn("DF001", ids("FROM registry.example.com:5000/team/app\nUSER 1000\n"))

    def test_scratch_and_stage_alias_are_ignored(self):
        text = f"FROM golang:1.24{DIGEST} AS build\nFROM build\nUSER 1000\n"
        self.assertEqual(ids(text), [])
        self.assertEqual(ids("FROM scratch\nUSER 1000\n"), [])

    def test_platform_option_is_skipped(self):
        found = ids("FROM --platform=linux/amd64 ubuntu:latest\nUSER 1000\n")
        self.assertIn("DF001", found)


class UserTests(unittest.TestCase):
    def test_missing_user_is_flagged(self):
        self.assertIn("DF003", ids(f"FROM alpine:3.20{DIGEST}\n"))

    def test_root_user_is_flagged(self):
        for user in ("root", "0", "0:0", "ROOT"):
            with self.subTest(user=user):
                self.assertIn("DF003", ids(f"FROM alpine:3.20{DIGEST}\nUSER {user}\n"))

    def test_last_user_wins(self):
        self.assertEqual(ids(f"FROM alpine:3.20{DIGEST}\nUSER root\nUSER 1000\n"), [])
        self.assertIn("DF003", ids(f"FROM alpine:3.20{DIGEST}\nUSER 1000\nUSER root\n"))

    def test_only_the_final_stage_counts(self):
        text = f"FROM golang:1.24{DIGEST} AS build\nUSER root\nFROM alpine:3.20{DIGEST}\nUSER 1000\n"
        self.assertEqual(ids(text), [])

    def test_location_names_the_line(self):
        finding = check_dockerfile(f"FROM alpine:3.20{DIGEST}\nUSER root\n")[0]
        self.assertEqual(finding.location, "Dockerfile line 2")


class CommandTests(unittest.TestCase):
    base = f"FROM alpine:3.20{DIGEST}\nUSER 1000\n"

    def test_remote_add(self):
        self.assertIn("DF004", ids(self.base + "ADD https://example.com/a.tgz /opt/\n"))
        self.assertNotIn("DF004", ids(self.base + "ADD app.tgz /opt/\n"))

    def test_secret_names_in_env_and_arg(self):
        self.assertIn("DF005", ids(self.base + "ENV DB_PASSWORD=example\n"))
        self.assertIn("DF005", ids(self.base + "ARG API_KEY\n"))
        self.assertIn("DF005", ids(self.base + "ENV MODE=prod AUTH_TOKEN=example\n"))
        self.assertNotIn("DF005", ids(self.base + "ENV MODE=prod\n"))

    def test_pipe_to_shell(self):
        self.assertIn("DF006", ids(self.base + "RUN curl -fsSL https://example.com/i.sh | sh\n"))
        self.assertIn("DF006", ids(self.base + "RUN wget -qO- https://example.com/i.sh | sudo bash\n"))
        self.assertNotIn("DF006", ids(self.base + "RUN curl -fsSLo /tmp/i.sh https://example.com/i.sh\n"))

    def test_wide_chmod(self):
        self.assertIn("DF007", ids(self.base + "RUN chmod -R 777 /opt\n"))
        self.assertNotIn("DF007", ids(self.base + "RUN chmod 755 /opt\n"))


class SampleTests(unittest.TestCase):
    def test_good_sample_is_clean(self):
        self.assertEqual(check_dockerfile((SAMPLES / "Dockerfile.good").read_text()), [])

    def test_bad_sample_hits_every_family(self):
        found = set(ids((SAMPLES / "Dockerfile.bad").read_text()))
        self.assertEqual(found, {"DF001", "DF002", "DF003", "DF004", "DF005", "DF006", "DF007"})


if __name__ == "__main__":
    unittest.main()
