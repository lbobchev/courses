import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import lab_injection as lab


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.conn = lab.make_db()

    def ids(self, term):
        return [row[0] for row in lab.search_notes(self.conn, "alice", term)]

    def test_plain_search(self):
        self.assertEqual(self.ids("Groc"), [1])

    def test_quote_in_term_is_data(self):
        self.assertEqual(self.ids("O'Brien"), [3])

    def test_or_clause_does_not_leak_other_owner(self):
        found = self.ids("zzz' OR owner = 'bob' --")
        self.assertEqual(found, [])

    def test_tautology_does_not_leak_secret_notes(self):
        found = self.ids("' OR 1=1 --")
        self.assertEqual(found, [])

    def test_like_wildcards_are_literal(self):
        self.assertEqual(self.ids("100%"), [2])
        self.assertEqual(self.ids("%"), [2])
        self.assertEqual(self.ids("_"), [])


class SortTests(unittest.TestCase):
    def setUp(self):
        self.conn = lab.make_db()

    def test_sort_by_created_desc(self):
        self.assertEqual(lab.sort_notes(self.conn, "alice", "created", "desc"), [3, 2, 1])

    def test_sort_by_title_asc(self):
        self.assertEqual(lab.sort_notes(self.conn, "alice", "title"), [1, 2, 3])

    def test_unknown_column_is_rejected(self):
        for column in ("secret", "id; DROP TABLE notes", "(CASE WHEN 1=1 THEN id END)"):
            with self.assertRaises(ValueError):
                lab.sort_notes(self.conn, "alice", column)

    def test_unknown_direction_is_rejected(self):
        for direction in ("sideways", "asc; DROP TABLE notes", "desc, secret"):
            with self.assertRaises(ValueError):
                lab.sort_notes(self.conn, "alice", "id", direction)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "my notes.txt").write_text("a\nb\nc\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_counts_lines_of_a_name_with_a_space(self):
        self.assertEqual(lab.count_lines(self.dir, "my notes.txt"), 3)

    def test_shell_metacharacters_do_not_run(self):
        for name in ("x.txt; touch pwned1.flag", "x.txt $(touch pwned2.flag)", "x.txt`touch pwned3.flag`"):
            with self.assertRaises((ValueError, lab.ReportError)):
                lab.count_lines(self.dir, name)
        self.assertEqual(list(self.dir.glob("pwned*.flag")), [])

    def test_option_like_names_are_rejected(self):
        for name in ("--help", "-n", "../etc/passwd", "a/b.txt", ""):
            with self.assertRaises((ValueError, lab.ReportError)):
                lab.count_lines(self.dir, name)

    def test_missing_file_raises_report_error(self):
        with self.assertRaises(lab.ReportError):
            lab.count_lines(self.dir, "missing.txt")


class HtmlTests(unittest.TestCase):
    def test_escape_html_five_characters(self):
        self.assertEqual(
            lab.escape_html("<a href=\"x\" onclick='y'>&"),
            "&lt;a href=&quot;x&quot; onclick=&#x27;y&#x27;&gt;&amp;",
        )

    def test_page_escapes_element_and_attribute_context(self):
        term = '"><script>alert(1)</script>'
        page = lab.render_search_page(term, [(1, "<b>t</b>")], "/back")
        self.assertNotIn("<script>", page)
        self.assertNotIn("<b>", page)
        self.assertIn('value="&quot;&gt;&lt;script&gt;', page)

    def test_href_blocks_script_schemes(self):
        for url in (
            "javascript:alert(1)",
            " JaVaScRiPt:alert(1)",
            "java\tscript:alert(1)",
            "data:text/html;base64,AAAA",
            "vbscript:x",
        ):
            self.assertEqual(lab.safe_href(url), "#", url)

    def test_href_blocks_protocol_relative_urls(self):
        for url in ("//evil.example/x", "/\\evil.example/x", "\\\\evil.example"):
            self.assertEqual(lab.safe_href(url), "#", url)

    def test_href_allows_normal_urls(self):
        for url in ("https://example.com/a?b=1&c=2", "/notes/1", "notes/1", "mailto:a@example.com"):
            self.assertEqual(lab.safe_href(url), url)

    def test_json_for_script_cannot_close_the_script_element(self):
        value = {"t": "</script><script>alert(1)</script>", "u": "a b", "n": 1}
        text = lab.json_for_script(value)
        self.assertNotIn("<", text)
        self.assertNotIn(">", text)
        self.assertNotIn("&", text)
        self.assertEqual(json.loads(text), value)


class HeaderAndLogTests(unittest.TestCase):
    def test_header_value_rejects_line_breaks(self):
        for value in ("a\r\nSet-Cookie: x=1", "a\nb", "a\rb", "a\x00b"):
            with self.assertRaises(ValueError):
                lab.clean_header_value(value)

    def test_header_value_accepts_normal_text(self):
        self.assertEqual(lab.clean_header_value("text/plain; charset=utf-8"), "text/plain; charset=utf-8")

    def test_log_line_stays_on_one_line(self):
        line = lab.log_line("alice", "ok\nuser=admin msg=forged")
        self.assertNotIn("\n", line)
        self.assertEqual(line, "user=alice msg=ok\\nuser=admin msg=forged")

    def test_log_line_escapes_other_controls_and_backslash(self):
        line = lab.log_line("a\rb", "x\x1b[2Jy\\n")
        self.assertEqual(line, "user=a\\rb msg=x\\x1b[2Jy\\\\n")


class TemplateTests(unittest.TestCase):
    def test_user_template_cannot_read_attributes(self):
        out = lab.greet("Hi {account.api_key} {account.__class__}", "Ann")
        self.assertNotIn("TEST-ONLY-NOT-A-KEY", out)
        self.assertNotIn("Account", out)

    def test_dollar_name_is_substituted(self):
        self.assertEqual(lab.greet("Hello $name", "Ann"), "Hello Ann")

    def test_value_is_not_expanded_again(self):
        self.assertEqual(lab.greet("Hello $name", "$name"), "Hello $name")


if __name__ == "__main__":
    unittest.main()
