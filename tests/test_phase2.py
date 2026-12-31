#!/usr/bin/env python3
"""Tests for Phase-2 additions: classes (also in test_classes.py),
number-to-words, circular import detection and explicit import export lists."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402
from zaban.errors import ZabaanRuntimeError  # noqa: E402


def run(code: str):
    lines: list[str] = []
    interp = Interpreter(output=lines.append)
    interp.run(code)
    return lines


class NumberToWordsTests(unittest.TestCase):
    def test_small_numbers(self):
        for n, expected in [
            (0, ""),
            (5, "five"),
            (21, "twenty-one"),
            (99, "ninety-nine"),
            (123, "one hundred twenty-three"),
            (1000, "one thousand"),
            (1234567, "one million two hundred thirty-four thousand five hundred sixty-seven"),
        ]:
            with self.subTest(n=n):
                lines = run(f"کہو الفاظ_میں({n})")
                self.assertEqual(lines, [expected])

    def test_negative(self):
        lines = run("کہو الفاظ_میں(-5)")
        self.assertEqual(lines, ["minus five"])

    def test_rejects_non_integer(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("کہو الفاظ_میں(\"x\")")


class ModuleSystemTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.td.name)
        (self.dir / "math.zb").write_text(
            'فنکشن add( a, b) { واپس a + b }\nرکھو secret = 1\n'
        )
        (self.dir / "a.zb").write_text('درآمد "b.zb"\n')
        (self.dir / "b.zb").write_text('درآمد "a.zb"\n')
        (self.dir / "self.zb").write_text('درآمد "self.zb"\n')

    def tearDown(self):
        self.td.cleanup()

    def run_with_file(self, code: str):
        interp = Interpreter(output=lambda *a: None)
        interp.current_file = str(self.dir / "main.zb")
        interp.run(code)
        return interp

    def test_explicit_export_list(self):
        lines = []
        interp = Interpreter(output=lines.append)
        interp.current_file = str(self.dir / "main.zb")
        interp.run('درآمد "math.zb" بطور [add]\nکہو add(2, 3)')
        self.assertEqual(lines, ["5"])

    def test_full_import_still_exports_all(self):
        lines = []
        interp = Interpreter(output=lines.append)
        interp.current_file = str(self.dir / "main.zb")
        interp.run('درآمد "math.zb"\nکہو secret')
        self.assertEqual(lines, ["1"])

    def test_circular_import_detected(self):
        interp = Interpreter(output=lambda *a: None)
        interp.current_file = str(self.dir / "main.zb")
        with self.assertRaises(ZabaanRuntimeError):
            interp.run('درآمد "a.zb"')

    def test_self_import_detected(self):
        interp = Interpreter(output=lambda *a: None)
        interp.current_file = str(self.dir / "main.zb")
        with self.assertRaises(ZabaanRuntimeError):
            interp.run('درآمد "self.zb"')


if __name__ == "__main__":
    unittest.main()
