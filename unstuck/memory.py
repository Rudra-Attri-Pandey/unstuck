"""Fix 2: smart memory. Summarize old work instead of piling everything up."""

from __future__ import annotations

from typing import Literal, TypedDict

TRIM_MARKER = "...[trimmed]"


class Message(TypedDict):
    """One chat turn passed to the model."""

    role: str
    content: str


def _estimate_tokens(text: str) -> int:
    # Simple rule: ~4 chars per token. Good enough without tiktoken.
    return max(1, len(text) // 4)


PinKind = Literal["goal", "constraint", "fact"]


class RequiredContextOverflow(ValueError):
    """Report that required context alone exceeds the estimated budget."""

    def __init__(self, required_tokens: int, budget: int) -> None:
        super().__init__(f"Required context needs {required_tokens} estimated tokens, budget is {budget}")
        self.required_tokens = required_tokens
        self.budget = budget


def _pin_message(kind: PinKind, key: str, content: str) -> Message:
    return {"role": "user", "content": f"Pinned {kind} ({key}): {content}"}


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
        self._pins: dict[tuple[PinKind, str], Message] = {}

    def set_system(self, text: str | None) -> None:
        system = text or ""
        if self._pins:
            self._check_required(system, self._pins)
        self.system = system
        if self._pins:
            self._condense_if_needed()

    def pin(self, kind: PinKind, key: str, content: str) -> None:
        """Insert or replace required task context under a stable key."""
        if kind not in ("goal", "constraint", "fact"):
            raise ValueError("Unknown pin kind")
        pins = self._pins.copy()
        pins[kind, key] = _pin_message(kind, key, content)
        self._check_required(self.system, pins)
        self._pins = pins
        self._condense_if_needed()

    def unpin(self, kind: PinKind, key: str) -> bool:
        """Remove a pin and report whether it existed."""
        return self._pins.pop((kind, key), None) is not None

    def _check_required(self, system: str, pins: dict[tuple[PinKind, str], Message]) -> None:
        required = _estimate_tokens(system) + sum(
            _estimate_tokens(message["content"]) + 4 for message in pins.values()
        )
        if required > self.budget():
            raise RequiredContextOverflow(required, self.budget())

    def add(self, role: str, content: str) -> None:
        if self._pins:
            self._check_required(self.system, self._pins)
        self.messages.append({"role": role, "content": content})
        self._condense_if_needed()

    def total_tokens(self) -> int:
        total = _estimate_tokens(self.system)
        total += sum(_estimate_tokens(m["content"]) + 4 for m in self._pins.values())
        return total + sum(_estimate_tokens(m["content"]) + 4 for m in self.messages)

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

        if self._pins and self.total_tokens() > limit:
            self._fit_history(limit)

    def _fit_history(self, limit: int) -> None:
        while len(self.messages) > 1 and self.total_tokens() > limit:
            self.messages.pop(0)
        if not self.messages or self.total_tokens() <= limit:
            return
        message = self.messages[0]
        allowance = limit - (self.total_tokens() - _estimate_tokens(message["content"]))
        max_chars = 4 * allowance + 3
        if allowance < 1 or max_chars < len(TRIM_MARKER):
            self.messages.clear()
        else:
            prefix = message["content"][:max_chars - len(TRIM_MARKER)]
            self.messages[0] = {"role": message["role"], "content": prefix + TRIM_MARKER}

    def window(self) -> list[Message]:
        """Return prompt window: system first, then messages."""
        if self._pins:
            self._check_required(self.system, self._pins)
            if self.total_tokens() > self.budget():
                self._condense_if_needed()
        out: list[Message] = []
        if self.system:
            out.append({"role": "system", "content": self.system})
        out.extend(message.copy() for message in self._pins.values())
        out.extend(self.messages)
        return out
