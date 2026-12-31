"""Code translator for زبان (Zabān) ↔ English / Roman-Urdu.

This is *not* a natural-language translator: it converts the language's
reserved vocabulary (and, optionally, its built-in function names, numerals
and punctuation) between three spellings:

* ``ur``    — Urdu script (``اگر``, ``کہو``, ``فنکشن`` …)
* ``en``    — English keywords (``if``, ``print``, ``function`` …)
* ``roman`` — Roman Urdu (``agar``, ``kaho``, ``fn`` …)

The transform is a single source scan that is aware of strings and comments,
so it only rewrites *code* words — never text inside a string literal or a
comment.  Whole-word matching means identifiers that merely contain a keyword
are left alone.

Public API::

    from zaban.translator import translate, auto_target
    urdu_code = translate(english_code, to="ur")
    english   = translate(urdu_code, to="en")
"""

from __future__ import annotations

from .errors import ZabaanRuntimeError
from .lexer import KEYWORDS, _RAW_KEYWORDS
from .tokens import TT
from .builtins import SPECS
from .urdu import digit_value, fold_word

URDU_DIGITS = "۰۱۲۳۴۵۶۷۸۹"  # U+06F0 .. U+06F9

# ---------------------------------------------------------------------------
# Canonical keyword spellings for each target
# ---------------------------------------------------------------------------
URDU_KW: dict[str, str] = {
    TT.IF: "اگر",
    TT.ELSE: "ورنہ",
    TT.WHILE: "جب",
    TT.FOR: "ہر",
    TT.IN: "میں",
    TT.PRINT: "کہو",
    TT.LET: "رکھو",
    TT.FUNC: "فنکشن",
    TT.RETURN: "واپس",
    TT.TRUE: "سچ",
    TT.FALSE: "جھوٹ",
    TT.NULL: "خالی",
    TT.AND: "اور",
    TT.OR: "یا",
    TT.NOT: "نہیں",
    TT.BREAK: "توڑو",
    TT.CONTINUE: "چھوڑو",
    TT.IMPORT: "درآمد",
    TT.AS: "بطور",
    TT.TRY: "کوشش",
    TT.CATCH: "پکڑو",
    TT.FINALLY: "آخرکار",
    TT.CLASS: "کلاس",
    TT.ELIF: "ورنہ_اگر",
    TT.MATCH: "ملائیں",
    TT.CASE: "صورت",
}

EN_KW: dict[str, str] = {
    TT.IF: "if",
    TT.ELSE: "else",
    TT.WHILE: "while",
    TT.FOR: "for",
    TT.IN: "in",
    TT.PRINT: "print",
    TT.LET: "let",
    TT.FUNC: "function",
    TT.RETURN: "return",
    TT.TRUE: "true",
    TT.FALSE: "false",
    TT.NULL: "null",
    TT.AND: "and",
    TT.OR: "or",
    TT.NOT: "not",
    TT.BREAK: "break",
    TT.CONTINUE: "continue",
    TT.IMPORT: "import",
    TT.AS: "as",
    TT.TRY: "try",
    TT.CATCH: "catch",
    TT.FINALLY: "finally",
    TT.CLASS: "class",
    TT.ELIF: "elif",
    TT.MATCH: "match",
    TT.CASE: "case",
}

ROMAN_KW: dict[str, str] = {
    TT.IF: "agar",
    TT.ELSE: "warna",
    TT.WHILE: "jab",
    TT.FOR: "har",
    TT.IN: "mein",
    TT.PRINT: "kaho",
    TT.LET: "rakho",
    TT.FUNC: "fn",
    TT.RETURN: "wapis",
    TT.TRUE: "sach",
    TT.FALSE: "jhoot",
    TT.NULL: "khali",
    TT.AND: "aur",
    TT.OR: "ya",
    TT.NOT: "nahi",
    TT.BREAK: "toro",
    TT.CONTINUE: "chhodo",
    TT.IMPORT: "import",
    TT.AS: "as",
    TT.TRY: "try",
    TT.CATCH: "catch",
    TT.FINALLY: "finally",
    TT.CLASS: "class",
    TT.ELIF: "elif",
    TT.MATCH: "match",
    TT.CASE: "case",
}

_KW_TARGETS = {"ur": URDU_KW, "en": EN_KW, "roman": ROMAN_KW}

# ---------------------------------------------------------------------------
# Built-in name mapping
# ---------------------------------------------------------------------------
# Any alias (folded) -> folded canonical Urdu name.
_ALIAS_TO_CANON: dict[str, str] = {}
# folded canonical Urdu -> English spelling.
_EN_BUILTIN: dict[str, str] = {
    "پوچھو": "input",
    "لمبائی": "len",
    "قسم": "type",
    "متن": "str",
    "عدد": "num",
    "شامل": "append",
    "نکالو": "pop",
    "حد": "range",
    "جوڑو": "join",
    "ٹکڑے": "split",
    "بدلو": "replace",
    "اوپری": "upper",
    "نیچے": "lower",
    "ٹرم": "strip",
    "مطلق": "abs",
    "گول": "round",
    "فرش": "floor",
    "چھت": "ceil",
    "طاقت": "pow",
    "زیادہ": "max",
    "کم": "min",
    "رینڈم": "random",
    "موجود": "contains",
    "چابیاں": "keys",
    "اقدار": "values",
    "جوڑے": "items",
    "حذف": "delete",
    "ضم": "merge",
    "پھینکو": "throw",
}
# Key the English map by the same folded form used for lookups.
_EN_BUILTIN = {fold_word(k): v for k, v in _EN_BUILTIN.items()}

# folded canonical Urdu -> Roman spelling (first ASCII alias after Urdu).
_ROMAN_BUILTIN: dict[str, str] = {}
_URDU_CANON: dict[str, str] = {}

for _names, _arity, _fn in SPECS:
    canonical = _names[0]
    canon_f = fold_word(canonical)
    _URDU_CANON[canon_f] = canonical
    for _n in _names:
        _ALIAS_TO_CANON[fold_word(_n)] = canon_f
    roman = next((n for n in _names[1:] if n.isascii()), None)
    if roman is None:
        roman = _EN_BUILTIN.get(canon_f, canonical)
    _ROMAN_BUILTIN[canon_f] = roman


# ---------------------------------------------------------------------------
# Punctuation / digit conversion
# ---------------------------------------------------------------------------
_PUNCT: dict[str, dict[str, str]] = {
    "en": {
        "،": ",",
        "؛": ";",
        "۔": ";",
        "٪": "%",
        "٫": ".",
    },
    "roman": {
        "،": ",",
        "؛": ";",
        "۔": ";",
        "٪": "%",
        "٫": ".",
    },
    "ur": {
        ",": "،",
        ";": "؛",
        "%": "٪",
    },
}

_QUOTE_CLOSE = {'"': '"', "'": "'", "“": "”", "‘": "’"}


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch in ("_", "\u200c", "\u200d")


def _is_urdu_char(ch: str) -> bool:
    return "\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f"


def _digit_for(ch: str, target: str) -> str | None:
    value = digit_value(ch)
    if value is None:
        return None
    if target == "ur":
        return URDU_DIGITS[value]
    return str(value)


def normalize_target(to: str | None) -> str:
    if not to:
        return "auto"
    t = str(to).strip().lower()
    if t in ("ur", "urdu", "اردو", "اردو میں", "urdu-script", "urdu_script"):
        return "ur"
    if t in ("en", "english", "انگریزی", "انگریزی میں", "eng"):
        return "en"
    if t in ("roman", "roman-urdu", "roman urdu", "رومن", "رومن اردو", "rom"):
        return "roman"
    if t in ("auto", "خودکار", ""):
        return "auto"
    raise ZabaanRuntimeError(
        f"نامعلوم ترجمے کی سمت: «{to}»",
        f"Unknown translation target {to!r}; use 'ur', 'en', 'roman' or 'auto'.",
    )


def auto_target(source: str) -> str:
    """Pick the destination script from the source's *keyword* script."""
    urdu_hits = 0
    latin_hits = 0
    i, n = 0, len(source)
    while i < n:
        ch = source[i]
        if ch in _QUOTE_CLOSE:
            close = _QUOTE_CLOSE[ch]
            i += 1
            while i < n and source[i] != close:
                if source[i] == "\\" and close in ('"', "'"):
                    i += 2
                    continue
                i += 1
            i += 1
            continue
        if ch == "#" or (ch == "/" and i + 1 < n and source[i + 1] == "/"):
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            j = source.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        if _is_word_char(ch):
            j = i
            while j < n and _is_word_char(source[j]):
                j += 1
            word = source[i:j]
            folded = fold_word(word)
            is_kw = folded in KEYWORDS or folded in _ALIAS_TO_CANON
            if is_kw:
                if any(_is_urdu_char(c) for c in word):
                    urdu_hits += 1
                elif word.isascii():
                    latin_hits += 1
            i = j
            continue
        i += 1
    return "en" if urdu_hits > latin_hits else "ur"


def translate_word(word: str, target: str, include_builtins: bool = True) -> str | None:
    """Translate a single code word, or return None if it should stay."""
    folded = fold_word(word)

    tt = KEYWORDS.get(folded)
    if tt is not None:
        return _KW_TARGETS[target][tt]

    if include_builtins:
        canon_f = _ALIAS_TO_CANON.get(folded)
        if canon_f is not None:
            if target == "ur":
                return _URDU_CANON[canon_f]
            if target == "en":
                return _EN_BUILTIN.get(canon_f, _URDU_CANON[canon_f])
            return _ROMAN_BUILTIN.get(canon_f, _URDU_CANON[canon_f])

    return None


def translate(
    source: str,
    to: str = "auto",
    include_builtins: bool = True,
    convert_punctuation: bool = True,
    convert_digits: bool = True,
) -> str:
    """Translate Zabān source between Urdu / English / Roman spellings.

    Parameters
    ----------
    source:
        The source code.
    to:
        ``"ur"``, ``"en"``, ``"roman"`` or ``"auto"`` (default).  ``auto``
        translates Urdu-script code to English and Latin-script code to Urdu.
    include_builtins:
        Also translate built-in function names (``len`` ↔ ``لمبائی`` …).
    convert_punctuation:
        Convert Urdu/ASCII commas, semicolons and percent signs.
    convert_digits:
        Convert numeral runs to/from Urdu digits.
    """
    target = normalize_target(to)
    if target == "auto":
        target = auto_target(source)

    punct_map = _PUNCT.get(target, {})
    out: list[str] = []
    i, n = 0, len(source)

    while i < n:
        ch = source[i]

        # ---- line comment: copy verbatim ----
        if ch == "#" or (ch == "/" and i + 1 < n and source[i + 1] == "/"):
            j = source.find("\n", i)
            j = n if j == -1 else j
            out.append(source[i:j])
            i = j
            continue

        # ---- block comment: copy verbatim ----
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            j = source.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append(source[i:j])
            i = j
            continue

        # ---- string literal: copy verbatim (do not translate contents) ----
        if ch in _QUOTE_CLOSE:
            close = _QUOTE_CLOSE[ch]
            j = i + 1
            while j < n:
                cj = source[j]
                if cj == "\\" and close in ('"', "'") and j + 1 < n:
                    j += 2
                    continue
                if cj == close:
                    j += 1
                    break
                if cj == "\n":  # unterminated; let the lexer report it later
                    break
                j += 1
            out.append(source[i:j])
            i = j
            continue

        # ---- word (keyword / builtin / number / identifier) ----
        if _is_word_char(ch):
            j = i
            while j < n and _is_word_char(source[j]):
                j += 1
            word = source[i:j]

            if convert_digits and word and all(digit_value(c) is not None for c in word):
                out.append("".join(_digit_for(c, target) or c for c in word))
            else:
                # Member names (after '.') and dictionary keys (before ':')
                # refer to data/method names, NOT to built-ins — never rewrite
                # them, or `.قسم` on an error dict would become `.type`.
                prev = i - 1
                while prev >= 0 and source[prev].isspace():
                    prev -= 1
                nxt = j
                while nxt < n and source[nxt].isspace():
                    nxt += 1
                is_member = prev >= 0 and source[prev] == "."
                is_key = nxt < n and source[nxt] == ":"
                if is_member or is_key:
                    out.append(word)
                else:
                    replacement = translate_word(word, target, include_builtins)
                    out.append(replacement if replacement is not None else word)
            i = j
            continue

        # ---- punctuation / everything else ----
        if convert_punctuation and ch in punct_map:
            out.append(punct_map[ch])
        else:
            out.append(ch)
        i += 1

    return "".join(out)


# ---------------------------------------------------------------------------
# Tiny CLI:  python3 -m zaban.translator --to ur file.zb
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="zaban-translate",
        description="Translate Zabān code between Urdu, English and Roman Urdu.",
    )
    parser.add_argument("file", nargs="?", help="input .zb file (default: stdin)")
    parser.add_argument("--to", "-t", default="auto", choices=["ur", "en", "roman", "auto"])
    parser.add_argument("--output", "-o", help="write output to this file")
    parser.add_argument("--no-builtins", action="store_true", help="keywords only")
    parser.add_argument("--no-punctuation", action="store_true")
    parser.add_argument("--no-digits", action="store_true")
    args = parser.parse_args(argv)

    if args.file:
        source = open(args.file, encoding="utf-8").read()
    else:
        source = sys_stdin_read()

    result = translate(
        source,
        to=args.to,
        include_builtins=not args.no_builtins,
        convert_punctuation=not args.no_punctuation,
        convert_digits=not args.no_digits,
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(result)
    else:
        import sys

        sys.stdout.write(result)
    return 0


def sys_stdin_read() -> str:
    import sys

    return sys.stdin.read()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
