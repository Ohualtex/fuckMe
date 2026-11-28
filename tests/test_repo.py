"""Verification test suite for Brainfuck files in fuckMe."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf, strip_comments


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestRepo(unittest.TestCase):
    def test_readme_is_valid_brainfuck(self) -> None:
        src = load_prog("README.md")
        out, _, _, _ = run_bf(src)
        self.assertIn("# fuckMe", out)
        self.assertIn("## Instructions", out)
        self.assertIn("The Unlicense", out)

    def test_license_is_valid_brainfuck(self) -> None:
        src = load_prog("LICENSE")
        out, _, _, _ = run_bf(src)
        self.assertIn("This is free and unencumbered software released into the public domain.", out)
        self.assertIn("https://unlicense.org/", out)

    def test_all_bf_files_contain_pure_instructions(self) -> None:
        for bf_file in ROOT.rglob("*.bf"):
            raw = bf_file.read_text(encoding="utf-8")
            stripped = strip_comments(raw)
            self.assertEqual(
                "".join(raw.split()),
                stripped,
                f"{bf_file.relative_to(ROOT)} should contain only Brainfuck instructions and whitespace",
            )

    def test_line_lengths_are_readable(self) -> None:
        targets = list(ROOT.rglob("*.bf")) + [ROOT / "README.md", ROOT / "LICENSE"]
        for path in targets:
            for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                self.assertLessEqual(
                    len(line),
                    72,
                    f"{path.relative_to(ROOT)}:{idx} exceeds 72 chars ({len(line)})",
                )


if __name__ == "__main__":
    unittest.main()
