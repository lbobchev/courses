import re
from pathlib import Path

URI_PATTERN = re.compile(r"^note:///([a-z0-9][a-z0-9-]*)$")


class NoteNotFound(Exception):
    pass


class NoteStore:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def list_resources(self):
        # TODO(5): list the *.md files of the root as {"uri": "note:///<stem>", "name": <stem>, "mimeType": "text/markdown"}, sorted by name.
        # Skip a file whose resolved parent is not the root (a symlink that leaves the folder).
        return []

    def read(self, uri):
        # TODO(5): accept only URI_PATTERN matches. Raise NoteNotFound for anything else, a missing file, or a path outside the root.
        # Return {"uri": uri, "mimeType": "text/markdown", "text": <file text>}.
        raise NoteNotFound(uri)

    def _inside(self, path):
        return path.resolve().parent == self.root
