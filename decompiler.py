"""
decompiler.py — Python bytecode decompiler / disassembler.

Supports:
  • Disassembling .pyc files (Python bytecode) using the built-in `dis` module.
  • Printing human-readable opcode listings to stdout or to a file.

Usage (CLI):
    python decompiler.py <file.pyc> [-o output.txt]

Usage (API):
    from decompiler import decompile_file, decompile_source

    result = decompile_file("example.pyc")
    print(result)
"""

import argparse
import dis
import io
import marshal
import struct
import sys
import time
import types


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def _read_code_object(path: str) -> types.CodeType:
    """Read a .pyc file and return the top-level code object."""
    with open(path, "rb") as fh:
        # Python 3.8+ .pyc header: magic (4) + bit-field (4) + mtime (4) + size (4) = 16 bytes
        magic = fh.read(16)
        if len(magic) < 16:
            raise ValueError(f"File too short to be a valid .pyc: {path!r}")
        code = marshal.load(fh)
    if not isinstance(code, types.CodeType):
        raise ValueError(f"Expected a code object, got {type(code).__name__}")
    return code


def disassemble_code(code: types.CodeType, depth: int = 0) -> str:
    """Return a human-readable disassembly of *code* and all nested code objects."""
    buf = io.StringIO()
    indent = "  " * depth

    # Header
    name = getattr(code, "co_qualname", None) or code.co_name or "<module>"
    buf.write(f"{indent}=== {name} ===\n")
    buf.write(f"{indent}  file      : {code.co_filename}\n")
    buf.write(f"{indent}  firstline : {code.co_firstlineno}\n")
    buf.write(f"{indent}  args      : {code.co_argcount}\n")
    buf.write("\n")

    # Disassembly
    with io.StringIO() as tmp:
        dis.dis(code, file=tmp)
        for line in tmp.getvalue().splitlines():
            buf.write(f"{indent}  {line}\n")

    buf.write("\n")

    # Recurse into nested code objects (functions, classes, lambdas, …)
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            buf.write(disassemble_code(const, depth + 1))

    return buf.getvalue()


def decompile_file(path: str) -> str:
    """Decompile a .pyc file and return the disassembly as a string."""
    code = _read_code_object(path)
    return disassemble_code(code)


def decompile_source(source: str, filename: str = "<string>") -> str:
    """Compile *source* to bytecode and return its disassembly."""
    code = compile(source, filename, "exec")
    return disassemble_code(code)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="decompiler",
        description="Disassemble a Python bytecode (.pyc) file.",
    )
    parser.add_argument("file", help="Path to the .pyc file to decompile.")
    parser.add_argument(
        "-o", "--output",
        metavar="FILE",
        default=None,
        help="Write output to FILE instead of stdout.",
    )
    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        result = decompile_file(args.file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.file!r}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(result)
        print(f"Output written to {args.output!r}")
    else:
        print(result, end="")

    return 0


if __name__ == "__main__":
    sys.exit(main())
