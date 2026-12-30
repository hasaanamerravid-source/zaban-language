"""Urdu / Unicode text helpers.

Urdu is typed with several visually-identical Unicode variants depending
on the keyboard (ہ vs ه, ی vs ي, with or without harakat/diacritics,
tatweel, zero-width joiners...).  To make the language robust to all of
them, every keyword and identifier is passed through :func:`fold_word`
before it is compared or stored.
"""

from __future__ import annotations

import unicodedata

# Variant folds.  We only fold forms that are the *same letter* in common
# Urdu usage; we deliberately do NOT fold ے (U+06D2, "e") onto ی (U+06CC,
# "i") because those are different vowels.
_FOLD_TABLE = {
    "\u06C1": "\u0647",  # ہ HEH GOAL  -> ه ARABIC HEH
    "\u06D5": "\u0647",  # ە AE         -> ه
    "\u06CC": "\u064A",  # ی URDU YEH   -> ي ARABIC YEH
    "\u0649": "\u064A",  # ى ALEF MAQSURA -> ي
}

# Characters that carry no meaning for code matching:
#   - Arabic harakat / diacritics U+064B..U+0652
#   - superscript alef U+0670
#   - tatweel / kashida U+0640 (the stretching line)
#   - zero-width non-joiner / joiner / space
_DROP = {0x0640, 0x0670, 0x200B, 0x200C, 0x200D, 0xFEFF}


def fold_word(word: str) -> str:
    """Canonicalize an Urdu/ASCII word for keyword and identifier matching."""
    word = unicodedata.normalize("NFKC", word)
    out_chars: list[str] = []
    for ch in word:
        code = ord(ch)
        if code in _DROP:
            continue
        if 0x064B <= code <= 0x0652:  # harakat
            continue
        out_chars.append(_FOLD_TABLE.get(ch, ch))
    return "".join(out_chars)


def digit_value(ch: str) -> int | None:
    """Return the numeric value of an ASCII or Urdu digit, else None."""
    if "0" <= ch <= "9":
        return ord(ch) - ord("0")
    code = ord(ch)
    if 0x0660 <= code <= 0x0669:  # Arabic-Indic ٠..٩
        return code - 0x0660
    if 0x06F0 <= code <= 0x06F9:  # Extended Arabic-Indic ۰..۹ (Urdu)
        return code - 0x06F0
    return None


def is_urdu_decimal(ch: str) -> bool:
    """The Urdu decimal separator ٫ (U+066B)."""
    return ch == "\u066B"


def format_number(value) -> str:
    """Format an int/float the way Zabān displays it.

    Integral floats are printed without a trailing ``.0`` so that
    ``4.0`` shows as ``4`` in output.
    """
    if isinstance(value, bool):
        return "سچ" if value else "جھوٹ"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != value:  # NaN
            return "NaN"
        if value in (float("inf"), float("-inf")):
            return str(value)
        if value.is_integer():
            return str(int(value))
        # Trim floating point noise but keep precision readable.
        text = f"{value:.12g}"
        return text
    return str(value)
