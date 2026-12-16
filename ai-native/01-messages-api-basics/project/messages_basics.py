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
    # TODO(1): return the request dict for client.messages.create(**request).
    # Include model, max_tokens, thinking {"type": "adaptive"}, output_config {"effort": effort}, messages (copies).
    # Add system only when it is given. Raise ValueError for a bad effort, a bad max_tokens,
    # empty messages, or a last message that is not from the user. Never add sampling parameters.
    return {}


def extract_text(content):
    # TODO(2): join the text of the blocks whose type is "text". Skip all other blocks.
    return None


def read_response(response):
    # TODO(3): branch on response.stop_reason BEFORE you read response.content.
    # end_turn, stop_sequence -> Reply. max_tokens, model_context_window_exceeded -> Reply with truncated=True.
    # refusal -> raise RefusalError(category, explanation) from response.stop_details (it can be None).
    # Any other value -> raise UnexpectedStopError(reason). Build usage with Usage.from_api(response.usage).
    return None


def send(client, request):
    # TODO(4): when request["max_tokens"] is above STREAMING_THRESHOLD, use
    # client.messages.stream(**request) as a context manager and stream.get_final_message().
    # Otherwise use client.messages.create(**request). Return read_response(response).
    return None


def ask(client, prompt, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium"):
    # TODO(5): build a one-message request, send it, raise TruncatedError(reply.stop_reason, reply.text)
    # for a truncated reply, and return the text otherwise.
    return None


def continue_if_truncated(
    client, prompt, *, system=None, max_tokens=DEFAULT_MAX_TOKENS, effort="medium", max_rounds=3
):
    # TODO(6): ask; while the reply is truncated, send [user prompt, assistant text so far, user notice].
    # The notice says: Your previous response was interrupted and ended with `<last TAIL_CHARS chars>`.
    # Continue from where you left off.  The last message must always be a user message.
    # Stop after max_rounds continuations (raise TruncatedError with all text) or when no text exists.
    return None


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
        # TODO(7): build the request from self._messages plus the new user message, send it,
        # and only after a complete reply store both turns and the usage. Raise on truncation
        # and leave the history unchanged when anything fails.
        return None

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
    # TODO(8): return a Decimal in US dollars. Prices are per million tokens, as strings in the row.
    # Add input, output, 5-minute cache writes, 1-hour cache writes, and cache reads.
    # With batch=True multiply the total by prices["batch_multiplier"].
    return None


def estimate_input_cost(client, request, prices):
    # TODO(9): call client.messages.count_tokens(model=..., messages=..., system=...) (system only when present)
    # and return Decimal(input_tokens) * input price / 1,000,000.
    return None
