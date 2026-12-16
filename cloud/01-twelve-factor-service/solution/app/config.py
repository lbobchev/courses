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
        errors: list[str] = []
        service_name = env.get("APP_SERVICE_NAME", "demo").strip()
        if not service_name:
            errors.append("APP_SERVICE_NAME: must not be empty")
        host = env.get("APP_HOST", "127.0.0.1").strip()
        if not host:
            errors.append("APP_HOST: must not be empty")
        port = _read_int(env, "APP_PORT", "8080", 0, 65535, errors)
        log_level = env.get("APP_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in LOG_LEVELS:
            errors.append(f"APP_LOG_LEVEL: must be one of {', '.join(LOG_LEVELS)}")
        grace = _read_float(env, "APP_SHUTDOWN_GRACE_SECONDS", "10", 0.1, 300.0, errors)
        drain = _read_float(env, "APP_DRAIN_DELAY_SECONDS", "0", 0.0, 60.0, errors)
        if errors:
            raise ConfigError(errors)
        return cls(service_name, host, port, log_level, grace, drain)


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
