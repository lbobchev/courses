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
    # TODO(6): for each case and rep send build_task_request. API exception, a served model other than MODEL, and JudgeError go to errors (kinds api_error, model_mismatch, grader_error). refusal gives a refused row with score 0.0. max_tokens gives a truncated row with no score. Otherwise grade the joined text blocks.
    raise NotImplementedError("TODO(6)")


def per_case_scores(rows):
    # TODO(7): mean score over the reps of each case. Use only rows with a status in SCORED.
    raise NotImplementedError("TODO(7)")


def summarize(rows):
    # TODO(7): return {"cases", "mean", "ok", "refused", "truncated"}. The mean is None when no case is scored.
    raise NotImplementedError("TODO(7)")


def estimate_cost(rows, input_price_per_mtok, output_price_per_mtok):
    # TODO(7): sum the recorded usage tokens and apply the prices per million tokens.
    raise NotImplementedError("TODO(7)")
