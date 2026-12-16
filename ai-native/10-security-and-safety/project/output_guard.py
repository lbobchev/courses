import html
import re
from urllib.parse import urlsplit

INLINE = re.compile(r'(!?)\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+"[^"]*")?\s*\)')
DEFINITION = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+).*$", re.MULTILINE)
RAW_IMAGE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def escape_html(text: str) -> str:
    # TODO(7): Escape markup and quotes.
    raise NotImplementedError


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
    # TODO(8): Remove images, links, reference definitions and img tags that point to a host outside allowed_hosts. Return (text, blocked urls).
    raise NotImplementedError


def build_argv(program: str, args: list[str], allowed: frozenset[str]) -> list[str]:
    # TODO(9): Return [program, *args]. Reject a program outside allowed and any argument with a NUL byte.
    raise NotImplementedError
