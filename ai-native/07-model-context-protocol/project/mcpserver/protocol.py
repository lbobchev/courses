from .jsonrpc import INVALID_PARAMS, UNSUPPORTED_PROTOCOL_VERSION, RpcError

PROTOCOL_VERSION = "2026-07-28"
LEGACY_VERSION = "2025-11-25"
SUPPORTED_VERSIONS = [PROTOCOL_VERSION, LEGACY_VERSION]
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
SERVER_INFO = {"name": "notes-server", "version": "1.0.0"}
CAPABILITIES = {"tools": {}, "resources": {}}


def has_modern_meta(params):
    meta = params.get("_meta") if isinstance(params, dict) else None
    return isinstance(meta, dict) and META_VERSION in meta


def check_meta(params):
    # TODO(3): raise RpcError(INVALID_PARAMS, ...) when the protocol version or the client capabilities are missing from params["_meta"].
    # Raise RpcError(UNSUPPORTED_PROTOCOL_VERSION, ..., {"supported": SUPPORTED_VERSIONS, "requested": requested}) when the version is not PROTOCOL_VERSION.
    return None
