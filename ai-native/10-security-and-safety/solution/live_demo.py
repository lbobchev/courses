import sys
from pathlib import Path

import anthropic

from gate import PermissionGate, parse_rule
from guarded_agent import make_tool_def, run_guarded
from limiter import SpendLimiter

PRICES = {"input": 4.0, "output": 20.0, "cache_read": 0.2, "cache_write": 5.0}


def main(folder: str, question: str) -> None:
    root = Path(folder).resolve()

    def read_file(name: str) -> str:
        path = (root / name).resolve()
        if root not in path.parents:
            raise ValueError("path outside the folder")
        return path.read_text(encoding="utf-8")

    tool_defs = [
        make_tool_def(
            "read_file",
            "Read one text file from the work folder by relative path.",
            {"name": {"type": "string", "description": "Relative file name"}},
            ["name"],
        )
    ]
    gate = PermissionGate([parse_rule("allow", "read_file")])
    limiter = SpendLimiter(max_usd=1.0, max_calls=10, prices=PRICES)
    answer = run_guarded(
        anthropic.Anthropic(),
        gate=gate,
        tools={"read_file": read_file},
        tool_defs=tool_defs,
        user_text=question,
        limiter=limiter,
        approve=lambda name, arguments: False,
    )
    print(answer)
    print(f"spent: {limiter.spent_usd:.4f} USD in {limiter.calls} calls")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
