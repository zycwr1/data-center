"""
MCP Server — base class for building MCP-compatible agent servers.

Usage:
    server = MCPServer(name="my_agent", version="1.0")

    @server.tool("greet", "Say hello", {"name": {"type": "string"}})
    async def greet(name: str) -> str:
        return f"Hello, {name}!"

    await server.run_stdio()   # or server.run_http(port=9001)
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from typing import Any, Callable

from mcp.protocol import (
    JSONRPCRequest,
    JSONRPCResponse,
    JSONRPCError,
    JSONRPCErrorCode,
    ToolDefinition,
    ToolCallResult,
    ResourceDefinition,
    ResourceContent,
    ListToolsResult,
    ListResourcesResult,
    parse_request,
    make_response,
    make_error,
    validate_request,
)

logger = logging.getLogger(__name__)

# Type for tool handler functions
ToolHandler = Callable[..., Any]


class MCPServer:
    """
    Base class for MCP-compatible servers.

    Each agent (客服, 设计师, 数据清洗) extends this to expose its
    tools and resources via the MCP protocol.

    Supports two transport modes:
    - stdio: stdin/stdout JSON-RPC (for CLI integration)
    - HTTP: POST /mcp endpoint (for networked agents)
    """

    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self._tools: dict[str, ToolDefinition] = {}
        self._tool_handlers: dict[str, ToolHandler] = {}
        self._resources: dict[str, ResourceDefinition] = {}
        self._resource_contents: dict[str, ResourceContent] = {}

    # ── Tool Registration ──────────────────────────────

    def tool(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any] | None = None,
    ):
        """
        Decorator to register a tool.

        Args:
            name: Unique tool name (e.g., "answer_question")
            description: Human-readable description
            parameters: JSON Schema for inputs
        """
        def decorator(func: ToolHandler):
            props = {}
            required = []
            if parameters:
                for pname, pdef in parameters.items():
                    props[pname] = pdef
                    if pdef.get("required", False):
                        required.append(pname)

            self._tools[name] = ToolDefinition(
                name=name,
                description=description,
                inputSchema={
                    "type": "object",
                    "properties": props,
                    "required": required,
                } if parameters else {"type": "object", "properties": {}, "required": []},
            )
            self._tool_handlers[name] = func
            return func
        return decorator

    # ── Resource Registration ──────────────────────────

    def resource(
        self,
        uri: str,
        name: str,
        description: str = "",
        mime_type: str = "text/plain",
    ):
        """Decorator to register a resource with static content."""
        def decorator(func: Callable[[], str]):
            self._resources[uri] = ResourceDefinition(
                uri=uri,
                name=name,
                description=description,
                mimeType=mime_type,
            )
            # Call immediately to get content (or could be lazy)
            self._resource_contents[uri] = ResourceContent(
                uri=uri,
                mimeType=mime_type,
                text=func(),
            )
            return func
        return decorator

    # ── Request Dispatch ───────────────────────────────

    async def handle_request(self, raw: str | bytes) -> str:
        """Process a single JSON-RPC request and return a response string."""
        try:
            req = parse_request(raw)
        except Exception as e:
            err = make_error(None, JSONRPCErrorCode.PARSE_ERROR, str(e))
            return err.model_dump_json()

        validation_err = validate_request(req)
        if validation_err:
            return validation_err.model_dump_json()

        try:
            result = await self._dispatch(req)
            resp = make_response(req.id, result)
            return resp.model_dump_json()
        except Exception as e:
            logger.exception(f"Error handling method '{req.method}'")
            err = make_error(
                req.id,
                JSONRPCErrorCode.INTERNAL_ERROR,
                str(e),
            )
            return err.model_dump_json()

    async def _dispatch(self, req: JSONRPCRequest) -> Any:
        """Route a request to the appropriate handler."""
        method = req.method
        params = req.params or {}

        if method == "tools/list":
            return ListToolsResult(
                tools=list(self._tools.values())
            ).model_dump()

        elif method == "tools/call":
            tool_name = params.get("name", "")
            arguments = params.get("arguments", {})

            if tool_name not in self._tool_handlers:
                raise ValueError(f"Tool not found: {tool_name}")

            handler = self._tool_handlers[tool_name]
            try:
                # Call the handler with arguments
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(**arguments)
                else:
                    result = handler(**arguments)

                # Wrap result in ToolCallResult format
                if isinstance(result, str):
                    content = [{"type": "text", "text": result}]
                elif isinstance(result, dict):
                    content = [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]
                elif isinstance(result, list):
                    content = result
                else:
                    content = [{"type": "text", "text": str(result)}]

                return ToolCallResult(content=content).model_dump()

            except Exception as e:
                return ToolCallResult(
                    content=[{"type": "text", "text": str(e)}],
                    isError=True,
                ).model_dump()

        elif method == "resources/list":
            return ListResourcesResult(
                resources=list(self._resources.values())
            ).model_dump()

        elif method == "resources/read":
            uri = params.get("uri", "")
            if uri not in self._resource_contents:
                raise ValueError(f"Resource not found: {uri}")
            return {
                "contents": [
                    self._resource_contents[uri].model_dump()
                ]
            }

        else:
            raise ValueError(f"Unknown method: {method}")

    # ── Transport Modes ────────────────────────────────

    async def run_stdio(self):
        """
        Run server over stdio (stdin/stdout).
        Used for local CLI integration.

        Reads one JSON-RPC request per line from stdin,
        writes one JSON-RPC response per line to stdout.
        """
        logger.info(f"MCP Server '{self.name}' v{self.version} running on stdio")
        loop = asyncio.get_event_loop()

        while True:
            try:
                line = await loop.run_in_executor(None, sys.stdin.readline)
                if not line:
                    break  # EOF
                line = line.strip()
                if not line:
                    continue

                response = await self.handle_request(line)
                sys.stdout.write(response + "\n")
                sys.stdout.flush()

            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.exception(f"stdio error: {e}")

    def run_http(self, host: str = "0.0.0.0", port: int = 9001, demo_html: str = ""):
        """
        Run server over HTTP. Each agent runs its own HTTP server.
        POST /mcp  —  JSON-RPC endpoint
        GET /tools —  convenience: list tools
        GET /health — health check
        GET /       — serve demo page if demo_html provided
        """
        from fastapi import FastAPI, Request
        from fastapi.responses import JSONResponse, FileResponse
        import uvicorn

        app = FastAPI(title=f"MCP Server: {self.name}", version=self.version)

        @app.get("/")
        async def root():
            if demo_html:
                return FileResponse(demo_html)
            return {"server": self.name, "docs": "/tools"}

        @app.post("/mcp")
        async def mcp_endpoint(request: Request):
            body = await request.body()
            response = await self.handle_request(body)
            return JSONResponse(content=json.loads(response))

        @app.get("/tools")
        async def list_tools():
            tools = [t.model_dump() for t in self._tools.values()]
            return {"server": self.name, "tools": tools}

        @app.get("/health")
        async def health():
            return {"server": self.name, "status": "ok", "tools": len(self._tools)}

        logger.info(f"MCP HTTP Server '{self.name}' on http://{host}:{port}")
        uvicorn.run(app, host=host, port=port, log_level="info")
