import argparse
import sys

from .server import Server, serve


def main():
    parser = argparse.ArgumentParser(prog="mcpserver")
    parser.add_argument("--notes-dir", required=True)
    args = parser.parse_args()
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    serve(Server(args.notes_dir), sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
