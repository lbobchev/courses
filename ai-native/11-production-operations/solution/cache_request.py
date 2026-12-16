import json

from prefix_check import canonical_json

MODEL = "claude-opus-5-5"


def normalize_tools(tools: list[dict]) -> list[dict]:
    ordered = sorted(tools, key=lambda tool: tool["name"])
    return [json.loads(canonical_json(tool)) for tool in ordered]


def build_cached_request(
    system_text: str,
    tools: list[dict],
    history: list[dict],
    user_text: str,
    now_text: str,
    effort: str = "medium",
    max_tokens: int = 16000,
) -> dict:
    final_message = {
        "role": "user",
        "content": [
            {"type": "text", "text": f"Current time: {now_text}"},
            {"type": "text", "text": user_text},
        ],
    }
    return {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {"effort": effort},
        "tools": normalize_tools(tools),
        "system": [
            {
                "type": "text",
                "text": system_text,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "messages": [*history, final_message],
    }
