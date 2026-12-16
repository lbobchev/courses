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
    findings = []
    for stage in _checkable_stages(dockerfile):
        _, tag, digest = _split_image(stage.image)
        if tag == "latest" or (tag is None and digest is None):
            findings.append(Finding("DF001", "error", stage.line, f"base image '{stage.image}' has no fixed tag"))
    return findings


def check_df002(dockerfile: Dockerfile) -> list[Finding]:
    findings = []
    for stage in _checkable_stages(dockerfile):
        _, _, digest = _split_image(stage.image)
        if digest is None:
            findings.append(Finding("DF002", "warning", stage.line, f"base image '{stage.image}' is not pinned by digest"))
    return findings


def check_df003(dockerfile: Dockerfile) -> list[Finding]:
    stages = dockerfile.stages()
    if not stages:
        return []
    final = stages[-1]
    users = [i for i in final.instructions if i.keyword == "USER"]
    if not users:
        return [Finding("DF003", "error", final.line, "the final stage never sets USER, so the process runs as root")]
    words = users[-1].words()
    name = words[0].split(":")[0] if words else ""
    if name in ("root", "0"):
        return [Finding("DF003", "error", users[-1].line, "the final stage runs as root")]
    return []


def check_df004(dockerfile: Dockerfile) -> list[Finding]:
    findings = []
    for instruction in dockerfile.instructions:
        if instruction.keyword != "ADD":
            continue
        sources = instruction.words()[:-1]
        plain = [s for s in sources if not _is_url(s) and not s.lower().endswith(ARCHIVE_SUFFIXES)]
        if plain:
            findings.append(Finding("DF004", "warning", instruction.line, "use COPY for local files; ADD is for URLs and archives"))
    return findings


def _is_url(source: str) -> bool:
    return source.startswith(("http://", "https://", "git@")) or source.startswith("git://")


def check_df005(dockerfile: Dockerfile) -> list[Finding]:
    findings = []
    for instruction in _runs(dockerfile):
        text = instruction.args
        if re.search(r"\bapt(-get)?\s+update\b", text) and not re.search(r"\bapt(-get)?\s+(-\S+\s+)*install\b", text):
            findings.append(Finding("DF005", "error", instruction.line, "apt-get update must run in the same RUN as apt-get install"))
    return findings


def check_df006(dockerfile: Dockerfile) -> list[Finding]:
    findings = []
    for instruction in dockerfile.instructions:
        if instruction.keyword not in ("ENV", "ARG"):
            continue
        for key in _names(instruction):
            if SECRET_NAME.search(key):
                findings.append(Finding("DF006", "error", instruction.line, f"{instruction.keyword} '{key}' looks like a secret and stays in the image"))
    return findings


def _names(instruction: Instruction) -> list[str]:
    words = instruction.words()
    if not words:
        return []
    if instruction.keyword == "ENV" and "=" not in words[0]:
        return [words[0]]
    return [word.split("=", 1)[0] for word in words if "=" in word or instruction.keyword == "ARG"]


def check_df007(dockerfile: Dockerfile) -> list[Finding]:
    return [
        Finding("DF007", "error", instruction.line, "a download is piped into a shell")
        for instruction in _runs(dockerfile)
        if PIPE_TO_SHELL.search(instruction.args)
    ]


def check_df008(dockerfile: Dockerfile) -> list[Finding]:
    findings = []
    for instruction in _runs(dockerfile):
        if not PIP_INSTALL.search(instruction.args):
            continue
        cached = any("type=cache" in flag for flag in instruction.flags)
        if "--no-cache-dir" not in instruction.args and not cached:
            findings.append(Finding("DF008", "warning", instruction.line, "pip install needs --no-cache-dir or a cache mount"))
    return findings


def check_df009(dockerfile: Dockerfile) -> list[Finding]:
    return [
        Finding("DF009", "warning", instruction.line, f"{instruction.keyword} uses the shell form; use the exec form so signals reach the process")
        for instruction in dockerfile.instructions
        if instruction.keyword in ("CMD", "ENTRYPOINT") and not instruction.is_json_form
    ]


def check_df010(dockerfile: Dockerfile) -> list[Finding]:
    stages = dockerfile.stages()
    if not stages:
        return []
    final = stages[-1]
    for instruction in final.instructions:
        if instruction.keyword == "LABEL" and OCI_SOURCE_LABEL in instruction.args:
            return []
    return [Finding("DF010", "info", final.line, f"the final stage has no {OCI_SOURCE_LABEL} label")]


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
