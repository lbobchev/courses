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
    # TODO(1): return (message, None) for a valid request or notification, else (None, error_response(...)).
    # Bad JSON -> -32700 with id null. Not an object, jsonrpc not "2.0", method not a string, or an id that is null, a boolean, or not a string/integer -> -32600.
    return None, error_response(None, INTERNAL_ERROR, "TODO")


def _valid_id(value):
    return isinstance(value, (str, int)) and not isinstance(value, bool)
