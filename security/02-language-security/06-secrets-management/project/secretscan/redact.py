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


# TODO(6): replace the secret in text with REDACTED. Use _redact_rule for each rule in RULES,
# then LOG_VALUE.sub to keep the name and the separator and replace only the value.
def redact_text(text):
    raise NotImplementedError("TODO(6)")


# TODO(7): replace record.msg with the redacted message, clear record.args, redact record.exc_text
# when record.exc_info is set, and return True.
class RedactingFilter(logging.Filter):
    def filter(self, record):
        return True
