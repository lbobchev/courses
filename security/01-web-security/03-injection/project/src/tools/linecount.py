import sys


def main(argv):
    args = argv[1:]
    if args[:1] == ["--"]:
        args = args[1:]
    if len(args) != 1:
        print("usage: linecount.py [--] FILE", file=sys.stderr)
        return 2
    try:
        with open(args[0], "rb") as handle:
            print(sum(1 for _ in handle))
    except OSError as error:
        print(f"error: {error.strerror}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
