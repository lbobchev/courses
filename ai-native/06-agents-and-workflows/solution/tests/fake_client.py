import json
import threading
from types import SimpleNamespace

ALLOWED_EFFORT = {"low", "medium", "high", "xhigh", "max"}


def usage(input_tokens=10, output_tokens=5):
    return SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens)


def text_block(text):
    return SimpleNamespace(type="text", text=text)


def thinking_block(signature="sig"):
    return SimpleNamespace(type="thinking", thinking="", signature=signature)


def tool_use_block(block_id, name, tool_input):
    return SimpleNamespace(type="tool_use", id=block_id, name=name, input=tool_input)


def response(content, stop_reason="end_turn", tokens=None):
    return SimpleNamespace(content=content, stop_reason=stop_reason, usage=tokens or usage())


def text_response(text, **kwargs):
    return response([text_block(text)], **kwargs)


def json_response(value, **kwargs):
    return text_response(json.dumps(value), **kwargs)


def tool_response(*calls, **kwargs):
    blocks = [tool_use_block(*call) for call in calls]
    return response(blocks, stop_reason="tool_use", **kwargs)


class FakeClient:
    def __init__(self, script=None, handler=None):
        self.requests = []
        self._script = list(script or [])
        self._handler = handler
        self._lock = threading.Lock()
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        snapshot = {**kwargs, "messages": list(kwargs["messages"])}
        with self._lock:
            self.requests.append(snapshot)
            if self._handler is None:
                if not self._script:
                    raise AssertionError("no scripted response left")
                return self._script.pop(0)
        return self._handler(snapshot)


def request_problems(request):
    problems = []
    if request.get("model") != "claude-opus-5-5":
        problems.append("model")
    for name in ("temperature", "top_p", "top_k"):
        if name in request:
            problems.append(name)
    if request.get("output_config", {}).get("effort") not in ALLOWED_EFFORT:
        problems.append("effort")
    if request.get("thinking", {"type": "adaptive"}) != {"type": "adaptive"}:
        problems.append("thinking")
    if request.get("tool_choice", {"type": "auto"}) != {"type": "auto"}:
        problems.append("tool_choice")
    if request["messages"][-1]["role"] != "user":
        problems.append("prefill")
    for tool in request.get("tools", []):
        if tool.get("strict") is not True or tool["input_schema"].get("additionalProperties") is not False:
            problems.append("strict:" + tool["name"])
    if not isinstance(request.get("max_tokens"), int):
        problems.append("max_tokens")
    return problems
