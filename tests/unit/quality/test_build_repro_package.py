#!/usr/bin/env python3
"""Unit tests for scripts/reports/build_repro_package.py (REPOD-006)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "build_repro_package", ROOT / "scripts" / "reports" / "build_repro_package.py"
)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


class TestSha256:
    def test_stable_and_sensitive(self, tmp_path):
        f = tmp_path / "a.bin"
        f.write_bytes(b"abc")
        h1 = mod._sha256(f)
        assert len(h1) == 64
        assert mod._sha256(f) == h1
        f.write_bytes(b"abd")
        assert mod._sha256(f) != h1


class TestCopyIfExists:
    def test_copies_file_and_dir(self, tmp_path):
        src = tmp_path / "src.txt"
        src.write_text("x", encoding="utf-8")
        d = tmp_path / "sub"
        d.mkdir()
        (d / "f.txt").write_text("y", encoding="utf-8")

        out = tmp_path / "out"
        assert mod._copy_if_exists(src, out / "src.txt") is True
        assert (out / "src.txt").read_text() == "x"
        assert mod._copy_if_exists(d, out / "dir") is True
        assert (out / "dir" / "f.txt").exists()
        assert mod._copy_if_exists(tmp_path / "nope", out / "nope") is False


class TestGitState:
    def test_returns_expected_keys(self):
        state = mod._git_state()
        for key in ("commit", "branch", "dirty", "changed_files", "remote"):
            assert key in state
        # git binary may be absent inside the api container — empty is OK,
        # a populated commit must be a full sha.
        if state["commit"]:
            assert len(state["commit"]) == 40


class TestBuild:
    def test_package_structure(self, tmp_path):
        pkg = mod.build(tmp_path, with_source=False)
        for name in (
            "REPRODUCE.md",
            "DATA-NOTICE.md",
            "LIMITATIONS.md",
            "MANIFEST.json",
            "SHA256SUMS.txt",
            "scripts-index.json",
        ):
            assert (pkg / name).exists(), name
        pins = list((pkg / "pins").glob("requirements*.lock"))
        # Inside soar_api only requirements.lock is baked into the image;
        # on the host all five locks are packaged.
        assert len(pins) >= 1
        manifest = json.loads((pkg / "MANIFEST.json").read_text(encoding="utf-8"))
        assert "commit" in manifest["git"]
        assert "files_sha256" in manifest
        # SHA256SUMS covers MANIFEST.json itself
        sums = (pkg / "SHA256SUMS.txt").read_text(encoding="utf-8")
        assert "MANIFEST.json" in sums
        assert "REPRODUCE.md" in sums

    def test_dataset_and_config_present(self, tmp_path):
        pkg = mod.build(tmp_path, with_source=False)
        if (ROOT / "datasets").is_dir():
            assert (pkg / "dataset" / "MANIFEST.json").exists()
        assert (pkg / "config" / ".env.example").exists()

    def test_scripts_index_covers_scripts_dir(self, tmp_path):
        pkg = mod.build(tmp_path, with_source=False)
        index = json.loads((pkg / "scripts-index.json").read_text(encoding="utf-8"))
        assert index, "scripts index empty"
        assert any(k.startswith("scripts/") for k in index)
        assert all(len(v) == 64 for v in index.values())
