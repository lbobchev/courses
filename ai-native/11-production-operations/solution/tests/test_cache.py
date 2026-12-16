import unittest

import cache_request
import prefix_check

TOOLS = [
    {"name": "zeta", "description": "z", "input_schema": {"type": "object", "properties": {"b": {}, "a": {}}}},
    {"name": "alpha", "description": "a", "input_schema": {"type": "object", "properties": {}}},
]


def request(now="2026-12-16 10:00", user="Q1", history=None, tools=None, system="Stable system prompt."):
    return cache_request.build_cached_request(
        system, tools if tools is not None else TOOLS, history or [], user, now
    )


class CanonicalJsonTest(unittest.TestCase):
    def test_key_order_does_not_matter(self):
        self.assertEqual(
            prefix_check.canonical_json({"b": 1, "a": [2, {"d": 1, "c": 2}]}),
            '{"a":[2,{"c":2,"d":1}],"b":1}',
        )

    def test_non_ascii_is_kept(self):
        self.assertEqual(prefix_check.canonical_json({"k": "é"}), '{"k":"é"}')


class BuildCachedRequestTest(unittest.TestCase):
    def test_request_shape(self):
        req = request()
        self.assertEqual(req["model"], "claude-opus-5-5")
        self.assertEqual(req["output_config"], {"effort": "medium"})
        for banned in ("temperature", "top_p", "top_k", "tool_choice"):
            self.assertNotIn(banned, req)
        self.assertNotIn("budget_tokens", str(req))

    def test_marker_is_on_the_last_system_block_only(self):
        req = request()
        self.assertEqual(req["system"][-1]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(req["system"][-1]["text"], "Stable system prompt.")
        self.assertNotIn("cache_control", str(req["messages"]))
        self.assertNotIn("cache_control", str(req["tools"]))

    def test_tools_are_sorted_by_name(self):
        self.assertEqual([t["name"] for t in request()["tools"]], ["alpha", "zeta"])
        self.assertEqual(
            [t["name"] for t in request(tools=list(reversed(TOOLS)))["tools"]],
            ["alpha", "zeta"],
        )

    def test_tool_key_order_is_canonical(self):
        zeta = request()["tools"][1]
        self.assertEqual(list(zeta["input_schema"]["properties"]), ["a", "b"])

    def test_time_is_in_the_last_message_not_the_system_prompt(self):
        req = request(now="2026-12-16 10:00")
        self.assertNotIn("2026", str(req["system"]))
        last = req["messages"][-1]
        self.assertEqual(last["role"], "user")
        self.assertEqual(last["content"][0]["text"], "Current time: 2026-12-16 10:00")
        self.assertEqual(last["content"][1]["text"], "Q1")

    def test_history_comes_first(self):
        history = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]
        req = request(history=history)
        self.assertEqual(req["messages"][:2], history)
        self.assertEqual(len(req["messages"]), 3)


class StripCacheControlTest(unittest.TestCase):
    def test_removes_markers_deeply(self):
        obj = {"a": [{"x": 1, "cache_control": {"type": "ephemeral"}}], "cache_control": {}}
        self.assertEqual(prefix_check.strip_cache_control(obj), {"a": [{"x": 1}]})

    def test_does_not_change_the_input(self):
        obj = {"cache_control": {}, "k": 1}
        prefix_check.strip_cache_control(obj)
        self.assertIn("cache_control", obj)


class FindVolatileTest(unittest.TestCase):
    def test_timestamp(self):
        self.assertEqual(
            prefix_check.find_volatile("Now: 2026-12-16T10:30:05Z ok"),
            [("timestamp", "2026-12-16T10:30:05")],
        )

    def test_uuid_and_request_id(self):
        text = "id 123e4567-e89b-12d3-a456-426614174000 and req_011CSHoEeqs5C35K2UUq"
        kinds = [k for k, _ in prefix_check.find_volatile(text)]
        self.assertEqual(kinds, ["uuid", "request id"])

    def test_epoch(self):
        self.assertEqual(prefix_check.find_volatile("t=1765880000")[0][0], "epoch")

    def test_clean_text(self):
        self.assertEqual(prefix_check.find_volatile("You are a helpful assistant."), [])


class DiffRequestsTest(unittest.TestCase):
    def test_same_prefix_new_turn_is_not_a_divergence(self):
        first = request()
        history = [first["messages"][-1], {"role": "assistant", "content": "A1"}]
        second = request(history=history, user="Q2", now="2026-12-16 10:05")
        self.assertIsNone(prefix_check.diff_requests(first, second))

    def test_moving_marker_is_ignored(self):
        first = request()
        second = request()
        second["system"][-1]["cache_control"] = {"type": "ephemeral", "ttl": "1h"}
        self.assertIsNone(prefix_check.diff_requests(first, second))

    def test_model_change(self):
        second = request()
        second["model"] = "claude-sonnet-5-5"
        self.assertEqual(
            prefix_check.diff_requests(request(), second),
            prefix_check.Divergence("model", "claude-opus-5-5 -> claude-sonnet-5-5"),
        )

    def test_effort_change(self):
        second = request()
        second["output_config"] = {"effort": "high"}
        self.assertEqual(
            prefix_check.diff_requests(request(), second),
            prefix_check.Divergence("settings", "output_config changed"),
        )

    def test_tool_added_removed_changed_reordered(self):
        base = request()
        added = request(tools=TOOLS + [{"name": "new", "description": "n", "input_schema": {}}])
        self.assertEqual(prefix_check.diff_requests(base, added).detail, "tool added: new")
        self.assertEqual(prefix_check.diff_requests(added, base).detail, "tool removed: new")
        changed = request()
        changed["tools"][0] = {**changed["tools"][0], "description": "different"}
        self.assertEqual(prefix_check.diff_requests(base, changed).detail, "tool changed: alpha")
        reordered = request()
        reordered["tools"].reverse()
        self.assertEqual(prefix_check.diff_requests(base, reordered).detail, "tools reordered")

    def test_system_change_with_timestamp(self):
        second = request(system="Stable system prompt. Today is 2026-12-17 09:00.")
        got = prefix_check.diff_requests(request(), second)
        self.assertEqual(got, prefix_check.Divergence("system", "system prompt changed"))

    def test_edited_history(self):
        first = request(history=[{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}])
        second = request(history=[{"role": "user", "content": "a"}, {"role": "assistant", "content": "B"}])
        self.assertEqual(
            prefix_check.diff_requests(first, second),
            prefix_check.Divergence("messages", "message 1 changed"),
        )

    def test_shorter_history(self):
        first = request(history=[{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}])
        second = request()
        self.assertEqual(
            prefix_check.diff_requests(first, second),
            prefix_check.Divergence("messages", "history is shorter than before"),
        )

    def test_first_divergence_wins_in_render_order(self):
        second = request(system="other")
        second["tools"] = second["tools"][:1]
        self.assertEqual(prefix_check.diff_requests(request(), second).section, "tools")


if __name__ == "__main__":
    unittest.main()
