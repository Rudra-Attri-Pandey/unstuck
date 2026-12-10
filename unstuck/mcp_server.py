"""Serve Unstuck tools over newline-delimited MCP stdio."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ._mcp_tools import TOOLS, GuardSession

VERSION = "2025-06-18"


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


class _Server:
    def __init__(self, directory):
        self.guards = GuardSession(directory)
        self.phase = "new"

    def dispatch(self, request):
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            return _error(None, -32600, "Invalid request")
        method = request["method"]
        if "id" not in request:
            if method == "notifications/initialized" and self.phase == "initializing":
                self.phase = "ready"
            return None
        ident = request["id"]
        if type(ident) not in (str, int):
            return _error(None, -32600, "Invalid request id")
        params = request.get("params", {})
        if not isinstance(params, dict):
            return _error(ident, -32602, "Expected object parameters")
        if method == "ping":
            result = {}
        elif method == "initialize" and self.phase == "new":
            if not isinstance(params.get("protocolVersion"), str):
                return _error(ident, -32602, "Expected protocolVersion")
            self.phase = "initializing"
            result = {"protocolVersion": VERSION, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "unstuck", "version": "0.1.0"}}
        elif self.phase != "ready":
            return _error(ident, -32600, "Complete initialization first")
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            if params.get("name") not in [tool["name"] for tool in TOOLS]:
                return _error(ident, -32602, "Unknown tool name")
            try:
                value = self.guards.call(params["name"], params.get("arguments", {}))
                result = {"content": [{"type": "text", "text": json.dumps(value, allow_nan=False)}]}
            except (ValueError, OverflowError, OSError) as exc:
                result = {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
        else:
            return _error(ident, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": ident, "result": result}


def main() -> None:
    """Read MCP requests from stdin until the client closes the pipe."""
    with TemporaryDirectory() as directory:
        server = _Server(Path(directory))
        for line in sys.stdin.buffer:
            try:
                request = json.loads(line)
                response = server.dispatch(request)
            except (ValueError, RecursionError):
                response = _error(None, -32700, "Invalid JSON")
            if response is not None:
                print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
