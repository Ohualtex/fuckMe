#!/usr/bin/env python3
"""Minimal, deterministic Brainfuck interpreter and debugger for the fuckMe repository."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TextIO

VALID_OPS = frozenset("+-<>.,[]")


class BrainfuckError(RuntimeError):
    """Raised when a Brainfuck program has syntax or runtime errors."""


def strip_comments(source: str) -> str:
    """Return only valid Brainfuck instructions from source."""
    return "".join(ch for ch in source if ch in VALID_OPS)


def build_jump_table(code: str) -> dict[int, int]:
    """Precompute matching bracket indices for '[' and ']'."""
    stack: list[int] = []
    jumps: dict[int, int] = {}
    for idx, op in enumerate(code):
        if op == "[":
            stack.append(idx)
        elif op == "]":
            if not stack:
                raise BrainfuckError(f"Unmatched ']' at instruction index {idx}")
            start = stack.pop()
            jumps[start] = idx
            jumps[idx] = start
    if stack:
        raise BrainfuckError(f"Unmatched '[' at instruction index {stack[-1]}")
    return jumps


def format_bf(source: str, *, max_width: int = 72, indent: str = "  ") -> str:
    """Format Brainfuck instructions with loop indentation and bounded line width."""
    code = strip_comments(source)
    build_jump_table(code)

    # Parse into nested list AST: strings for instruction runs, lists for [...] loops.
    root: list[str | list] = []
    stack: list[list[str | list]] = [root]
    buf: list[str] = []

    def flush_buf() -> None:
        if buf:
            stack[-1].append("".join(buf))
            buf.clear()

    for ch in code:
        if ch == "[":
            flush_buf()
            node: list[str | list] = []
            stack[-1].append(node)
            stack.append(node)
        elif ch == "]":
            flush_buf()
            stack.pop()
        else:
            buf.append(ch)
    flush_buf()

    def try_inline_loop(node: list) -> str | None:
        if any(isinstance(child, list) for child in node):
            return None
        body = "".join(node)
        if len(body) + 2 > 10:
            return None
        return f"[{body}]"

    def split_run(run: str, avail: int) -> list[str]:
        """Split an instruction run into logical chunks within avail width."""
        groups: list[str] = []
        i = 0
        n = len(run)
        while i < n:
            j = i + 1
            while j < n and run[j] == run[i]:
                j += 1
            tok = run[i:j]
            # Keep short I/O punctuation attached to the preceding op run
            if run[i] in ".," and groups and len(groups[-1]) + len(tok) <= avail:
                groups[-1] += tok
            else:
                groups.append(tok)
            i = j
        chunks: list[str] = []
        cur = ""
        for g in groups:
            if len(g) > avail:
                if cur:
                    chunks.append(cur)
                    cur = ""
                for k in range(0, len(g), avail):
                    chunks.append(g[k : k + avail])
            elif not cur:
                cur = g
            elif len(cur) + len(g) <= avail:
                cur += g
            else:
                chunks.append(cur)
                cur = g
        if cur:
            chunks.append(cur)
        return chunks

    lines: list[str] = []

    def emit_block(nodes: list[str | list], depth: int) -> None:
        prefix = indent * depth
        avail = max(20, max_width - len(prefix))
        tokens: list[str] = []

        def flush_tokens() -> None:
            if not tokens:
                return
            cur_line = prefix
            for tok in tokens:
                # Natural line break before a cell-reset idiom when line already has output/ops
                starts_new_stmt = tok in ("[-]", "[+]") and ("." in cur_line or "," in cur_line)
                if cur_line == prefix:
                    if len(tok) <= avail:
                        cur_line += tok
                    else:
                        for part in split_run(tok, avail):
                            lines.append(prefix + part)
                        cur_line = prefix
                elif not starts_new_stmt and len(cur_line) + 1 + len(tok) <= max_width:
                    cur_line += " " + tok
                else:
                    lines.append(cur_line)
                    if len(tok) <= avail:
                        cur_line = prefix + tok
                    else:
                        for part in split_run(tok, avail):
                            lines.append(prefix + part)
                        cur_line = prefix
            if cur_line != prefix:
                lines.append(cur_line)
            tokens.clear()

        for item in nodes:
            if isinstance(item, str):
                tokens.extend(split_run(item, avail))
            else:
                inline = try_inline_loop(item)
                if inline is not None:
                    tokens.append(inline)
                else:
                    flush_tokens()
                    lines.append(prefix + "[")
                    emit_block(item, depth + 1)
                    lines.append(prefix + "]")
        flush_tokens()

    emit_block(root, 0)
    return ("\n".join(lines) + "\n") if lines else ""


def _compile_ir(code: str) -> list[tuple[str, object]]:
    """Compile stripped Brainfuck code into a semantic-preserving RLE + linear-loop IR."""
    # First pass: RLE and [-] / [+]
    ir: list[tuple[str, object]] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch in "+-":
            delta = 0
            while i < n and code[i] in "+-":
                delta += 1 if code[i] == "+" else -1
                i += 1
            delta &= 0xFF
            if delta:
                ir.append(("ADD", delta))
        elif ch in "<>":
            shift = 0
            while i < n and code[i] in "<>":
                shift += 1 if code[i] == ">" else -1
                i += 1
            if shift:
                ir.append(("MOV", shift))
        elif code[i : i + 3] in ("[-]", "[+]"):
            ir.append(("CLR", 0))
            i += 3
        elif ch == "[":
            # Try to match a pure linear transfer/multiply loop: no nested [], no .,
            j = i + 1
            off = 0
            min_off = 0
            max_off = 0
            deltas: dict[int, int] = {}
            linear = True
            while j < n and code[j] != "]":
                c = code[j]
                if c in "[.,":
                    linear = False
                    break
                if c == ">":
                    off += 1
                    if off > max_off:
                        max_off = off
                elif c == "<":
                    off -= 1
                    if off < min_off:
                        min_off = off
                elif c == "+":
                    deltas[off] = deltas.get(off, 0) + 1
                elif c == "-":
                    deltas[off] = deltas.get(off, 0) - 1
                j += 1
            if linear and j < n and off == 0 and deltas.get(0, 0) in (-1, 1):
                step_dir = deltas.pop(0)
                items = tuple((o, d) for o, d in deltas.items() if d != 0)
                ir.append(("LIN", (step_dir, min_off, max_off, items)))
                i = j + 1
            else:
                ir.append(("JZ", 0))
                i += 1
        elif ch == "]":
            ir.append(("JNZ", 0))
            i += 1
        elif ch == ".":
            ir.append(("OUT", 0))
            i += 1
        elif ch == ",":
            ir.append(("IN", 0))
            i += 1

    stack: list[int] = []
    for idx, (op, _) in enumerate(ir):
        if op == "JZ":
            stack.append(idx)
        elif op == "JNZ":
            start = stack.pop()
            ir[start] = ("JZ", idx)
            ir[idx] = ("JNZ", start)
    return ir


def run_bf(
    source: str,
    stdin_data: str = "",
    *,
    tape_size: int = 30_000,
    eof_value: int = 0,
    max_steps: int = 10_000_000,
    trace: bool = False,
) -> tuple[str, list[int], int, int]:
    """Execute Brainfuck source code and return (output, tape, pointer, steps)."""
    code = strip_comments(source)
    jumps = build_jump_table(code)

    tape = [0] * tape_size
    ptr = 0
    pc = 0
    in_idx = 0
    in_bytes = stdin_data.encode("latin-1")
    out_bytes = bytearray()
    steps = 0

    if not trace:
        ir = _compile_ir(code)
        ir_len = len(ir)
        while pc < ir_len:
            if steps >= max_steps:
                raise BrainfuckError(f"Execution exceeded max_steps ({max_steps})")
            op, arg = ir[pc]
            if op == "ADD":
                tape[ptr] = (tape[ptr] + arg) & 0xFF  # type: ignore[operator]
            elif op == "MOV":
                ptr += arg  # type: ignore[operator]
                if ptr >= tape_size:
                    raise BrainfuckError(f"Tape pointer out of bounds (>= {tape_size})")
                if ptr < 0:
                    raise BrainfuckError("Tape pointer out of bounds (< 0)")
            elif op == "CLR":
                tape[ptr] = 0
            elif op == "LIN":
                v = tape[ptr]
                if v:
                    step_dir, min_off, max_off, items = arg  # type: ignore[misc]
                    if ptr + min_off < 0:
                        raise BrainfuckError("Tape pointer out of bounds (< 0)")
                    if ptr + max_off >= tape_size:
                        raise BrainfuckError(f"Tape pointer out of bounds (>= {tape_size})")
                    mult = v if step_dir == -1 else (256 - v)
                    for off, delta in items:
                        tape[ptr + off] = (tape[ptr + off] + mult * delta) & 0xFF
                    tape[ptr] = 0
            elif op == "OUT":
                out_bytes.append(tape[ptr])
            elif op == "IN":
                if in_idx < len(in_bytes):
                    tape[ptr] = in_bytes[in_idx]
                    in_idx += 1
                else:
                    tape[ptr] = eof_value & 0xFF
            elif op == "JZ":
                if tape[ptr] == 0:
                    pc = arg  # type: ignore[assignment]
            elif op == "JNZ":
                if tape[ptr] != 0:
                    pc = arg  # type: ignore[assignment]
            pc += 1
            steps += 1
        return out_bytes.decode("latin-1"), tape, ptr, steps

    code_len = len(code)

    while pc < code_len:
        if steps >= max_steps:
            raise BrainfuckError(f"Execution exceeded max_steps ({max_steps})")

        op = code[pc]
        if trace:
            window_start = max(0, ptr - 3)
            window_end = min(tape_size, ptr + 4)
            tape_slice = tape[window_start:window_end]
            print(
                f"step={steps:06d} pc={pc:04d} op={op} ptr={ptr:04d} val={tape[ptr]:3d} tape[{window_start}:{window_end}]={tape_slice}",
                file=sys.stderr,
            )

        if op == ">":
            ptr += 1
            if ptr >= tape_size:
                raise BrainfuckError(f"Tape pointer out of bounds (>= {tape_size})")
        elif op == "<":
            ptr -= 1
            if ptr < 0:
                raise BrainfuckError("Tape pointer out of bounds (< 0)")
        elif op == "+":
            tape[ptr] = (tape[ptr] + 1) & 0xFF
        elif op == "-":
            tape[ptr] = (tape[ptr] - 1) & 0xFF
        elif op == ".":
            out_bytes.append(tape[ptr])
        elif op == ",":
            if in_idx < len(in_bytes):
                tape[ptr] = in_bytes[in_idx]
                in_idx += 1
            else:
                tape[ptr] = eof_value & 0xFF
        elif op == "[":
            if tape[ptr] == 0:
                pc = jumps[pc]
        elif op == "]":
            if tape[ptr] != 0:
                pc = jumps[pc]

        pc += 1
        steps += 1

    return out_bytes.decode("latin-1"), tape, ptr, steps


def run_interactive(source: str, stdin: TextIO, stdout: TextIO, *, tape_size: int = 30_000) -> int:
    """Execute Brainfuck source interactively using live stdin/stdout streams."""
    code = strip_comments(source)
    jumps = build_jump_table(code)
    tape = [0] * tape_size
    ptr = 0
    pc = 0
    code_len = len(code)

    while pc < code_len:
        op = code[pc]
        if op == ">":
            ptr += 1
            if ptr >= tape_size:
                raise BrainfuckError(f"Tape pointer out of bounds (>= {tape_size})")
        elif op == "<":
            ptr -= 1
            if ptr < 0:
                raise BrainfuckError("Tape pointer out of bounds (< 0)")
        elif op == "+":
            tape[ptr] = (tape[ptr] + 1) & 0xFF
        elif op == "-":
            tape[ptr] = (tape[ptr] - 1) & 0xFF
        elif op == ".":
            stdout.write(chr(tape[ptr]))
            stdout.flush()
        elif op == ",":
            ch = stdin.read(1)
            tape[ptr] = ord(ch) & 0xFF if ch else 0
        elif op == "[":
            if tape[ptr] == 0:
                pc = jumps[pc]
        elif op == "]":
            if tape[ptr] != 0:
                pc = jumps[pc]
        pc += 1

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a Brainfuck (.bf) program.")
    parser.add_argument("file", type=Path, help="Path to the .bf file")
    parser.add_argument("-i", "--input", default=None, help="Inline stdin string")
    parser.add_argument("--interactive", action="store_true", help="Stream stdin/stdout interactively")
    parser.add_argument("--trace", action="store_true", help="Print step-by-step execution trace to stderr")
    parser.add_argument("--dump-tape", type=int, default=0, metavar="N", help="Print first N tape cells to stderr")
    parser.add_argument("--max-steps", type=int, default=10_000_000, help="Safety step limit (default: 10000000)")
    args = parser.parse_args()

    source = args.file.read_text(encoding="utf-8")

    if args.interactive:
        return run_interactive(source, sys.stdin, sys.stdout)

    if args.input is not None:
        stdin_data = args.input
    elif "," not in strip_comments(source) or sys.stdin.isatty():
        stdin_data = ""
    else:
        stdin_data = sys.stdin.read()
    output, tape, ptr, steps = run_bf(
        source,
        stdin_data,
        max_steps=args.max_steps,
        trace=args.trace,
    )
    sys.stdout.write(output)
    sys.stdout.flush()

    if args.dump_tape > 0:
        print(f"\n[steps={steps} ptr={ptr}] tape[0:{args.dump_tape}]={tape[:args.dump_tape]}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
