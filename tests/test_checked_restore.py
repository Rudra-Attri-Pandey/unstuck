"""Exercise checked restore and recovery from disk."""

from tempfile import NamedTemporaryFile

import pytest

from unstuck import CheckpointManager


def test_preview_and_restore_refuse_external_edits(tmp_path):
    target = tmp_path / "draft.txt"
    target.write_bytes(b"before")
    undo = CheckpointManager()
    original = undo.file_hash(target)
    undo.checkpoint(target)
    target.write_bytes(b"agent")
    expected = undo.file_hash(target)
    preview = undo.preview_restore(target, expected_hash=expected)
    assert preview.status == "ready"
    assert preview.checkpoint_hash == original
    assert target.read_bytes() == b"agent"

    target.write_bytes(b"reviewer")
    result = undo.restore_checked(target, expected_hash=expected)
    assert result.status == "conflict"
    assert result.current_hash == undo.file_hash(target)
    assert target.read_bytes() == b"reviewer"


def test_checked_restore_recovers_existing_snapshot_after_restart(tmp_path):
    target = tmp_path / "draft.txt"
    target.write_bytes(b"before")
    undo = CheckpointManager()
    undo.checkpoint(target)
    target.unlink()
    fresh_manager = CheckpointManager()
    assert fresh_manager.restore_checked(target, expected_hash="missing").status == "restored"
    assert target.read_bytes() == b"before"


def test_absence_snapshot_clears_stale_disk_backup(tmp_path):
    target = tmp_path / "draft.txt"
    target.write_bytes(b"before")
    undo = CheckpointManager()
    undo.checkpoint(target)
    target.unlink()
    undo.checkpoint(target)
    target.write_bytes(b"agent")
    expected = undo.file_hash(target)
    assert CheckpointManager().preview_restore(target, expected_hash=expected).status == "no_checkpoint"
    assert undo.restore_checked(target, expected_hash=expected).status == "restored"
    assert not target.exists()


def test_failed_replace_leaves_original_and_cleans_staging(tmp_path, monkeypatch):
    target = tmp_path / "draft.txt"
    target.write_bytes(b"before")
    undo = CheckpointManager()
    undo.checkpoint(target)
    target.write_bytes(b"agent")
    expected = undo.file_hash(target)

    def interrupt(*_):
        raise OSError("interrupted")

    monkeypatch.setattr("unstuck.undo.os.replace", interrupt)
    before = set(tmp_path.iterdir())
    with pytest.raises(OSError, match="interrupted"):
        undo.restore_checked(target, expected_hash=expected)
    assert set(tmp_path.iterdir()) == before
    assert target.read_bytes() == b"agent"
    assert undo.preview_restore(target, expected_hash=expected).status == "ready"


def test_checked_restore_refuses_directory(tmp_path):
    undo = CheckpointManager()
    assert undo.restore_checked(tmp_path, expected_hash="missing").status == "unsupported_target"


def test_checked_restore_rechecks_after_staging(tmp_path, monkeypatch):
    target = tmp_path / "draft.txt"
    target.write_bytes(b"before")
    undo = CheckpointManager()
    undo.checkpoint(target)
    target.write_bytes(b"agent")
    expected = undo.file_hash(target)

    def stage(*args, **kwargs):
        target.write_bytes(b"reviewer")
        return NamedTemporaryFile(*args, **kwargs)

    monkeypatch.setattr("unstuck.undo.NamedTemporaryFile", stage)
    before = set(tmp_path.iterdir())
    result = undo.restore_checked(target, expected_hash=expected)
    assert result.status == "conflict"
    assert target.read_bytes() == b"reviewer"
    assert set(tmp_path.iterdir()) == before
