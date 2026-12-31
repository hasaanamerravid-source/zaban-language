"""Lexer (tokenizer) for زبان (Zabān).

The lexer is Unicode-first:

* Urdu-script keywords and Roman-Urdu / English aliases.
* Urdu identifiers (متغیر کے نام) and Urdu numerals (۰۱۲۳...).
* Urdu punctuation: ``،`` (U+060C) as comma, ``؛`` (U+061B) and
  ``۔`` (U+06D4) as statement terminators, ``٪`` (U+066A) as percent.
* Newlines are emitted as ``NEWLINE`` tokens except inside unmatched
  ``( )`` / ``[ ]`` where they are treated as ordinary whitespace, so
  multi-line calls and lists just work.
"""

from __future__ import annotations

from .errors import ZabaanLexError
from .tokens import TT, Token
from .urdu import digit_value, fold_word, is_urdu_decimal


# ---------------------------------------------------------------------------
# Keyword table.  Keys are folded at import time, so the exact Urdu code
# points used here do not need to match the user's keyboard variants.
# ---------------------------------------------------------------------------
_RAW_KEYWORDS: dict[str, str] = {
    # Urdu script
    "اگر": TT.IF,
    "ورنہ": TT.ELSE,
    "جب": TT.WHILE,
    "ہر": TT.FOR,
    "میں": TT.IN,
    "کہو": TT.PRINT,
    "لکھو": TT.PRINT,
    "رکھو": TT.LET,
    "بناؤ": TT.LET,
    "فنکشن": TT.FUNC,
    "کام": TT.FUNC,
    "واپس": TT.RETURN,
    "سچ": TT.TRUE,
    "جھوٹ": TT.FALSE,
    "خالی": TT.NULL,
    "اور": TT.AND,
    "یا": TT.OR,
    "نہیں": TT.NOT,
    "توڑو": TT.BREAK,
    "روکو": TT.BREAK,
    "چھوڑو": TT.CONTINUE,
    "اگلا": TT.CONTINUE,
    # Roman Urdu
    "agar": TT.IF,
    "warna": TT.ELSE,
    "jab": TT.WHILE,
    "har": TT.FOR,
    "mein": TT.IN,
    "men": TT.IN,
    "in": TT.IN,
    # Plain English control words (the rest already have English aliases)
    "if": TT.IF,
    "else": TT.ELSE,
    "while": TT.WHILE,
    "for": TT.FOR,
    "kaho": TT.PRINT,
    "likho": TT.PRINT,
    "bolo": TT.PRINT,
    "print": TT.PRINT,
    "rakho": TT.LET,
    "banao": TT.LET,
    "let": TT.LET,
    "var": TT.LET,
    "function": TT.FUNC,
    "fun": TT.FUNC,
    "fn": TT.FUNC,
    "kaam": TT.FUNC,
    "wapis": TT.RETURN,
    "return": TT.RETURN,
    "sach": TT.TRUE,
    "true": TT.TRUE,
    "jhoot": TT.FALSE,
    "false": TT.FALSE,
    "khali": TT.NULL,
    "null": TT.NULL,
    "none": TT.NULL,
    "aur": TT.AND,
    "and": TT.AND,
    "ya": TT.OR,
    "or": TT.OR,
    "nahi": TT.NOT,
    "nahin": TT.NOT,
    "not": TT.NOT,
    "toro": TT.BREAK,
    "roko": TT.BREAK,
    "break": TT.BREAK,
    "chhodo": TT.CONTINUE,
    "skip": TT.CONTINUE,
    "agla": TT.CONTINUE,
    "continue": TT.CONTINUE,
    # modules / errors / aliases
    "درآمد": TT.IMPORT,
    "بطور": TT.AS,
    "کوشش": TT.TRY,
    "پکڑو": TT.CATCH,
    "آخرکار": TT.FINALLY,
    "ملائیں": TT.MATCH,
    "صورت": TT.CASE,
    "ورنہ_اگر": TT.ELIF,
    "کلاس": TT.CLASS,
    # extra natural aliases (design review §3)
    "پرنٹ": TT.PRINT,
    "بولو": TT.PRINT,
    "صحیح": TT.TRUE,
    "کوئی_نہیں": TT.NULL,
    "ختم": TT.BREAK,
    "جاری_رکھو": TT.CONTINUE,
    "import": TT.IMPORT,
    "include": TT.IMPORT,
    "as": TT.AS,
    "try": TT.TRY,
    "catch": TT.CATCH,
    "finally": TT.FINALLY,
    "match": TT.MATCH,
    "milayein": TT.MATCH,
    "case": TT.CASE,
    "surat": TT.CASE,
    "elif": TT.ELIF,
    "warna_agar": TT.ELIF,
    "class": TT.CLASS,
    "jari_rakho": TT.CONTINUE,
}

KEYWORDS: dict[str, str] = {fold_word(k): v for k, v in _RAW_KEYWORDS.items()}

# Two-character operators.  Order does not matter because we test exact
# prefixes, but longer operators must be listed before their prefixes are
# handled as single characters.
_TWO_CHAR = {
    "==": TT.EQ,
    "!=": TT.NEQ,
    "<=": TT.LTE,
    ">=": TT.GTE,
    "+=": TT.PLUS_ASSIGN,
    "-=": TT.MINUS_ASSIGN,
    "*=": TT.STAR_ASSIGN,
    "/=": TT.SLASH_ASSIGN,
    "..": TT.RANGE,
}

# Curly / smart quotes mapped to their closing quote.
_QUOTE_CLOSE = {
    '"': '"',
    "'": "'",
    "\u201c": "\u201d",  # “ ... ”
    "\u2018": "\u2019",  # ‘ ... ’
}


class Lexer:
    def __init__(self, source: str):
        # Normalize line endings.  We deliberately do NOT append a newline:
        # the parser treats EOF as a statement boundary and the lexer emits a
        # synthetic NEWLINE token at the real final line, which keeps error
        # line numbers accurate.
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        # Tolerate a UTF-8 BOM from Windows editors.
        if self.source and self.source[0] == "\ufeff":
            self.source = self.source[1:]
        self.n = len(self.source)
        self.i = 0
        self.line = 1
        self.col = 1
        self.paren_depth = 0
        self.tokens: list[Token] = []

    # -- low level ---------------------------------------------------------
    def _peek(self, offset: int = 0) -> str:
        j = self.i + offset
        if j >= self.n:
            return "\0"
        return self.source[j]

    def _advance(self) -> str:
        ch = self.source[self.i]
        self.i += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _add(self, type_: str, value, line: int, col: int) -> None:
        self.tokens.append(Token(type_, value, line, col))

    # -- main entry --------------------------------------------------------
    def tokenize(self) -> list[Token]:
        while self.i < self.n:
            ch = self._peek()

            # whitespace (but newlines are significant)
            if ch == "\n":
                start_line, start_col = self.line, self.col
                self._advance()
                if self.paren_depth == 0:
                    # Collapse runs of blank lines into a single NEWLINE.
                    if not self.tokens or self.tokens[-1].type != TT.NEWLINE:
                        self._add(TT.NEWLINE, "\n", start_line, start_col)
                continue

            # Invisible Unicode bidi/format controls are ignored so that
            # bidi-isolated source files (LRI/PDI around Urdu words for clean
            # rendering in LTR editors and GitHub) parse identically.
            if (
                ch in " \t\u00a0\u200b"
                or ch in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
                or ch.isspace()
            ):
                self._advance()
                continue

            # block comments: /* ... */ (non-nested)
            if ch == "/" and self._peek(1) == "*":
                self._advance()
                self._advance()
                while self.i < self.n:
                    if self._peek() == "*" and self._peek(1) == "/":
                        self._advance()
                        self._advance()
                        break
                    self._advance()
                continue

            # line comments: # ... or // ...
            if ch == "#" or (ch == "/" and self._peek(1) == "/"):
                while self.i < self.n and self._peek() != "\n":
                    self._advance()
                continue

            start_line, start_col = self.line, self.col

            # numbers (ASCII + Urdu digits)
            dv = digit_value(ch)
            if dv is not None:
                self._read_number(start_line, start_col)
                continue

            # triple-quoted multi-line strings: """...""" / '''...'''
            # optionally f-prefixed (f""" ... {expr} ... """)
            _is_f3 = ch in ("f", "F", "ق")
            _qpos = 1 if _is_f3 else 0
            if (
                self._peek(_qpos) in _QUOTE_CLOSE
                and self._peek(_qpos + 1) == self._peek(_qpos)
                and self._peek(_qpos + 2) == self._peek(_qpos)
            ):
                _q3 = self._peek(_qpos)
                if _is_f3:
                    self._advance()  # prefix
                self._advance(); self._advance(); self._advance()  # opening qqq
                self._read_triple_body(start_line, start_col, _q3, _is_f3)
                continue

            # interpolated strings: f"..." or ق"..."
            if (ch in ("f", "F") and self._peek(1) in _QUOTE_CLOSE) or (
                ch == "ق" and self._peek(1) in _QUOTE_CLOSE
            ):
                self._read_fstring(start_line, start_col)
                continue

            # identifiers / keywords
            if ch.isalpha() or ch == "_":
                self._read_ident(start_line, start_col)
                continue

            # strings
            if ch in _QUOTE_CLOSE:
                self._read_string(start_line, start_col)
                continue

            # Urdu punctuation aliases
            if ch == "\u060c":  # ، Arabic/Urdu comma
                self._advance()
                self._add(TT.COMMA, ch, start_line, start_col)
                continue
            if ch in (";", "\u061b", "\u06d4"):  # ; ؛ ۔
                self._advance()
                self._add(TT.SEMI, ch, start_line, start_col)
                continue
            if ch == "\u066a":  # ٪ Urdu percent
                self._advance()
                self._add(TT.PERCENT, ch, start_line, start_col)
                continue

            # two-character operators
            two = ch + self._peek(1)
            if two in _TWO_CHAR:
                self._advance()
                self._advance()
                self._add(_TWO_CHAR[two], two, start_line, start_col)
                continue

            # single-character tokens
            simple = {
                "+": TT.PLUS,
                "-": TT.MINUS,
                "*": TT.STAR,
                "/": TT.SLASH,
                "%": TT.PERCENT,
                "=": TT.ASSIGN,
                "<": TT.LT,
                ">": TT.GT,
                "(": TT.LPAREN,
                ")": TT.RPAREN,
                "{": TT.LBRACE,
                "}": TT.RBRACE,
                "[": TT.LBRACKET,
                "]": TT.RBRACKET,
                ",": TT.COMMA,
                ".": TT.DOT,
                ":": TT.COLON,
            }
            if ch in simple:
                self._advance()
                tok = simple[ch]
                if ch == "(" or ch == "[":
                    self.paren_depth += 1
                elif ch == ")" or ch == "]":
                    self.paren_depth = max(0, self.paren_depth - 1)
                self._add(tok, ch, start_line, start_col)
                continue

            raise ZabaanLexError(
                f"نامعلوم علامت «{ch}»",
                f"Unexpected character {ch!r}",
                start_line,
                start_col,
            )

        # Make sure the token stream ends cleanly.
        if not self.tokens or self.tokens[-1].type != TT.NEWLINE:
            self._add(TT.NEWLINE, "\n", self.line, self.col)
        self._add(TT.EOF, None, self.line, self.col)
        return self.tokens

    # -- readers -----------------------------------------------------------
    def _read_number(self, line: int, col: int) -> None:
        digits: list[str] = []
        is_float = False

        # integer part
        while True:
            dv = digit_value(self._peek())
            if dv is None:
                break
            digits.append(str(dv))  # normalize Urdu digits to ASCII
            self._advance()

        # optional decimal point: ASCII '.' or Urdu ٫, but only when a digit
        # follows (otherwise '.' is member access / '..' is a range).
        nxt = self._peek()
        if (nxt == "." or is_urdu_decimal(nxt)) and digit_value(self._peek(1)) is not None:
            is_float = True
            digits.append(".")
            self._advance()  # consume separator
            while True:
                dv = digit_value(self._peek())
                if dv is None:
                    break
                digits.append(str(dv))
                self._advance()

        text = "".join(digits)
        value = float(text) if is_float else int(text)
        self._add(TT.NUMBER, value, line, col)

    def _read_ident(self, line: int, col: int) -> None:
        chars: list[str] = []
        while True:
            ch = self._peek()
            if ch == "\0":
                break
            if ch.isalnum() or ch in ("_", "\u200c", "\u200d"):
                chars.append(ch)
                self._advance()
            else:
                break
        raw = "".join(chars)
        canonical = fold_word(raw)
        kw = KEYWORDS.get(canonical)
        if kw is not None:
            self._add(kw, canonical, line, col)
        else:
            self._add(TT.IDENT, canonical, line, col)

    def _read_triple_body(
        self, line: int, col: int, quote: str, interpolated: bool
    ) -> None:
        """Read the body of a triple-quoted string (opening quotes consumed)."""
        raw: list[str] = []
        while True:
            ch = self._peek()
            if ch == "\0":
                raise ZabaanLexError(
                    "تین اقتباسی نشان والی تار بند نہیں ہوئی",
                    "Unterminated triple-quoted string",
                    line, col,
                )
            if ch == quote and self._peek(1) == quote and self._peek(2) == quote:
                self._advance(); self._advance(); self._advance()
                break
            raw.append(ch)
            self._advance()
        body = "".join(raw)
        if interpolated:
            self._add(TT.FSTRING, interp_segments(body), line, col)
        else:
            self._add(TT.STRING, decode_escapes(body), line, col)

    def _read_fstring(self, line: int, col: int) -> None:
        """Read an interpolated string: ``f"..."`` / ``ق"..."``.

        The token value is a list of ``("t", literal)`` and ``("e", source)``
        segments; the parser turns ``e`` segments into expression AST nodes.
        """
        self._advance()  # prefix (f / F / ق)
        quote = self._advance()  # opening quote
        segments: list[tuple[str, str]] = []
        literal: list[str] = []
        expr_chars: list[str] = []
        state = "lit"
        # "INTERP" is the sentinel for the outermost interpolation brace.
        bracket_stack: list[str] = []
        expr_quote: str | None = None

        def flush_literal() -> None:
            if literal:
                # Decode escapes so f-strings behave like plain strings.
                segments.append(("t", decode_escapes("".join(literal))))
                literal.clear()

        while True:
            ch = self._peek()
            if ch == "\0" or ch == "\n":
                raise ZabaanLexError(
                    "تار (string) بند نہیں ہوئی",
                    "Unterminated interpolated string; strings must end on the same line",
                    line,
                    col,
                )

            if state == "lit":
                if ch == quote:
                    self._advance()
                    break
                if ch == "{" and self._peek(1) == "{":
                    literal.append("{")
                    self._advance()
                    self._advance()
                    continue
                if ch == "}" and self._peek(1) == "}":
                    literal.append("}")
                    self._advance()
                    self._advance()
                    continue
                if ch == "{":
                    flush_literal()
                    state = "expr"
                    bracket_stack = ["INTERP"]
                    expr_chars = []
                    self._advance()
                    continue
                literal.append(ch)
                self._advance()
                continue

            # ---- inside an interpolation expression ----
            if expr_quote is not None:
                if ch == "\\":
                    expr_chars.append(ch)
                    self._advance()
                    nxt = self._peek()
                    if nxt != "\0" and nxt != "\n":
                        expr_chars.append(nxt)
                        self._advance()
                    continue
                expr_chars.append(ch)
                self._advance()
                if ch == expr_quote:
                    expr_quote = None
                continue

            if ch in ('"', "'"):
                expr_quote = ch
                expr_chars.append(ch)
                self._advance()
                continue

            if ch in "([{":
                bracket_stack.append(ch)
                expr_chars.append(ch)
                self._advance()
                continue

            if ch in ")]}":
                if ch == "}":
                    if bracket_stack and bracket_stack[-1] == "{":
                        bracket_stack.pop()
                        expr_chars.append(ch)
                        self._advance()
                        continue
                    if bracket_stack and bracket_stack[-1] == "INTERP":
                        segments.append(("e", "".join(expr_chars)))
                        expr_chars = []
                        state = "lit"
                        self._advance()  # consume closing }
                        continue
                    # mismatched brace: keep it; the expression parser reports it
                    expr_chars.append(ch)
                    self._advance()
                    continue
                match = {")": "(", "]": "["}[ch]
                if bracket_stack and bracket_stack[-1] == match:
                    bracket_stack.pop()
                expr_chars.append(ch)
                self._advance()
                continue

            expr_chars.append(ch)
            self._advance()

        flush_literal()
        self._add(TT.FSTRING, segments, line, col)

    def _read_string(self, line: int, col: int) -> None:
        quote = self._advance()  # opening quote
        close = _QUOTE_CLOSE[quote]
        out: list[str] = []
        while True:
            ch = self._peek()
            if ch == "\0" or ch == "\n":
                raise ZabaanLexError(
                    "تار (string) بند نہیں ہوئی",
                    "Unterminated string literal; strings must end on the same line",
                    line,
                    col,
                )
            if ch == close:
                self._advance()
                break
            if ch == "\\" and close in ('"', "'"):
                self._advance()
                esc = self._peek()
                self._advance()
                mapping = {
                    "n": "\n",
                    "t": "\t",
                    "r": "\r",
                    "0": "\0",
                    "\\": "\\",
                    '"': '"',
                    "'": "'",
                }
                if esc == "u":
                    hex_digits = self.source[self.i : self.i + 4]
                    if len(hex_digits) == 4 and all(
                        c in "0123456789abcdefABCDEF" for c in hex_digits
                    ):
                        out.append(chr(int(hex_digits, 16)))
                        self.i += 4
                        self.col += 4
                    else:
                        raise ZabaanLexError(
                            "غلط \\u یونیکوڈ فرار",
                            "Invalid \\u escape (expected 4 hex digits)",
                            self.line,
                            self.col,
                        )
                else:
                    out.append(mapping.get(esc, esc))
                continue
            out.append(ch)
            self._advance()
        self._add(TT.STRING, "".join(out), line, col)


def decode_escapes(text: str) -> str:
    """Decode the usual backslash escapes; real newlines are preserved."""
    out: list[str] = []
    i = 0
    n = len(text)
    simple = {"n": "\n", "t": "\t", "r": "\r", "0": "\0",
              "\\": "\\", '"': '"', "'": "'"}
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n:
            e = text[i + 1]
            if e == "u" and i + 5 < n and all(
                x in "0123456789abcdefABCDEF" for x in text[i + 2:i + 6]
            ):
                out.append(chr(int(text[i + 2:i + 6], 16)))
                i += 6
                continue
            out.append(simple.get(e, e))
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def interp_segments(body: str) -> list[tuple[str, str]]:
    """Split a triple-quoted interpolated body into ('t'|'e', text) segments.

    Braces nested inside the expression (and quotes within it) are respected.
    """
    segs: list[tuple[str, str]] = []
    lit: list[str] = []
    i, n = 0, len(body)

    def flush() -> None:
        if lit:
            segs.append(("t", decode_escapes("".join(lit))))
            lit.clear()

    while i < n:
        c = body[i]
        if c == "{" and i + 1 < n and body[i + 1] == "{":
            lit.append("{"); i += 2; continue
        if c == "}" and i + 1 < n and body[i + 1] == "}":
            lit.append("}"); i += 2; continue
        if c == "{":
            flush()
            i += 1
            depth = 1
            start = i
            quote: str | None = None
            while i < n and depth > 0:
                ch = body[i]
                if quote is not None:
                    if ch == "\\" and i + 1 < n:
                        i += 2; continue
                    if ch == quote:
                        quote = None
                    i += 1; continue
                if ch in ('"', "'"):
                    quote = ch; i += 1; continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
                i += 1
            expr = body[start:i]
            if i < n and body[i] == "}":
                i += 1
            segs.append(("e", expr))
            continue
        lit.append(c)
        i += 1
    flush()
    return segs


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
