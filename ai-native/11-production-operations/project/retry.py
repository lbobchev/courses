RETRYABLE_STATUS = frozenset({429, 500, 504, 529})
FALLBACK_CATEGORIES = frozenset({"cyber"})


def is_retryable(status: int, error_code: str | None = None) -> bool:
    # TODO(17): True for 429, 500, 504, 529. False for the spend cap error code.
    raise NotImplementedError


def retry_delay(
    attempt: int,
    retry_after: float | None = None,
    base: float = 1.0,
    cap: float = 30.0,
    jitter=lambda: 0.0,
) -> float:
    # TODO(17): retry_after wins. Else exponential from base, capped, plus jitter().
    raise NotImplementedError


def call_with_fallback(client, request: dict, fallback_model: str):
    # TODO(18): On a cyber refusal, send the same request to the fallback model. Return (response, model_used).
    raise NotImplementedError
