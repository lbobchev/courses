from __future__ import annotations

from .model import Dockerfile, Instruction


def parse(text: str) -> Dockerfile:
    # TODO(1): build one Instruction per Dockerfile instruction: skip comments and blank lines,
    # join lines that end with a backslash, upper-case the keyword, keep 1-based line and end_line.
    return Dockerfile(())
