import json
from dataclasses import dataclass
from decimal import Decimal

MODEL = "claude-opus-5-5"
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")
DEFAULT_MAX_TOKENS = 16000
STREAMING_THRESHOLD = 16000
TAIL_CHARS = 200
TOKENS_PER_MTOK = Decimal(1_000_000)


class StopReasonError(Exception):
    def __init__(self, reason, message=None):
        super().__init__(message or "stop_reason: %s" % reason)
        self.reason = reason


class TruncatedError(StopReasonError):
    def __init__(self, reason, partial_text):
        super().__init__(reason, "the response stopped early: %s" % reason)
        self.partial_text = partial_text


class RefusalError(StopReasonError):
    def __init__(self, category=None, explanation=None):
        super().__init__("refusal", "the model refused the request (%s)" % category)
        self.category = category
        self.explanation = explanation


class UnexpectedStopError(StopReasonError):
    pass


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_5m_tokens: int = 0
    cache_write_1h_tokens: int = 0
    cache_read_tokens: int = 0

    @classmethod
    def from_api(cls, usage):
        write_total = getattr(usage, "cache_creation_input_tokens", 0) or 0
        by_ttl = getattr(usage, "cache_creation", None)
        if by_ttl is not None:
            write_5m = getattr(by_ttl, "ephemeral_5m_input_tokens", 0) or 0
            write_1h = getattr(by_ttl, "ephemeral_1h_input_tokens", 0) or 0
        else:
            write_5m, write_1h = write_total, 0
        return cls(
            input_tokens=getattr(usage, "input_tokens", 0) or 0,
            output_tokens=getattr(usage, "output_tokens", 0) or 0,
            cache_write_5m_tokens=write_5m,
            cache_write_1h_tokens=write_1h,
            cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
        )

    def __add__(self, other):
        return Usage(
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
            self.cache_write_5m_tokens + other.cache_write_5m_tokens,
            self.cache_write_1h_tokens + other.cache_write_1h_tokens,
            self.cache_read_tokens + other.cache_read_tokens,
        )


@dataclass(frozen=True)
class Reply:
    text: str
    stop_reason: str
    usage: Usage
    truncated: bool = False


def user_message(text):
    return {"role": "user", "content": text}


def build_request(messages, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium"):
    if effort not in EFFORT_LEVELS:
        raise ValueError("effort must be one of %s" % (EFFORT_LEVELS,))
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 1:
        raise ValueError("max_tokens must be a positive integer")
    if not messages:
        raise ValueError("messages must not be empty")
    if messages[-1]["role"] != "user":
        raise ValueError("the last message must have the role user")
    request = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": effort},
        "messages": [dict(message) for message in messages],
    }
    if system:
        request["system"] = system
    return request


def extract_text(content):
    return "".join(block.text for block in content if block.type == "text")


def read_response(response):
    reason = response.stop_reason
    if reason in ("end_turn", "stop_sequence"):
        return Reply(extract_text(response.content), reason, Usage.from_api(response.usage))
    if reason in ("max_tokens", "model_context_window_exceeded"):
        return Reply(
            extract_text(response.content), reason, Usage.from_api(response.usage), truncated=True
        )
    if reason == "refusal":
        details = getattr(response, "stop_details", None)
        raise RefusalError(
            getattr(details, "category", None), getattr(details, "explanation", None)
        )
    raise UnexpectedStopError(reason)


def send(client, request):
    if request["max_tokens"] > STREAMING_THRESHOLD:
        with client.messages.stream(**request) as stream:
            response = stream.get_final_message()
    else:
        response = client.messages.create(**request)
    return read_response(response)


def ask(client, prompt, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium"):
    request = build_request(
        [user_message(prompt)], system=system, max_tokens=max_tokens, effort=effort
    )
    reply = send(client, request)
    if reply.truncated:
        raise TruncatedError(reply.stop_reason, reply.text)
    return reply.text


def continue_if_truncated(
    client, prompt, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium", max_rounds=3
):
    messages = [user_message(prompt)]
    parts = []
    for _ in range(max_rounds + 1):
        reply = send(
            client, build_request(messages, system=system, max_tokens=max_tokens, effort=effort)
        )
        parts.append(reply.text)
        text_so_far = "".join(parts)
        if not reply.truncated:
            return text_so_far
        if not text_so_far:
            break
        notice = (
            "Your previous response was interrupted and ended with `%s`. "
            "Continue from where you left off." % text_so_far[-TAIL_CHARS:]
        )
        messages = [
            user_message(prompt),
            {"role": "assistant", "content": text_so_far},
            user_message(notice),
        ]
    raise TruncatedError("max_tokens", "".join(parts))


class Conversation:
    def __init__(self, client, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium"):
        self.client = client
        self.system = system
        self.max_tokens = max_tokens
        self.effort = effort
        self._messages = []
        self.usages = []

    @property
    def history(self):
        return [dict(message) for message in self._messages]

    def send(self, text):
        pending = self._messages + [user_message(text)]
        request = build_request(
            pending, system=self.system, max_tokens=self.max_tokens, effort=self.effort
        )
        reply = send(self.client, request)
        if reply.truncated:
            raise TruncatedError(reply.stop_reason, reply.text)
        self._messages = pending + [{"role": "assistant", "content": reply.text}]
        self.usages.append(reply.usage)
        return reply.text

    def total_usage(self):
        total = Usage()
        for usage in self.usages:
            total = total + usage
        return total

    def reset(self):
        self._messages = []
        self.usages = []


def load_price_table(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["models"]


def cost_usd(usage, prices, *, batch=False):
    rate = {key: Decimal(str(value)) for key, value in prices.items()}
    total = (
        usage.input_tokens * rate["input"]
        + usage.output_tokens * rate["output"]
        + usage.cache_write_5m_tokens * rate["cache_write_5m"]
        + usage.cache_write_1h_tokens * rate["cache_write_1h"]
        + usage.cache_read_tokens * rate["cache_read"]
    ) / TOKENS_PER_MTOK
    if batch:
        total *= rate["batch_multiplier"]
    return total


def estimate_input_cost(client, request, prices):
    arguments = {"model": request["model"], "messages": request["messages"]}
    if "system" in request:
        arguments["system"] = request["system"]
    counted = client.messages.count_tokens(**arguments)
    return Decimal(counted.input_tokens) * Decimal(str(prices["input"])) / TOKENS_PER_MTOK
