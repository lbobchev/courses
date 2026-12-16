import re
from pathlib import Path

URI_PATTERN = re.compile(r"^note:///([a-z0-9][a-z0-9-]*)$")


class NoteNotFound(Exception):
    pass


class NoteStore:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def list_resources(self):
        resources = []
        for path in sorted(self.root.glob("*.md")):
            if self._inside(path):
                resources.append(
                    {"uri": f"note:///{path.stem}", "name": path.stem, "mimeType": "text/markdown"}
                )
        return resources

    def read(self, uri):
        match = URI_PATTERN.match(uri) if isinstance(uri, str) else None
        if match is None:
            raise NoteNotFound(uri)
        path = self.root / f"{match.group(1)}.md"
        if not path.is_file() or not self._inside(path):
            raise NoteNotFound(uri)
        return {"uri": uri, "mimeType": "text/markdown", "text": path.read_text(encoding="utf-8")}

    def _inside(self, path):
        return path.resolve().parent == self.root
