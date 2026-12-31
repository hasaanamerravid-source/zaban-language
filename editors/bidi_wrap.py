#!/usr/bin/env python3
"""Wrap Urdu code words with Unicode bidi isolates (LRI/PDI).

Mixed Urdu + Latin code gets visually scrambled in LTR code views (GitHub,
plain editors).  Wrapping each Urdu word in U+2066 … U+2069 (Left-to-Right
Isolate … Pop Directional Isolate) preserves the logical source order in the
browser while remaining invisible in editors.  The Zabān lexer ignores these
control characters, so the code runs identically.

Run:  python3 editors/bidi_wrap.py
Idempotent: existing isolates are removed before re-wrapping.
"""

from __future__ import annotations

from pathlib import Path

LRI = "\u2066"
PDI = "\u2069"
CONTROLS = "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
QUOTE_CLOSE = {'"': '"', "'": "'", "“": "”", "‘": "’"}


def is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch in ("_", "\u200c", "\u200d")


def has_urdu_letter(word: str) -> bool:
    return any(
        0x0600 <= ord(ch) <= 0x06FF and ch.isalpha()
        for ch in word
    )


def wrap_code(text: str) -> str:
    for c in CONTROLS:
        text = text.replace(c, "")

    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]

        # line comments — verbatim
        if ch == "#" or (ch == "/" and i + 1 < n and text[i + 1] == "/"):
            j = text.find("\n", i)
            j = n if j == -1 else j
            out.append(text[i:j])
            i = j
            continue

        # block comments — verbatim
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append(text[i:j])
            i = j
            continue

        # strings — verbatim
        if ch in QUOTE_CLOSE:
            close = QUOTE_CLOSE[ch]
            j = i + 1
            while j < n:
                cj = text[j]
                if cj == "\\" and close in ('"', "'") and j + 1 < n:
                    j += 2
                    continue
                if cj == close:
                    j += 1
                    break
                if cj == "\n":
                    break
                j += 1
            out.append(text[i:j])
            i = j
            continue

        # word runs: wrap only those containing an Urdu letter
        if is_word_char(ch):
            j = i
            while j < n and is_word_char(text[j]):
                j += 1
            word = text[i:j]
            out.append(LRI + word + PDI if has_urdu_letter(word) else word)
            i = j
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def wrap_markdown(text: str) -> str:
    lines = text.splitlines(keepends=True)
    inside = False
    out: list[str] = []
    for line in lines:
        if line.startswith("```"):
            inside = not inside
            out.append(line)
            continue
        out.append(wrap_code(line) if inside else line)
    return "".join(out)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    count = 0
    for path in sorted((root / "examples").glob("*.zb")):
        src = path.read_text(encoding="utf-8")
        wrapped = wrap_code(src)
        if wrapped != src:
            path.write_text(wrapped, encoding="utf-8")
            count += 1
            print("wrapped", path.relative_to(root))
    readme = root / "README.md"
    src = readme.read_text(encoding="utf-8")
    wrapped = wrap_markdown(src)
    if wrapped != src:
        readme.write_text(wrapped, encoding="utf-8")
        print("wrapped README code blocks")
        count += 1
    print("total files updated:", count)


if __name__ == "__main__":
    main()
