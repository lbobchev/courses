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
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", f"{prefix}-{key}")
    return cleaned[:64]


def build_batch(
    items: list[tuple[str, str]],
    *,
    model: str,
    system: str,
    max_tokens: int = 16000,
    effort: str = "low",
) -> list[dict]:
    seen = set()
    requests = []
    for custom_id, user_text in items:
        if not CUSTOM_ID.match(custom_id):
            raise ValueError(f"invalid custom_id: {custom_id!r}")
        if custom_id in seen:
            raise ValueError(f"duplicate custom_id: {custom_id}")
        seen.add(custom_id)
        requests.append(
            {
                "custom_id": custom_id,
                "params": {
                    "model": model,
                    "max_tokens": max_tokens,
                    "output_config": {"effort": effort},
                    "system": [
                        {
                            "type": "text",
                            "text": system,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                    "messages": [{"role": "user", "content": user_text}],
                },
            }
        )
    return requests


def split_batches(
    requests: list[dict],
    max_requests: int = 100_000,
    max_bytes: int = 256 * 1024 * 1024,
) -> list[list[dict]]:
    batches: list[list[dict]] = []
    current: list[dict] = []
    size = 0
    for request in requests:
        request_size = len(canonical_json(request).encode("utf-8"))
        if current and (len(current) >= max_requests or size + request_size > max_bytes):
            batches.append(current)
            current, size = [], 0
        current.append(request)
        size += request_size
    if current:
        batches.append(current)
    return batches


def _first_text(message) -> str:
    return next((b.text for b in message.content if b.type == "text"), "")


def join_results(custom_ids: list[str], results) -> list[Outcome]:
    by_id = {}
    for entry in results:
        if entry.custom_id not in custom_ids:
            raise ValueError(f"unknown custom_id in results: {entry.custom_id}")
        if entry.custom_id in by_id:
            raise ValueError(f"duplicate result: {entry.custom_id}")
        by_id[entry.custom_id] = entry.result
    outcomes = []
    for custom_id in custom_ids:
        result = by_id.get(custom_id)
        if result is None:
            outcomes.append(Outcome(custom_id, "missing", retry=True))
        elif result.type == "succeeded":
            message = result.message
            if message.stop_reason == "refusal":
                outcomes.append(Outcome(custom_id, "refused"))
            elif message.stop_reason == "max_tokens":
                outcomes.append(Outcome(custom_id, "truncated", _first_text(message)))
            else:
                outcomes.append(Outcome(custom_id, "succeeded", _first_text(message)))
        elif result.type == "errored":
            error_type = result.error.error.type
            outcomes.append(
                Outcome(
                    custom_id,
                    "errored",
                    error_type=error_type,
                    retry=error_type in RETRYABLE_ERRORS,
                )
            )
        else:
            outcomes.append(Outcome(custom_id, result.type, retry=True))
    return outcomes


def retry_ids(outcomes: list[Outcome]) -> list[str]:
    return [o.custom_id for o in outcomes if o.retry]
