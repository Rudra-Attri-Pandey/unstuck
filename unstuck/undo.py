"""Fix 4: undo button. Auto-save before every edit, restore in 1 click."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal


@dataclass(frozen=True)
class RestorePreview:
    """Describe a checked restore without changing the target."""

    status: Literal["ready", "conflict", "no_checkpoint", "unsupported_target", "restored"]
    current_hash: str | None = None
    checkpoint_hash: str | None = None


def _content_hash(data: bytes | None) -> str:
    return "missing" if data is None else hashlib.sha256(data).hexdigest()[:16]


def _inspect_target(path: Path) -> tuple[str | None, int | None]:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return "missing", None
    if not stat.S_ISREG(mode):
        return None, None
    try:
        return _content_hash(path.read_bytes()), stat.S_IMODE(mode)
    except FileNotFoundError:
        return "missing", None


class CheckpointManager:
    """Simple backup + restore. No git required, git-friendly if present.

    Backups live in <file's folder>/.unstuck_backups/ by default.
    """

    backup_dir: Path | None
    _memory: dict[str, bytes | None]

    def __init__(self, backup_dir: str | Path | None = None) -> None:
        self.backup_dir = Path(backup_dir) if backup_dir else None
        self._memory = {}  # path -> bytes, for fast restore in tests

    def _backup_path(self, path: str | Path) -> Path:
        p = Path(path)
        base = self.backup_dir or (p.parent / ".unstuck_backups")
        digest = hashlib.sha256(str(p.resolve()).encode()).hexdigest()[:10]
        return base / f"{p.name}.{digest}.bak"

    def checkpoint(self, path: str | Path) -> str | None:
        """Save current file. Call BEFORE editing."""
        p = Path(path)
        if not p.exists():
            self._backup_path(p).unlink(missing_ok=True)
            self._memory[str(p)] = None
            return None
        data = p.read_bytes()
        self._memory[str(p)] = data
        bak = self._backup_path(p)
        bak.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, bak)
        return str(bak)

    def restore(self, path: str | Path) -> bool:
        """Restore last checkpoint. Returns True if restored."""
        p = Path(path)
        key = str(p)
        if key in self._memory:
            data = self._memory[key]
            if data is None:
                if p.exists():
                    p.unlink()
                return True
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            return True
        bak = self._backup_path(p)
        if bak.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bak, p)
            return True
        return False

    def _snapshot(self, path: Path) -> tuple[bool, bytes | None]:
        key = str(path)
        if key in self._memory:
            return True, self._memory[key]
        try:
            return True, self._backup_path(path).read_bytes()
        except FileNotFoundError:
            return False, None

    def preview_restore(self, path: str | Path, *, expected_hash: str) -> RestorePreview:
        """Compare the current target to the caller's last known hash."""
        preview, _, _ = self._inspect_restore(Path(path), expected_hash)
        return preview

    def _inspect_restore(
        self, path: Path, expected_hash: str,
    ) -> tuple[RestorePreview, bytes | None, int | None]:
        current_hash, mode = _inspect_target(path)
        if current_hash is None:
            return RestorePreview("unsupported_target"), None, None
        found, data = self._snapshot(path)
        if not found:
            return RestorePreview("no_checkpoint", current_hash), None, mode
        status = "ready" if current_hash == expected_hash else "conflict"
        return RestorePreview(status, current_hash, _content_hash(data)), data, mode

    def restore_checked(self, path: str | Path, *, expected_hash: str) -> RestorePreview:
        """Restore only if the target still matches the expected state."""
        target = Path(path)
        preview, data, mode = self._inspect_restore(target, expected_hash)
        if preview.status != "ready":
            return preview

        if preview.current_hash != preview.checkpoint_hash:
            refused = _apply_checked(target, data, mode, preview)
            if refused is not None:
                return refused
        return RestorePreview("restored", preview.checkpoint_hash, preview.checkpoint_hash)

    def file_hash(self, path: str | Path) -> str:
        p = Path(path)
        if not p.exists():
            return "missing"
        return _content_hash(p.read_bytes())


def _apply_checked(
    target: Path, data: bytes | None, mode: int | None, preview: RestorePreview,
) -> RestorePreview | None:
    temp: Path | None = None
    try:
        if data is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=target.parent, delete=False) as staged:
                temp = Path(staged.name)
                staged.write(data)
            if mode is not None and os.name != "nt":
                temp.chmod(mode)

        current_hash, _ = _inspect_target(target)
        if current_hash is None:
            return RestorePreview("unsupported_target", checkpoint_hash=preview.checkpoint_hash)
        if current_hash != preview.current_hash:
            return RestorePreview("conflict", current_hash, preview.checkpoint_hash)
        if temp is None:
            target.unlink(missing_ok=True)
        else:
            os.replace(temp, target)
            temp = None
        return None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
