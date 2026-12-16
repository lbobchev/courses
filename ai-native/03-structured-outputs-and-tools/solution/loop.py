from dataclasses import dataclass, field

from extract import MODEL, RefusalError, TruncatedError


class StepLimitError(Exception):
    pass


@dataclass
class LoopResult:
    text: str
    steps: int
    stop_reason: str
    messages: list = field(default_factory=list)


def tool_result_block(tool_use_id, result):
    block = {"type": "tool_result", "tool_use_id": tool_use_id, "content": result.content}
    if result.is_error:
        block["is_error"] = True
    return block


def final_text(response):
    return "".join(block.text for block in response.content if block.type == "text")


def run_tool_loop(client, registry, prompt, system=None, max_steps=8, max_tokens=16000, effort="medium"):
    messages = [{"role": "user", "content": prompt}]
    for step in range(1, max_steps + 1):
        request = {
            "model": MODEL,
            "max_tokens": max_tokens,
            "output_config": {"effort": effort},
            "tools": registry.definitions(),
            "tool_choice": {"type": "auto"},
            "messages": messages,
        }
        if system:
            request["system"] = system
        response = client.messages.create(**request)
        reason = response.stop_reason
        if reason == "refusal":
            raise RefusalError("the model refused the request")
        if reason == "max_tokens":
            raise TruncatedError("the output reached max_tokens")
        if reason in ("end_turn", "stop_sequence"):
            return LoopResult(final_text(response), step, reason, messages)
        messages.append({"role": "assistant", "content": response.content})
        if reason == "tool_use":
            results = [
                tool_result_block(block.id, registry.execute(block.name, block.input))
                for block in response.content
                if block.type == "tool_use"
            ]
            messages.append({"role": "user", "content": results})
        elif reason != "pause_turn":
            raise ValueError(f"unexpected stop_reason: {reason}")
    raise StepLimitError(f"the loop did not finish in {max_steps} steps")
