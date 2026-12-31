#!/usr/bin/env python3
"""Tests for Phase-1 language additions (design review):

- multi-line strings (plain and f-prefixed triple-quoted)
- destructuring (list and dict patterns)
- ``elif`` chains (``ورنہ_اگر``)
- ``match`` / ``صورت`` with a default
- indexed for loops ``ہر (i، قدر) میں``
- natural keyword aliases (پرنٹ, بولو, صحیح, کوئی_نہیں, ختم, جاری_رکھو)
- file I/O (فائل_پڑھو / فائل_لکھو) and JSON (جے_پڑھو / جے_لکھو)
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402


def run(code: str, answers=None):
    lines: list[str] = []
    queue = list(answers or [])

    def fake_input(prompt=""):
        return queue.pop(0) if queue else ""

    interp = Interpreter(output=lines.append, input_fn=fake_input)
    interp.run(code)
    return lines


class MultiLineStringTests(unittest.TestCase):
    def test_plain_triple_string_keeps_newlines(self):
        lines = run('رکھو s = """a\nb\nc"""\nکہو s')
        self.assertEqual(lines, ["a\nb\nc"])

    def test_plain_triple_string_does_not_interpolate(self):
        lines = run('رکھو s = """x {1+1} y"""\nکہو s')
        self.assertEqual(lines, ["x {1+1} y"])

    def test_f_triple_string_interpolates(self):
        lines = run('رکھو s = f"""ہیلو {1+1}"""\nکہو s')
        self.assertEqual(lines, ["ہیلو 2"])

    def test_triple_string_escapes_are_decoded(self):
        lines = run('رکھو s = """a\\nb"""\nکہو s')
        self.assertEqual(lines, ["a\nb"])


class DestructuringTests(unittest.TestCase):
    def test_list_destructuring(self):
        lines = run("رکھو [a، b] = [1, 2]\nکہو a، b")
        self.assertEqual(lines, ["1 2"])

    def test_dict_destructuring(self):
        lines = run("رکھو {x: a, y: b} = {x: 10, y: 20}\nکہو a، b")
        self.assertEqual(lines, ["10 20"])


class ElifTests(unittest.TestCase):
    def test_elif_chain(self):
        lines = run(
            'اگر 1 == 2 { کہو "a" } ورنہ_اگر 1 == 1 { کہو "b" } ورنہ { کہو "c" }'
        )
        self.assertEqual(lines, ["b"])

    def test_elif_chain_multiple(self):
        lines = run(
            'اگر 1 == 1 { کہو "a" } ورنہ_اگر 1 == 2 { کہو "b" }'
            ' ورنہ_اگر 2 == 2 { کہو "c" } ورنہ { کہو "d" }'
        )
        self.assertEqual(lines, ["a"])


class MatchTests(unittest.TestCase):
    def test_match_case(self):
        lines = run(
            'رکھو ق = 2\nملائیں ق\nصورت 1 { کہو "یک" }\nصورت 2 { کہو "دو" }'
        )
        self.assertEqual(lines, ["دو"])

    def test_match_default(self):
        lines = run(
            'رکھو ق = 9\nملائیں ق\nصورت 1 { کہو "یک" }\nورنہ { کہو "خالی" }'
        )
        self.assertEqual(lines, ["خالی"])

    def test_match_string_pattern(self):
        lines = run(
            'رکھو x = "hi"\nملائیں x\nصورت "hi" { کہو "اہم" }\nصورت "bye" { کہو "غیرہ" }'
        )
        self.assertEqual(lines, ["اہم"])


class IndexedForTests(unittest.TestCase):
    def test_indexed_for(self):
        lines = run("ہر (i، قدر) میں [1, 2, 3] { کہو i، قدر }")
        self.assertEqual(lines, ["1 0", "2 1", "3 2"])


class KeywordAliasTests(unittest.TestCase):
    def test_print_alias_پرنٹ(self):
        lines = run('پرنٹ "x"')
        self.assertEqual(lines, ["x"])

    def test_print_alias_بولو(self):
        lines = run('بولو "y"')
        self.assertEqual(lines, ["y"])

    def test_true_alias_صحیح(self):
        lines = run('اگر صحیح { کہو "t" }')
        self.assertEqual(lines, ["t"])

    def test_null_alias_assigns_null(self):
        lines = run('رکھو ق = کوئی_نہیں\nکہو ق')
        self.assertEqual(lines, ["خالی"])

    def test_break_alias_ختم(self):
        lines = run("ہر i میں [1, 2, 3] {\n اگر i == 2 { ختم }\n کہو i\n}")
        self.assertEqual(lines, ["1"])

    def test_continue_alias_جاری_رکھو(self):
        lines = run("ہر i میں [1, 2, 3] {\n اگر i == 1 { جاری_رکھو }\n کہو i\n}")
        self.assertEqual(lines, ["2", "3"])


class FileIoJsonTests(unittest.TestCase):
    def test_read_file(self):
        lines = run('رکھو r = فائل_پڑھو("README.md")\nکہو لمبائی(r)')
        self.assertTrue(lines[0].isdigit())

    def test_write_and_read_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "t.zb"
            interp = Interpreter(output=lambda *a: None)
            interp.run(f'رکھو s = "سلام"\nفائل_لکھو("{path}", s)')
            lines = run(f'رکھو r = فائل_پڑھو("{path}")\nکہو r')
            self.assertEqual(lines, ["سلام"])

    def test_json_parse_and_dump(self):
        lines = run('رکھو d = جے_پڑھو("{\\"x\\": 1}")\nکہو d.x')
        self.assertEqual(lines, ["1"])

    def test_json_dump(self):
        lines = run('رکھو s = جے_لکھو({x: 1})\nکہو s')
        data = json.loads(lines[0])
        self.assertEqual(data, {"x": 1})


if __name__ == "__main__":
    unittest.main()
