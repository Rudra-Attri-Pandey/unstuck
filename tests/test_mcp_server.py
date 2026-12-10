"""Exercise the MCP server through a real stdio subprocess."""

import json
import subprocess
import sys


def test_stdio_guard_session():
    messages = []

    def request(method, **params):
        ident = len(messages) + 1
        messages.append({"jsonrpc": "2.0", "id": ident, "method": method, "params": params})
        return ident

    def call(name, **arguments):
        return request("tools/call", name=name, arguments=arguments)

    early = request("tools/list")
    init = request("initialize", protocolVersion="2025-06-18", capabilities={},
                   clientInfo={"name": "test", "version": "1"})
    messages.append({"jsonrpc": "2.0", "method": "notifications/initialized"})
    catalog = request("tools/list")
    delay = call("retry_delay", attempt=0, retry_after=2)
    exhausted = call("retry_delay", attempt=4)
    bad = call("retry_delay", attempt=True)
    call("memory_add", role="user", content="hello")
    window = call("memory_add", role="assistant", content="hi")
    call("loop_action", tool="lookup")
    call("loop_action", tool="lookup")
    halt = call("loop_action", tool="lookup")
    missing = call("checkpoint", operation="restore")
    call("checkpoint", operation="save", text="draft\r\nrevision")
    restored = call("checkpoint", operation="restore")
    process = subprocess.run([sys.executable, "-m", "unstuck.mcp_server"],
                             input="".join(json.dumps(m) + "\n" for m in messages),
                             capture_output=True, text=True, timeout=10, check=True)
    replies = [json.loads(line) for line in process.stdout.splitlines()]
    assert len(replies) == len(messages) - 1
    results = {r["id"]: r for r in replies}

    def value(ident):
        return json.loads(results[ident]["result"]["content"][0]["text"])

    assert "error" in results[early]
    assert results[init]["result"]["protocolVersion"] == "2025-06-18"
    assert {tool["name"] for tool in results[catalog]["result"]["tools"]} == {
        "retry_delay", "memory_add", "loop_action", "checkpoint"}
    assert value(delay) == 2
    assert value(exhausted) is None
    assert results[bad]["result"]["isError"]
    assert [turn["content"] for turn in value(window)] == ["hello", "hi"]
    assert value(halt).startswith("halt_exact")
    assert results[missing]["result"]["isError"]
    assert value(restored) == "draft\r\nrevision"
