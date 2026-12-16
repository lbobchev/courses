from dataclasses import dataclass, field

from .request import build_request, call_model, parse_json_reply, response_text

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {"passed": {"type": "boolean"}, "feedback": {"type": "string"}},
    "required": ["passed", "feedback"],
    "additionalProperties": False,
}

GENERATOR_SYSTEM = "Write the answer to the task. When feedback is given, revise the previous draft."
EVALUATOR_SYSTEM = "Judge the draft against the criteria. Set passed to true only when every criterion is met."


@dataclass
class OptimizeResult:
    draft: str
    rounds: int
    passed: bool
    feedback: list = field(default_factory=list)


def generate(client, task, previous, feedback, *, budget):
    content = f"<task>\n{task}\n</task>"
    if previous is not None:
        content += f"\n<previous_draft>\n{previous}\n</previous_draft>\n<feedback>\n{feedback}\n</feedback>"
    request = build_request(
        system=GENERATOR_SYSTEM,
        messages=[{"role": "user", "content": content}],
        max_tokens=8000,
        effort="medium",
    )
    return response_text(call_model(client, budget, request))


def evaluate(client, task, draft, criteria, *, budget):
    content = f"<task>\n{task}\n</task>\n<criteria>\n{criteria}\n</criteria>\n<draft>\n{draft}\n</draft>"
    request = build_request(
        system=EVALUATOR_SYSTEM,
        messages=[{"role": "user", "content": content}],
        max_tokens=2048,
        effort="medium",
        schema=VERDICT_SCHEMA,
    )
    verdict = parse_json_reply(call_model(client, budget, request))
    return verdict["passed"], verdict["feedback"]


def evaluate_optimize(client, task, *, criteria, budget, max_rounds=3):
    # TODO(6): generate a first draft, then evaluate it. If it fails and rounds remain, generate a revision from the feedback and evaluate again.
    # Stop at the first pass or after max_rounds evaluations. Return OptimizeResult(draft, rounds, passed, feedback).
    return OptimizeResult("", 0, False, [])
