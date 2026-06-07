"""MCP package (server-only)."""
from mcp.server import MCPServer
from mcp.protocol import (
    JSONRPCRequest,
    JSONRPCResponse,
    JSONRPCError,
    JSONRPCErrorCode,
    ToolDefinition,
    ToolCallResult,
)

__all__ = [
    "MCPServer",
    "JSONRPCRequest",
    "JSONRPCResponse",
    "JSONRPCError",
    "JSONRPCErrorCode",
    "ToolDefinition",
    "ToolCallResult",
]
