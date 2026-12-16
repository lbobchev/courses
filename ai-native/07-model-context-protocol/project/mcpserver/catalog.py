import json

UNITS = ["celsius", "fahrenheit", "kelvin"]

WORD_COUNT = {
    "name": "word_count",
    "title": "Word count",
    "description": "Count the words, characters, and lines of a text.",
    "inputSchema": {
        "type": "object",
        "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 100000}},
        "required": ["text"],
        "additionalProperties": False,
    },
    "outputSchema": {
        "type": "object",
        "properties": {
            "words": {"type": "integer"},
            "characters": {"type": "integer"},
            "lines": {"type": "integer"},
        },
        "required": ["words", "characters", "lines"],
        "additionalProperties": False,
    },
}

CONVERT_TEMPERATURE = {
    "name": "convert_temperature",
    "title": "Convert temperature",
    "description": "Convert a temperature between celsius, fahrenheit, and kelvin.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "value": {"type": "number"},
            "from_unit": {"type": "string", "enum": UNITS},
            "to_unit": {"type": "string", "enum": UNITS},
        },
        "required": ["value", "from_unit", "to_unit"],
        "additionalProperties": False,
    },
}

TOOLS = [WORD_COUNT, CONVERT_TEMPERATURE]


class ToolFailure(Exception):
    pass


def run_word_count(arguments):
    text = arguments["text"]
    stats = {"words": len(text.split()), "characters": len(text), "lines": len(text.splitlines())}
    return json.dumps(stats), stats


def run_convert_temperature(arguments):
    value, source, target = arguments["value"], arguments["from_unit"], arguments["to_unit"]
    kelvin = {"celsius": value + 273.15, "fahrenheit": (value - 32) * 5 / 9 + 273.15, "kelvin": value}[source]
    if kelvin < 0:
        raise ToolFailure("The temperature is below absolute zero. Check the value and the unit.")
    converted = {"celsius": kelvin - 273.15, "fahrenheit": (kelvin - 273.15) * 9 / 5 + 32, "kelvin": kelvin}[target]
    converted = round(converted, 2)
    return f"{converted} {target}", {"value": converted, "unit": target}


HANDLERS = {"word_count": run_word_count, "convert_temperature": run_convert_temperature}
