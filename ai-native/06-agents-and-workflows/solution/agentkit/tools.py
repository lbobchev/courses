from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class ToolOutcome:
    content: str
    is_error: bool = False


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict
    handler: Callable[[dict], str]
    dangerous: bool = False

    def __post_init__(self):
        if self.input_schema.get("additionalProperties") is not False:
            raise ValueError(f"{self.name}: input_schema must set additionalProperties to false")

    def definition(self):
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "strict": True,
        }


@dataclass
class ToolRegistry:
    tools: list = field(default_factory=list)
    approve: Callable[[str, dict], bool] | None = None

    def list_tools(self):
        return list(self.tools)

    def execute(self, name, arguments):
        tool = next((t for t in self.tools if t.name == name), None)
        if tool is None:
            return ToolOutcome(f"Unknown tool: {name}", True)
        if tool.dangerous and not (self.approve and self.approve(name, arguments)):
            return ToolOutcome(f"The user declined the call to {name}. Do not retry it.", True)
        try:
            return ToolOutcome(str(tool.handler(arguments)))
        except Exception as exc:
            return ToolOutcome(f"{type(exc).__name__}: {exc}", True)
