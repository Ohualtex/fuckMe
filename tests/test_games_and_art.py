"""Verification tests for programs in 03-games-and-art/."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestGamesAndArt(unittest.TestCase):
    def test_sierpinski(self) -> None:
        out, _, _, _ = run_bf(load_prog("03-games-and-art/sierpinski.bf"))
        lines = out.splitlines()
        self.assertEqual(len(lines), 16)
        self.assertEqual(lines[0].strip(), "*")
        self.assertEqual(lines[-1], "* " * 15 + "*")

    def test_guess_number(self) -> None:
        src = load_prog("03-games-and-art/guess_number.bf")
        out, _, _, _ = run_bf(src, "10\n75\n42\n")
        self.assertEqual(
            out,
            "Guess the number (1-99):\nToo low!\nToo high!\nCorrect! You win!\n",
        )


if __name__ == "__main__":
    unittest.main()
