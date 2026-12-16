SPAN_NAME = "anthropic.messages.create"


def _count(obj, name: str) -> int:
    return getattr(obj, name, 0) or 0


def usage_attributes(usage) -> dict:
    read = _count(usage, "cache_read_input_tokens")
    write = _count(usage, "cache_creation_input_tokens")
    return {
        "gen_ai.usage.input_tokens": _count(usage, "input_tokens") + read + write,
        "gen_ai.usage.output_tokens": _count(usage, "output_tokens"),
        "gen_ai.usage.cache_read.input_tokens": read,
        "gen_ai.usage.cache_write.input_tokens": write,
    }


def build_span(request: dict, response, start_ns: int, end_ns: int, error=None) -> dict:
    attributes = {
        "gen_ai.operation.name": "chat",
        "gen_ai.provider.name": "anthropic",
        "gen_ai.request.model": request["model"],
        "gen_ai.request.max_tokens": request["max_tokens"],
        "app.request.effort": request.get("output_config", {}).get("effort"),
    }
    if error is not None:
        attributes["error.type"] = getattr(error, "type", None) or type(error).__name__
        status = "ERROR"
    else:
        attributes["gen_ai.response.id"] = response.id
        attributes["gen_ai.response.model"] = response.model
        attributes["gen_ai.response.finish_reasons"] = [response.stop_reason]
        attributes["anthropic.message.stop_reason"] = response.stop_reason
        attributes.update(usage_attributes(response.usage))
        status = "OK"
    return {
        "name": SPAN_NAME,
        "kind": "CLIENT",
        "start_time_unix_nano": start_ns,
        "end_time_unix_nano": end_ns,
        "status": {"code": status},
        "attributes": {k: v for k, v in attributes.items() if v is not None},
    }
