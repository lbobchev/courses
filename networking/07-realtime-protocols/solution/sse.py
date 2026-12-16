import codecs
import re

LINE_END = re.compile(r"\r\n|\n|\r")


def format_event(data, event=None, id=None, retry=None):
    for name, value in (("event", event), ("id", id)):
        if value is not None and re.search(r"[\r\n]", value):
            raise ValueError(f"{name} must not contain a line break")
    lines = []
    if event is not None:
        lines.append(f"event: {event}")
    if id is not None:
        lines.append(f"id: {id}")
    if retry is not None:
        lines.append(f"retry: {int(retry)}")
    for line in LINE_END.split(data):
        lines.append(f"data: {line}")
    return ("\n".join(lines) + "\n\n").encode("utf-8")


class SseParser:
    def __init__(self):
        self.decoder = codecs.getincrementaldecoder("utf-8")()
        self.text = ""
        self.started = False
        self.data = []
        self.event = ""
        self.last_event_id = ""
        self.retry = None

    def feed(self, chunk):
        text = self.decoder.decode(chunk)
        if not self.started and text:
            self.started = True
            text = text.removeprefix("﻿")
        self.text += text
        events = []
        while True:
            match = LINE_END.search(self.text)
            if match is None or (match.group() == "\r" and match.end() == len(self.text)):
                return events
            line, self.text = self.text[:match.start()], self.text[match.end():]
            dispatched = self.line(line)
            if dispatched is not None:
                events.append(dispatched)

    def line(self, line):
        if line == "":
            if not self.data:
                self.event = ""
                return None
            result = {"event": self.event or "message", "data": "\n".join(self.data), "id": self.last_event_id}
            self.data, self.event = [], ""
            return result
        if line.startswith(":"):
            return None
        name, sep, value = line.partition(":")
        value = value.removeprefix(" ") if sep else ""
        if name == "data":
            self.data.append(value)
        elif name == "event":
            self.event = value
        elif name == "id":
            if "\x00" not in value:
                self.last_event_id = value
        elif name == "retry":
            if value.isascii() and value.isdigit():
                self.retry = int(value)
        return None
