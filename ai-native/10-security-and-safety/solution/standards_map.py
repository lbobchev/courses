import importlib
import json
from pathlib import Path

MAP_PATH = Path(__file__).resolve().parent / "standards_map.json"
LLM_IDS = tuple(f"LLM{n:02d}:2025" for n in range(1, 11))
AGENTIC_IDS = tuple(f"ASI{n:02d}" for n in range(1, 11))


def load_map(path: Path = MAP_PATH) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def check_map(data: dict, required_ids: tuple[str, ...]) -> list[str]:
    problems = []
    items = {item["id"]: item for item in data.get("items", [])}
    for required in required_ids:
        item = items.get(required)
        if item is None:
            problems.append(f"{required}: missing")
            continue
        control = (item.get("control") or "").strip()
        if not control:
            problems.append(f"{required}: no control")
        elif control.startswith("process:"):
            if not control[len("process:"):].strip():
                problems.append(f"{required}: empty process note")
        elif ":" in control:
            module_name, _, attribute = control.partition(":")
            try:
                module = importlib.import_module(module_name)
            except ImportError:
                problems.append(f"{required}: module not found: {module_name}")
                continue
            if not hasattr(module, attribute):
                problems.append(f"{required}: no {attribute} in {module_name}")
        else:
            problems.append(f"{required}: control must be module:name or process:note")
    return problems
