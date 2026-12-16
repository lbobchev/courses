import os
import sys

from net.client import fetch_url


def parse_config(path):
    # TODO: support yaml files
    with open(path) as handle:
        return handle.read()


def home_dir():
    return os.environ["HOME"]


def main(argv):
    if len(argv) < 2:
        raise ValueError("missing config path")
    config = parse_config(argv[1])
    print(len(config))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
