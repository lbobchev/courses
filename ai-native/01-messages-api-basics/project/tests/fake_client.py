import copy


class FakeBadRequestError(Exception):
    status_code = 400


class Obj:
    def __init__(self, data):
        for key, value in data.items():
            setattr(self, key, wrap(value))

    def __repr__(self):
        return "Obj(%r)" % (self.__dict__,)


def wrap(value):
    if isinstance(value, dict):
        return Obj(value)
    if isinstance(value, list):
        return [wrap(item) for item in value]
    return value


def text_block(text):
    return {"type": "text", "text": text}


def thinking_block(text=""):
    return {"type": "thinking", "thinking": text, "signature": "fake-signature"}


def tool_use_block(block_id, name, tool_input):
    return {"type": "tool_use", "id": block_id, "name": name, "input": tool_input}


def usage(input_tokens=10, output_tokens=5, cache_creation_input_tokens=0,
          cache_read_input_tokens=0, cache_creation=None):
    data = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_creation_input_tokens": cache_creation_input_tokens,
        "cache_read_input_tokens": cache_read_input_tokens,
    }
    if cache_creation is not None:
        data["cache_creation"] = cache_creation
    return data


def make_message(content, stop_reason="end_turn", message_usage=None,
                 stop_details=None, model="claude-opus-5-5"):
    return Obj({
        "id": "msg_fake",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": content,
        "stop_reason": stop_reason,
        "stop_details": stop_details,
        "usage": message_usage if message_usage is not None else usage(),
    })


def text_message(text, stop_reason="end_turn", **kwargs):
    return make_message([text_block(text)], stop_reason=stop_reason, **kwargs)


def validate_request(kwargs):
    for key in ("model", "max_tokens", "messages"):
        if key not in kwargs:
            raise FakeBadRequestError("missing required parameter: %s" % key)
    messages = kwargs["messages"]
    if not messages:
        raise FakeBadRequestError("messages: array must not be empty")
    if messages[0]["role"] != "user":
        raise FakeBadRequestError("messages: first message must use the user role")
    if messages[-1]["role"] == "assistant":
        raise FakeBadRequestError("assistant prefill is not supported on this model")
    for previous, current in zip(messages, messages[1:]):
        if previous["role"] == current["role"] == "assistant":
            raise FakeBadRequestError("messages: roles must alternate")
    for key in ("temperature", "top_p", "top_k"):
        if key in kwargs:
            raise FakeBadRequestError("%s is not supported on this model" % key)
    thinking = kwargs.get("thinking")
    if thinking is not None and thinking.get("type") != "adaptive":
        raise FakeBadRequestError("thinking.type.%s is not supported" % thinking.get("type"))
    choice = kwargs.get("tool_choice")
    if choice is not None and choice.get("type") in ("any", "tool"):
        raise FakeBadRequestError("tool_choice: type any and tool are not supported")
    effort = kwargs.get("output_config", {}).get("effort")
    if effort is not None and effort not in ("low", "medium", "high", "xhigh", "max"):
        raise FakeBadRequestError("invalid effort: %s" % effort)


class FakeStream:
    def __init__(self, message):
        self._message = message

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    @property
    def text_stream(self):
        for block in self._message.content:
            if block.type == "text":
                yield block.text

    def get_final_message(self):
        return self._message


class FakeMessages:
    def __init__(self, client):
        self._client = client

    def _next(self):
        if not self._client.responses:
            raise AssertionError("the fake client has no scripted response left")
        item = self._client.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def create(self, **kwargs):
        self._client.record("create", kwargs)
        validate_request(kwargs)
        return self._next()

    def stream(self, **kwargs):
        self._client.record("stream", kwargs)
        validate_request(kwargs)
        return FakeStream(self._next())

    def count_tokens(self, **kwargs):
        self._client.record("count_tokens", kwargs)
        if self._client.token_counts:
            tokens = self._client.token_counts.pop(0)
        else:
            tokens = default_token_count(kwargs)
        return Obj({"input_tokens": tokens})


def default_token_count(kwargs):
    total = 0
    system = kwargs.get("system")
    if isinstance(system, str):
        total += len(system)
    for message in kwargs.get("messages", []):
        total += len(str(message["content"]))
    return max(1, total // 4)


class FakeClient:
    def __init__(self, responses=None, token_counts=None):
        self.responses = list(responses or [])
        self.token_counts = list(token_counts or [])
        self.requests = []
        self.calls = []
        self.messages = FakeMessages(self)

    def record(self, name, kwargs):
        self.calls.append(name)
        self.requests.append(copy.deepcopy(kwargs))
