import json
import threading
import time

from .context import current_context

SEVERITY_NUMBERS = {"TRACE": 1, "DEBUG": 5, "INFO": 9, "WARN": 13, "ERROR": 17, "FATAL": 21}


class JsonLogger:
    def __init__(self, stream, service, clock=time.time_ns):
        self._stream = stream
        self._service = service
        self._clock = clock
        self._lock = threading.Lock()

    def log(self, severity, body, **attributes):
        record = {
            "time_unix_nano": self._clock(),
            "severity_text": severity,
            "severity_number": SEVERITY_NUMBERS[severity],
            "body": body,
            "service.name": self._service,
            "attributes": attributes,
        }
        # TODO(5): when current_context.get() is not None, add trace_id, span_id, and trace_flags ("01" or "00")
        line = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
        with self._lock:
            self._stream.write(line + "\n")
            self._stream.flush()

    def info(self, body, **attributes):
        self.log("INFO", body, **attributes)

    def error(self, body, **attributes):
        self.log("ERROR", body, **attributes)
