"""Command-line interface and interactive REPL for زبان (Zabān).

Usage::

    python3 -m zaban script.zb [args...]
    python3 -m zaban -c 'کہو "ہیلو"'
    python3 -m zaban                 # interactive REPL (TTY)
    echo 'کہو "ہیلو"' | python3 -m zaban   # piped stdin
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import __version__
from .errors import ZabaanError
from .interpreter import Interpreter
from .urdu import fold_word

BANNER = r"""
  ______        _          ____
 |___  /       | |        |  _ \
    / /  __ _  | |__  __ _| |_) | __ _  __ _ _ __
   / /  / _` | | '_ \/ _` |  _ < / _` |/ _` | '_ \
  / /__| (_| | | |_) | (_| | |_) | (_| | (_| | | | |
 /_____|\__,_| |_.__/ \__,_|____/ \__,_|\__,_|_| |_|

        ز ب ا ن   —   اردو پروگرامنگ زبان
        Zabān v{version}  ·  Urdu programming language
""".strip()

HELP = """
زبان (Zabān) — فوری رہنما / Quick reference
==========================================

کہو "ہیلو"                         print / say
رکھو نام = "علی"                    let / variable
نام = "سارا"                        دوبارہ تفویض / assignment

اگر عمر >= 18 {                    if
    کہو "بالغ"
} ورنہ {                            else
    کہو "نابالغ"
}

جب گنتی <= 5 {                     while
    کہو گنتی
    گنتی += 1
}

ہر نام میں ناموں {                  for-each  (میں = in)
    کہو نام
}

فنکشن جمع(a, b) {                  function
    واپس a + b                     return
}
کہو جمع(3, 4)

رکھو ل = [1, 2, 3]                 list
کہو ل[0]
شامل(ل, 4)                         append
کہو لمبائی(ل)                      length

کہو 1..5                           inclusive range -> [1,2,3,4,5]
کہو حد(1, 6)                       range() -> [1,2,3,4,5]

سچ / جھوٹ / خالی                   true / false / null
اور / یا / نہیں                    and / or / not
توڑو / چھوڑو                      break / continue

اردو رموز:  ، = comma   ؛ ۔ = statement end   ۰۱۲۳ = digits
ہر لفظ کا رومن اردو متبادل بھی ہے:  agar, warna, jab, har, mein,
kaho, rakho, fn, wapis, sach, jhoot, aur, ya, nahi ...

REPL commands:  مدد / help   ·   نیا / reset   ·   خروج / exit
""".strip()


# ---------------------------------------------------------------------------
# Bracket balance for multi-line REPL input (string/comment aware)
# ---------------------------------------------------------------------------
def _unclosed_depth(text: str) -> int:
    stack: list[str] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    opens = set("([{")
    i = 0
    n = len(text)
    quote: str | None = None
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'", "\u201c", "\u2018"):
            quote = ch
            i += 1
            continue
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch in opens:
            stack.append(ch)
        elif ch in pairs:
            if stack and stack[-1] == pairs[ch]:
                stack.pop()
            else:
                # mismatched closing bracket; let the parser report it
                return 0
        i += 1
    return len(stack)


# ---------------------------------------------------------------------------
# REPL
# ---------------------------------------------------------------------------
def _print_help() -> None:
    print(HELP)


def repl() -> int:
    interp = Interpreter()
    print(BANNER.format(version=__version__))
    print("ٹائپ کریں «مدد» برائے رہنما، «خروج» برائے خروج۔\n")

    buffer = ""
    while True:
        try:
            prompt = "زبان ❯ " if not buffer else "   … "
            line = input(prompt)
        except EOFError:
            print("\nخداحافظ! 👋")
            return 0
        except KeyboardInterrupt:
            print("\n(منسوخ — بفر صاف)")
            buffer = ""
            continue

        stripped = line.strip()

        # REPL commands only when not inside a multi-line block.
        if not buffer:
            if stripped in ("خروج", "exit", "quit", "نکلو"):
                print("خداحافظ! 👋")
                return 0
            if stripped in ("مدد", "help", "?", "ہیلپ"):
                _print_help()
                continue
            if stripped in ("نیا", "reset", "صاف", "clear"):
                interp = Interpreter()
                print("نیا ماحول شروع ہو گیا (متغیرات صاف)۔")
                continue
            if stripped == "":
                continue

        buffer += line + "\n"

        if _unclosed_depth(buffer) > 0:
            continue

        # Balanced — execute the accumulated chunk.
        source = buffer
        buffer = ""
        try:
            interp.run(source)
        except ZabaanError as err:
            print(str(err), file=sys.stderr)
        except Exception as err:  # defensive: never kill the REPL
            print(f"غیر متوقع داخلی غلطی: {err!r}", file=sys.stderr)


# ---------------------------------------------------------------------------
# File / command execution
# ---------------------------------------------------------------------------
def _define_argv(interp: Interpreter, argv: list[str]) -> None:
    interp.global_env.define(fold_word("دلائل"), list(argv))
    interp.global_env.define("args", list(argv))


def run_file(path: str, script_args: list[str]) -> int:
    p = Path(path)
    if not p.exists():
        print(f"غلطی: فائل نہیں ملی: {path}", file=sys.stderr)
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1
    try:
        source = p.read_text(encoding="utf-8")
    except OSError as err:
        print(f"فائل پڑھنے میں ناکامی: {err}", file=sys.stderr)
        return 1

    interp = Interpreter()
    interp.current_file = str(p.resolve())
    _define_argv(interp, script_args)
    try:
        interp.run(source)
    except ZabaanError as err:
        print(str(err), file=sys.stderr)
        return 1
    return 0


def check_file(path: str) -> int:
    """Parse-only check used by editors / CI. Prints OK or the error."""
    from .parser import parse_source

    p = Path(path)
    if not p.exists():
        print(f"فائل نہیں ملی: {path}", file=sys.stderr)
        return 1
    try:
        parse_source(p.read_text(encoding="utf-8"))
    except ZabaanError as err:
        print(str(err), file=sys.stderr)
        return 1
    print(f"ٹھیک ہے: {path}")
    return 0


def run_command(code: str, script_args: list[str]) -> int:
    interp = Interpreter()
    _define_argv(interp, script_args)
    try:
        interp.run(code)
    except ZabaanError as err:
        print(str(err), file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        if sys.stdin.isatty():
            return repl()
        # Piped / redirected source.
        source = sys.stdin.read()
        if not source.strip():
            print(BANNER.format(version=__version__))
            print("استعمال: python3 -m zaban <file.zb>  —  مدد کے لیے --help")
            return 0
        interp = Interpreter()
        try:
            interp.run(source)
        except ZabaanError as err:
            print(str(err), file=sys.stderr)
            return 1
        return 0

    # Help / version flags.
    if args[0] in ("-h", "--help", "مدد"):
        print(BANNER.format(version=__version__))
        print()
        _print_help()
        print(
            "\nUsage:\n"
            "  python3 -m zaban <file.zb> [script args...]\n"
            "  python3 -m zaban -c '<code>'\n"
            "  python3 -m zaban                 # REPL\n"
        )
        return 0
    if args[0] in ("--version", "-v"):
        print(f"زبان Zabān v{__version__}")
        return 0

    # Language server mode (also available as the zaban-lsp command).
    if args[0] == "--lsp":
        from .lsp import main as lsp_main

        return lsp_main()

    # Parse-only check: zaban --check file.zb
    if args[0] == "--check":
        if len(args) < 2:
            print("غلطی: --check کے بعد فائل کا نام درکار ہے", file=sys.stderr)
            return 2
        return check_file(args[1])

    # Code translation: zaban translate --to ur|en|roman file.zb
    if args[0] == "translate":
        from .translator import main as translate_main

        return translate_main(args[1:])

    # -c / --command
    if args[0] in ("-c", "--command"):
        if len(args) < 2:
            print("غلطی: -c کے بعد کوڈ درکار ہے", file=sys.stderr)
            return 2
        return run_command(args[1], args[2:])

    # Optional leading `--`
    if args[0] == "--":
        args = args[1:]

    # First positional argument is the script file; the rest are its args.
    script = args[0]
    script_args = args[1:]
    return run_file(script, script_args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
