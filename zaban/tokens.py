"""Token types and the Token container for زبان (Zabān)."""

from __future__ import annotations

from dataclasses import dataclass


# Token type constants. Using plain strings keeps the debugger output
# readable and makes the parser tables easy to scan.
class TT:
    # literals
    NUMBER = "NUMBER"
    STRING = "STRING"
    FSTRING = "FSTRING"   # interpolated string; value is a list of segments
    IDENT = "IDENT"

    # keywords
    IF = "IF"
    ELSE = "ELSE"
    WHILE = "WHILE"
    FOR = "FOR"
    IN = "IN"
    PRINT = "PRINT"
    LET = "LET"
    FUNC = "FUNC"
    RETURN = "RETURN"
    TRUE = "TRUE"
    FALSE = "FALSE"
    NULL = "NULL"
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    BREAK = "BREAK"
    CONTINUE = "CONTINUE"
    IMPORT = "IMPORT"
    AS = "AS"
    TRY = "TRY"
    CATCH = "CATCH"
    FINALLY = "FINALLY"
    ELIF = "ELIF"
    MATCH = "MATCH"
    CASE = "CASE"
    CLASS = "CLASS"

    # operators
    PLUS = "PLUS"
    MINUS = "MINUS"
    STAR = "STAR"
    SLASH = "SLASH"
    PERCENT = "PERCENT"

    ASSIGN = "ASSIGN"
    PLUS_ASSIGN = "PLUS_ASSIGN"
    MINUS_ASSIGN = "MINUS_ASSIGN"
    STAR_ASSIGN = "STAR_ASSIGN"
    SLASH_ASSIGN = "SLASH_ASSIGN"

    EQ = "EQ"
    NEQ = "NEQ"
    LT = "LT"
    GT = "GT"
    LTE = "LTE"
    GTE = "GTE"

    # punctuation
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACE = "LBRACE"
    RBRACE = "RBRACE"
    LBRACKET = "LBRACKET"
    RBRACKET = "RBRACKET"
    COMMA = "COMMA"
    DOT = "DOT"
    COLON = "COLON"
    RANGE = "RANGE"
    SEMI = "SEMI"

    NEWLINE = "NEWLINE"
    EOF = "EOF"


@dataclass(frozen=True)
class Token:
    type: str
    value: object
    line: int
    col: int

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Token({self.type}, {self.value!r}, L{self.line}:{self.col})"
