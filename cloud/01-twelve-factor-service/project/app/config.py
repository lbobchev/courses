from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class ConfigError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


@dataclass(frozen=True)
class Config:
    service_name: str
    host: str
    port: int
    log_level: str
    shutdown_grace_seconds: float
    drain_delay_seconds: float

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Config":
        # TODO(1): read the APP_* variables with the helpers below, apply the defaults from the README,
        # collect every error, and raise ConfigError(errors) when the list is not empty.
        return cls("", "", 0, "", 0.0, 0.0)


def _read_int(env, name, default, low, high, errors) -> int:
    raw = env.get(name, default).strip()
    try:
        value = int(raw)
    except ValueError:
        errors.append(f"{name}: must be an integer")
        return low
    if not low <= value <= high:
        errors.append(f"{name}: must be between {low} and {high}")
    return value


def _read_float(env, name, default, low, high, errors) -> float:
    raw = env.get(name, default).strip()
    try:
        value = float(raw)
    except ValueError:
        errors.append(f"{name}: must be a number")
        return low
    if not low <= value <= high:
        errors.append(f"{name}: must be between {low} and {high}")
    return value
