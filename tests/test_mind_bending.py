"""Verification tests for programs in 04-mind-bending/."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestMindBending(unittest.TestCase):
    def test_quine(self) -> None:
        src = load_prog("04-mind-bending/quine.bf")
        out, _, _, _ = run_bf(src, max_steps=20_000_000)
        self.assertEqual(out, src)

    def test_bf_in_bf(self) -> None:
        src = load_prog("04-mind-bending/bf_in_bf.bf")
        self.assertEqual(run_bf(src, ",[.,]!Hello!")[0], "Hello!")
        self.assertEqual(run_bf(src, "++++++++[>++++++<-]>.!", max_steps=10_000_000)[0], "0")


if __name__ == "__main__":
    unittest.main()
