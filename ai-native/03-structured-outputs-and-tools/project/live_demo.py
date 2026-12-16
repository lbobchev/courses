import json
import sys
import tempfile
from datetime import datetime, timezone

import anthropic

from extract import build_extraction_request, extract
from loop import run_tool_loop
from tools import build_default_registry

SCHEMA = {
    "type": "object",
    "properties": {
        "customer": {"type": "string"},
        "item": {"type": "string"},
        "quantity": {"type": "integer", "minimum": 1},
    },
    "required": ["customer", "item", "quantity"],
    "additionalProperties": False,
}
TEXT = "Ana Petrova ordered 12 hydraulic hoses on Monday."


def main(dry_run):
    client = anthropic.Anthropic(api_key="placeholder-not-used") if dry_run else anthropic.Anthropic()
    with tempfile.TemporaryDirectory() as folder:
        registry = build_default_registry(folder, datetime.now(timezone.utc))
        if dry_run:
            print(json.dumps(build_extraction_request(TEXT, SCHEMA), indent=2))
            print(json.dumps(registry.definitions(), indent=2))
            return
        print(extract(client, TEXT, SCHEMA))
        result = run_tool_loop(client, registry, "What is 17 * 23, and what time is it at UTC+2?")
        print(result.text)


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
