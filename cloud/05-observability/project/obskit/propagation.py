from dataclasses import replace

from .traceparent import format_traceparent, format_tracestate, parse_traceparent, parse_tracestate


def _lookup(headers, name):
    for key, value in headers.items():
        if key.lower() == name:
            return value
    return None


def inject(headers, context):
    # TODO(4): set the traceparent header, and the tracestate header when it is not empty
    return headers


def extract(headers):
    # TODO(4): parse traceparent (return None when missing or invalid)
    # TODO(4): normalize tracestate with parse_tracestate and format_tracestate; a bad tracestate becomes ""
    return None
