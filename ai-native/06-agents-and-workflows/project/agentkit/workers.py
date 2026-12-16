from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from .loop import run_agent
from .request import build_request, call_model, parse_json_reply, response_text
from .tools import ToolRegistry

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "subtasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"title": {"type": "string"}, "instruction": {"type": "string"}},
                "required": ["title", "instruction"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["subtasks"],
    "additionalProperties": False,
}

PLANNER_SYSTEM = "Split the task into independent subtasks. Each instruction must be complete on its own."
WORKER_SYSTEM = "You solve one subtask. Reply with the result only."
SYNTHESIS_SYSTEM = "Combine the worker results into one answer for the original task."


@dataclass
class OrchestratorResult:
    titles: list
    outputs: list
    answer: str


def plan(client, task, *, budget, max_subtasks):
    request = build_request(
        system=PLANNER_SYSTEM,
        messages=[{"role": "user", "content": task}],
        max_tokens=4096,
        effort="medium",
        schema=PLAN_SCHEMA,
    )
    subtasks = parse_json_reply(call_model(client, budget, request))["subtasks"]
    return subtasks[:max_subtasks]


def synthesize(client, task, titles, outputs, *, budget):
    parts = "\n".join(
        f'<result index="{i}" title="{title}">\n{output}\n</result>'
        for i, (title, output) in enumerate(zip(titles, outputs), start=1)
    )
    content = f"<task>\n{task}\n</task>\n{parts}"
    request = build_request(
        system=SYNTHESIS_SYSTEM,
        messages=[{"role": "user", "content": content}],
        max_tokens=8000,
        effort="medium",
    )
    return response_text(call_model(client, budget, request))


def orchestrate(client, task, *, budget, max_workers=3, max_subtasks=5):
    # TODO(5): plan(...), run each subtask with run_agent in a ThreadPoolExecutor (an empty ToolRegistry, WORKER_SYSTEM, one history per worker),
    # keep the outputs in plan order, then synthesize(...). Return OrchestratorResult(titles, outputs, answer).
    return OrchestratorResult([], [], "")
