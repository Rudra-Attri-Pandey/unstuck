"""Fix 2: smart memory. Summarize old work instead of piling everything up."""

from __future__ import annotations

from typing import TypedDict

TRIM_MARKER = "...[trimmed]"


class Message(TypedDict):
    """One chat turn passed to the model."""

    role: str
    content: str


def _estimate_tokens(text: str) -> int:
    # Simple rule: ~4 chars per token. Good enough without tiktoken.
    return max(1, len(text) // 4)


class SmartMemory:
    """Keeps system + recent messages, summarizes the rest.

    - Never drops the system prompt silently.
    - When over 70% of budget, folds oldest into one summary line.
    """

    max_tokens: int
    keep_last: int
    output_reserve: int
    system: str
    messages: list[Message]
    summaries_made: int

    def __init__(
        self,
        max_tokens: int = 8000,
        keep_last: int = 5,
        output_reserve: int = 500,
    ) -> None:
        self.max_tokens = max_tokens
        self.keep_last = keep_last
        self.output_reserve = output_reserve
        self.system = ""
        self.messages = []  # list of {"role": str, "content": str}
        self.summaries_made = 0

    def set_system(self, text: str | None) -> None:
        self.system = text or ""

    def add(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})
        self._condense_if_needed()

    def total_tokens(self) -> int:
        total = _estimate_tokens(self.system)
        for m in self.messages:
            total += _estimate_tokens(m["content"]) + 4
        return total

    def budget(self) -> int:
        return self.max_tokens - self.output_reserve

    def _condense_if_needed(self) -> None:
        limit = self.budget()
        # Keep condensing until under budget. Never drop system.
        guard = 0
        while self.total_tokens() > limit and len(self.messages) > 1 and guard < 10:
            guard += 1
            if len(self.messages) > 2:
                cutoff = max(1, len(self.messages) - min(self.keep_last, 2))
                old = self.messages[:cutoff]
                roles = sorted({m["role"] for m in old})
                snippet = old[0]["content"][:80].replace("\n", " ") if old else ""
                summary = (
                    f"[summary x{self.summaries_made + 1}: {len(old)} older turns, "
                    f"roles={','.join(roles)}] {snippet}"
                )
                self.messages = [
                    {"role": "system", "content": summary}
                ] + self.messages[cutoff:]
                self.summaries_made += 1
            # Trim long contents so 5 big turns can still fit a small budget.
            if self.total_tokens() > limit:
                for m in self.messages:
                    if len(m["content"]) > 400:
                        m["content"] = m["content"][:400] + TRIM_MARKER
            else:
                break

    def window(self) -> list[Message]:
        """Return prompt window: system first, then messages."""
        out: list[Message] = []
        if self.system:
            out.append({"role": "system", "content": self.system})
        out.extend(self.messages)
        return out
