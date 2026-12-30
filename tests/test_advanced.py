#!/usr/bin/env python3
"""Tests for the extended Zabān features: dicts, try/catch/finally,
modules, interpolation, block comments and new built-ins."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402
from zaban.errors import ZabaanRuntimeError, ZabaanThrow  # noqa: E402
from zaban.values import ZDict  # noqa: E402


def run(code: str, answers=None, current_file=None):
    lines: list[str] = []
    queue = list(answers or [])

    def fake_input(prompt=""):
        return queue.pop(0) if queue else ""

    interp = Interpreter(output=lines.append, input_fn=fake_input)
    if current_file is not None:
        interp.current_file = current_file
    interp.run(code)
    return lines, interp


class DictTests(unittest.TestCase):
    def test_literal_and_access(self):
        lines, interp = run('رکھو d = {"a": 1, "b": 2}\nکہو d["a"]\nکہو d.b')
        self.assertEqual(lines, ["1", "2"])
        self.assertIsInstance(interp.global_env.get("d"), ZDict)

    def test_urdu_bare_keys(self):
        lines, _ = run('رکھو شخص = {نام: "علی", عمر: 20}\nکہو شخص.نام\nکہو شخص["عمر"]')
        self.assertEqual(lines, ["علی", "20"])

    def test_assignment_new_keys(self):
        lines, _ = run(
            'رکھو d = {"a": 1}\n'
            'd["b"] = 2\n'
            'd.c = 3\n'
            "کہو d"
        )
        self.assertEqual(lines, ["{a: 1, b: 2, c: 3}"])

    def test_keys_values_items(self):
        lines, _ = run(
            'رکھو d = {"a": 1, "b": 2}\n'
            "کہو چابیاں(d)\n"
            "کہو اقدار(d)\n"
            "کہو لمبائی(d)"
        )
        self.assertEqual(lines, ["[a, b]", "[1, 2]", "2"])

    def test_delete_and_merge(self):
        lines, _ = run(
            'رکھو d = {"a": 1, "b": 2}\n'
            'حذف(d, "a")\n'
            'رکھو e = {"c": 3}\n'
            "ضم(d, e)\n"
            "کہو چابیاں(d)"
        )
        self.assertEqual(lines, ["[b, c]"])

    def test_membership_and_iteration(self):
        lines, _ = run(
            'رکھو d = {"a": 1, "b": 2}\n'
            'کہو "a" میں d\n'
            "ہر k میں d { کہو k }"
        )
        self.assertEqual(lines, ["سچ", "a", "b"])

    def test_type_name_and_equality(self):
        lines, _ = run(
            'کہو قسم({})\n'
            'رکھو a = {"x": 1}\n'
            'رکھو b = {"x": 1}\n'
            "کہو a == b"
        )
        self.assertEqual(lines, ["ڈکشنری", "سچ"])

    def test_missing_key_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run('رکھو d = {}\nکہو d["nope"]')

    def test_nested(self):
        lines, _ = run(
            'رکھو d = {"person": {"name": "سارا"}}\n'
            'کہو d.person.name'
        )
        self.assertEqual(lines, ["سارا"])

    def test_computed_key(self):
        lines, _ = run('رکھو d = { [1 + 1]: "two" }\nکہو d[2]')
        self.assertEqual(lines, ["two"])

    def test_bool_and_int_keys_distinct(self):
        lines, _ = run(
            'رکھو d = {1: "number", [سچ]: "bool"}\n'
            'کہو d[1]\n'
            'کہو d[سچ]'
        )
        self.assertEqual(lines, ["number", "bool"])

    def test_dict_methods(self):
        lines, _ = run(
            'رکھو d = {"a": 1, "b": 2}\n'
            "کہو d.چابیاں()\n"
            'کہو d.موجود("a")'
        )
        self.assertEqual(lines, ["[a, b]", "سچ"])


class TryCatchTests(unittest.TestCase):
    def test_catch_runtime_error(self):
        lines, _ = run(
            "کوشش {\n"
            "  کہو 10 / 0\n"
            "} پکڑو غ {\n"
            '  کہو "پیغام:", غ.پیغام\n'
            "}"
        )
        self.assertEqual(len(lines), 1)
        self.assertIn("صفر", lines[0])

    def test_finally_runs_on_success(self):
        lines, env = run(
            "رکھو done = 0\n"
            "کوشش {\n"
            '  کہو "کام"\n'
            "} آخرکار {\n"
            "  done = 1\n"
            '  کہو "صفائی"\n'
            "}"
        )
        self.assertIn("کام", lines)
        self.assertIn("صفائی", lines)
        self.assertEqual(env.global_env.get("done"), 1)

    def test_finally_runs_after_catch(self):
        lines, _ = run(
            "کوشش { کہو 1 / 0 }\n"
            "پکڑو غ { کہو \"پکڑا\" }\n"
            "آخرکار { کہو \"آخر\" }"
        )
        self.assertEqual(lines, ["پکڑا", "آخر"])

    def test_throw_and_catch(self):
        lines, _ = run(
            "کوشش {\n"
            '  پھینکو("بری چیز")\n'
            "} پکڑو ای {\n"
            "  کہو ای.پیغام\n"
            "}"
        )
        self.assertEqual(lines, ["بری چیز"])

    def test_uncaught_throw_is_runtime_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run('پھینکو("اکیلا")')

    def test_finally_runs_on_return(self):
        lines, _ = run(
            "فنکشن f() {\n"
            "  کوشش { واپس 42 }\n"
            "  آخرکار { کہو \"صفائی\" }\n"
            "}\n"
            "رکھو r = f()\n"
            "کہو r"
        )
        self.assertIn("صفائی", lines)
        self.assertIn("42", lines)

    def test_catch_without_binding(self):
        lines, _ = run("کوشش { کہو 1 / 0 } پکڑو { کہو \"ٹھیک\" }")
        self.assertEqual(lines, ["ٹھیک"])


class InterpolationTests(unittest.TestCase):
    def test_basic(self):
        lines, _ = run('رکھو n = "دنیا"\nکہو f"ہیلو {n}"')
        self.assertEqual(lines, ["ہیلو دنیا"])

    def test_expression(self):
        lines, _ = run('کہو f"جواب {2 + 3 * 4}"')
        self.assertEqual(lines, ["جواب 14"])

    def test_urdu_prefix(self):
        lines, _ = run('رکھو نام = "علی"\nکہو ق"ہیلو {نام}"')
        self.assertEqual(lines, ["ہیلو علی"])

    def test_escaped_braces(self):
        lines, _ = run('کہو f"{{x}}"')
        self.assertEqual(lines, ["{x}"])

    def test_plain_string_not_interpolated(self):
        lines, _ = run('رکھو n = "علی"\nکہو "ہیلو {n}"')
        self.assertEqual(lines, ["ہیلو {n}"])


class BlockCommentTests(unittest.TestCase):
    def test_multiline_comment(self):
        lines, _ = run(
            "/* یہ\n"
            "   کئی سطروں\n"
            "   پر پھیلا ہے */\n"
            'کہو "زندہ"'
        )
        self.assertEqual(lines, ["زندہ"])

    def test_inline_block_comment(self):
        # A block comment inside an expression is ignored...
        lines, _ = run('کہو 2 /* درمیان */ * 3')
        self.assertEqual(lines, ["6"])
        # ...and between statements a separator is still required.
        lines, _ = run('کہو "a"؛ /* تبصرہ */ کہو "b"')
        self.assertEqual(lines, ["a", "b"])


class ModuleTests(unittest.TestCase):
    def test_import_alias_and_star(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            (tmp_path / "ریاضی.zb").write_text(
                "فنکشن جمع(a, b) { واپس a + b }\n"
                "رکھو ورژن = 3\n",
                encoding="utf-8",
            )
            main_file = str(tmp_path / "main.zb")

            lines, _ = run(
                'درآمد "ریاضی.zb" بطور ریاضی\n'
                "کہو ریاضی.جمع(20, 22)\n"
                "کہو ریاضی.ورژن\n",
                current_file=main_file,
            )
            self.assertEqual(lines, ["42", "3"])

            lines2, _ = run(
                'درآمد "ریاضی.zb"\n'
                "کہو جمع(2, 3)\n"
                "کہو ورژن\n",
                current_file=main_file,
            )
            self.assertEqual(lines2, ["5", "3"])

    def test_import_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ZabaanRuntimeError):
                run(
                    'درآمد "نہیں_ہے.zb"',
                    current_file=str(pathlib.Path(tmp) / "main.zb"),
                )

    def test_import_without_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            (tmp_path / "mod.zb").write_text('رکھو x = 9\n', encoding="utf-8")
            lines, _ = run(
                'درآمد "mod" بطور m\nکہو m.x',
                current_file=str(tmp_path / "main.zb"),
            )
            self.assertEqual(lines, ["9"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
