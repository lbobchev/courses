from __future__ import annotations

import json
import shlex
from dataclasses import dataclass


@dataclass(frozen=True)
class Instruction:
    keyword: str
    args: str
    line: int
    end_line: int

    @property
    def is_json_form(self) -> bool:
        return self.args.lstrip().startswith("[")

    @property
    def flags(self) -> list[str]:
        flags = []
        for token in self.args.split():
            if not token.startswith("--"):
                break
            flags.append(token)
        return flags

    @property
    def body(self) -> str:
        rest = self.args.strip()
        for flag in self.flags:
            rest = rest[len(flag):].lstrip()
        return rest

    def words(self) -> list[str]:
        if self.is_json_form:
            try:
                parsed = json.loads(self.body)
            except ValueError:
                return []
            return [str(item) for item in parsed] if isinstance(parsed, list) else []
        try:
            return shlex.split(self.body)
        except ValueError:
            return self.body.split()


@dataclass(frozen=True)
class Stage:
    name: str | None
    image: str
    line: int
    instructions: tuple[Instruction, ...]


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    line: int
    message: str


@dataclass(frozen=True)
class Dockerfile:
    instructions: tuple[Instruction, ...]

    def stages(self) -> list[Stage]:
        stages: list[Stage] = []
        current: list[Instruction] = []
        head: Instruction | None = None
        for instruction in self.instructions:
            if instruction.keyword == "FROM":
                if head is not None:
                    stages.append(_make_stage(head, current))
                head, current = instruction, []
            elif head is not None:
                current.append(instruction)
        if head is not None:
            stages.append(_make_stage(head, current))
        return stages


def _make_stage(head: Instruction, body: list[Instruction]) -> Stage:
    words = head.body.split()
    image = words[0] if words else ""
    name = None
    if len(words) >= 3 and words[1].upper() == "AS":
        name = words[2]
    return Stage(name, image, head.line, tuple(body))
