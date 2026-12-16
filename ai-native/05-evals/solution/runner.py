from dataclasses import asdict, dataclass, field

from judge import JudgeError

MODEL = "claude-opus-5-5"
SCORED = ("ok", "refused")


@dataclass
class Row:
    case_id: str
    rep: int
    status: str
    output: str = ""
    score: float = None
    reason: str = ""
    tags: tuple = ()
    model: str = ""
    usage: dict = field(default_factory=dict)

    def to_dict(self):
        data = asdict(self)
        data["tags"] = list(self.tags)
        return data


@dataclass
class RunResult:
    rows: list
    errors: list


def build_task_request(case, system=None, effort="medium", max_tokens=16000):
    request = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {"effort": effort},
        "messages": [{"role": "user", "content": case.input}],
    }
    if system:
        request["system"] = system
    return request


def _usage(response):
    usage = response.usage
    return {
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_read_input_tokens": usage.cache_read_input_tokens,
        "cache_creation_input_tokens": usage.cache_creation_input_tokens,
    }


def run_eval(client, cases, grader, system=None, reps=1, effort="medium"):
    rows, errors = [], []
    for case in cases:
        for rep in range(reps):
            try:
                response = client.messages.create(**build_task_request(case, system, effort))
            except Exception as error:
                errors.append({"case_id": case.id, "rep": rep, "kind": "api_error", "message": type(error).__name__})
                continue
            if response.model != MODEL:
                errors.append({"case_id": case.id, "rep": rep, "kind": "model_mismatch", "message": response.model})
                continue
            base = {"case_id": case.id, "rep": rep, "tags": case.tags, "model": response.model, "usage": _usage(response)}
            if response.stop_reason == "refusal":
                rows.append(Row(status="refused", score=0.0, reason="the model refused", **base))
                continue
            output = "".join(block.text for block in response.content if block.type == "text")
            if response.stop_reason == "max_tokens":
                rows.append(Row(status="truncated", output=output, reason="the output reached max_tokens", **base))
                continue
            try:
                grade = grader(case, output)
            except JudgeError as error:
                errors.append({"case_id": case.id, "rep": rep, "kind": "grader_error", "message": str(error)})
                continue
            rows.append(Row(status="ok", output=output, score=grade.score, reason=grade.reason, **base))
    return RunResult(rows, errors)


def per_case_scores(rows):
    scores = {}
    for row in rows:
        if row.status in SCORED:
            scores.setdefault(row.case_id, []).append(row.score)
    return {case_id: sum(values) / len(values) for case_id, values in scores.items()}


def summarize(rows):
    scores = per_case_scores(rows)
    return {
        "cases": len(scores),
        "mean": sum(scores.values()) / len(scores) if scores else None,
        "ok": sum(1 for r in rows if r.status == "ok"),
        "refused": sum(1 for r in rows if r.status == "refused"),
        "truncated": sum(1 for r in rows if r.status == "truncated"),
    }


def estimate_cost(rows, input_price_per_mtok, output_price_per_mtok):
    input_tokens = sum(r.usage.get("input_tokens", 0) for r in rows)
    output_tokens = sum(r.usage.get("output_tokens", 0) for r in rows)
    return (input_tokens * input_price_per_mtok + output_tokens * output_price_per_mtok) / 1_000_000
