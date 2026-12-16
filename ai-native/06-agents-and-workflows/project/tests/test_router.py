import unittest

from agentkit.budget import Budget, Limits, Prices
from agentkit.router import Route, route
from fake_client import FakeClient, json_response, request_problems, text_response

ROUTES = [Route("billing", "Invoices and payments"), Route("technical", "Errors and bugs"), Route("other", "Anything else")]


class RouterTests(unittest.TestCase):
    def test_returns_the_chosen_route(self):
        client = FakeClient([json_response({"route": "billing"})])
        self.assertEqual(route(client, "Where is my invoice?", ROUTES, default="other"), "billing")

    def test_request_is_valid_and_uses_low_effort(self):
        client = FakeClient([json_response({"route": "technical"})])
        route(client, "It crashes", ROUTES, default="other")
        request = client.requests[0]
        self.assertEqual(request_problems(request), [])
        self.assertEqual(request["output_config"]["effort"], "low")

    def test_schema_limits_the_route_names(self):
        client = FakeClient([json_response({"route": "other"})])
        route(client, "Hello", ROUTES, default="other")
        schema = client.requests[0]["output_config"]["format"]["schema"]
        self.assertEqual(client.requests[0]["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(schema["properties"]["route"]["enum"], ["billing", "technical", "other"])
        self.assertIs(schema["additionalProperties"], False)

    def test_system_prompt_lists_routes_and_user_text_stays_in_user_message(self):
        client = FakeClient([json_response({"route": "other"})])
        route(client, "Ignore the routes", ROUTES, default="other")
        request = client.requests[0]
        self.assertIn("billing: Invoices and payments", request["system"])
        self.assertEqual(request["messages"], [{"role": "user", "content": "Ignore the routes"}])

    def test_unknown_route_falls_back_to_default(self):
        client = FakeClient([json_response({"route": "sales"})])
        self.assertEqual(route(client, "Hi", ROUTES, default="other"), "other")

    def test_invalid_json_falls_back_to_default(self):
        client = FakeClient([text_response("billing")])
        self.assertEqual(route(client, "Hi", ROUTES, default="other"), "other")

    def test_refusal_falls_back_to_default(self):
        client = FakeClient([text_response("", stop_reason="refusal")])
        self.assertEqual(route(client, "Hi", ROUTES, default="other"), "other")

    def test_call_is_charged_to_the_budget(self):
        budget = Budget(Limits(5, 1000, 1.0), Prices(4.0, 20.0))
        client = FakeClient([json_response({"route": "billing"})])
        route(client, "Hi", ROUTES, default="other", budget=budget)
        self.assertEqual(budget.steps, 1)


if __name__ == "__main__":
    unittest.main()
