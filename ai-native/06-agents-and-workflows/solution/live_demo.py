import os

import anthropic

from agentkit.budget import Budget, Limits, Prices
from agentkit.loop import run_agent
from agentkit.request import build_request
from agentkit.tools import Tool, ToolRegistry

SCHEMA = {
    "type": "object",
    "properties": {"path": {"type": "string"}},
    "required": ["path"],
    "additionalProperties": False,
}


def list_folder(arguments):
    return "\n".join(sorted(os.listdir(arguments["path"])))


def delete_file(arguments):
    os.remove(arguments["path"])
    return "deleted " + arguments["path"]


def approve_on_console(name, arguments):
    answer = input(f"Allow {name} with {arguments}? [y/N] ")
    return answer.strip().lower() == "y"


def make_registry():
    tools = [
        Tool("list_folder", "List the files in a folder.", SCHEMA, list_folder),
        Tool("delete_file", "Delete one file.", SCHEMA, delete_file, dangerous=True),
    ]
    return ToolRegistry(tools, approve_on_console)


def preview_request():
    registry = make_registry()
    return build_request(
        system="You tidy folders.",
        messages=[{"role": "user", "content": "List the current folder."}],
        tools=registry.list_tools(),
    )


def main():
    client = anthropic.Anthropic()
    budget = Budget(Limits(max_steps=10, max_tokens=200_000, max_usd=1.0), Prices(4.0, 20.0))
    result = run_agent(
        client,
        task="List the current folder, then say what you see.",
        registry=make_registry(),
        budget=budget,
        system="You tidy folders. Ask before you delete.",
    )
    print(result.text)
    print(f"steps={budget.steps} tokens={budget.tokens} usd={budget.usd:.4f}")


if __name__ == "__main__":
    main()
