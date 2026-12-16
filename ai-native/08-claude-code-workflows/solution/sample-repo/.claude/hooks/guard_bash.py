import json
import shlex
import sys
from dataclasses import dataclass

WRAPPERS = {"sudo", "time", "nohup", "command", "env"}
SHELLS = {"sh", "bash", "zsh", "dash"}
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")"}
DANGEROUS_TARGETS = {"/", "/*", "~", "~/", "~/*", "$HOME", "${HOME}", "$HOME/", "*", ".", "./", "./*", "..", "../"}
FORCE_FLAGS = {"--force", "--force-with-lease", "-f"}
SEVERITY = {"allow": 0, "ask": 1, "deny": 2}


@dataclass(frozen=True)
class Decision:
    kind: str
    reason: str = ""


ALLOW = Decision("allow")


def split_segments(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    segments, current, previous_separator = [], [], ""
    for token in lexer:
        if token in SEPARATORS:
            if current:
                segments.append((previous_separator, current))
            current, previous_separator = [], token
        else:
            current.append(token)
    if current:
        segments.append((previous_separator, current))
    return segments


def strip_wrappers(tokens):
    tokens = list(tokens)
    while tokens:
        head = tokens[0]
        if head in WRAPPERS:
            tokens.pop(0)
            while tokens and tokens[0].startswith("-"):
                tokens.pop(0)
        elif head == "timeout" and len(tokens) > 1:
            del tokens[:2]
        elif "=" in head and head.split("=", 1)[0].isidentifier():
            tokens.pop(0)
        else:
            break
    return tokens


def flags_of(args):
    letters, longs = set(), set()
    for arg in args:
        if arg.startswith("--"):
            longs.add(arg)
        elif arg.startswith("-") and len(arg) > 1:
            letters.update(arg[1:])
    return letters, longs


def git_subcommand(args):
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in {"-C", "-c"} else 1
    if index >= len(args):
        return "", []
    return args[index], args[index + 1 :]


def check_segment(tokens):
    tokens = strip_wrappers(tokens)
    if not tokens:
        return ALLOW
    name, args = tokens[0], tokens[1:]
    if name in SHELLS and "-c" in args:
        position = args.index("-c")
        if position + 1 < len(args):
            return evaluate(args[position + 1])
    if name == "rm":
        letters, longs = flags_of(args)
        targets = [a for a in args if not a.startswith("-")]
        recursive = bool(letters & {"r", "R"}) or "--recursive" in longs
        if "--no-preserve-root" in longs:
            return Decision("deny", "rm with --no-preserve-root is blocked.")
        if recursive and any(t in DANGEROUS_TARGETS for t in targets):
            return Decision("deny", "Recursive delete of a root, home, or working folder is blocked.")
    if name == "chmod":
        letters, longs = flags_of(args)
        if ("R" in letters or "--recursive" in longs) and "777" in args:
            return Decision("deny", "chmod -R 777 is blocked.")
    if name == "git":
        sub, sub_args = git_subcommand(args)
        if sub == "push" and any(a in FORCE_FLAGS or a.startswith("--force") for a in sub_args):
            return Decision("deny", "A forced git push is blocked.")
        if sub == "reset" and "--hard" in sub_args:
            return Decision("ask", "git reset --hard discards uncommitted work.")
        if sub == "clean":
            return Decision("ask", "git clean deletes untracked files.")
    if name == "npm" and args[:1] == ["publish"]:
        return Decision("ask", "npm publish releases a package.")
    return ALLOW


def evaluate(command):
    try:
        segments = split_segments(command)
    except ValueError:
        return Decision("deny", "The command cannot be parsed, so the hook blocks it.")
    worst = ALLOW
    for index, (separator, tokens) in enumerate(segments):
        decision = check_segment(tokens)
        if separator == "|" and index > 0:
            current = strip_wrappers(tokens)
            before = strip_wrappers(segments[index - 1][1])
            if current and current[0] in SHELLS and before and before[0] in {"curl", "wget"}:
                decision = Decision("deny", "Piping a download into a shell is blocked.")
        if SEVERITY[decision.kind] > SEVERITY[worst.kind]:
            worst = decision
    return worst


def main():
    try:
        payload = json.load(sys.stdin)
        tool_name = payload["tool_name"]
        command = payload["tool_input"]["command"] if tool_name == "Bash" else ""
    except (ValueError, KeyError, TypeError):
        print("Hook input is not valid.", file=sys.stderr)
        return 2
    if tool_name != "Bash":
        return 0
    if not isinstance(command, str):
        print("Bash command is missing.", file=sys.stderr)
        return 2
    decision = evaluate(command)
    if decision.kind == "deny":
        print(decision.reason, file=sys.stderr)
        return 2
    if decision.kind == "ask":
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": decision.reason,
            }
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
