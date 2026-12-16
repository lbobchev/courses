import copy


class Obj:
    def __init__(self, **fields):
        self.__dict__.update(fields)

    def to_plain(self):
        return {k: to_plain(v) for k, v in self.__dict__.items()}

    def __repr__(self):
        return f"Obj({self.to_plain()!r})"


def to_plain(value):
    if isinstance(value, Obj):
        return value.to_plain()
    if isinstance(value, dict):
        return {k: to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return copy.deepcopy(value)


def usage(input_tokens=0, output_tokens=0, cache_read=0, cache_write=0):
    return Obj(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_input_tokens=cache_read,
        cache_creation_input_tokens=cache_write,
    )


def text_response(text, stop_reason="end_turn", **usage_fields):
    return Obj(
        id="msg_fake",
        type="message",
        role="assistant",
        model="claude-opus-5-5",
        content=[Obj(type="text", text=text)],
        stop_reason=stop_reason,
        stop_details=None,
        usage=usage(**usage_fields),
    )


def tool_use_response(calls, **usage_fields):
    blocks = [
        Obj(type="tool_use", id=call_id, name=name, input=tool_input)
        for call_id, name, tool_input in calls
    ]
    return Obj(
        id="msg_fake",
        type="message",
        role="assistant",
        model="claude-opus-5-5",
        content=blocks,
        stop_reason="tool_use",
        stop_details=None,
        usage=usage(**usage_fields),
    )


def refusal_response(category="cyber"):
    return Obj(
        id="msg_fake",
        type="message",
        role="assistant",
        model="claude-opus-5-5",
        content=[],
        stop_reason="refusal",
        stop_details=Obj(category=category, explanation=None),
        usage=usage(input_tokens=10),
    )


class _Messages:
    def __init__(self, owner):
        self._owner = owner

    def create(self, **kwargs):
        self._owner.requests.append(to_plain(kwargs))
        if not self._owner.responses:
            raise AssertionError("the fake client has no scripted response left")
        item = self._owner.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.messages = _Messages(self)
