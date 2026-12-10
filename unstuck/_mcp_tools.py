"""Expose the four guards to a single local MCP session."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import CheckpointManager, LoopAlarm, PoliteWaiter, RateLimitedError, SmartMemory


def _tool(name: str, description: str, fields: dict, required: list) -> dict:
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": fields, "required": required, "additionalProperties": False,
    }}


STRING = {"type": "string"}
TOOLS = [
    _tool("retry_delay", "Return seconds before retrying a rate limit, or null when retries are exhausted.",
          {"attempt": {"type": "integer", "minimum": 0}, "retry_after": {"type": "number", "minimum": 0}}, ["attempt"]),
    _tool("memory_add", "Append a message and return the current prompt window.",
          {"role": STRING, "content": STRING}, ["role", "content"]),
    _tool("loop_action", "Record an action and return the loop guard decision.",
          {"tool": STRING, "args": {"type": "object"}}, ["tool"]),
    _tool("checkpoint", "Save text in the session checkpoint or restore the last saved text.",
          {"operation": {"type": "string", "enum": ["save", "restore"]}, "text": STRING}, ["operation"]),
]


class GuardSession:
    """Keep guard state for the lifetime of one client process."""

    def __init__(self, directory: Path) -> None:
        self.waiter = PoliteWaiter()
        self.memory = SmartMemory()
        self.alarm = LoopAlarm()
        self.checkpoints = CheckpointManager()
        self.document = directory / "document.txt"

    def call(self, name: str, args: dict) -> Any:
        """Validate a tool call and apply it to the session."""
        spec = next((item["inputSchema"] for item in TOOLS if item["name"] == name), None)
        if spec is None:
            raise ValueError("Unknown tool")
        fields = spec["properties"]
        if not isinstance(args, dict) or args.keys() - fields.keys() or set(spec["required"]) - args.keys():
            raise ValueError("Unexpected or missing arguments")
        types = {"string": (str,), "object": (dict,), "integer": (int,), "number": (int, float)}
        for key, value in args.items():
            rule = fields[key]
            if type(value) not in types[rule["type"]]:
                raise ValueError(f"Invalid type for {key}")
            if "minimum" in rule and value < rule["minimum"]:
                raise ValueError(f"{key} must be nonnegative")
            if "enum" in rule and value not in rule["enum"]:
                raise ValueError(f"Invalid {key}")
        if name == "retry_delay":
            error = RateLimitedError(retry_after=args.get("retry_after"))
            return self.waiter._retry_delay(error, args["attempt"], 0)
        if name == "memory_add":
            self.memory.add(args["role"], args["content"])
            return self.memory.window()
        if name == "loop_action":
            return self.alarm.record_action(args["tool"], args.get("args"))
        if args["operation"] == "save":
            if "text" not in args:
                raise ValueError("Saving requires text")
            self.document.write_bytes(args["text"].encode("utf-8"))
            self.checkpoints.checkpoint(self.document)
            return "saved"
        if "text" in args:
            raise ValueError("Restore takes no text")
        if not self.checkpoints.restore(self.document):
            raise ValueError("No checkpoint saved")
        return self.document.read_bytes().decode("utf-8")
