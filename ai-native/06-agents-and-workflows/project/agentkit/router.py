import json
from dataclasses import dataclass

from .request import build_request, call_model, response_text


@dataclass(frozen=True)
class Route:
    name: str
    description: str


def route(client, text, routes, *, default, budget=None):
    # TODO(3): ask for a JSON object {"route": <name>} with a json_schema whose enum holds the route names.
    # Use build_request with effort "low" and call_model. Return `default` for a bad reply, a stop_reason other than end_turn, or an unknown name.
    return default
