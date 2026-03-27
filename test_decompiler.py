"""
Tests for decompiler.py
"""

import os
import py_compile
import tempfile
import types
import unittest

from decompiler import decompile_file, decompile_source, disassemble_code, _read_code_object


def _compile_to_pyc(source: str) -> str:
    """Write *source* to a temp .py file, compile it, and return the .pyc path."""
    with tempfile.NamedTemporaryFile(
        suffix=".py", delete=False, mode="w", encoding="utf-8"
    ) as src_file:
        src_file.write(source)
        src_path = src_file.name
    py_compile.compile(src_path, cfile=src_path + "c", doraise=True)
    os.unlink(src_path)
    return src_path + "c"


class TestDecompileSource(unittest.TestCase):
    """Tests for the decompile_source() helper."""

    def test_returns_string(self):
        result = decompile_source("x = 1 + 2")
        self.assertIsInstance(result, str)

    def test_contains_opcode(self):
        result = decompile_source("x = 1 + 2")
        # The disassembly should mention the STORE_NAME or STORE_FAST opcode
        self.assertRegex(result, r"STORE_")

    def test_simple_function(self):
        source = "def add(a, b):\n    return a + b\n"
        result = decompile_source(source)
        self.assertIn("add", result)
        self.assertIn("RETURN", result)

    def test_nested_function(self):
        source = (
            "def outer():\n"
            "    def inner():\n"
            "        pass\n"
        )
        result = decompile_source(source)
        self.assertIn("outer", result)
        self.assertIn("inner", result)

    def test_custom_filename(self):
        result = decompile_source("pass", filename="mymodule.py")
        self.assertIn("mymodule.py", result)


class TestDisassembleCode(unittest.TestCase):
    """Tests for the disassemble_code() helper."""

    def _make_code(self, source: str) -> types.CodeType:
        return compile(source, "<test>", "exec")

    def test_header_present(self):
        code = self._make_code("x = 42")
        result = disassemble_code(code)
        self.assertIn("===", result)

    def test_depth_indentation(self):
        code = self._make_code("pass")
        result_depth0 = disassemble_code(code, depth=0)
        result_depth1 = disassemble_code(code, depth=1)
        # Deeper level should be longer (more leading spaces)
        self.assertGreater(len(result_depth1), len(result_depth0))

    def test_metadata_lines(self):
        code = self._make_code("pass")
        result = disassemble_code(code)
        self.assertIn("file", result)
        self.assertIn("firstline", result)
        self.assertIn("args", result)


class TestDecompileFile(unittest.TestCase):
    """Integration tests for decompile_file() using real .pyc files."""

    def setUp(self):
        self._pyc_files = []

    def tearDown(self):
        for path in self._pyc_files:
            if os.path.exists(path):
                os.unlink(path)

    def _make_pyc(self, source: str) -> str:
        path = _compile_to_pyc(source)
        self._pyc_files.append(path)
        return path

    def test_simple_module(self):
        pyc = self._make_pyc("x = 1\ny = 2\n")
        result = decompile_file(pyc)
        self.assertIsInstance(result, str)
        self.assertIn("STORE_", result)

    def test_function_in_module(self):
        pyc = self._make_pyc("def greet(name):\n    return 'Hello ' + name\n")
        result = decompile_file(pyc)
        self.assertIn("greet", result)
        self.assertIn("RETURN", result)

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            decompile_file("/nonexistent/path/to/file.pyc")

    def test_read_code_object(self):
        pyc = self._make_pyc("a = 1\n")
        code = _read_code_object(pyc)
        self.assertIsInstance(code, types.CodeType)


class TestCLI(unittest.TestCase):
    """Tests for the CLI entry-point (main())."""

    def setUp(self):
        self._files = []

    def tearDown(self):
        for path in self._files:
            if os.path.exists(path):
                os.unlink(path)

    def test_main_success(self):
        from decompiler import main

        pyc = _compile_to_pyc("z = 99\n")
        self._files.append(pyc)
        rc = main([pyc])
        self.assertEqual(rc, 0)

    def test_main_file_not_found(self):
        from decompiler import main

        rc = main(["/no/such/file.pyc"])
        self.assertEqual(rc, 1)

    def test_main_output_file(self):
        from decompiler import main

        pyc = _compile_to_pyc("pass\n")
        self._files.append(pyc)

        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as out:
            out_path = out.name
        self._files.append(out_path)

        rc = main([pyc, "-o", out_path])
        self.assertEqual(rc, 0)
        with open(out_path, encoding="utf-8") as fh:
            content = fh.read()
        self.assertIn("===", content)


if __name__ == "__main__":
    unittest.main()
