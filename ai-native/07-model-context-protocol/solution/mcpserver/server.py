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
        name = params.get("name")
        arguments = params.get("arguments", {})
        tool = next((t for t in catalog.TOOLS if t["name"] == name), None)
        if tool is None:
            raise RpcError(INVALID_PARAMS, f"Unknown tool: {name}")
        problems = validate(tool["inputSchema"], arguments)
        if problems:
            return {"content": [{"type": "text", "text": "Invalid arguments: " + "; ".join(problems)}], "isError": True}
        try:
            text, structured = catalog.HANDLERS[name](arguments)
        except catalog.ToolFailure as exc:
            return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        return {"content": [{"type": "text", "text": text}], "structuredContent": structured, "isError": False}

    def list_resources(self, params):
        return {"resources": self.notes.list_resources(), "ttlMs": 300000, "cacheScope": "public"}

    def read_resource(self, params):
        uri = params.get("uri")
        try:
            return {"contents": [self.notes.read(uri)]}
        except NoteNotFound:
            raise RpcError(INVALID_PARAMS, "Resource not found", {"uri": uri})


def serve(server, stdin, stdout):
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        message, failure = parse_message(line)
        response = failure if failure is not None else server.handle(message)
        if response is not None:
            stdout.write(encode(response) + "\n")
            stdout.flush()
