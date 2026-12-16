from dataclasses import dataclass

from .request import SYSTEM_BASE, build_request, call_model, response_text


@dataclass
class AgentResult:
    text: str
    stop_reason: str
    steps: int
    messages: list


def run_agent(client, *, task, registry, budget, system=SYSTEM_BASE, effort="medium", max_tokens=16000):
    # TODO(4): loop on stop_reason. tool_use: append the assistant content unchanged, run every tool_use block through registry.execute,
    # and send ALL tool_result blocks in ONE user message (add "is_error": True for an error outcome).
    # pause_turn: append the assistant content and call again. Any other reason: return AgentResult(text, reason, steps, messages).
    messages = [{"role": "user", "content": task}]
    return AgentResult("", "not_implemented", 0, messages)
