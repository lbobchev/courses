from __future__ import annotations

from .model import Dockerfile, Instruction


def parse(text: str) -> Dockerfile:
    lines = text.splitlines()
    instructions: list[Instruction] = []
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        start = index
        parts: list[str] = []
        while index < len(lines):
            current = lines[index].strip()
            index += 1
            if current.startswith("#") or (not current and parts):
                continue
            if current.endswith("\\"):
                parts.append(current[:-1].strip())
                continue
            parts.append(current)
            break
        joined = " ".join(part for part in parts if part)
        keyword, _, args = joined.partition(" ")
        instructions.append(Instruction(keyword.upper(), args.strip(), start + 1, index))
    return Dockerfile(tuple(instructions))
