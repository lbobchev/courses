from contextvars import ContextVar

current_context = ContextVar("current_context", default=None)
