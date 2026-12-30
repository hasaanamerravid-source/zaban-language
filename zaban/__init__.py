"""
زبان (Zabān) — a programming language that works in Urdu.

A small but real language with an Urdu + Roman-Urdu vocabulary,
Unicode identifiers, Urdu numerals, and a tree-walking interpreter.

Public API:
    from zaban import run_source, Interpreter, ZabaanError
"""

from .interpreter import Interpreter, run_source
from .errors import ZabaanError, ZabaanLexError, ZabaanParseError, ZabaanRuntimeError

__all__ = [
    "Interpreter",
    "run_source",
    "ZabaanError",
    "ZabaanLexError",
    "ZabaanParseError",
    "ZabaanRuntimeError",
]

__version__ = "1.1.0"
