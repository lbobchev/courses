import json

from prefix_check import canonical_json

MODEL = "claude-opus-5-5"


def normalize_tools(tools: list[dict]) -> list[dict]:
    # TODO(6): Sort the tools by name. Rebuild each tool with canonical key order.
    raise NotImplementedError


def build_cached_request(
    system_text: str,
    tools: list[dict],
    history: list[dict],
    user_text: str,
    now_text: str,
    effort: str = "medium",
    max_tokens: int = 16000,
) -> dict:
    # TODO(6): Stable system block with one marker. Sorted tools. The time goes into the last user message.
    raise NotImplementedError
