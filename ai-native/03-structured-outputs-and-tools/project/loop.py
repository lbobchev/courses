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
    # TODO(8): call client.messages.create in a loop (model, max_tokens, output_config effort, tools, tool_choice auto).
    # end_turn returns a LoopResult. tool_use runs every tool_use block and answers all of them in ONE user message.
    # pause_turn appends the assistant turn and continues. refusal and max_tokens raise. Too many steps raise StepLimitError.
    raise NotImplementedError("TODO(8)")
