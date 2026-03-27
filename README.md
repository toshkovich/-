# Decompiler

A lightweight Python bytecode decompiler / disassembler.

## Features

- Disassemble `.pyc` (Python bytecode) files into human-readable opcode listings
- Recursively disassemble nested code objects (functions, lambdas, classes, comprehensions)
- Use as a command-line tool or as a Python library

## Requirements

Python 3.8+ (uses only the standard library — no external dependencies).

## CLI usage

```bash
# Print disassembly to stdout
python decompiler.py path/to/module.pyc

# Write disassembly to a file
python decompiler.py path/to/module.pyc -o output.txt
```

## API usage

```python
from decompiler import decompile_file, decompile_source

# Decompile a compiled .pyc file
print(decompile_file("path/to/module.pyc"))

# Compile a source string and disassemble it on the fly
print(decompile_source("def add(a, b):\n    return a + b\n"))
```

## Running the tests

```bash
python -m unittest test_decompiler -v
```