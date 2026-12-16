import hashlib
import json
import math
import re
from dataclasses import dataclass

VARIABLE_PATTERN = re.compile(r"\{\{\s*([a-z_][a-z0-9_]*)\s*\}\}")


class MissingVariableError(KeyError):
    def __init__(self, names):
        super().__init__("missing variables: %s" % ", ".join(names))
        self.names = list(names)


class UnknownVariableError(KeyError):
    def __init__(self, names):
        super().__init__("unknown variables: %s" % ", ".join(names))
        self.names = list(names)


class IntegrityError(ValueError):
    pass


class PromptTemplate:
    def __init__(self, text):
        self.text = text

    @property
    def variables(self):
        # TODO(1): return the unique variable names in the order of first use (use VARIABLE_PATTERN).
        return None

    def render(self, **values):
        # TODO(2): raise MissingVariableError(sorted missing names) or UnknownVariableError(sorted extra names),
        # then replace every {{name}} in ONE pass with str(value). Do not expand text inside a value.
        return None


def xml_escape(text):
    # TODO(3): escape & first, then < and >.
    return None


def document_block(index, source, content):
    # TODO(3): return the <document index="N"> block with <source> and <document_content>
    # (see the README for the exact layout). Escape the source and the content.
    return None


def documents_block(documents):
    # TODO(4): wrap the blocks in <documents> ... </documents>. Number the documents from 1.
    # documents is a list of (source, content) pairs.
    return None


def long_context_prompt(documents, question, instructions=None):
    # TODO(4): documents first, then <instructions> (only when given), then <question> last.
    # Join the parts with a blank line.
    return None


@dataclass(frozen=True)
class RankedDoc:
    id: str
    source: str
    text: str
    score: float


@dataclass(frozen=True)
class PackResult:
    included: list
    excluded: list
    used_tokens: int
    budget: int


def approx_tokens(text):
    # TODO(5): round up len(text) / 4.
    return None


def pack(documents, budget, count_tokens=approx_tokens, *, reserve=0):
    # TODO(5): raise ValueError for a negative budget or reserve. Sort by score (highest first, stable).
    # For each document count the tokens of its rendered document_block (index = included so far + 1).
    # Include it when used + cost <= budget - reserve. Otherwise add it to excluded and go on.
    return None


def client_token_counter(client, model):
    # TODO(6): return a function text -> int that calls client.messages.count_tokens(model=..., messages=[...])
    # with one user message and returns result.input_tokens.
    return None


def normalize(text):
    return text.replace("\r\n", "\n").rstrip()


def digest(text):
    # TODO(7): return the SHA-256 hex digest of normalize(text) encoded as UTF-8.
    return None


@dataclass(frozen=True)
class PromptVersion:
    name: str
    version: int
    text: str
    digest: str


@dataclass(frozen=True)
class RenderedPrompt:
    name: str
    version: int
    digest: str
    text: str


class PromptRegistry:
    def __init__(self):
        self._versions = {}

    def register(self, name, text):
        # TODO(7): raise ValueError for an empty name. Return the latest version when its digest equals the digest
        # of text. Otherwise append PromptVersion(name, next number from 1, normalize(text), digest) and return it.
        return None

    def get(self, name, version=None):
        history = self._versions[name]
        if version is None:
            return history[-1]
        if not 1 <= version <= len(history):
            raise KeyError("%s has no version %s" % (name, version))
        return history[version - 1]

    def versions(self, name):
        return list(self._versions[name])

    def names(self):
        return sorted(self._versions)

    def render(self, prompt_name, version=None, /, **values):
        entry = self.get(prompt_name, version)
        text = PromptTemplate(entry.text).render(**values)
        return RenderedPrompt(entry.name, entry.version, entry.digest, text)

    def to_json(self):
        data = {
            name: [
                {"version": entry.version, "digest": entry.digest, "text": entry.text}
                for entry in history
            ]
            for name, history in self._versions.items()
        }
        return json.dumps(data, indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_json(cls, raw):
        # TODO(8): rebuild the registry. Raise IntegrityError when a version number is out of order
        # or when the digest of a stored text does not match the stored digest.
        return None

    def save(self, path):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(self.to_json())

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as handle:
            return cls.from_json(handle.read())
