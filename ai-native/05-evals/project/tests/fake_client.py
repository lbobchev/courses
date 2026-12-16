import copy
import itertools
from types import SimpleNamespace as NS

MODEL = "claude-opus-5-5"
EFFORTS = ("low", "medium", "high", "xhigh", "max")
SAMPLING_PARAMETERS = ("temperature", "top_p", "top_k")
_ids = itertools.count(1)


class FakeBadRequest(Exception):
    status_code = 400


def _get(block, key, default=None):
    if isinstance(block, dict):
        return block.get(key, default)
    return getattr(block, key, default)


def _blocks(content):
    return content if isinstance(content, list) else []


def request_problem(kwargs):
    if kwargs.get("model") != MODEL:
        return f"model must be {MODEL}"
    if not isinstance(kwargs.get("max_tokens"), int):
        return "max_tokens is required"
    for name in SAMPLING_PARAMETERS:
        if name in kwargs:
            return f"{name} is not supported for this model"
    thinking = kwargs.get("thinking")
    if thinking is not None and thinking.get("type") != "adaptive":
        return "only thinking type adaptive is supported for this model"
    choice = kwargs.get("tool_choice")
    if choice is not None and choice.get("type") in ("any", "tool"):
        return 'tool_choice: type "tool" and "any" are not supported for this model.'
    config = kwargs.get("output_config") or {}
    if "effort" in config and config["effort"] not in EFFORTS:
        return "output_config.effort is not valid"
    messages = kwargs.get("messages") or []
    if not messages or messages[0]["role"] != "user":
        return "the first message must be a user message"
    last = messages[-1]
    if last["role"] == "assistant" and isinstance(last["content"], str):
        return "assistant prefill is not supported for this model"
    if "format" in config:
        for message in messages:
            for block in _blocks(message["content"]):
                if _get(block, "type") == "document" and (_get(block, "citations") or {}).get("enabled"):
                    return "citations cannot be used with output_config.format"
    for index, message in enumerate(messages):
        if message["role"] == "assistant":
            wanted = [_get(b, "id") for b in _blocks(message["content"]) if _get(b, "type") == "tool_use"]
            if not wanted or index + 1 >= len(messages):
                continue
            following = _blocks(messages[index + 1]["content"])
            kinds = [_get(b, "type") for b in following]
            answered = [_get(b, "tool_use_id") for b in following if _get(b, "type") == "tool_result"]
            if messages[index + 1]["role"] != "user" or sorted(answered) != sorted(wanted):
                return "tool_use ids were found without tool_result blocks immediately after"
            if "tool_result" in kinds and kinds != sorted(kinds, key=lambda k: k != "tool_result"):
                return "tool_result blocks must come before any text in the user message"
    return None


def usage(input_tokens=10, output_tokens=5, cache_creation=0, cache_read=0):
    return NS(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_creation_input_tokens=cache_creation,
        cache_read_input_tokens=cache_read,
    )


def text_block(text, citations=None):
    return NS(type="text", text=text, citations=citations)


def thinking_block(text=""):
    return NS(type="thinking", thinking=text, signature="fake-signature")


def tool_use_block(name, tool_input, block_id=None):
    return NS(type="tool_use", id=block_id or f"toolu_fake_{next(_ids)}", name=name, input=tool_input)


def char_citation(document_index, cited_text, start, end, title=None):
    return NS(
        type="char_location",
        cited_text=cited_text,
        document_index=document_index,
        document_title=title,
        start_char_index=start,
        end_char_index=end,
    )


def message(content, stop_reason="end_turn", model=MODEL, token_usage=None):
    return NS(
        id=f"msg_fake_{next(_ids)}",
        type="message",
        role="assistant",
        model=model,
        content=content,
        stop_reason=stop_reason,
        stop_details=None,
        usage=token_usage or usage(),
    )


def text_response(text, stop_reason="end_turn", **kwargs):
    return message([text_block(text)], stop_reason=stop_reason, **kwargs)


def tool_use_response(calls, text=None, **kwargs):
    blocks = [text_block(text)] if text else []
    for call in calls:
        name, tool_input, *rest = call
        blocks.append(tool_use_block(name, tool_input, rest[0] if rest else None))
    return message(blocks, stop_reason="tool_use", **kwargs)


class _Messages:
    def __init__(self, owner):
        self._owner = owner

    def create(self, **kwargs):
        owner = self._owner
        owner.calls.append(copy.deepcopy(kwargs))
        problem = request_problem(kwargs)
        if problem:
            raise FakeBadRequest(problem)
        if not owner.script:
            raise AssertionError("the fake client has no scripted response left")
        item = owner.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item(kwargs) if callable(item) else item


class FakeClient:
    def __init__(self, script=()):
        self.script = list(script)
        self.calls = []
        self.messages = _Messages(self)
