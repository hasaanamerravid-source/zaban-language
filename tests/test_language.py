#!/usr/bin/env python3
"""
جامع ٹیسٹ سوٹ برائے زبان (Zabān)
Comprehensive test suite for the Zabān Urdu programming language.

Run from the project root:
    python3 -m unittest discover -s tests -v
or directly:
    python3 tests/test_language.py
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import unittest

# Make the package importable without installation.
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from zaban import Interpreter  # noqa: E402
from zaban.errors import (  # noqa: E402
    ZabaanLexError,
    ZabaanParseError,
    ZabaanRuntimeError,
)
from zaban.lexer import KEYWORDS, tokenize  # noqa: E402
from zaban.tokens import TT  # noqa: E402
from zaban.urdu import fold_word  # noqa: E402

EXAMPLES = ROOT / "examples"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
class ScriptedInput:
    """Replacement for input(): returns queued answers."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = 0

    def __call__(self, prompt: str = "") -> str:
        if self.calls < len(self.answers):
            value = self.answers[self.calls]
        else:
            value = ""
        self.calls += 1
        return value


def run(code: str, answers=None, argv=None):
    """Run source in a fresh interpreter; return (printed_lines, interp)."""
    lines: list[str] = []
    inp = ScriptedInput(answers or [])
    interp = Interpreter(output=lines.append, input_fn=inp)
    if argv is not None:
        interp.global_env.define("args", list(argv))
    interp.run(code)
    return lines, interp


def run_example(filename: str, answers=None):
    path = EXAMPLES / filename
    lines: list[str] = []
    inp = ScriptedInput(answers or [])
    interp = Interpreter(output=lines.append, input_fn=inp)
    interp.run(path.read_text(encoding="utf-8"))
    return lines, interp, inp


# ---------------------------------------------------------------------------
# Lexer / Urdu handling
# ---------------------------------------------------------------------------
class LexerTests(unittest.TestCase):
    def test_urdu_keywords_recognized(self):
        for word, expected in [
            ("اگر", TT.IF),
            ("ورنہ", TT.ELSE),
            ("جب", TT.WHILE),
            ("ہر", TT.FOR),
            ("میں", TT.IN),
            ("کہو", TT.PRINT),
            ("رکھو", TT.LET),
            ("فنکشن", TT.FUNC),
            ("واپس", TT.RETURN),
            ("سچ", TT.TRUE),
            ("جھوٹ", TT.FALSE),
            ("اور", TT.AND),
            ("یا", TT.OR),
            ("نہیں", TT.NOT),
            ("توڑو", TT.BREAK),
            ("چھوڑو", TT.CONTINUE),
        ]:
            self.assertEqual(KEYWORDS[fold_word(word)], expected, word)

    def test_roman_aliases_match(self):
        for word, expected in [
            ("agar", TT.IF),
            ("warna", TT.ELSE),
            ("jab", TT.WHILE),
            ("har", TT.FOR),
            ("in", TT.IN),
            ("kaho", TT.PRINT),
            ("rakho", TT.LET),
            ("fn", TT.FUNC),
            ("wapis", TT.RETURN),
            ("sach", TT.TRUE),
            ("jhoot", TT.FALSE),
            ("aur", TT.AND),
            ("ya", TT.OR),
            ("nahi", TT.NOT),
            ("break", TT.BREAK),
            ("continue", TT.CONTINUE),
        ]:
            self.assertEqual(KEYWORDS[fold_word(word)], expected, word)

    def test_keyboard_variant_folding(self):
        # "نہیں" with common Urdu yeh/heh vs Arabic yeh/heh code points.
        normal = "نہیں"
        variant = "ن\u0647\u064A\u06ba"  # ن + ه + ي + ں
        self.assertEqual(fold_word(normal), fold_word(variant))
        self.assertEqual(KEYWORDS[fold_word(variant)], TT.NOT)

    def test_urdu_digits_tokenize(self):
        toks = tokenize("۰۱۲ + ۳")
        nums = [t.value for t in toks if t.type == TT.NUMBER]
        self.assertEqual(nums, [12, 3])

    def test_urdu_punctuation(self):
        toks = tokenize("کہو \"a\" ، \"b\" ۔")
        types = [t.type for t in toks]
        self.assertIn(TT.COMMA, types)
        self.assertIn(TT.SEMI, types)

    def test_utf8_bom_tolerated(self):
        lines, _ = run("\ufeffکہو \"ٹھیک\"")
        self.assertEqual(lines, ["ٹھیک"])

    def test_bidi_isolates_ignored(self):
        # Invisible LRI/PDI around Urdu words (for clean LTR rendering) parse
        # exactly like plain source.
        lines, _ = run("\u2066کہو\u2069 1 + 1")
        self.assertEqual(lines, ["2"])

    def test_semicolon_separates_statements(self):
        lines, _ = run("رکھو x = 1؛ کہو x؛ کہو x + 1")
        self.assertEqual(lines, ["1", "2"])

    def test_comments_ignored(self):
        lines, _ = run(
            "# پہلی کمنٹ\n"
            "کہو 1 # آخر کی کمنٹ\n"
            "// دوسری طرز کی کمنٹ\n"
            "کہو 2\n"
        )
        self.assertEqual(lines, ["1", "2"])


# ---------------------------------------------------------------------------
# Numbers & arithmetic
# ---------------------------------------------------------------------------
class NumberTests(unittest.TestCase):
    def test_basic_arithmetic(self):
        lines, _ = run("کہو 2 + 3 * 4")
        self.assertEqual(lines, ["14"])

    def test_parentheses(self):
        lines, _ = run("کہو (2 + 3) * 4")
        self.assertEqual(lines, ["20"])

    def test_division_exact_and_float(self):
        self.assertEqual(run("کہو 20 / 4")[0], ["5"])
        self.assertEqual(run("کہو 7 / 2")[0], ["3.5"])

    def test_modulo(self):
        self.assertEqual(run("کہو 17 % 5")[0], ["2"])

    def test_unary_minus(self):
        self.assertEqual(run("رکھو x = 5\nکہو -x")[0], ["-5"])

    def test_urdu_digit_arithmetic(self):
        self.assertEqual(run("کہو ۱۰ + ۵")[0], ["15"])

    def test_number_conversion_builtin(self):
        self.assertEqual(run("کہو عدد(\"۴۲\")")[0], ["42"])
        self.assertEqual(run("کہو عدد(\"3.5\")")[0], ["3.5"])

    def test_division_by_zero_is_runtime_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("کہو 1 / 0")


# ---------------------------------------------------------------------------
# Strings
# ---------------------------------------------------------------------------
class StringTests(unittest.TestCase):
    def test_concatenation(self):
        self.assertEqual(run('کہو "ہیلو" + " " + "دنیا"')[0], ["ہیلو دنیا"])

    def test_string_plus_number(self):
        self.assertEqual(run('کہو "عمر " + 20')[0], ["عمر 20"])

    def test_escapes(self):
        lines, _ = run('کہو "a\\nb"')
        self.assertEqual(lines, ["a\nb"])

    def test_indexing(self):
        self.assertEqual(run('کہو "زبان"[0]')[0], ["ز"])
        self.assertEqual(run('کہو "زبان"[-1]')[0], ["ن"])

    def test_methods(self):
        self.assertEqual(run('کہو "  hi  ".ٹرم().اوپری()')[0], ["HI"])
        self.assertEqual(run('کہو "a,b,c".ٹکڑے(",")')[0], ["[a, b, c]"])
        self.assertEqual(
            run('کہو "مجھے بلی پسند".بدلو("بلی", "کتا")')[0],
            ["مجھے کتا پسند"],
        )
        self.assertEqual(run('کہو "abc".اوپری()')[0], ["ABC"])
        self.assertEqual(run('کہو "ABC".نیچے()')[0], ["abc"])

    def test_length(self):
        self.assertEqual(run('کہو لمبائی("اردو")')[0], ["4"])


# ---------------------------------------------------------------------------
# Variables & assignment
# ---------------------------------------------------------------------------
class VariableTests(unittest.TestCase):
    def test_declare_and_use(self):
        lines, env = run("رکھو x = 10\nکہو x")
        self.assertEqual(lines, ["10"])
        self.assertEqual(env.global_env.get("x"), 10)

    def test_reassignment(self):
        lines, _ = run("رکھو x = 1\nx = 2\nکہو x")
        self.assertEqual(lines, ["2"])

    def test_compound_assignment(self):
        lines, _ = run("رکھو x = 10\nx += 5\nx -= 3\nx *= 2\nکہو x")
        self.assertEqual(lines, ["24"])

    def test_urdu_identifier(self):
        lines, env = run("رکھو نام = \"علی\"\nکہو نام")
        self.assertEqual(lines, ["علی"])
        self.assertEqual(env.global_env.get(fold_word("نام")), "علی")

    def test_assign_undeclared_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("x = 5")

    def test_read_undefined_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("کہو کوئی_نام_نہیں")

    def test_block_scoping(self):
        # A variable declared inside an if-block is local to that block.
        with self.assertRaises(ZabaanRuntimeError):
            run("اگر سچ { رکھو اندرونی = 1 }\nکہو اندرونی")

    def test_outer_mutation_from_block(self):
        lines, _ = run(
            "رکھو x = 1\n"
            "اگر سچ { x = 2 }\n"
            "کہو x\n"
        )
        self.assertEqual(lines, ["2"])


# ---------------------------------------------------------------------------
# Booleans & logic
# ---------------------------------------------------------------------------
class LogicTests(unittest.TestCase):
    def test_boolean_literals(self):
        self.assertEqual(run("کہو سچ")[0], ["سچ"])
        self.assertEqual(run("کہو جھوٹ")[0], ["جھوٹ"])

    def test_not(self):
        self.assertEqual(run("کہو نہیں سچ")[0], ["جھوٹ"])
        self.assertEqual(run("کہو نہیں 0")[0], ["سچ"])
        self.assertEqual(run('کہو نہیں ""')[0], ["سچ"])

    def test_comparisons(self):
        self.assertEqual(run("کہو 3 < 5")[0], ["سچ"])
        self.assertEqual(run("کہو 5 >= 5")[0], ["سچ"])
        self.assertEqual(run("کہو 2 == 3")[0], ["جھوٹ"])
        self.assertEqual(run("کہو 2 != 3")[0], ["سچ"])

    def test_strict_bool_equality(self):
        # In Zabān, True is not equal to 1.
        self.assertEqual(run("کہو 1 == سچ")[0], ["جھوٹ"])
        self.assertEqual(run("کہو 0 == جھوٹ")[0], ["جھوٹ"])
        self.assertEqual(run("کہو سچ == سچ")[0], ["سچ"])

    def test_logic_returns_values(self):
        self.assertEqual(run("کہو 0 یا 7")[0], ["7"])
        self.assertEqual(run("کہو 3 اور 9")[0], ["9"])
        self.assertEqual(run("کہو جھوٹ اور 9")[0], ["جھوٹ"])

    def test_short_circuit(self):
        lines, _ = run(
            "رکھو x = 0\n"
            "رکھو y = سچ یا (x = 5)\n"
            "کہو x\n"
        )
        self.assertEqual(lines, ["0"])

    def test_mixed_comparison_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run('کہو 2 < "x"')


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------
class ControlFlowTests(unittest.TestCase):
    def test_if_else(self):
        self.assertEqual(run("اگر سچ { کہو \"ہاں\" } ورنہ { کہو \"نہیں\" }")[0], ["ہاں"])
        self.assertEqual(run("اگر جھوٹ { کہو \"ہاں\" } ورنہ { کہو \"نہیں\" }")[0], ["نہیں"])

    def test_elif_chain(self):
        code = (
            "رکھو n = 72\n"
            "اگر n >= 80 { کہو \"A\" }\n"
            "ورنہ اگر n >= 60 { کہو \"B\" }\n"
            "ورنہ { کہو \"C\" }\n"
        )
        self.assertEqual(run(code)[0], ["B"])

    def test_else_on_its_own_line(self):
        code = (
            "اگر جھوٹ {\n"
            "  کہو \"ہاں\"\n"
            "}\n"
            "ورنہ {\n"
            "  کہو \"نہیں\"\n"
            "}\n"
        )
        self.assertEqual(run(code)[0], ["نہیں"])

    def test_else_if_on_next_line(self):
        code = (
            "رکھو n = 30\n"
            "اگر n > 100 {\n"
            "  کہو \"بڑا\"\n"
            "}\n"
            "ورنہ اگر n > 20 {\n"
            "  کہو \"درمیانہ\"\n"
            "}\n"
            "ورنہ {\n"
            "  کہو \"چھوٹا\"\n"
            "}\n"
        )
        self.assertEqual(run(code)[0], ["درمیانہ"])

    def test_while_loop(self):
        code = "رکھو i = 3\nجب i > 0 { کہو i\ni -= 1 }\n"
        self.assertEqual(run(code)[0], ["3", "2", "1"])

    def test_break(self):
        code = "ہر i میں 1..10 { اگر i == 4 { توڑو }\nکہو i }\n"
        self.assertEqual(run(code)[0], ["1", "2", "3"])

    def test_continue(self):
        code = "ہر i میں 1..5 { اگر i == 3 { چھوڑو }\nکہو i }\n"
        self.assertEqual(run(code)[0], ["1", "2", "4", "5"])

    def test_break_outside_loop_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("توڑو")

    def test_continue_outside_loop_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("چھوڑو")


# ---------------------------------------------------------------------------
# For loops & ranges
# ---------------------------------------------------------------------------
class ForLoopTests(unittest.TestCase):
    def test_for_over_list(self):
        lines, _ = run("ہر x میں [1, 2, 3] { کہو x }")
        self.assertEqual(lines, ["1", "2", "3"])

    def test_for_over_string(self):
        lines, _ = run('ہر c میں "abc" { کہو c }')
        self.assertEqual(lines, ["a", "b", "c"])

    def test_for_over_number_counts(self):
        lines, _ = run("ہر i میں 3 { کہو i }")
        self.assertEqual(lines, ["0", "1", "2"])

    def test_inclusive_range_operator(self):
        self.assertEqual(run("کہو 1..5")[0], ["[1, 2, 3, 4, 5]"])

    def test_range_builtin_exclusive(self):
        self.assertEqual(run("کہو حد(1, 5)")[0], ["[1, 2, 3, 4]"])
        self.assertEqual(run("کہو حد(3)")[0], ["[0, 1, 2]"])

    def test_membership(self):
        self.assertEqual(run("کہو 2 میں [1, 2, 3]")[0], ["سچ"])
        self.assertEqual(run('کہو "ز" میں "زبان"')[0], ["سچ"])
        self.assertEqual(run("کہو 9 میں [1, 2]")[0], ["جھوٹ"])


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------
class FunctionTests(unittest.TestCase):
    def test_function_call_and_return(self):
        code = "فنکشن جمع(a, b) { واپس a + b }\nکہو جمع(3, 4)\n"
        self.assertEqual(run(code)[0], ["7"])

    def test_function_without_return_is_null(self):
        code = "فنکشن خاموش() { کہو \"ہائے\" }\nرکھو r = خاموش()\nکہو r\n"
        lines, _ = run(code)
        self.assertEqual(lines, ["ہائے", "خالی"])

    def test_recursion(self):
        code = (
            "فنکشن fib(n) {\n"
            "  اگر n < 2 { واپس n }\n"
            "  واپس fib(n - 1) + fib(n - 2)\n"
            "}\n"
            "کہو fib(10)\n"
        )
        self.assertEqual(run(code)[0], ["55"])

    def test_closure_mutable_state(self):
        code = (
            "فنکشن کاؤنٹر_بناؤ() {\n"
            "  رکھو x = 0\n"
            "  فنکشن اضافہ() { x += 1\nواپس x }\n"
            "  واپس اضافہ\n"
            "}\n"
            "رکھو c = کاؤنٹر_بناؤ()\n"
            "کہو c()\n"
            "کہو c()\n"
            "کہو c()\n"
        )
        self.assertEqual(run(code)[0], ["1", "2", "3"])

    def test_wrong_arity_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("فنکشن f(a) {}\nf()")

    def test_return_outside_function_is_error(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("واپس 5")

    def test_function_is_first_class_value(self):
        code = (
            "فنکشن مربع(n) { واپس n * n }\n"
            "رکھو g = مربع\n"
            "کہو g(6)\n"
        )
        self.assertEqual(run(code)[0], ["36"])


# ---------------------------------------------------------------------------
# Lists & builtins
# ---------------------------------------------------------------------------
class ListBuiltinTests(unittest.TestCase):
    def test_list_literal_and_index(self):
        lines, _ = run("رکھو l = [10, 20, 30]\nکہو l[0]\nکہو l[-1]")
        self.assertEqual(lines, ["10", "30"])

    def test_list_index_assignment(self):
        lines, _ = run("رکھو l = [1, 2, 3]\nl[1] = 99\nکہو l")
        self.assertEqual(lines, ["[1, 99, 3]"])

    def test_append_and_pop(self):
        code = "رکھو l = [1]\nشامل(l, 2)\nشامل(l, 3)\nکہو l\nکہو نکالو(l)\nکہو l\n"
        self.assertEqual(run(code)[0], ["[1, 2, 3]", "3", "[1, 2]"])

    def test_list_methods(self):
        code = "رکھو l = [3, 1, 2]\nl.ترتیب()\nکہو l\nl.الٹ()\nکہو l\n"
        self.assertEqual(run(code)[0], ["[1, 2, 3]", "[3, 2, 1]"])

    def test_nested_lists(self):
        code = "رکھو m = [[1, 2], [3, 4]]\nکہو m[1][0]\n"
        self.assertEqual(run(code)[0], ["3"])

    def test_join_split_roundtrip(self):
        code = (
            "رکھو حصے = \"a,b,c\".ٹکڑے(\",\")\n"
            "کہو جوڑو(حصے, \"-\")\n"
        )
        self.assertEqual(run(code)[0], ["a-b-c"])

    def test_math_builtins(self):
        self.assertEqual(run("کہو مطلق(-5)")[0], ["5"])
        self.assertEqual(run("کہو گول(3.7)")[0], ["4"])
        self.assertEqual(run("کہو فرش(3.9)")[0], ["3"])
        self.assertEqual(run("کہو چھت(3.1)")[0], ["4"])
        self.assertEqual(run("کہو زیادہ(3, 9, 2)")[0], ["9"])
        self.assertEqual(run("کہو کم(3, 9, 2)")[0], ["2"])
        self.assertEqual(run("کہو طاقت(2, 10)")[0], ["1024"])

    def test_type_builtin(self):
        lines, _ = run('کہو قسم(1)\nکہو قسم("متن")\nکہو قسم([])\nکہو قسم(سچ)')
        self.assertEqual(lines, ["عدد", "متن", "فہرست", "منطقی"])

    def test_random_in_bounds(self):
        for _ in range(20):
            lines, _ = run("کہو رینڈم(1, 10)")
            value = int(lines[0])
            self.assertTrue(1 <= value <= 10)

    def test_index_out_of_range(self):
        with self.assertRaises(ZabaanRuntimeError):
            run("رکھو l = [1]\nکہو l[5]")

    def test_index_non_list(self):
        with self.assertRaises(ZabaanRuntimeError):
            run('کہو "abc"[10]')


# ---------------------------------------------------------------------------
# Parser / lexer errors
# ---------------------------------------------------------------------------
class ErrorTests(unittest.TestCase):
    def test_unclosed_brace_reports_line(self):
        with self.assertRaises(ZabaanParseError) as cm:
            run("اگر سچ {\nکہو 1\n")
        self.assertEqual(cm.exception.line, 1)

    def test_missing_paren(self):
        with self.assertRaises(ZabaanParseError):
            run("کہو جمع(1, 2")

    def test_unexpected_character(self):
        with self.assertRaises(ZabaanLexError):
            run("کہو @")

    def test_statement_separator_required(self):
        with self.assertRaises(ZabaanParseError):
            run("رکھو x = 1 رکھو y = 2")


# ---------------------------------------------------------------------------
# Examples end-to-end
# ---------------------------------------------------------------------------
class ExamplesTests(unittest.TestCase):
    def test_all_example_files_present(self):
        files = sorted(p.name for p in EXAMPLES.glob("*.zb"))
        self.assertGreaterEqual(len(files), 9)

    def test_01_hello(self):
        lines, _, _ = run_example("01_hello.zb")
        self.assertTrue(any("خوش آمدید" in x for x in lines))
        self.assertIn("1 + 2 * 3 = 7", lines)

    def test_02_variables(self):
        lines, _, _ = run_example("02_variables.zb")
        joined = "\n".join(lines)
        for expected in ["42", "15", "26", "123", "اردو زبان"]:
            self.assertIn(expected, joined)

    def test_03_control_flow(self):
        lines, _, _ = run_example("03_control_flow.zb")
        self.assertIn("گریڈ: B", lines)
        # The final loop prints "شمار: i"; continue skips 3, break stops at 8.
        shumar = [x for x in lines if x.startswith("شمار:")]
        self.assertEqual(
            shumar,
            ["شمار: 1", "شمار: 2", "شمار: 4", "شمار: 5",
             "شمار: 6", "شمار: 7"],
        )

    def test_04_functions(self):
        lines, _, _ = run_example("04_functions.zb")
        joined = "\n".join(lines)
        self.assertIn("120", joined)
        self.assertIn("42", joined)
        self.assertIn("خالی", joined)

    def test_05_lists_strings(self):
        lines, _, _ = run_example("05_lists_strings.zb")
        joined = "\n".join(lines)
        for expected in [
            "[10, 25, 30, 40]",
            "[1, 2, 3]",
            "[3, 2, 1]",
            "اردو زبان زندہ باد",
        ]:
            self.assertIn(expected, joined)

    def test_06_fizzbuzz(self):
        lines, _, _ = run_example("06_fizzbuzz.zb")
        self.assertEqual(len(lines), 30)
        self.assertEqual(lines[2], "فز")       # 3
        self.assertEqual(lines[4], "بز")       # 5
        self.assertEqual(lines[14], "فزبز")    # 15
        self.assertEqual(lines[29], "فزبز")    # 30

    def test_07_quiz_all_correct(self):
        answers = ["1", "2", "2", "2", "3"]
        lines, _, inp = run_example("07_quiz.zb", answers)
        self.assertEqual(inp.calls, 5)
        self.assertTrue(any("5 / 5" in x for x in lines))

    def test_07_quiz_wrong_answers_score(self):
        answers = ["3", "1", "1", "1", "1"]  # all wrong
        lines, _, _ = run_example("07_quiz.zb", answers)
        self.assertTrue(any("0 / 5" in x for x in lines))

    def test_08_number_game(self):
        answers = [str(i) for i in range(1, 101)]
        lines, _, inp = run_example("08_number_game.zb", answers)
        joined = "\n".join(lines)
        self.assertIn("شاباش", joined)
        self.assertIn("کھیل ختم", joined)
        self.assertLessEqual(inp.calls, 100)

    def test_09_roman(self):
        lines, _, _ = run_example("09_roman_urdu.zb")
        joined = "\n".join(lines)
        self.assertIn("55", joined)
        self.assertIn("Total bara hai", joined)
        self.assertIn("Sab kuch theek hai!", joined)


# ---------------------------------------------------------------------------
# CLI / packaging
# ---------------------------------------------------------------------------
class CliTests(unittest.TestCase):
    def _run_cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, "-m", "zaban", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            input=input_text,
            timeout=30,
        )

    def test_version(self):
        result = self._run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Zabān", result.stdout)

    def test_run_file(self):
        result = self._run_cli(str(EXAMPLES / "01_hello.zb"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("خوش آمدید", result.stdout)

    def test_dash_c(self):
        result = self._run_cli("-c", 'کہو 2 + 2')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4", result.stdout)

    def test_stdin_pipe(self):
        result = self._run_cli(input_text='کہو "پائپ"\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("پائپ", result.stdout)

    def test_error_exit_code(self):
        result = self._run_cli("-c", "کہو یقیناً_غیر_معروف")
        self.assertEqual(result.returncode, 1)
        self.assertIn("غلطی", result.stderr)

    def test_missing_file(self):
        result = self._run_cli("does_not_exist.zb")
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
