import json

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
HEADER_MISMATCH = -32020
MISSING_REQUIRED_CLIENT_CAPABILITY = -32021
UNSUPPORTED_PROTOCOL_VERSION = -32022


class RpcError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


def result_response(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def error_response(request_id, code, message, data=None):
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def encode(message):
    return json.dumps(message, separators=(",", ":"), ensure_ascii=True)


def parse_message(line):
    try:
        message = json.loads(line)
    except ValueError:
        return None, error_response(None, PARSE_ERROR, "Parse error")
    if not isinstance(message, dict):
        return None, error_response(None, INVALID_REQUEST, "Invalid Request")
    request_id = message.get("id")
    if message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        return None, error_response(request_id if _valid_id(request_id) else None, INVALID_REQUEST, "Invalid Request")
    if "id" in message and not _valid_id(request_id):
        return None, error_response(None, INVALID_REQUEST, "Invalid Request")
    return message, None


def _valid_id(value):
    return isinstance(value, (str, int)) and not isinstance(value, bool)
