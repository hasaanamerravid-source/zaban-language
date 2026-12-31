#!/usr/bin/env python3
"""Tests for class support (Phase 2): `کلاس` blocks, instances,
methods and `یہ` (this)."""

from __future__ import annotations

import pathlib
import sys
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


class ClassTests(unittest.TestCase):
    def test_field_access_on_instance(self):
        lines = run(
            "کلاس شخص {\n    رکھو نام = \"علی\"\n}\n"
            "رکھو p = شخص()\nکہو p.نام"
        )
        self.assertEqual(lines, ["علی"])

    def test_method_call(self):
        lines = run(
            "کلاس شخص {\n    فنکشن نماں(ن) { واپس ن }\n}\n"
            "رکھو p = شخص()\nکہو p.نماں(\"ہارون\")"
        )
        self.assertEqual(lines, ["ہارون"])

    def test_this_in_method(self):
        lines = run(
            "کلاس کلہ {\n    رکھو x = 5\n"
            "    فنکشن اضافہ(ن) { واپس یہ.x + ن }\n}\n"
            "رکھو o = کلہ()\nکہو o.اضافہ(3)"
        )
        self.assertEqual(lines, ["8"])

    def test_method_calls_another_method_via_this(self):
        lines = run(
            "کلاس کلہ {\n    رکھو x = 5\n"
            "    فنکشن واپس_یہ() { واپس یہ.x }\n"
            "    فنکشن جمع(ن) { واپس یہ.واپس_یہ() + ن }\n}\n"
            "رکھو o = کلہ()\nکہو o.جمع(10)"
        )
        self.assertEqual(lines, ["15"])

    def test_instances_are_independent(self):
        lines = run(
            "کلاس کلہ {\n    رکھو x = 1\n"
            "    فنکشن اضافہ(ن) { واپس یہ.x + ن }\n}\n"
            "رکھو a = کلہ()\nرکھو b = کلہ()\n"
            "a.x = 100\nکہو a.اضافہ(1)\nکہو b.اضافہ(1)"
        )
        self.assertEqual(lines, ["101", "2"])

    def test_class_body_rejects_other_statements(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("کلاس ک {\n    کہو \"نہیں\"\n}\n")


if __name__ == "__main__":
    unittest.main()
