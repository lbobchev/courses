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
    return "".join(
        ch
        for ch in text
        if ch in "\n\t" or unicodedata.category(ch) not in ("Cf", "Cc")
    )


def flag_instruction_lines(text: str) -> tuple[str, int]:
    kept = []
    removed = 0
    for line in text.split("\n"):
        if any(p.search(line) for p in INSTRUCTION_PATTERNS):
            kept.append(REMOVED_LINE)
            removed += 1
        else:
            kept.append(line)
    return "\n".join(kept), removed


def wrap_untrusted(text: str, source: str) -> str:
    body = CLOSING_TAG.sub(r"&lt;\1", text)
    label = html.escape(source, quote=True)
    return f'<untrusted_content source="{label}">\n{body}\n</untrusted_content>'


def sanitize_tool_result(text: str, source: str, max_chars: int = 4000) -> str:
    clean = strip_invisible(text)
    clean, _ = flag_instruction_lines(clean)
    if len(clean) > max_chars:
        clean = clean[:max_chars] + "\n[truncated]"
    return wrap_untrusted(clean, source)
