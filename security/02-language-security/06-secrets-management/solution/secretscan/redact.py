import logging
import re
import traceback

from .rules import RULES

REDACTED = "[REDACTED]"

LOG_VALUE = re.compile(
    r"""(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token|authorization)\b(["']?\s*[=:]\s*["']?)([^\s,;&"'}]+)"""
)


def _redact_rule(rule, text):
    def replace(match):
        if rule.group == 0:
            return REDACTED
        start, end = match.span(rule.group)
        whole = match.group(0)
        offset = match.start()
        return whole[: start - offset] + REDACTED + whole[end - offset :]

    return rule.pattern.sub(replace, text)


def redact_text(text):
    for rule in RULES:
        text = _redact_rule(rule, text)
    return LOG_VALUE.sub(lambda m: m.group(1) + m.group(2) + REDACTED, text)


class RedactingFilter(logging.Filter):
    def filter(self, record):
        record.msg = redact_text(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = redact_text("".join(traceback.format_exception(*record.exc_info)).rstrip("\n"))
        return True
