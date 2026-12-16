import sys

from . import catalog, protocol
from .jsonrpc import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    METHOD_NOT_FOUND,
    RpcError,
    encode,
    error_response,
    parse_message,
    result_response,
)
from .notes import NoteNotFound, NoteStore
from .schema import validate


class Server:
    def __init__(self, notes_dir):
        self.notes = NoteStore(notes_dir)
        self.legacy_ready = False
        self.methods = {
            "server/discover": self.discover,
            "tools/list": self.list_tools,
            "tools/call": self.call_tool,
            "resources/list": self.list_resources,
            "resources/read": self.read_resource,
        }

    def handle(self, message):
        method = message["method"]
        params = message.get("params") or {}
        if "id" not in message:
            if method == "notifications/initialized":
                self.legacy_ready = True
            return None
        request_id = message["id"]
        try:
            if not isinstance(params, dict):
                raise RpcError(INVALID_PARAMS, "params must be an object")
            if method == "initialize":
                return result_response(request_id, self.initialize(params))
            modern = protocol.has_modern_meta(params)
            if modern or not self.legacy_ready:
                protocol.check_meta(params)
            handler = self.methods.get(method)
            if handler is None or (method == "server/discover" and not modern):
                raise RpcError(METHOD_NOT_FOUND, f"Method not found: {method}")
            result = handler(params)
            if modern:
                result = {"resultType": "complete", **result}
                result.setdefault("_meta", {})[protocol.META_SERVER_INFO] = protocol.SERVER_INFO
            return result_response(request_id, result)
        except RpcError as exc:
            return error_response(request_id, exc.code, exc.message, exc.data)
        except Exception as exc:
            print(f"internal error: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            return error_response(request_id, INTERNAL_ERROR, "Internal error")

    def initialize(self, params):
        if not isinstance(params.get("protocolVersion"), str):
            raise RpcError(INVALID_PARAMS, "protocolVersion is required")
        return {
            "protocolVersion": protocol.LEGACY_VERSION,
            "capabilities": protocol.CAPABILITIES,
            "serverInfo": protocol.SERVER_INFO,
            "instructions": "Read the notes as resources. Use the tools for counts and conversions.",
        }

    def discover(self, params):
        return {
            "supportedVersions": protocol.SUPPORTED_VERSIONS,
            "capabilities": protocol.CAPABILITIES,
            "instructions": "Read the notes as resources. Use the tools for counts and conversions.",
            "ttlMs": 3600000,
            "cacheScope": "public",
        }

    def list_tools(self, params):
        return {"tools": catalog.TOOLS, "ttlMs": 300000, "cacheScope": "public"}

    def call_tool(self, params):
        # TODO(4): unknown tool -> RpcError(INVALID_PARAMS, "Unknown tool: <name>").
        # Validate the arguments with validate(); problems -> result with isError true and a text block that lists them.
        # ToolFailure from the handler -> isError true. Success -> content text, structuredContent, isError false.
        return {"content": [], "isError": True}

    def list_resources(self, params):
        return {"resources": self.notes.list_resources(), "ttlMs": 300000, "cacheScope": "public"}

    def read_resource(self, params):
        uri = params.get("uri")
        try:
            return {"contents": [self.notes.read(uri)]}
        except NoteNotFound:
            raise RpcError(INVALID_PARAMS, "Resource not found", {"uri": uri})


def serve(server, stdin, stdout):
    # TODO(6): read one line at a time from stdin; skip blank lines; parse with parse_message; answer with server.handle.
    # Write each response as one line (encode(...) + "\n") and flush. Write nothing for a notification. Return at end of input.
    return None
