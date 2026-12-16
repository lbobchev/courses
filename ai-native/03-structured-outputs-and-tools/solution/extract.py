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
    return {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {
            "effort": effort,
            "format": {"type": "json_schema", "schema": prepare_schema_for_api(schema)},
        },
        "messages": [
            {
                "role": "user",
                "content": f"Extract the data from the text between the tags.\n<text>\n{text}\n</text>",
            }
        ],
    }


def first_text(response):
    for block in response.content:
        if block.type == "text":
            return block.text
    raise ExtractionError(["the response has no text block"])


def extract(client, text, schema, effort="medium", retries=1):
    request = build_extraction_request(text, schema, effort)
    errors = []
    for _ in range(retries + 1):
        response = client.messages.create(**request)
        if response.stop_reason == "refusal":
            raise RefusalError("the model refused the request")
        if response.stop_reason == "max_tokens":
            raise TruncatedError("the output reached max_tokens")
        raw = first_text(response)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as error:
            errors = [f"$: the output is not valid JSON ({error.msg})"]
        else:
            errors = validate(data, schema)
            if not errors:
                return data
        request = {
            **request,
            "messages": request["messages"]
            + [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": "The JSON has these problems:\n" + "\n".join(errors) + "\nReturn the corrected JSON.",
                },
            ],
        }
    raise ExtractionError(errors)
