import unittest

from dflint.lint import lint

PIN = "@sha256:" + "0" * 64


def ids(text):
    return [(f.rule, f.line) for f in lint(text)]


def rule_ids(text):
    return {f.rule for f in lint(text)}


def final(body, image="alpine:3.21" + PIN):
    return f"FROM {image}\nLABEL org.opencontainers.image.source=x\nUSER 1000\n{body}"


class BaseImageTest(unittest.TestCase):
    def test_df001_latest_and_untagged(self):
        self.assertIn(("DF001", 1), ids("FROM alpine:latest\nUSER 1\n"))
        self.assertIn(("DF001", 1), ids("FROM alpine\nUSER 1\n"))

    def test_df001_accepts_tag_and_digest(self):
        self.assertNotIn("DF001", rule_ids("FROM alpine:3.21\nUSER 1\n"))
        self.assertNotIn("DF001", rule_ids("FROM alpine" + PIN + "\nUSER 1\n"))

    def test_df001_registry_port_is_not_a_tag(self):
        self.assertIn("DF001", rule_ids("FROM localhost:5000/team/app\nUSER 1\n"))
        self.assertNotIn("DF001", rule_ids("FROM localhost:5000/team/app:1.2\nUSER 1\n"))

    def test_df001_and_df002_skip_scratch_stage_names_and_variables(self):
        text = "ARG BASE\nFROM ${BASE}\nFROM scratch AS empty\nFROM empty\nUSER 1\n"
        self.assertFalse({"DF001", "DF002"} & rule_ids(text))

    def test_df002_digest(self):
        self.assertIn(("DF002", 1), ids("FROM alpine:3.21\nUSER 1\n"))
        self.assertNotIn("DF002", rule_ids("FROM alpine:3.21" + PIN + "\nUSER 1\n"))

    def test_each_stage_is_checked(self):
        found = [f.line for f in lint("FROM a:latest AS one\nFROM b:latest\nUSER 1\n") if f.rule == "DF001"]
        self.assertEqual(found, [1, 2])


class UserTest(unittest.TestCase):
    def test_df003_missing_user_points_to_final_from(self):
        self.assertIn(("DF003", 3), ids("FROM a:1 AS b\nUSER app\nFROM c:1\n"))

    def test_df003_root_variants(self):
        for user in ("root", "0", "root:root", "0:0"):
            with self.subTest(user=user):
                self.assertIn(("DF003", 2), ids(f"FROM a:1\nUSER {user}\n"))

    def test_df003_last_user_wins(self):
        self.assertNotIn("DF003", rule_ids("FROM a:1\nUSER root\nRUN x\nUSER 1000:1000\n"))
        self.assertIn("DF003", rule_ids("FROM a:1\nUSER 1000\nUSER root\n"))

    def test_df003_only_the_final_stage_counts(self):
        self.assertNotIn("DF003", rule_ids("FROM a:1 AS b\nUSER root\nFROM c:1\nUSER 10\n"))


class CopyAndRunTest(unittest.TestCase):
    def test_df004_add_local_file(self):
        self.assertIn(("DF004", 4), ids(final("ADD . /app\n")))

    def test_df004_allows_url_and_archive(self):
        self.assertNotIn("DF004", rule_ids(final("ADD https://example.com/x.bin /x\nADD rootfs.tar.gz /\n")))

    def test_df005_update_alone(self):
        self.assertIn(("DF005", 4), ids(final("RUN apt-get update\n")))

    def test_df005_update_with_install_is_fine(self):
        text = final("RUN apt-get update \\\n && apt-get install -y --no-install-recommends curl\n")
        self.assertNotIn("DF005", rule_ids(text))

    def test_df006_env_and_arg(self):
        text = final("ENV DB_PASSWORD=x\nARG GITHUB_TOKEN\nENV PLAIN=1 API_KEY=2\n")
        self.assertEqual([(f.line, f.rule) for f in lint(text) if f.rule == "DF006"], [(4, "DF006"), (5, "DF006"), (6, "DF006")])

    def test_df006_ignores_other_names(self):
        self.assertNotIn("DF006", rule_ids(final("ENV APP_PORT=8080\nARG VERSION=1\n")))

    def test_df006_old_env_syntax(self):
        self.assertIn("DF006", rule_ids(final("ENV SECRET_VALUE abc\n")))

    def test_df007_pipe_to_shell(self):
        for command in ("curl -sSL https://x.io/i.sh | sh", "wget -qO- https://x.io/i | sudo bash", "curl https://x.io | bash -s -- -y"):
            with self.subTest(command=command):
                self.assertIn(("DF007", 4), ids(final(f"RUN {command}\n")))

    def test_df007_download_to_file_is_fine(self):
        self.assertNotIn("DF007", rule_ids(final("RUN curl -fsSLo /tmp/i.sh https://x.io/i.sh && sha256sum -c i.sha\n")))

    def test_df008_pip(self):
        self.assertIn(("DF008", 4), ids(final("RUN pip install -r requirements.txt\n")))
        self.assertIn(("DF008", 4), ids(final("RUN python -m pip install flask\n")))

    def test_df008_accepts_no_cache_dir_and_cache_mount(self):
        self.assertNotIn("DF008", rule_ids(final("RUN pip install --no-cache-dir flask\n")))
        self.assertNotIn("DF008", rule_ids(final("RUN --mount=type=cache,target=/root/.cache/pip pip install flask\n")))


class ProcessAndLabelTest(unittest.TestCase):
    def test_df009_shell_form(self):
        self.assertIn(("DF009", 4), ids(final("CMD python -m app\n")))
        self.assertIn(("DF009", 4), ids(final("ENTRYPOINT /run.sh\n")))

    def test_df009_exec_form(self):
        self.assertNotIn("DF009", rule_ids(final('CMD ["python", "-m", "app"]\nENTRYPOINT ["/run.sh"]\n')))

    def test_df010_label(self):
        self.assertIn(("DF010", 1), ids("FROM a:1" + PIN + "\nUSER 1\n"))
        self.assertNotIn("DF010", rule_ids(final("")))

    def test_df010_label_in_an_earlier_stage_does_not_count(self):
        text = "FROM a:1 AS b\nLABEL org.opencontainers.image.source=x\nFROM c:1\nUSER 1\n"
        self.assertIn(("DF010", 3), ids(text))

    def test_severities(self):
        found = {f.rule: f.severity for f in lint(open("samples/bad.Dockerfile").read())}
        self.assertEqual(found["DF001"], "error")
        self.assertEqual(found["DF002"], "warning")
        self.assertEqual(found["DF010"], "info")


if __name__ == "__main__":
    unittest.main()
