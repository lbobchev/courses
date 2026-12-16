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
        # TODO(2): find the tool; unknown name -> ToolOutcome(..., True).
        # A dangerous tool runs only if self.approve(name, arguments) is true; otherwise return an error outcome that contains "declined".
        # A handler exception -> error outcome with the exception type and message.
        return ToolOutcome("TODO", True)
