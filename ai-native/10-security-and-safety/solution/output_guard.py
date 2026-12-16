import html
import re
from urllib.parse import urlsplit

INLINE = re.compile(r'(!?)\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+"[^"]*")?\s*\)')
DEFINITION = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+).*$", re.MULTILINE)
RAW_IMAGE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def escape_html(text: str) -> str:
    return html.escape(text, quote=True)


def _allowed(url: str, allowed_hosts: frozenset[str]) -> bool:
    if url.startswith("#"):
        return True
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return False
    return (parts.hostname or "").lower() in allowed_hosts


def strip_exfil_markdown(
    text: str, allowed_hosts: frozenset[str]
) -> tuple[str, list[str]]:
    blocked: list[str] = []

    def replace_inline(match: re.Match) -> str:
        bang, label, url = match.groups()
        if _allowed(url, allowed_hosts):
            return match.group(0)
        blocked.append(url)
        return "[image removed]" if bang else label

    def replace_definition(match: re.Match) -> str:
        if _allowed(match.group(1), allowed_hosts):
            return match.group(0)
        blocked.append(match.group(1))
        return ""

    def replace_raw_image(match: re.Match) -> str:
        blocked.append(match.group(0))
        return "[image removed]"

    text = INLINE.sub(replace_inline, text)
    text = DEFINITION.sub(replace_definition, text)
    text = RAW_IMAGE.sub(replace_raw_image, text)
    return text, blocked


def build_argv(program: str, args: list[str], allowed: frozenset[str]) -> list[str]:
    if program not in allowed:
        raise ValueError(f"program not allowed: {program}")
    for arg in args:
        if not isinstance(arg, str) or "\x00" in arg:
            raise ValueError("invalid argument")
    return [program, *args]
