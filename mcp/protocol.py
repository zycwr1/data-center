"""
MCP Protocol — JSON-RPC 2.0 message types, parsing, and validation.

Implements the Model Context Protocol specification:
- tools/list: List available tools
- tools/call: Call a specific tool
- resources/list: List available resources
- resources/read: Read a resource
"""

from __future__ import annotations

import json
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── JSON-RPC 2.0 Core ────────────────────────────────

class JSONRPCErrorCode(int, Enum):
    """Standard JSON-RPC 2.0 error codes."""
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    # MCP-specific
    TOOL_NOT_FOUND = -32001
    TOOL_EXECUTION_ERROR = -32002
    RESOURCE_NOT_FOUND = -32003


class JSONRPCRequest(BaseModel):
    """A JSON-RPC 2.0 request."""
    jsonrpc: str = "2.0"
    id: int | str | None = None
    method: str
    params: dict[str, Any] | None = None


class JSONRPCResponse(BaseModel):
    """A JSON-RPC 2.0 success response."""
    jsonrpc: str = "2.0"
    id: int | str | None = None
    result: Any = None


class JSONRPCError(BaseModel):
    """A JSON-RPC 2.0 error response."""
    jsonrpc: str = "2.0"
    id: int | str | None = None
    error: dict[str, Any]


# ── MCP Tool Definition ──────────────────────────────

class ToolParameter(BaseModel):
    """Parameter definition for a tool."""
    type: str = "string"
    description: str = ""
    enum: list[str] | None = None
    default: Any = None


class ToolDefinition(BaseModel):
    """Definition of a tool that an MCP server exposes."""
    name: str
    description: str
    inputSchema: dict[str, Any] = Field(default_factory=lambda: {
        "type": "object",
        "properties": {},
        "required": [],
    })


class ToolCallRequest(BaseModel):
    """Parameters for tools/call."""
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResult(BaseModel):
    """Result of a tool call."""
    content: list[dict[str, Any]]  # [{"type": "text", "text": "..."}]
    isError: bool = False


# ── MCP Resource Definition ──────────────────────────

class ResourceDefinition(BaseModel):
    """Definition of a resource that an MCP server exposes."""
    uri: str
    name: str
    description: str = ""
    mimeType: str = "text/plain"


class ResourceContent(BaseModel):
    """Content of a read resource."""
    uri: str
    mimeType: str = "text/plain"
    text: str = ""


# ── MCP Capability Result Types ──────────────────────

class ListToolsResult(BaseModel):
    """Result for tools/list."""
    tools: list[ToolDefinition]


class ListResourcesResult(BaseModel):
    """Result for resources/list."""
    resources: list[ResourceDefinition]


# ── Protocol Helpers ─────────────────────────────────

def parse_request(raw: str | bytes) -> JSONRPCRequest:
    """Parse a raw JSON-RPC request string."""
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    data = json.loads(raw)
    return JSONRPCRequest(**data)


def make_response(request_id: int | str | None, result: Any) -> JSONRPCResponse:
    """Build a success response."""
    return JSONRPCResponse(id=request_id, result=result)


def make_error(
    request_id: int | str | None,
    code: JSONRPCErrorCode,
    message: str,
    data: Any = None,
) -> JSONRPCError:
    """Build an error response."""
    err = {"code": int(code), "message": message}
    if data is not None:
        err["data"] = data
    return JSONRPCError(id=request_id, error=err)


def validate_request(req: JSONRPCRequest) -> JSONRPCError | None:
    """Validate a request, returning an error if invalid."""
    if req.jsonrpc != "2.0":
        return make_error(req.id, JSONRPCErrorCode.INVALID_REQUEST, "Invalid JSON-RPC version")
    if not req.method:
        return make_error(req.id, JSONRPCErrorCode.INVALID_REQUEST, "Missing method")
    return None
