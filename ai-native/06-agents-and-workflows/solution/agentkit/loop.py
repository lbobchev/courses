from dataclasses import dataclass

from .request import SYSTEM_BASE, build_request, call_model, response_text


@dataclass
class AgentResult:
    text: str
    stop_reason: str
    steps: int
    messages: list


def run_agent(client, *, task, registry, budget, system=SYSTEM_BASE, effort="medium", max_tokens=16000):
    messages = [{"role": "user", "content": task}]
    steps = 0
    while True:
        request = build_request(
            system=system,
            messages=messages,
            max_tokens=max_tokens,
            effort=effort,
            tools=registry.list_tools(),
        )
        response = call_model(client, budget, request)
        steps += 1
        reason = response.stop_reason
        if reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue
        if reason != "tool_use":
            return AgentResult(response_text(response), reason, steps, messages)
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            outcome = registry.execute(block.name, block.input)
            result = {"type": "tool_result", "tool_use_id": block.id, "content": outcome.content}
            if outcome.is_error:
                result["is_error"] = True
            results.append(result)
        messages.append({"role": "user", "content": results})
