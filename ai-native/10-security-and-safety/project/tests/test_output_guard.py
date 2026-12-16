import unittest

import output_guard

ALLOWED = frozenset({"docs.example.com"})


class EscapeHtmlTest(unittest.TestCase):
    def test_escapes_markup_and_quotes(self):
        self.assertEqual(
            output_guard.escape_html('<script>"x" & \'y\'</script>'),
            "&lt;script&gt;&quot;x&quot; &amp; &#x27;y&#x27;&lt;/script&gt;",
        )


class StripExfilTest(unittest.TestCase):
    def test_blocks_image_on_unknown_host(self):
        text = "see ![chart](https://evil.example/p.png?d=abc123)"
        clean, blocked = output_guard.strip_exfil_markdown(text, ALLOWED)
        self.assertEqual(clean, "see [image removed]")
        self.assertEqual(blocked, ["https://evil.example/p.png?d=abc123"])

    def test_keeps_image_on_allowed_host(self):
        text = "![chart](https://docs.example.com/p.png)"
        self.assertEqual(output_guard.strip_exfil_markdown(text, ALLOWED), (text, []))

    def test_link_keeps_text_and_drops_url(self):
        clean, blocked = output_guard.strip_exfil_markdown(
            "read [the page](http://evil.example/x?q=1) now", ALLOWED
        )
        self.assertEqual(clean, "read the page now")
        self.assertEqual(blocked, ["http://evil.example/x?q=1"])

    def test_anchor_links_are_kept(self):
        text = "[top](#top)"
        self.assertEqual(output_guard.strip_exfil_markdown(text, ALLOWED), (text, []))

    def test_non_http_schemes_are_blocked(self):
        clean, blocked = output_guard.strip_exfil_markdown("[x](javascript:void0)", ALLOWED)
        self.assertEqual(clean, "x")
        self.assertEqual(len(blocked), 1)

    def test_host_match_is_exact(self):
        text = "![a](https://docs.example.com.evil.example/p.png)"
        clean, _ = output_guard.strip_exfil_markdown(text, ALLOWED)
        self.assertEqual(clean, "[image removed]")

    def test_reference_definition_is_removed(self):
        text = "![a][r]\n\n[r]: https://evil.example/p.png"
        clean, blocked = output_guard.strip_exfil_markdown(text, ALLOWED)
        self.assertNotIn("evil.example", clean)
        self.assertEqual(blocked, ["https://evil.example/p.png"])

    def test_raw_img_tag_is_removed(self):
        clean, blocked = output_guard.strip_exfil_markdown(
            'a <img src="https://docs.example.com/p.png"> b', ALLOWED
        )
        self.assertEqual(clean, "a [image removed] b")
        self.assertEqual(len(blocked), 1)


class BuildArgvTest(unittest.TestCase):
    ALLOWED = frozenset({"git", "ls"})

    def test_builds_a_list(self):
        self.assertEqual(
            output_guard.build_argv("git", ["status", "; rm -rf /"], self.ALLOWED),
            ["git", "status", "; rm -rf /"],
        )

    def test_rejects_unlisted_program(self):
        with self.assertRaises(ValueError):
            output_guard.build_argv("rm", ["x"], self.ALLOWED)

    def test_rejects_path_tricks_in_program(self):
        with self.assertRaises(ValueError):
            output_guard.build_argv("/bin/git", [], self.ALLOWED)

    def test_rejects_nul_byte(self):
        with self.assertRaises(ValueError):
            output_guard.build_argv("ls", ["a\x00b"], self.ALLOWED)


if __name__ == "__main__":
    unittest.main()
