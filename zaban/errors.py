"""Error types for زبان (Zabān).

Every error carries an Urdu message (``ur``), usually an English explanation
(``en``), and optionally a source ``line`` / ``col`` so editors can place
diagnostics precisely.
"""

from __future__ import annotations


class ZabaanError(Exception):
    """Base class for all Zabān errors."""

    kind_ur = "غلطی"   # "error"
    kind_en = "Error"

    def __init__(
        self,
        ur: str,
        en: str | None = None,
        line: int | None = None,
        col: int | None = None,
    ):
        self.ur = ur
        self.en = en
        self.line = line
        self.col = col
        super().__init__(self._format())

    def _location(self) -> str:
        parts = []
        if self.line:
            parts.append(f"سطر {self.line}")  # line N
        if self.col:
            parts.append(f"کالم {self.col}")  # column N
        return "، ".join(parts)

    def _format(self) -> str:
        loc = self._location()
        head = f"{self.kind_ur}"
        if loc:
            head += f" ({loc})"
        msg = f"{head}: {self.ur}"
        if self.en:
            msg += f"\n    ↳ {self.kind_en}: {self.en}"
        return msg


class ZabaanLexError(ZabaanError):
    kind_ur = "لفظی غلطی"   # lexical error
    kind_en = "Lexical error"


class ZabaanParseError(ZabaanError):
    kind_ur = "نحوی غلطی"   # syntax/parse error
    kind_en = "Syntax error"


class ZabaanRuntimeError(ZabaanError):
    kind_ur = "چلانے کی غلطی"  # runtime error
    kind_en = "Runtime error"


class ZabaanThrow(Exception):
    """Internal: a value thrown by the ``پھینکو`` / ``throw`` builtin."""

    def __init__(self, value):
        self.value = value


class ReturnSignal(Exception):
    """Internal: raised by ``واپس`` / ``return`` to unwind a function."""

    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    """Internal: ``توڑو`` / ``break``."""


class ContinueSignal(Exception):
    """Internal: ``چھوڑو`` / ``continue``."""
