"""Tests for skillpack.claude_md — CLAUDE.md marker injection system."""

from __future__ import annotations

from pathlib import Path

import pytest

from skillpack.claude_md import (
    ManagedBlock,
    _content_hash,
    _make_block,
    read_claude_md,
    find_managed_blocks,
    inject_skill,
    remove_skill,
    has_skill,
    detect_modification,
    backup_claude_md,
)


# ── Helpers ──────────────────────────────────────────────────────────


SAMPLE_CONTENT = "# My Skill\n\nDo something useful."


@pytest.fixture
def claude_md(tmp_path: Path) -> Path:
    return tmp_path / "CLAUDE.md"


@pytest.fixture
def backup_dir(tmp_path: Path) -> Path:
    d = tmp_path / "backups"
    d.mkdir()
    return d


# ── _content_hash ────────────────────────────────────────────────────


class TestContentHash:
    def test_returns_16_char_hex(self):
        h = _content_hash("hello")
        assert len(h) == 16
        assert all(c in "0123456789abcdef" for c in h)

    def test_deterministic(self):
        assert _content_hash("hello") == _content_hash("hello")

    def test_different_inputs_different_hashes(self):
        assert _content_hash("hello") != _content_hash("world")


# ── _make_block ──────────────────────────────────────────────────────


class TestMakeBlock:
    def test_contains_markers(self):
        block = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        assert "<!-- skillpack:start my-skill@1.0.0 -->" in block
        assert "<!-- skillpack:end my-skill -->" in block

    def test_contains_hash(self):
        block = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        assert "<!-- skillpack:hash" in block

    def test_contains_content(self):
        block = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        assert SAMPLE_CONTENT in block

    def test_hash_matches_content(self):
        block = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        expected_hash = _content_hash(SAMPLE_CONTENT)
        assert expected_hash in block


# ── read_claude_md ───────────────────────────────────────────────────


class TestReadClaudeMd:
    def test_missing_file_returns_empty(self, claude_md: Path):
        assert read_claude_md(claude_md) == ""

    def test_reads_existing_file(self, claude_md: Path):
        claude_md.write_text("hello")
        assert read_claude_md(claude_md) == "hello"

    def test_empty_file(self, claude_md: Path):
        claude_md.write_text("")
        assert read_claude_md(claude_md) == ""


# ── find_managed_blocks ─────────────────────────────────────────────


class TestFindManagedBlocks:
    def test_empty_text(self):
        assert find_managed_blocks("") == []

    def test_no_blocks(self):
        assert find_managed_blocks("# My Project\n\nSome notes.") == []

    def test_single_block(self):
        text = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        blocks = find_managed_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].name == "my-skill"
        assert blocks[0].version == "1.0.0"

    def test_multiple_blocks(self):
        text = _make_block("alpha", "1.0.0", "Alpha content")
        text += "\n" + _make_block("beta", "2.0.0", "Beta content")
        blocks = find_managed_blocks(text)
        assert len(blocks) == 2
        names = {b.name for b in blocks}
        assert names == {"alpha", "beta"}

    def test_block_with_surrounding_text(self):
        text = "# My Notes\n\n"
        text += _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        text += "\n## Other Stuff\n"
        blocks = find_managed_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].name == "my-skill"

    def test_stored_hash_extracted(self):
        text = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        blocks = find_managed_blocks(text)
        expected_hash = _content_hash(SAMPLE_CONTENT)
        assert blocks[0].stored_hash == expected_hash

    def test_content_without_hash_line(self):
        text = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        blocks = find_managed_blocks(text)
        assert "skillpack:hash" not in blocks[0].content

    def test_returns_managed_block_dataclass(self):
        text = _make_block("my-skill", "1.0.0", SAMPLE_CONTENT)
        blocks = find_managed_blocks(text)
        assert isinstance(blocks[0], ManagedBlock)


# ── inject_skill ────────────────────────────────────────────────────


class TestInjectSkill:
    def test_creates_file_if_missing(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        assert claude_md.exists()
        text = claude_md.read_text()
        assert "<!-- skillpack:start my-skill@1.0.0 -->" in text

    def test_creates_parent_dirs(self, tmp_path: Path):
        deep = tmp_path / "a" / "b" / "CLAUDE.md"
        inject_skill(deep, "my-skill", "1.0.0", SAMPLE_CONTENT)
        assert deep.exists()

    def test_appends_to_existing(self, claude_md: Path):
        claude_md.write_text("# My Project\n")
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        text = claude_md.read_text()
        assert text.startswith("# My Project\n")
        assert "<!-- skillpack:start my-skill@1.0.0 -->" in text

    def test_replaces_existing_block(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", "Old content")
        inject_skill(claude_md, "my-skill", "2.0.0", "New content")
        text = claude_md.read_text()
        assert "Old content" not in text
        assert "New content" in text
        assert "<!-- skillpack:start my-skill@2.0.0 -->" in text
        # Should only have one block
        blocks = find_managed_blocks(text)
        assert len(blocks) == 1

    def test_multiple_skills_coexist(self, claude_md: Path):
        inject_skill(claude_md, "alpha", "1.0.0", "Alpha")
        inject_skill(claude_md, "beta", "1.0.0", "Beta")
        text = claude_md.read_text()
        blocks = find_managed_blocks(text)
        assert len(blocks) == 2

    def test_preserves_user_content(self, claude_md: Path):
        claude_md.write_text("# User Notes\n\nMy custom stuff.\n")
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        text = claude_md.read_text()
        assert "# User Notes" in text
        assert "My custom stuff." in text


# ── remove_skill ────────────────────────────────────────────────────


class TestRemoveSkill:
    def test_removes_existing_block(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        result = remove_skill(claude_md, "my-skill")
        assert result is True
        text = claude_md.read_text()
        assert "skillpack:start" not in text

    def test_returns_false_for_missing_block(self, claude_md: Path):
        claude_md.write_text("no blocks here\n")
        assert remove_skill(claude_md, "my-skill") is False

    def test_returns_false_for_missing_file(self, claude_md: Path):
        assert remove_skill(claude_md, "my-skill") is False

    def test_preserves_other_blocks(self, claude_md: Path):
        inject_skill(claude_md, "alpha", "1.0.0", "Alpha")
        inject_skill(claude_md, "beta", "1.0.0", "Beta")
        remove_skill(claude_md, "alpha")
        text = claude_md.read_text()
        blocks = find_managed_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].name == "beta"

    def test_preserves_user_content(self, claude_md: Path):
        claude_md.write_text("# User Notes\n\nKeep me.\n")
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        remove_skill(claude_md, "my-skill")
        text = claude_md.read_text()
        assert "# User Notes" in text
        assert "Keep me." in text

    def test_cleans_extra_blank_lines(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        remove_skill(claude_md, "my-skill")
        text = claude_md.read_text()
        assert "\n\n\n" not in text


# ── has_skill ────────────────────────────────────────────────────────


class TestHasSkill:
    def test_returns_true_when_present(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        assert has_skill(claude_md, "my-skill") is True

    def test_returns_false_when_absent(self, claude_md: Path):
        claude_md.write_text("nothing here\n")
        assert has_skill(claude_md, "my-skill") is False

    def test_returns_false_for_missing_file(self, claude_md: Path):
        assert has_skill(claude_md, "my-skill") is False


# ── detect_modification ─────────────────────────────────────────────


class TestDetectModification:
    def test_unmodified_returns_false(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        assert detect_modification(claude_md, "my-skill") is False

    def test_modified_returns_true(self, claude_md: Path):
        inject_skill(claude_md, "my-skill", "1.0.0", SAMPLE_CONTENT)
        text = claude_md.read_text()
        text = text.replace("Do something useful.", "I changed this!")
        claude_md.write_text(text)
        assert detect_modification(claude_md, "my-skill") is True

    def test_missing_skill_returns_false(self, claude_md: Path):
        claude_md.write_text("no blocks\n")
        assert detect_modification(claude_md, "my-skill") is False

    def test_missing_file_returns_false(self, claude_md: Path):
        assert detect_modification(claude_md, "my-skill") is False


# ── backup_claude_md ────────────────────────────────────────────────


class TestBackupClaudeMd:
    def test_creates_backup(self, claude_md: Path, backup_dir: Path):
        claude_md.write_text("important content\n")
        result = backup_claude_md(claude_md, backup_dir)
        assert result is not None
        assert result.exists()
        assert result.read_text() == "important content\n"

    def test_returns_none_for_missing_file(self, claude_md: Path, backup_dir: Path):
        assert backup_claude_md(claude_md, backup_dir) is None

    def test_backup_filename_has_timestamp(self, claude_md: Path, backup_dir: Path):
        claude_md.write_text("content\n")
        result = backup_claude_md(claude_md, backup_dir)
        assert result.name.startswith("CLAUDE.md.")
        # Should have a timestamp-like suffix (YYYYMMDDTHHMMSS)
        suffix = result.name.replace("CLAUDE.md.", "")
        assert "T" in suffix

    def test_creates_backup_dir_if_missing(self, claude_md: Path, tmp_path: Path):
        new_dir = tmp_path / "new" / "backup"
        claude_md.write_text("content\n")
        result = backup_claude_md(claude_md, new_dir)
        assert new_dir.exists()
        assert result.exists()
