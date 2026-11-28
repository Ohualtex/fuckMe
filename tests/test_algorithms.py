"""Verification tests for programs in 02-algorithms/."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from bf import run_bf


def load_prog(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


class TestAlgorithms(unittest.TestCase):
    def test_fibonacci(self) -> None:
        out, _, _, _ = run_bf(load_prog("02-algorithms/fibonacci.bf"))
        expected = "\n".join(str(x) for x in [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233]) + "\n"
        self.assertEqual(out, expected)

    def test_fizzbuzz(self) -> None:
        out, _, _, _ = run_bf(load_prog("02-algorithms/fizzbuzz.bf"))
        expected = (
            "\n".join(
                "FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else "Buzz" if i % 5 == 0 else str(i)
                for i in range(1, 101)
            )
            + "\n"
        )
        self.assertEqual(out, expected)

    def test_rot13(self) -> None:
        src = load_prog("02-algorithms/rot13.bf")
        self.assertEqual(run_bf(src, "Hello, World! 123 [AZaz]")[0], "Uryyb, Jbeyq! 123 [NMnm]")
        roundtrip = run_bf(src, run_bf(src, "fuckMe Brainfuck!")[0])[0]
        self.assertEqual(roundtrip, "fuckMe Brainfuck!")

    def test_primes(self) -> None:
        out, _, _, _ = run_bf(load_prog("02-algorithms/primes.bf"), max_steps=60_000_000)
        expected = "\n".join(str(n) for n in range(2, 101) if all(n % d != 0 for d in range(2, n))) + "\n"
        self.assertEqual(out, expected)


if __name__ == "__main__":
    unittest.main()
