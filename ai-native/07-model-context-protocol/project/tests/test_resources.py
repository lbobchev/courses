import os
import unittest

from harness import ServerProcess

NOTES = {"alpha.md": "# Alpha\nFirst note.\n", "beta-2.md": "# Beta\nSecond note.\n", "ignore.txt": "not a note"}


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.server = ServerProcess(NOTES)
        self.addCleanup(self.server.close)

    def read(self, uri):
        return self.server.request("resources/read", {"uri": uri})

    def test_list_returns_markdown_notes_sorted(self):
        resources = self.server.request("resources/list")["result"]["resources"]
        self.assertEqual([r["uri"] for r in resources], ["note:///alpha", "note:///beta-2"])
        self.assertEqual(resources[0]["name"], "alpha")
        self.assertEqual(resources[0]["mimeType"], "text/markdown")

    def test_read_returns_the_text(self):
        content = self.read("note:///alpha")["result"]["contents"][0]
        self.assertEqual(content, {"uri": "note:///alpha", "mimeType": "text/markdown", "text": NOTES["alpha.md"]})

    def test_missing_note_is_invalid_params_with_the_uri(self):
        reply = self.read("note:///gamma")
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertEqual(reply["error"]["data"], {"uri": "note:///gamma"})

    def test_empty_contents_are_never_used_for_a_missing_note(self):
        self.assertNotIn("result", self.read("note:///gamma"))

    def test_path_traversal_is_refused(self):
        for uri in ("note:///../secret", "note:///a/b", "note:///..", "note://alpha", "note:///Alpha", "note:///alpha.md"):
            self.assertEqual(self.read(uri)["error"]["code"], -32602, uri)

    def test_other_schemes_are_refused(self):
        for uri in ("file:///etc/passwd", "https://example.com/alpha", "alpha"):
            self.assertEqual(self.read(uri)["error"]["code"], -32602, uri)

    def test_uri_must_be_a_string(self):
        self.assertEqual(self.read(7)["error"]["code"], -32602)

    def test_symlink_that_leaves_the_folder_is_refused(self):
        outside = self.server.notes_dir + "-outside.md"
        with open(outside, "w", encoding="utf-8") as handle:
            handle.write("secret")
        self.addCleanup(os.remove, outside)
        os.symlink(outside, os.path.join(self.server.notes_dir, "link.md"))
        self.assertEqual(self.read("note:///link")["error"]["code"], -32602)
        uris = [r["uri"] for r in self.server.request("resources/list")["result"]["resources"]]
        self.assertNotIn("note:///link", uris)

    def test_new_notes_appear_without_a_restart(self):
        with open(os.path.join(self.server.notes_dir, "gamma.md"), "w", encoding="utf-8") as handle:
            handle.write("# Gamma")
        uris = [r["uri"] for r in self.server.request("resources/list")["result"]["resources"]]
        self.assertIn("note:///gamma", uris)

    def test_read_result_has_a_result_type(self):
        self.assertEqual(self.read("note:///alpha")["result"]["resultType"], "complete")


if __name__ == "__main__":
    unittest.main()
