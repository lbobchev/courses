from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from .model import Dockerfile, Finding, Instruction, Stage

ARCHIVE_SUFFIXES = (".tar", ".tar.gz", ".tgz", ".tar.xz", ".txz", ".tar.bz2", ".tbz2")
SECRET_NAME = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY", re.IGNORECASE)
PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(sh|bash|zsh)\b")
PIP_INSTALL = re.compile(r"\bpip3?\s+install\b|\bpython3?\s+-m\s+pip\s+install\b")
OCI_SOURCE_LABEL = "org.opencontainers.image.source"


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    title: str
    check: Callable[[Dockerfile], list[Finding]]


def _checkable_stages(dockerfile: Dockerfile) -> list[Stage]:
    seen: set[str] = set()
    result = []
    for stage in dockerfile.stages():
        image = stage.image
        if image and image.lower() != "scratch" and "$" not in image and image not in seen:
            result.append(stage)
        if stage.name:
            seen.add(stage.name)
    return result


def _split_image(image: str) -> tuple[str, str | None, str | None]:
    name, _, digest = image.partition("@")
    last = name.rsplit("/", 1)[-1]
    tag = None
    if ":" in last:
        name, _, tag = name.rpartition(":")
    return name, tag, digest or None


def check_df001(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(2): DF001 error, tag is latest or missing and there is no digest
    return []


def check_df002(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(2): DF002 warning, no @sha256 digest
    return []


def check_df003(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(2): DF003 error, the last USER of the final stage is missing or root
    return []


def check_df004(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(3): DF004 warning, ADD with a local source
    return []


def _is_url(source: str) -> bool:
    return source.startswith(("http://", "https://", "git@")) or source.startswith("git://")


def check_df005(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(3): DF005 error, apt-get update without install in the same RUN
    return []


def check_df006(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(4): DF006 error, secret-like name in ENV or ARG
    return []


def _names(instruction: Instruction) -> list[str]:
    words = instruction.words()
    if not words:
        return []
    if instruction.keyword == "ENV" and "=" not in words[0]:
        return [words[0]]
    return [word.split("=", 1)[0] for word in words if "=" in word or instruction.keyword == "ARG"]


def check_df007(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(4): DF007 error, curl or wget piped into a shell
    return []


def check_df008(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(5): DF008 warning, pip install without --no-cache-dir or a cache mount
    return []


def check_df009(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(5): DF009 warning, CMD or ENTRYPOINT in shell form
    return []


def check_df010(dockerfile: Dockerfile) -> list[Finding]:
    # TODO(5): DF010 info, final stage has no OCI source label
    return []


def _runs(dockerfile: Dockerfile) -> list[Instruction]:
    return [i for i in dockerfile.instructions if i.keyword == "RUN"]


RULES = (
    Rule("DF001", "error", "base image uses latest or has no tag", check_df001),
    Rule("DF002", "warning", "base image is not pinned by digest", check_df002),
    Rule("DF003", "error", "final stage runs as root", check_df003),
    Rule("DF004", "warning", "ADD used for a local file", check_df004),
    Rule("DF005", "error", "apt-get update in its own RUN", check_df005),
    Rule("DF006", "error", "secret name in ENV or ARG", check_df006),
    Rule("DF007", "error", "download piped into a shell", check_df007),
    Rule("DF008", "warning", "pip install without cache control", check_df008),
    Rule("DF009", "warning", "shell form CMD or ENTRYPOINT", check_df009),
    Rule("DF010", "info", "missing OCI source label", check_df010),
)
