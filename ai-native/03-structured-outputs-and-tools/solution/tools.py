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
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(f"Error: unknown tool '{name}'. Available tools: {', '.join(self._tools)}.", True)
        problems = validate(tool_input, tool.input_schema)
        if problems:
            return ToolResult("Error: invalid input. " + "; ".join(problems), True)
        try:
            return ToolResult(str(tool.run(**tool_input)))
        except ToolError as error:
            return ToolResult(f"Error: {error}", True)


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ToolError(f"the exponent must not be larger than {MAX_EXPONENT}")
        try:
            return _OPERATORS[type(node.op)](left, right)
        except ZeroDivisionError:
            raise ToolError("division by zero") from None
    raise ToolError("only numbers and the operators + - * / ** and parentheses are allowed")


def calculate(expression):
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError:
        raise ToolError(f"'{expression}' is not a valid arithmetic expression") from None
    value = _evaluate(tree.body)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def lookup_file(root, name):
    base = os.path.realpath(root)
    path = os.path.realpath(os.path.join(base, name))
    if os.path.commonpath([base, path]) != base:
        raise ToolError("the path must stay inside the document folder")
    if not os.path.isfile(path):
        available = ", ".join(sorted(os.listdir(base)))
        raise ToolError(f"file '{name}' not found. Available files: {available}")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if len(text) > MAX_FILE_CHARS:
        return text[:MAX_FILE_CHARS] + f"\n[truncated: showing {MAX_FILE_CHARS} of {len(text)} characters]"
    return text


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
