import json
import unittest

from harness import META, VERSION, ServerProcess


class ModernEraTests(unittest.TestCase):
    def setUp(self):
        self.server = ServerProcess()
        self.addCleanup(self.server.close)

    def test_discover_result(self):
        reply = self.server.request("server/discover")
        result = reply["result"]
        self.assertEqual(reply["jsonrpc"], "2.0")
        self.assertEqual(result["resultType"], "complete")
        self.assertIn(VERSION, result["supportedVersions"])
        self.assertEqual(sorted(result["capabilities"]), ["resources", "tools"])
        info = result["_meta"]["io.modelcontextprotocol/serverInfo"]
        self.assertEqual(info["name"], "notes-server")

    def test_every_modern_result_has_a_result_type(self):
        for method in ("tools/list", "resources/list"):
            self.assertEqual(self.server.request(method)["result"]["resultType"], "complete")

    def test_missing_protocol_version_is_invalid_params(self):
        meta = {k: v for k, v in META.items() if not k.endswith("protocolVersion")}
        reply = self.server.request("tools/list", {"_meta": meta}, modern=False)
        self.assertEqual(reply["error"]["code"], -32602)

    def test_missing_client_capabilities_is_invalid_params(self):
        meta = {k: v for k, v in META.items() if not k.endswith("clientCapabilities")}
        reply = self.server.request("tools/list", {"_meta": meta}, modern=False)
        self.assertEqual(reply["error"]["code"], -32602)

    def test_no_meta_at_all_is_invalid_params(self):
        reply = self.server.request("tools/list", {}, modern=False)
        self.assertEqual(reply["error"]["code"], -32602)

    def test_unsupported_version_lists_the_supported_versions(self):
        meta = dict(META)
        meta["io.modelcontextprotocol/protocolVersion"] = "1900-01-01"
        reply = self.server.request("tools/list", {"_meta": meta}, modern=False)
        self.assertEqual(reply["error"]["code"], -32022)
        self.assertEqual(reply["error"]["data"]["requested"], "1900-01-01")
        self.assertIn(VERSION, reply["error"]["data"]["supported"])

    def test_unknown_method_is_method_not_found(self):
        self.assertEqual(self.server.request("prompts/list")["error"]["code"], -32601)

    def test_params_that_are_not_an_object_are_invalid_params(self):
        self.server.send_raw(json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list", "params": [1]}) + "\n")
        reply = self.server.read_message()
        self.assertEqual((reply["id"], reply["error"]["code"]), (7, -32602))

    def test_requests_are_independent_of_each_other(self):
        self.server.request("tools/call", {"name": "nope"})
        self.assertIn("result", self.server.request("tools/list"))


class LegacyEraTests(unittest.TestCase):
    def setUp(self):
        self.server = ServerProcess()
        self.addCleanup(self.server.close)

    def initialize(self):
        return self.server.request(
            "initialize",
            {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "old", "version": "1"}},
            modern=False,
        )

    def test_initialize_result(self):
        result = self.initialize()["result"]
        self.assertEqual(result["protocolVersion"], "2025-11-25")
        self.assertIn("tools", result["capabilities"])
        self.assertEqual(result["serverInfo"]["name"], "notes-server")

    def test_initialize_without_a_version_is_invalid_params(self):
        reply = self.server.request("initialize", {}, modern=False)
        self.assertEqual(reply["error"]["code"], -32602)

    def test_requests_after_initialized_need_no_meta(self):
        self.initialize()
        self.server.notify("notifications/initialized")
        reply = self.server.request("tools/list", {}, modern=False)
        names = [tool["name"] for tool in reply["result"]["tools"]]
        self.assertEqual(names, ["word_count", "convert_temperature"])
        self.assertNotIn("resultType", reply["result"])

    def test_requests_before_initialized_are_rejected(self):
        self.initialize()
        reply = self.server.request("tools/list", {}, modern=False)
        self.assertEqual(reply["error"]["code"], -32602)

    def test_initialized_notification_gets_no_reply(self):
        self.initialize()
        self.server.notify("notifications/initialized")
        self.server.request("tools/list", {}, modern=False)
        self.assertEqual(len(self.server.stdout_lines), 2)

    def test_discover_is_not_a_legacy_method(self):
        self.initialize()
        self.server.notify("notifications/initialized")
        reply = self.server.request("server/discover", {}, modern=False)
        self.assertEqual(reply["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
