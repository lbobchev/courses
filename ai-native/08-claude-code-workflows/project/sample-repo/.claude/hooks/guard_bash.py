import sys


def evaluate(command):
    # TODO(3): return a decision for a Bash command: deny (exit code 2 with a reason on stderr),
    # ask (JSON on stdout, exit code 0), or allow (no output, exit code 0).
    return "allow"


def main():
    # TODO(3): read the hook JSON from stdin. Ignore tools other than Bash. Fail closed (exit code 2) on bad input.
    return 0


if __name__ == "__main__":
    sys.exit(main())
