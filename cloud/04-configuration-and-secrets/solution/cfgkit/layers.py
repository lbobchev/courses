def flatten(nested, prefix=""):
    flat = {}
    for key, value in nested.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten(value, f"{path}."))
        else:
            flat[path] = value
    return flat


def merge_layers(*layers):
    merged = {}
    for layer in layers:
        merged.update(layer)
    return merged


def env_layer(environ, prefix):
    layer = {}
    for name, value in environ.items():
        if name.startswith(prefix) and len(name) > len(prefix):
            layer[name[len(prefix):].lower().replace("__", ".")] = value
    return layer
