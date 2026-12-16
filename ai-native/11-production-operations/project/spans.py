SPAN_NAME = "anthropic.messages.create"


def _count(obj, name: str) -> int:
    return getattr(obj, name, 0) or 0


def usage_attributes(usage) -> dict:
    # TODO(15): input_tokens includes the cache read and write tokens.
    raise NotImplementedError


def build_span(request: dict, response, start_ns: int, end_ns: int, error=None) -> dict:
    # TODO(16): Build the span dict. No prompt or answer text. An error gives status ERROR and error.type.
    raise NotImplementedError
