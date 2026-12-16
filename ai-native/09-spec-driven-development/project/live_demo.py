import json
import shlex
import subprocess
import sys

PLAN_PROMPT = (
    "Read the specification in {spec}. Print a numbered implementation plan. "
    "Do not change any file."
)
BUILD_PROMPT = (
    "Follow this plan step by step. Respect the do-not-touch list in {spec}. "
    "Run the verification commands of the specification when you finish.\n\n{plan}"
)


def plan_command(spec: str, budget_usd: float = 2.0) -> list[str]:
    return [
        "claude", "-p", PLAN_PROMPT.format(spec=spec),
        "--model", "opus",
        "--permission-mode", "plan",
        "--output-format", "json",
        "--max-budget-usd", str(budget_usd),
    ]


def build_command(spec: str, plan: str, budget_usd: float = 5.0) -> list[str]:
    return [
        "claude", "-p", BUILD_PROMPT.format(spec=spec, plan=plan),
        "--model", "sonnet",
        "--permission-mode", "acceptEdits",
        "--allowedTools", "Read,Edit,Bash(make test)",
        "--output-format", "json",
        "--max-budget-usd", str(budget_usd),
    ]


def run(command: list[str]) -> dict:
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "claude exited with an error")
    return json.loads(completed.stdout)


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: live_demo.py SPEC.md [--run]")
        return 2
    spec = argv[0]
    if "--run" not in argv:
        print(shlex.join(plan_command(spec)))
        print(shlex.join(build_command(spec, "<plan text from step 1>")))
        return 0
    planned = run(plan_command(spec))
    print(planned.get("result", ""))
    built = run(build_command(spec, planned.get("result", "")))
    print(built.get("result", ""))
    print(f"cost: {planned.get('total_cost_usd')} + {built.get('total_cost_usd')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
