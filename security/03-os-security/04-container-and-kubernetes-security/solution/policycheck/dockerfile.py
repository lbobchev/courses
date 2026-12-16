import re

from .finding import Finding

SECRET_NAME = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY", re.IGNORECASE)
PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(sh|bash)\b")
WIDE_CHMOD = re.compile(r"\bchmod\s+(-\w+\s+)*0?777\b")
REMOTE_ADD = re.compile(r"^(--\S+\s+)*https?://", re.IGNORECASE)


def parse_instructions(text):
    instructions = []
    buffer = ""
    start = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line.startswith("#") or (not line and not buffer):
            continue
        if not buffer:
            start = number
        if line.endswith("\\"):
            buffer += line[:-1].rstrip() + " "
            continue
        buffer += line
        keyword, _, args = buffer.partition(" ")
        instructions.append((start, keyword.upper(), args.strip()))
        buffer = ""
    if buffer:
        keyword, _, args = buffer.strip().partition(" ")
        instructions.append((start, keyword.upper(), args.strip()))
    return instructions


def _from_parts(args):
    while args.startswith("--"):
        args = args.split(None, 1)[1] if " " in args else ""
    tokens = args.split()
    image = tokens[0] if tokens else ""
    alias = tokens[2] if len(tokens) >= 3 and tokens[1].upper() == "AS" else None
    return image, alias


def check_from(instructions):
    findings = []
    aliases = set()
    for line, keyword, args in instructions:
        if keyword != "FROM":
            continue
        image, alias = _from_parts(args)
        external = image and image.lower() != "scratch" and image.lower() not in aliases and "$" not in image
        if alias:
            aliases.add(alias.lower())
        if not external:
            continue
        pinned = "@" in image
        name = image.split("@")[0].rsplit("/", 1)[-1]
        tag = name.split(":", 1)[1] if ":" in name else None
        location = f"Dockerfile line {line}"
        if not pinned and tag in (None, "latest"):
            findings.append(Finding("DF001", "high", "Base image tag",
                                    f"Base image {image} has no fixed tag", location))
        if not pinned:
            findings.append(Finding("DF002", "low", "Base image digest",
                                    f"Base image {image} is not pinned by digest", location))
    return findings


def check_user(instructions):
    final_from = None
    for index, (_, keyword, _) in enumerate(instructions):
        if keyword == "FROM":
            final_from = index
    if final_from is None:
        return []
    last_user = None
    for line, keyword, args in instructions[final_from + 1:]:
        if keyword == "USER":
            last_user = (line, args)
    from_line = instructions[final_from][0]
    if last_user is None:
        return [Finding("DF003", "high", "Run as non-root",
                        "The final stage has no USER instruction", f"Dockerfile line {from_line}")]
    line, args = last_user
    if args.split(":")[0].strip().lower() in ("root", "0"):
        return [Finding("DF003", "high", "Run as non-root",
                        "The final stage runs as root", f"Dockerfile line {line}")]
    return []


def check_commands(instructions):
    findings = []
    for line, keyword, args in instructions:
        location = f"Dockerfile line {line}"
        if keyword == "ADD" and REMOTE_ADD.match(args):
            findings.append(Finding("DF004", "medium", "Remote ADD",
                                    "ADD fetches a remote URL; use curl with a checksum", location))
        if keyword in ("ENV", "ARG"):
            names = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)=", args) or args.split()[:1]
            for name in names:
                if SECRET_NAME.search(name):
                    findings.append(Finding("DF005", "high", "Secret in image metadata",
                                            f"{keyword} {name} can leak a secret into an image layer", location))
        if keyword == "RUN":
            if PIPE_TO_SHELL.search(args):
                findings.append(Finding("DF006", "medium", "Pipe to shell",
                                        "RUN pipes a download into a shell", location))
            if WIDE_CHMOD.search(args):
                findings.append(Finding("DF007", "medium", "Wide file mode",
                                        "RUN sets mode 777", location))
    return findings


def check_dockerfile(text):
    instructions = parse_instructions(text)
    return check_from(instructions) + check_user(instructions) + check_commands(instructions)
