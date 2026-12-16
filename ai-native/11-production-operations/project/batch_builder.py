import re

from prefix_check import canonical_json

CUSTOM_ID = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
RETRYABLE_ERRORS = ("api_error", "overloaded_error", "timeout_error", "rate_limit_error")


class Outcome:
    def __init__(self, custom_id, status, text=None, error_type=None, retry=False):
        self.custom_id = custom_id
        self.status = status
        self.text = text
        self.error_type = error_type
        self.retry = retry

    def __eq__(self, other):
        return isinstance(other, Outcome) and vars(self) == vars(other)

    def __repr__(self):
        return f"Outcome({vars(self)!r})"


def make_custom_id(prefix: str, key: str) -> str:
    # TODO(10): Join prefix and key. Replace invalid characters with _. Cut to 64 characters.
    raise NotImplementedError


def build_batch(
    items: list[tuple[str, str]],
    *,
    model: str,
    system: str,
    max_tokens: int = 16000,
    effort: str = "low",
) -> list[dict]:
    # TODO(11): Validate and deduplicate custom_id. Build the params. Share one cached system block.
    raise NotImplementedError


def split_batches(
    requests: list[dict],
    max_requests: int = 100_000,
    max_bytes: int = 256 * 1024 * 1024,
) -> list[list[dict]]:
    # TODO(12): Greedy split by request count and by UTF-8 size of the canonical JSON.
    raise NotImplementedError


def _first_text(message) -> str:
    return next((b.text for b in message.content if b.type == "text"), "")


def join_results(custom_ids: list[str], results) -> list[Outcome]:
    # TODO(13): Return one Outcome per id in input order. Handle every result type, refusal, truncation, missing, unknown and duplicate results.
    raise NotImplementedError


def retry_ids(outcomes: list[Outcome]) -> list[str]:
    # TODO(14): Return the custom_id of each outcome with retry set.
    raise NotImplementedError
