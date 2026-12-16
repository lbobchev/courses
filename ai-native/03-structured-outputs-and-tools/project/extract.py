import json

from schema import prepare_schema_for_api, validate

MODEL = "claude-opus-5-5"


class RefusalError(Exception):
    pass


class TruncatedError(Exception):
    pass


class ExtractionError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def build_extraction_request(text, schema, effort="medium", max_tokens=16000):
    # TODO(3): return the keyword arguments for client.messages.create.
    # Use output_config with "effort" and "format" (type json_schema, the prepared schema). Wrap the text in <text> tags.
    raise NotImplementedError("TODO(3)")


def first_text(response):
    for block in response.content:
        if block.type == "text":
            return block.text
    raise ExtractionError(["the response has no text block"])


def extract(client, text, schema, effort="medium", retries=1):
    # TODO(4): send the request, check stop_reason (refusal, max_tokens), parse the first text block,
    # validate it with the original schema, and retry with the error list as a new user message.
    raise NotImplementedError("TODO(4)")
