"""Runtime values, scopes and value helpers for زبان (Zabān)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from .errors import ZabaanRuntimeError
from .urdu import fold_word, format_number


# ---------------------------------------------------------------------------
# Scopes
# ---------------------------------------------------------------------------
class Environment:
    """A lexical scope.  ``define`` writes here; ``set`` walks the chain."""

    def __init__(self, parent: "Environment | None" = None):
        self.vars: dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        self.vars[name] = value

    def get(self, name: str) -> Any:
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise ZabaanRuntimeError(
            f"متغیر «{name}» کی تعریف نہیں ہوئی",
            f"Undefined variable {name!r}. Use «رکھو {name} = ...» to declare it.",
        )

    def set(self, name: str, value: Any) -> None:
        if name in self.vars:
            self.vars[name] = value
            return
        if self.parent is not None:
            self.parent.set(name, value)
            return
        raise ZabaanRuntimeError(
            f"متغیر «{name}» کی تعریف نہیں ہوئی، اسے تبدیل نہیں کیا جا سکتا",
            f"Cannot assign to undeclared variable {name!r}; "
            f"declare it first with «رکھو {name} = ...».",
        )

    def has(self, name: str) -> bool:
        if name in self.vars:
            return True
        return self.parent.has(name) if self.parent else False


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------
@dataclass
class UserFunction:
    name: str
    params: list[str]
    body: list
    closure: Environment
    line: int = 1

    def __repr__(self) -> str:
        return f"<فنکشن {self.name}/{len(self.params)}>"


@dataclass
class BuiltinFunction:
    name: str
    fn: Callable[["Any", list[Any]], Any]
    # arity: int for exact, or (min, max) with max=None meaning unbounded
    arity: "int | tuple[int, int | None]" = 0
    variadic: bool = False

    def __repr__(self) -> str:
        return f"<بلٹ ان فنکشن {self.name}>"


# ---------------------------------------------------------------------------
# Type helpers
# ---------------------------------------------------------------------------
def is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_integer(v: Any) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return True
    if isinstance(v, float) and math.isfinite(v) and v.is_integer():
        return True
    return False


def as_int(v: Any, what: str = "عدد") -> int:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    raise ZabaanRuntimeError(
        f"{what} ایک صحیح عدد (integer) ہونا چاہیے، ملا {type_name(v)}",
        f"Expected an integer, got {type_name(v)} ({v!r})",
    )


# ---------------------------------------------------------------------------
# Dictionaries / maps / objects
# ---------------------------------------------------------------------------
def normalize_key(key: Any):
    """Return a hashable, type-stable identity for a dictionary key.

    ``True`` and ``1`` are deliberately *different* keys (matching Zabān's
    strict bool/int equality), while ``1`` and ``1.0`` are the same number.
    """
    if key is None:
        return ("null",)
    if isinstance(key, bool):
        return ("bool", key)
    if is_number(key):
        return ("num", float(key))
    if isinstance(key, str):
        # Fold string keys with the same keyboard-variant normalization used
        # for identifiers, so d.نام and d["نام"] always agree.
        return ("str", fold_word(key))
    raise ZabaanRuntimeError(
        "ڈکشنری کی کلید صرف متن، عدد، منطقی، یا خالی ہو سکتی ہے",
        f"Dictionary keys must be strings, numbers, booleans or null; got {type_name(key)}",
    )


@dataclass
class ClassValue:
    """A class created by a `کلاس` block.

    ``fields`` are the class-level variable defaults; ``methods`` maps a
    method name to its UserFunction.  Instances are ZDicts that carry
    the fields and bound methods; ``یہ`` (this) inside a method refers
    to the instance.
    """

    name: str
    fields: dict = field(default_factory=dict)
    methods: dict = field(default_factory=dict)
    line: int = 1


class ZDict:
    """Ordered dictionary with normalized, type-stable keys."""

    def __init__(self, pairs: "list[tuple[Any, Any]] | None" = None):
        # each entry: [normalized_key, original_key, value]
        self._entries: list[list] = []
        if pairs:
            for k, v in pairs:
                self.set(k, v)

    def set(self, key: Any, value: Any) -> None:
        nk = normalize_key(key)
        for entry in self._entries:
            if entry[0] == nk:
                entry[1] = key
                entry[2] = value
                return
        self._entries.append([nk, key, value])

    def get(self, key: Any) -> Any:
        nk = normalize_key(key)
        for entry in self._entries:
            if entry[0] == nk:
                return entry[2]
        raise KeyError(key)

    def has(self, key: Any) -> bool:
        try:
            nk = normalize_key(key)
        except ZabaanRuntimeError:
            return False
        return any(entry[0] == nk for entry in self._entries)

    def delete(self, key: Any) -> bool:
        nk = normalize_key(key)
        for i, entry in enumerate(self._entries):
            if entry[0] == nk:
                del self._entries[i]
                return True
        return False

    def merge(self, other: "ZDict") -> "ZDict":
        for _nk, k, v in other._entries:
            self.set(k, v)
        return self

    def keys(self) -> list:
        return [entry[1] for entry in self._entries]

    def values(self) -> list:
        return [entry[2] for entry in self._entries]

    def items(self) -> list:
        return [[entry[1], entry[2]] for entry in self._entries]

    def __len__(self) -> int:
        return len(self._entries)

    def __contains__(self, key: Any) -> bool:
        return self.has(key)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "ZDict(" + repr(self.items()) + ")"


def type_name(v: Any) -> str:
    if v is None:
        return "خالی"
    if isinstance(v, ClassValue):
        return "کلاس"
    if isinstance(v, bool):
        return "منطقی"
    if is_number(v):
        return "عدد"
    if isinstance(v, str):
        return "متن"
    if isinstance(v, list):
        return "فہرست"
    if isinstance(v, ZDict):
        return "ڈکشنری"
    if isinstance(v, (UserFunction, BuiltinFunction)):
        return "فنکشن"
    return type(v).__name__


def is_truthy(v: Any) -> bool:
    if v is None or v is False:
        return False
    if v is True:
        return True
    if is_number(v):
        return v != 0
    if isinstance(v, (str, list, dict, ZDict)):
        return len(v) > 0
    return bool(v)


def values_equal(a: Any, b: Any) -> bool:
    # bool must not equal int (True != 1 in Zabān)
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if is_number(a) and is_number(b):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, ZDict) and isinstance(b, ZDict):
        if len(a) != len(b):
            return False
        for _nk, key, value in a._entries:
            if not b.has(key) or not values_equal(value, b.get(key)):
                return False
        return True
    return a == b


def escape_string(s: str) -> str:
    out = []
    for ch in s:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        else:
            out.append(ch)
    return "".join(out)


def repr_value(v: Any) -> str:
    """Unambiguous representation (strings quoted) — used inside lists."""
    if v is None:
        return "خالی"
    if isinstance(v, bool):
        return "سچ" if v else "جھوٹ"
    if is_number(v):
        return format_number(v)
    if isinstance(v, str):
        return '"' + escape_string(v) + '"'
    if isinstance(v, list):
        return "[" + ", ".join(repr_value(x) for x in v) + "]"
    if isinstance(v, ZDict):
        body = ", ".join(
            repr_value(k) + ": " + repr_value(val) for _nk, k, val in v._entries
        )
        return "{" + body + "}"
    if isinstance(v, UserFunction):
        return f"<فنکشن {v.name}>"
    if isinstance(v, BuiltinFunction):
        return f"<بلٹ ان {v.name}>"
    return str(v)


def display_value(v: Any) -> str:
    """How a value is printed by the «کہو» statement."""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "[" + ", ".join(display_value(x) for x in v) + "]"
    if isinstance(v, ZDict):
        body = ", ".join(
            display_value(k) + ": " + display_value(val) for _nk, k, val in v._entries
        )
        return "{" + body + "}"
    return repr_value(v)
