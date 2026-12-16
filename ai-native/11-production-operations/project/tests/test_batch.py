import unittest

from fake_client import Obj, text_response

import batch_builder as bb

SYSTEM = "You classify tickets."


def succeeded(custom_id, text, stop_reason="end_turn"):
    message = text_response(text, stop_reason=stop_reason)
    return Obj(custom_id=custom_id, result=Obj(type="succeeded", message=message))


def errored(custom_id, error_type):
    return Obj(
        custom_id=custom_id,
        result=Obj(type="errored", error=Obj(type="error", error=Obj(type=error_type, message="m"))),
    )


def other(custom_id, kind):
    return Obj(custom_id=custom_id, result=Obj(type=kind))


class CustomIdTest(unittest.TestCase):
    def test_valid_id_is_kept(self):
        self.assertEqual(bb.make_custom_id("ticket", "42"), "ticket-42")

    def test_invalid_characters_are_replaced(self):
        self.assertEqual(bb.make_custom_id("t", "a b/c.d"), "t-a_b_c_d")

    def test_long_id_is_cut_to_64(self):
        got = bb.make_custom_id("t", "x" * 100)
        self.assertEqual(len(got), 64)
        self.assertTrue(bb.CUSTOM_ID.match(got))


class BuildBatchTest(unittest.TestCase):
    def test_request_shape(self):
        built = bb.build_batch([("t-1", "hello")], model="claude-opus-5-5", system=SYSTEM)
        self.assertEqual(
            built,
            [
                {
                    "custom_id": "t-1",
                    "params": {
                        "model": "claude-opus-5-5",
                        "max_tokens": 16000,
                        "output_config": {"effort": "low"},
                        "system": [
                            {"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}
                        ],
                        "messages": [{"role": "user", "content": "hello"}],
                    },
                }
            ],
        )

    def test_no_sampling_or_stream_fields(self):
        params = bb.build_batch([("a", "x")], model="claude-opus-5-5", system=SYSTEM)[0]["params"]
        for banned in ("temperature", "top_p", "top_k", "stream", "thinking", "tool_choice"):
            self.assertNotIn(banned, params)

    def test_rejects_bad_id(self):
        with self.assertRaises(ValueError):
            bb.build_batch([("bad id", "x")], model="m", system=SYSTEM)

    def test_rejects_duplicate_id(self):
        with self.assertRaises(ValueError):
            bb.build_batch([("a", "x"), ("a", "y")], model="m", system=SYSTEM)


class SplitBatchesTest(unittest.TestCase):
    def requests(self, n):
        return bb.build_batch([(f"r{i}", "x") for i in range(n)], model="m", system="s")

    def test_split_by_count(self):
        parts = bb.split_batches(self.requests(5), max_requests=2)
        self.assertEqual([len(p) for p in parts], [2, 2, 1])

    def test_split_by_size(self):
        reqs = self.requests(4)
        one = len(bb.canonical_json(reqs[0]).encode("utf-8"))
        parts = bb.split_batches(reqs, max_bytes=one * 2 + 1)
        self.assertEqual([len(p) for p in parts], [2, 2])

    def test_order_is_kept(self):
        reqs = self.requests(5)
        flat = [r for part in bb.split_batches(reqs, max_requests=2) for r in part]
        self.assertEqual(flat, reqs)

    def test_empty(self):
        self.assertEqual(bb.split_batches([]), [])

    def test_one_oversized_request_gets_its_own_batch(self):
        parts = bb.split_batches(self.requests(2), max_bytes=1)
        self.assertEqual([len(p) for p in parts], [1, 1])


class JoinResultsTest(unittest.TestCase):
    IDS = ["a", "b", "c", "d", "e", "f"]

    def test_order_follows_the_input_not_the_results(self):
        results = [succeeded("c", "C"), succeeded("a", "A"), succeeded("b", "B")]
        outcomes = bb.join_results(["a", "b", "c"], results)
        self.assertEqual([o.custom_id for o in outcomes], ["a", "b", "c"])
        self.assertEqual([o.text for o in outcomes], ["A", "B", "C"])

    def test_every_status(self):
        results = [
            succeeded("a", "A"),
            errored("b", "invalid_request_error"),
            errored("c", "overloaded_error"),
            other("d", "expired"),
            succeeded("e", "", stop_reason="refusal"),
        ]
        outcomes = {o.custom_id: o for o in bb.join_results(self.IDS, results)}
        self.assertEqual(outcomes["a"], bb.Outcome("a", "succeeded", "A"))
        self.assertEqual(outcomes["b"], bb.Outcome("b", "errored", error_type="invalid_request_error", retry=False))
        self.assertEqual(outcomes["c"], bb.Outcome("c", "errored", error_type="overloaded_error", retry=True))
        self.assertEqual(outcomes["d"], bb.Outcome("d", "expired", retry=True))
        self.assertEqual(outcomes["e"], bb.Outcome("e", "refused"))
        self.assertEqual(outcomes["f"], bb.Outcome("f", "missing", retry=True))

    def test_truncated_text_is_marked(self):
        outcomes = bb.join_results(["a"], [succeeded("a", "part", stop_reason="max_tokens")])
        self.assertEqual(outcomes[0].status, "truncated")
        self.assertEqual(outcomes[0].text, "part")

    def test_canceled_can_be_retried(self):
        outcomes = bb.join_results(["a"], [other("a", "canceled")])
        self.assertEqual(outcomes[0], bb.Outcome("a", "canceled", retry=True))

    def test_unknown_and_duplicate_results_raise(self):
        with self.assertRaises(ValueError):
            bb.join_results(["a"], [succeeded("zzz", "x")])
        with self.assertRaises(ValueError):
            bb.join_results(["a"], [succeeded("a", "x"), succeeded("a", "y")])

    def test_retry_ids_keep_input_order(self):
        results = [other("d", "expired"), errored("c", "api_error"), succeeded("a", "A")]
        outcomes = bb.join_results(["a", "c", "d"], results)
        self.assertEqual(bb.retry_ids(outcomes), ["c", "d"])


if __name__ == "__main__":
    unittest.main()
