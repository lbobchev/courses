RETRYABLE_STATUS = frozenset({429, 500, 504, 529})
FALLBACK_CATEGORIES = frozenset({"cyber"})


def is_retryable(status: int, error_code: str | None = None) -> bool:
    if error_code == "enforced_spend_limit_reached":
        return False
    return status in RETRYABLE_STATUS


def retry_delay(
    attempt: int,
    retry_after: float | None = None,
    base: float = 1.0,
    cap: float = 30.0,
    jitter=lambda: 0.0,
) -> float:
    if retry_after is not None:
        return float(retry_after)
    return min(cap, base * 2 ** (attempt - 1)) + jitter()


def call_with_fallback(client, request: dict, fallback_model: str):
    response = client.messages.create(**request)
    if response.stop_reason != "refusal":
        return response, request["model"]
    details = response.stop_details
    if details is None or details.category not in FALLBACK_CATEGORIES:
        return response, request["model"]
    retried = client.messages.create(**{**request, "model": fallback_model})
    return retried, fallback_model
