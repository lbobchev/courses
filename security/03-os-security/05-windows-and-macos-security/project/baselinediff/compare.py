from .model import BaselineError, Result


def _same(actual, expected):
    if isinstance(actual, bool) or isinstance(expected, bool):
        return isinstance(actual, bool) and isinstance(expected, bool) and actual == expected
    return actual == expected


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def evaluate(operator, actual, expected):
    # TODO(2): implement eq, ne, in, not_in, gte, lte. A bool is not an integer. gte and lte need numbers.
    return False


def diff(baseline, export):
    # TODO(3): one Result per baseline setting (pass, fail, missing), then one "unmanaged" Result per extra exported key.
    # Raise BaselineError when the platforms differ.
    return []
