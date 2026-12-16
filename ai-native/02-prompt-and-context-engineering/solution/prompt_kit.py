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
        seen = []
        for name in VARIABLE_PATTERN.findall(self.text):
            if name not in seen:
                seen.append(name)
        return seen

    def render(self, **values):
        expected = set(self.variables)
        missing = sorted(expected - set(values))
        if missing:
            raise MissingVariableError(missing)
        unknown = sorted(set(values) - expected)
        if unknown:
            raise UnknownVariableError(unknown)
        return VARIABLE_PATTERN.sub(lambda match: str(values[match.group(1)]), self.text)


def xml_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def document_block(index, source, content):
    return (
        '<document index="%d">\n'
        "<source>%s</source>\n"
        "<document_content>\n%s\n</document_content>\n"
        "</document>"
    ) % (index, xml_escape(source), xml_escape(content))


def documents_block(documents):
    blocks = [
        document_block(position, source, content)
        for position, (source, content) in enumerate(documents, start=1)
    ]
    return "\n".join(["<documents>"] + blocks + ["</documents>"])


def long_context_prompt(documents, question, instructions=None):
    parts = [documents_block(documents)]
    if instructions:
        parts.append("<instructions>\n%s\n</instructions>" % instructions)
    parts.append("<question>\n%s\n</question>" % question)
    return "\n\n".join(parts)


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
    return math.ceil(len(text) / 4)


def pack(documents, budget, count_tokens=approx_tokens, *, reserve=0):
    if budget < 0 or reserve < 0:
        raise ValueError("budget and reserve must not be negative")
    available = budget - reserve
    ranked = sorted(documents, key=lambda doc: -doc.score)
    included, excluded, used = [], [], 0
    for doc in ranked:
        block = document_block(len(included) + 1, doc.source, doc.text)
        cost = count_tokens(block)
        if used + cost <= available:
            included.append(doc)
            used += cost
        else:
            excluded.append(doc)
    return PackResult(included, excluded, used, available)


def client_token_counter(client, model):
    def count(text):
        result = client.messages.count_tokens(
            model=model, messages=[{"role": "user", "content": text}]
        )
        return result.input_tokens

    return count


def normalize(text):
    return text.replace("\r\n", "\n").rstrip()


def digest(text):
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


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
        if not name or not name.strip():
            raise ValueError("a prompt needs a name")
        history = self._versions.setdefault(name, [])
        fingerprint = digest(text)
        if history and history[-1].digest == fingerprint:
            return history[-1]
        entry = PromptVersion(name, len(history) + 1, normalize(text), fingerprint)
        history.append(entry)
        return entry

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
        registry = cls()
        for name, items in json.loads(raw).items():
            history = []
            for position, item in enumerate(items, start=1):
                if item["version"] != position:
                    raise IntegrityError("%s: versions are not in order" % name)
                if digest(item["text"]) != item["digest"]:
                    raise IntegrityError("%s version %d: digest mismatch" % (name, position))
                history.append(PromptVersion(name, position, item["text"], item["digest"]))
            registry._versions[name] = history
        return registry

    def save(self, path):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(self.to_json())

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as handle:
            return cls.from_json(handle.read())
