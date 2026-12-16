import re

from .finding import Finding

SECRET_NAME = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY", re.IGNORECASE)
PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(sh|bash)\b")
WIDE_CHMOD = re.compile(r"\bchmod\s+(-\w+\s+)*0?777\b")
REMOTE_ADD = re.compile(r"^(--\S+\s+)*https?://", re.IGNORECASE)


def parse_instructions(text):
    # TODO(1): return a list of (line_number, KEYWORD, args). Join "\" continuations, skip comments.
    return []


def _from_parts(args):
    while args.startswith("--"):
        args = args.split(None, 1)[1] if " " in args else ""
    tokens = args.split()
    image = tokens[0] if tokens else ""
    alias = tokens[2] if len(tokens) >= 3 and tokens[1].upper() == "AS" else None
    return image, alias


def check_from(instructions):
    # TODO(2): report DF001 (no fixed tag) and DF002 (no digest) for external base images.
    return []


def check_user(instructions):
    # TODO(3): report DF003 when the final stage has no USER or the last USER is root.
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
