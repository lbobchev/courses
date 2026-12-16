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
    # TODO(12): Return problems for each required id: missing, no control, module not found, no attribute, empty process note, bad format. Also complete the empty controls in standards_map.json.
    raise NotImplementedError
