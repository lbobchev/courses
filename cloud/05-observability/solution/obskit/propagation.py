from dataclasses import replace

from .traceparent import format_traceparent, format_tracestate, parse_traceparent, parse_tracestate


def _lookup(headers, name):
    for key, value in headers.items():
        if key.lower() == name:
            return value
    return None


def inject(headers, context):
    headers["traceparent"] = format_traceparent(context)
    if context.tracestate:
        headers["tracestate"] = context.tracestate
    return headers


def extract(headers):
    context = parse_traceparent(_lookup(headers, "traceparent"))
    if context is None:
        return None
    state = _lookup(headers, "tracestate")
    if state:
        context = replace(context, tracestate=format_tracestate(parse_tracestate(state)))
    return context
