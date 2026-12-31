#!/usr/bin/env python3
"""Run the extended example programs (10-14) end-to-end."""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402

EXAMPLES = ROOT / "examples"


def run_file(name: str):
    path = EXAMPLES / name
    lines: list[str] = []
    interp = Interpreter(output=lines.append, input_fn=lambda p="": "")
    interp.current_file = str(path.resolve())
    interp.run(path.read_text(encoding="utf-8"))
    return lines


class ExtendedExamplesTests(unittest.TestCase):
    def test_10_dictionaries(self):
        lines = run_file("10_dictionaries.zb")
        joined = "\n".join(lines)
        self.assertIn("علی", joined)
        self.assertIn("لاہور", joined)
        self.assertIn("مضمون: ریاضی", joined)

    def test_11_error_handling(self):
        lines = run_file("11_error_handling.zb")
        joined = "\n".join(lines)
        self.assertIn("5", joined)
        self.assertIn("صفر پر تقسیم", joined)
        self.assertIn("صفائی", joined)
        self.assertIn("آگے بڑھ", joined)

    def test_12_modules(self):
        lines = run_file("12_modules.zb")
        joined = "\n".join(lines)
        self.assertIn("9", joined)
        self.assertIn("12", joined)
        self.assertIn("30", joined)

    def test_13_translation(self):
        lines = run_file("13_translation.zb")
        joined = "\n".join(lines)
        self.assertIn("فنکشن greet", joined)
        self.assertIn('print "ہیلو"', joined)
        self.assertIn("kaho sach", joined)

    def test_14_classes(self):
        lines = run_file("14_classes.zb")
        joined = "\n".join(lines)
        self.assertIn("علی", joined)
        self.assertIn("ہارون", joined)
        self.assertIn("8", joined)

    def test_module_library_itself_runs(self):
        # The shared module contains only definitions and should run cleanly.
        run_file("riyazi.zb")


if __name__ == "__main__":
    unittest.main(verbosity=2)
