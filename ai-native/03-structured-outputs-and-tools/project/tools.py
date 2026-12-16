import ast
import operator
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from schema import validate

MAX_EXPONENT = 64
MAX_FILE_CHARS = 2000


class ToolError(Exception):
    pass


@dataclass
class ToolResult:
    content: str
    is_error: bool = False


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    run: object

    def definition(self):
        return {
            "name": self.name,
            "description": self.description,
            "strict": True,
            "input_schema": self.input_schema,
        }


class ToolRegistry:
    def __init__(self, tools):
        self._tools = {tool.name: tool for tool in tools}

    def definitions(self):
        return [tool.definition() for tool in self._tools.values()]

    def execute(self, name, tool_input):
        # TODO(7): return a ToolResult. Unknown tool, invalid input (use validate), and ToolError give is_error=True.
        raise NotImplementedError("TODO(7)")


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression):
    # TODO(5): evaluate + - * / ** and parentheses with the ast module. No eval. Raise ToolError for anything else,
    # for division by zero, and for an exponent larger than MAX_EXPONENT. Print whole floats as integers.
    raise NotImplementedError("TODO(5)")


def lookup_file(root, name):
    # TODO(6): read a file below root. Block paths that leave root (use os.path.realpath and os.path.commonpath).
    # A missing file raises ToolError that lists the available files. Cut text longer than MAX_FILE_CHARS
    # and add the notice "[truncated: showing 2000 of N characters]".
    raise NotImplementedError("TODO(6)")


def current_time(now, offset_hours):
    if not -12 <= offset_hours <= 14:
        raise ToolError("offset_hours must be between -12 and 14")
    zone = timezone(timedelta(hours=offset_hours))
    return now.astimezone(zone).isoformat(timespec="seconds")


def build_default_registry(doc_root, now):
    return ToolRegistry(
        [
            Tool(
                "calculator",
                "Evaluate an arithmetic expression. Call this for any calculation instead of computing in your head.",
                {
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string", "description": "For example: (17 + 3) * 4"},
                    },
                    "required": ["expression"],
                    "additionalProperties": False,
                },
                lambda expression: calculate(expression),
            ),
            Tool(
                "read_document",
                "Read a text file from the document folder. Call this when the user refers to a file by name.",
                {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "The file name, for example notes.txt"},
                    },
                    "required": ["name"],
                    "additionalProperties": False,
                },
                lambda name: lookup_file(doc_root, name),
            ),
            Tool(
                "get_time",
                "Get the current date and time at a UTC offset. Call this when the user asks for the time or the date.",
                {
                    "type": "object",
                    "properties": {
                        "offset_hours": {
                            "type": "integer",
                            "description": "Hours from UTC, from -12 to 14. Use 0 for UTC.",
                        },
                    },
                    "required": ["offset_hours"],
                    "additionalProperties": False,
                },
                lambda offset_hours: current_time(now, offset_hours),
            ),
        ]
    )
