import json
from dataclasses import dataclass

from .request import build_request, call_model, response_text


@dataclass(frozen=True)
class Route:
    name: str
    description: str


def route(client, text, routes, *, default, budget=None):
    names = [r.name for r in routes]
    schema = {
        "type": "object",
        "properties": {"route": {"type": "string", "enum": names}},
        "required": ["route"],
        "additionalProperties": False,
    }
    lines = "\n".join(f"- {r.name}: {r.description}" for r in routes)
    system = f"Classify the user message into exactly one route.\n{lines}"
    request = build_request(
        system=system,
        messages=[{"role": "user", "content": text}],
        max_tokens=1024,
        effort="low",
        schema=schema,
    )
    response = call_model(client, budget, request)
    if response.stop_reason != "end_turn":
        return default
    try:
        choice = json.loads(response_text(response))["route"]
    except (ValueError, KeyError, TypeError):
        return default
    return choice if choice in names else default
