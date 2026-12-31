#!/usr/bin/env python3
"""Tests for the Urdu <-> English/Roman code translator."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402
from zaban.translator import auto_target, translate  # noqa: E402


def run(code: str):
    lines: list[str] = []
    Interpreter(output=lines.append, input_fn=lambda p="": "").run(code)
    return lines


class KeywordTranslationTests(unittest.TestCase):
    def test_en_to_ur(self):
        self.assertEqual(translate("if x { }", to="ur"), "اگر x { }")
        self.assertEqual(translate("else", to="ur"), "ورنہ")
        self.assertEqual(translate("while", to="ur"), "جب")
        self.assertEqual(translate("for i in list", to="ur"), "ہر i میں list")
        self.assertEqual(translate("print x", to="ur"), "کہو x")
        self.assertEqual(translate("let x = 1", to="ur"), "رکھو x = ۱")
        self.assertEqual(translate("function f() { return }", to="ur"),
                         "فنکشن f() { واپس }")
        self.assertEqual(translate("true false null", to="ur"), "سچ جھوٹ خالی")
        self.assertEqual(translate("and or not", to="ur"), "اور یا نہیں")
        self.assertEqual(translate("break continue", to="ur"), "توڑو چھوڑو")
        self.assertEqual(translate("try { } catch e { } finally { }", to="ur"),
                         "کوشش { } پکڑو e { } آخرکار { }")
        self.assertEqual(translate('import "m" as x', to="ur"),
                         'درآمد "m" بطور x')

    def test_ur_to_en(self):
        self.assertEqual(translate("اگر سچ { کہو 1 }", to="en"),
                         "if true { print 1 }")
        self.assertEqual(translate("ہر x میں ل { کہو x }", to="en"),
                         "for x in ل { print x }")
        self.assertEqual(translate("فنکشن f(a) { واپس a }", to="en"),
                         "function f(a) { return a }")

    def test_roman_target(self):
        out = translate("اگر سچ { کہو 1 }", to="roman")
        self.assertIn("agar", out)
        self.assertIn("kaho", out)
        self.assertIn("sach", out)

    def test_whole_word_only(self):
        # "if" inside a larger identifier must not be replaced.
        out = translate("let iffy = 1", to="ur")
        self.assertIn("iffy", out)
        self.assertNotIn("اگر", out)

    def test_strings_are_not_translated(self):
        out = translate('print "if else while"', to="ur")
        self.assertEqual(out, 'کہو "if else while"')

    def test_comments_are_not_translated(self):
        src = "# if else while\nprint 1 // for\n"
        out = translate(src, to="ur")
        self.assertIn("# if else while", out)
        self.assertIn("// for", out)
        self.assertIn("کہو", out)

    def test_builtin_names(self):
        self.assertEqual(translate("len(x)", to="ur"), "لمبائی(x)")
        self.assertEqual(translate('append(l, 1)', to="ur"), "شامل(l، ۱)")
        self.assertEqual(translate("range(3)", to="ur"), "حد(۳)")
        self.assertEqual(translate("لمبائی(x)", to="en"), "len(x)")

    def test_digits_and_punctuation(self):
        out = translate("print 123, 45;", to="ur")
        self.assertIn("۱۲۳", out)
        self.assertIn("،", out)
        self.assertIn("؛", out)
        back = translate(out, to="en")
        self.assertIn("123", back)
        self.assertIn(",", back)

    def test_auto_detection(self):
        self.assertEqual(auto_target('کہو "ہیلو"'), "en")
        self.assertEqual(auto_target("kaho 1"), "ur")
        self.assertEqual(auto_target("print true"), "ur")

    def test_auto_translate(self):
        self.assertEqual(translate("کہو سچ"), "print true")
        self.assertEqual(translate("kaho 1 + 1"), "کہو ۱ + ۱")

    def test_member_names_and_dict_keys_are_not_translated(self):
        # Built-in names used as method names or dict keys must keep their
        # original spelling, otherwise `.قسم` on an error dict breaks.
        self.assertEqual(
            translate('کہو "a,b".ٹکڑے(",")', to="roman"),
            'kaho "a,b".ٹکڑے(",")',
        )
        self.assertEqual(
            translate("کہو غلطی.قسم", to="en"),
            "print غلطی.قسم",
        )
        self.assertEqual(
            translate('رکھو d = {قسم: "runtime"}', to="en"),
            'let d = {قسم: "runtime"}',
        )
        self.assertEqual(
            translate("کہو لمبائی([1, 2])", to="en"),
            "print len([1, 2])",
        )


class SemanticRoundTripTests(unittest.TestCase):
    SOURCE_EN = (
        "function square(n) {\n"
        "    return n * n\n"
        "}\n"
        "let total = 0\n"
        "for i in 1..6 {\n"
        "    total += square(i)\n"
        "}\n"
        'print "total", total\n'
        'print "len", len([1, 2, 3])\n'
    )

    def test_translated_urdu_runs_identically(self):
        expected = run(self.SOURCE_EN)
        urdu = translate(self.SOURCE_EN, to="ur")
        self.assertEqual(run(urdu), expected)

    def test_back_to_english_runs_identically(self):
        expected = run(self.SOURCE_EN)
        urdu = translate(self.SOURCE_EN, to="ur")
        back = translate(urdu, to="en")
        self.assertEqual(run(back), expected)

    def test_urdu_to_english_semantics(self):
        urdu = (
            "رکھو مجموعہ = 0\n"
            "ہر i میں 1..10 { مجموعہ += i }\n"
            "کہو مجموعہ\n"
        )
        expected = run(urdu)
        english = translate(urdu, to="en")
        self.assertEqual(run(english), expected)
        self.assertEqual(expected, ["55"])

    def test_translate_builtin_in_language(self):
        lines = run('رکھو t = ترجمہ("print 1", "ur")\nکہو t')
        self.assertEqual(lines, ["کہو ۱"])

    def test_translate_builtin_auto(self):
        lines = run('کہو ترجمہ("کہو سچ")')
        self.assertEqual(lines, ["print true"])


class TranslateCliTests(unittest.TestCase):
    def test_cli_to_urdu(self):
        result = subprocess.run(
            [sys.executable, "-m", "zaban", "translate", "--to", "ur"],
            cwd=ROOT,
            input="print true\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("کہو", result.stdout)
        self.assertIn("سچ", result.stdout)

    def test_cli_file_roundtrip(self):
        src = ROOT / "examples" / "09_roman_urdu.zb"
        result = subprocess.run(
            [sys.executable, "-m", "zaban", "translate", "--to", "en", str(src)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("print", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
