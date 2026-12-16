def flatten(nested, prefix=""):
    # TODO(5): turn {"db": {"host": "h"}} into {"db.host": "h"}; keep lists as values
    return nested


def merge_layers(*layers):
    # TODO(5): later layers win; do not change the input dicts
    return {}


def env_layer(environ, prefix):
    # TODO(6): keep names that start with prefix, drop the prefix, lower-case, and map "__" to "."
    return {}
