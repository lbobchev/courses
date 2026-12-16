import re


def slugify(text):
    if not text:
        raise ValueError("empty text")
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_int(value):
    try:
        return int(value)
    except ValueError:
        return None
