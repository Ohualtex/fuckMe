"""Verification tests for programs in 01-basics/."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestBasics(unittest.TestCase):
    def test_hello_world(self) -> None:
        out, _, _, _ = run_bf(load_prog("01-basics/hello_world.bf"))
        self.assertEqual(out, "Hello, World!\n")

    def test_cat(self) -> None:
        out, _, _, _ = run_bf(load_prog("01-basics/cat.bf"), "Brainfuck 100%!")
        self.assertEqual(out, "Brainfuck 100%!")

    def test_ascii_table(self) -> None:
        out, _, _, _ = run_bf(load_prog("01-basics/ascii_table.bf"))
        self.assertEqual(out, "".join(chr(i) for i in range(32, 127)) + "\n")

    def test_add_digits(self) -> None:
        src = load_prog("01-basics/add_digits.bf")
        self.assertEqual(run_bf(src, "00")[0], "0\n")
        self.assertEqual(run_bf(src, "35")[0], "8\n")
        self.assertEqual(run_bf(src, "78")[0], "15\n")
        self.assertEqual(run_bf(src, "99")[0], "18\n")


if __name__ == "__main__":
    unittest.main()
