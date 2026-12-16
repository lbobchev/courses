import codecs
import re

LINE_END = re.compile(r"\r\n|\n|\r")


def format_event(data, event=None, id=None, retry=None):
    # TODO(8): Build the event text: optional event, id, retry lines, then one data line for each line of data, and an empty line. Reject line breaks in event and id.
    return b""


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
        # TODO(8): Decode the chunk, split lines (LF, CRLF, CR), and return the list of events that are complete. Keep the rest for the next call.
        return []

    def line(self, line):
        # TODO(8): Handle one line: blank line dispatches, a colon at the start is a comment, then the fields data, event, id, and retry.
        return None
