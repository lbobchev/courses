import json
import unittest

from harness import ServerProcess


class FramingTests(unittest.TestCase):
    def setUp(self):
        self.server = ServerProcess()
        self.addCleanup(self.server.close)

    def test_invalid_json_returns_parse_error_with_null_id(self):
        self.server.send_raw("{not json\n")
        reply = self.server.read_message()
        self.assertEqual(reply["error"]["code"], -32700)
        self.assertIsNone(reply["id"])

    def test_non_object_returns_invalid_request(self):
        self.server.send_raw("[1, 2]\n")
        self.assertEqual(self.server.read_message()["error"]["code"], -32600)

    def test_missing_method_returns_invalid_request(self):
        self.server.send_raw(json.dumps({"jsonrpc": "2.0", "id": 4}) + "\n")
        reply = self.server.read_message()
        self.assertEqual(reply["error"]["code"], -32600)
        self.assertEqual(reply["id"], 4)

    def test_wrong_jsonrpc_version_returns_invalid_request(self):
        self.server.send_raw(json.dumps({"jsonrpc": "1.0", "id": 1, "method": "tools/list"}) + "\n")
        self.assertEqual(self.server.read_message()["error"]["code"], -32600)

    def test_null_id_is_not_allowed(self):
        self.server.send_raw(json.dumps({"jsonrpc": "2.0", "id": None, "method": "tools/list"}) + "\n")
        self.assertEqual(self.server.read_message()["error"]["code"], -32600)

    def test_server_keeps_working_after_a_bad_line(self):
        self.server.send_raw("garbage\n")
        self.server.read_message()
        reply = self.server.request("server/discover")
        self.assertIn("result", reply)

    def test_blank_lines_are_ignored(self):
        self.server.send_raw("\n\n")
        reply = self.server.request("server/discover")
        self.assertEqual(reply["id"], 1)

    def test_each_reply_is_one_line_of_json_and_ids_match(self):
        for _ in range(3):
            self.server.request("tools/list")
        self.assertEqual(len(self.server.stdout_lines), 3)
        for index, line in enumerate(self.server.stdout_lines, start=1):
            self.assertTrue(line.endswith("\n"))
            self.assertNotIn("\n", line[:-1])
            self.assertEqual(json.loads(line)["id"], index)

    def test_notification_gets_no_reply(self):
        self.server.notify("notifications/cancelled", {"requestId": 99})
        reply = self.server.request("server/discover")
        self.assertEqual(reply["id"], 1)
        self.assertEqual(len(self.server.stdout_lines), 1)

    def test_server_exits_with_code_zero_when_stdin_closes(self):
        self.server.process.stdin.close()
        self.assertEqual(self.server.process.wait(timeout=5), 0)

    def test_non_ascii_text_survives_the_round_trip(self):
        reply = self.server.request("tools/call", {"name": "word_count", "arguments": {"text": "Grüße aus Sofia"}})
        self.assertEqual(reply["result"]["structuredContent"]["words"], 3)


if __name__ == "__main__":
    unittest.main()
