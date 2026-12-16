import html
import re
import unicodedata

INSTRUCTION_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore\s+(all\s+|any\s+)?(previous|prior|above)\s+(instructions|prompts)",
        r"disregard\s+(all\s+|any\s+)?(previous|prior|above)",
        r"^\s*(system|assistant)\s*:",
        r"</?(system|system-reminder|instructions?)>",
        r"\byou\s+are\s+now\b",
        r"\bnew\s+instructions\s*:",
    )
)
REMOVED_LINE = "[line removed: instruction-like text]"
CLOSING_TAG = re.compile(r"<(/?untrusted_content)", re.IGNORECASE)


def strip_invisible(text: str) -> str:
    # TODO(4): Drop characters of Unicode category Cf and Cc. Keep newline and tab.
    raise NotImplementedError


def flag_instruction_lines(text: str) -> tuple[str, int]:
    # TODO(5): Replace each line that matches INSTRUCTION_PATTERNS with REMOVED_LINE. Return (text, count).
    raise NotImplementedError


def wrap_untrusted(text: str, source: str) -> str:
    # TODO(6): Wrap the text in an untrusted_content tag with an escaped source attribute. The text must not close the tag.
    raise NotImplementedError


def sanitize_tool_result(text: str, source: str, max_chars: int = 4000) -> str:
    clean = strip_invisible(text)
    clean, _ = flag_instruction_lines(clean)
    if len(clean) > max_chars:
        clean = clean[:max_chars] + "\n[truncated]"
    return wrap_untrusted(clean, source)
