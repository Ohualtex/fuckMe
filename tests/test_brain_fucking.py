"""Verification tests for programs in 05-brain-fucking/."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestBrainFucking(unittest.TestCase):
    def test_mandelbrot(self) -> None:
        out, _, _, _ = run_bf(load_prog("05-brain-fucking/mandelbrot.bf"), max_steps=40_000_000)
        lines = out.splitlines()
        self.assertEqual(len(lines), 15)
        self.assertTrue(all(len(line) == 43 for line in lines))
        self.assertEqual(lines, list(reversed(lines)))
        self.assertEqual(lines[7], "@" * 39 + "#*++")


if __name__ == "__main__":
    unittest.main()
