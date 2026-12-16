import hashlib
import os
import threading
import tomllib

from .layers import env_layer, flatten, merge_layers
from .secret import MASK, Secret


class Config:
    def __init__(self, schema, path=None, environ=None, prefix="APP_"):
        self._schema = schema
        self._path = path
        self._environ = os.environ if environ is None else environ
        self._prefix = prefix
        self._lock = threading.Lock()
        self._values = {}
        self._digest = None
        self.last_error = None

    def _build(self):
        file_layer = {}
        digest = None
        if self._path is not None:
            with open(self._path, "rb") as handle:
                data = handle.read()
            digest = hashlib.sha256(data).hexdigest()
            file_layer = flatten(tomllib.loads(data.decode("utf-8")))
        merged = merge_layers(file_layer, env_layer(self._environ, self._prefix))
        return self._schema.validate(merged), digest

    def load(self):
        values, digest = self._build()
        with self._lock:
            self._values = values
            self._digest = digest
            self.last_error = None

    def get(self, key):
        return self._values[key]

    def reload_if_changed(self):
        with self._lock:
            if self._path is None:
                return False
            try:
                with open(self._path, "rb") as handle:
                    current = hashlib.sha256(handle.read()).hexdigest()
            except OSError as exc:
                self.last_error = str(exc)
                return False
            if current == self._digest:
                return False
            try:
                values, digest = self._build()
            except Exception as exc:
                self.last_error = str(exc)
                return False
            self._values = values
            self._digest = digest
            self.last_error = None
            return True

    def snapshot(self):
        return dict(self._values)

    def safe_dict(self):
        return {
            key: MASK if isinstance(value, Secret) else value
            for key, value in self._values.items()
        }

    def secrets(self):
        return [v for v in self._values.values() if isinstance(v, Secret)]
