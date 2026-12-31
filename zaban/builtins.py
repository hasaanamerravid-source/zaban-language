"""Built-in functions and methods for زبان (Zabān).

Every built-in is registered under at least one Urdu name and usually an
English / Roman-Urdu alias, so ``لمبائی(x)`` and ``len(x)`` are identical.
"""

from __future__ import annotations

import math
import random as _random
from typing import Any, Callable

from .errors import ZabaanRuntimeError, ZabaanThrow
from .urdu import digit_value, fold_word
from .values import (
    BuiltinFunction,
    ZDict,
    display_value,
    is_integer,
    is_number,
    as_int,
    type_name,
    values_equal,
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _need_list(args: list[Any], idx: int = 0) -> list:
    v = args[idx]
    if not isinstance(v, list):
        raise ZabaanRuntimeError(
            f"دلیل نمبر {idx + 1} ایک فہرست ہونی چاہیے، ملا {type_name(v)}",
            f"Argument {idx + 1} must be a list, got {type_name(v)}",
        )
    return v


def _need_str(args: list[Any], idx: int = 0) -> str:
    v = args[idx]
    if not isinstance(v, str):
        raise ZabaanRuntimeError(
            f"دلیل نمبر {idx + 1} ایک متن ہونا چاہیے، ملا {type_name(v)}",
            f"Argument {idx + 1} must be a string, got {type_name(v)}",
        )
    return v


# ---------------------------------------------------------------------------
# Built-in implementations — signature: (interpreter, args) -> value
# ---------------------------------------------------------------------------
def b_input(interp, args):
    prompt = display_value(args[0]) if args else ""
    return interp.input_fn(prompt)


def b_len(interp, args):
    x = args[0]
    if isinstance(x, (str, list, ZDict)):
        return len(x)
    raise ZabaanRuntimeError(
        f"لمبائی صرف متن، فہرست یا ڈکشنری کی ہوتی ہے، ملا {type_name(x)}",
        f"len() expects a string, list or dict, got {type_name(x)}",
    )


def b_type(interp, args):
    return type_name(args[0])


def b_str(interp, args):
    return display_value(args[0])


def b_num(interp, args):
    x = args[0]
    if isinstance(x, bool):
        return int(x)
    if is_number(x):
        return int(x) if isinstance(x, float) and x.is_integer() else x
    if isinstance(x, str):
        s = x.strip()
        if not s:
            raise ZabaanRuntimeError(
                "خالی متن کو عدد میں تبدیل نہیں کیا جا سکتا",
                "Cannot convert an empty string to a number",
            )
        # Normalize Urdu digits and decimal separator to ASCII.
        buf = []
        for ch in s:
            dv = digit_value(ch)
            if dv is not None:
                buf.append(str(dv))
            elif ch == "\u066b":  # Urdu decimal ٫
                buf.append(".")
            else:
                buf.append(ch)
        norm = "".join(buf)
        try:
            f = float(norm)
        except ValueError:
            raise ZabaanRuntimeError(
                f"«{x}» کو عدد میں تبدیل نہیں کیا جا سکتا",
                f"Cannot convert {x!r} to a number",
            )
        return int(f) if f.is_integer() else f
    raise ZabaanRuntimeError(
        f"قسم {type_name(x)} کو عدد میں تبدیل نہیں کیا جا سکتا",
        f"Cannot convert {type_name(x)} to a number",
    )


def b_append(interp, args):
    lst = _need_list(args, 0)
    lst.append(args[1])
    return lst


def b_pop(interp, args):
    lst = _need_list(args, 0)
    idx = as_int(args[1]) if len(args) > 1 else -1
    try:
        return lst.pop(idx)
    except IndexError:
        raise ZabaanRuntimeError(
            "فہرست سے نکالنے کے لیے انڈیکس حد سے باہر ہے",
            f"pop index {idx} out of range for list of length {len(lst)}",
        )


def b_range(interp, args):
    if len(args) == 1:
        start, end = 0, as_int(args[0], "حد کی اختتامی قدر")
    else:
        start = as_int(args[0], "حد کی ابتدائی قدر")
        end = as_int(args[1], "حد کی اختتامی قدر")
    return list(range(start, end))


def b_join(interp, args):
    lst = _need_list(args, 0)
    sep = args[1] if len(args) > 1 else ", "
    if not isinstance(sep, str):
        raise ZabaanRuntimeError("جوڑنے والا جداکنندہ متن ہونا چاہیے", "separator must be a string")
    return sep.join(display_value(x) for x in lst)


def b_split(interp, args):
    s = _need_str(args, 0)
    if len(args) < 2 or args[1] is None:
        return s.split()
    sep = args[1]
    if not isinstance(sep, str):
        raise ZabaanRuntimeError("جداکنندہ متن ہونا چاہیے", "split separator must be a string")
    if sep == "":
        return list(s)
    return s.split(sep)


def b_replace(interp, args):
    s = _need_str(args, 0)
    old = _need_str(args, 1)
    new = _need_str(args, 2)
    return s.replace(old, new)


def b_upper(interp, args):
    return _need_str(args, 0).upper()


def b_lower(interp, args):
    return _need_str(args, 0).lower()


def b_strip(interp, args):
    return _need_str(args, 0).strip()


def b_abs(interp, args):
    x = args[0]
    if not is_number(x):
        raise ZabaanRuntimeError("مطلق قدر صرف عدد کی ہوتی ہے", "abs() expects a number")
    return abs(x)


def b_round(interp, args):
    x = args[0]
    if not is_number(x):
        raise ZabaanRuntimeError("گول صرف عدد پر ہوتا ہے", "round() expects a number")
    nd = as_int(args[1]) if len(args) > 1 else 0
    return round(x, nd)


def b_floor(interp, args):
    x = args[0]
    if not is_number(x):
        raise ZabaanRuntimeError("فرش صرف عدد پر ہوتا ہے", "floor() expects a number")
    return math.floor(x)


def b_ceil(interp, args):
    x = args[0]
    if not is_number(x):
        raise ZabaanRuntimeError("چھت صرف عدد پر ہوتی ہے", "ceil() expects a number")
    return math.ceil(x)


def b_pow(interp, args):
    a, b = args[0], args[1]
    if not (is_number(a) and is_number(b)):
        raise ZabaanRuntimeError("طاقت کے دونوں اعداد ہونے چاہییں", "pow() expects two numbers")
    return a ** b


def b_minmax(interp, args, want_max: bool):
    if len(args) == 1 and isinstance(args[0], list):
        items = args[0]
    else:
        items = args
    if not items:
        name = "زیادہ" if want_max else "کم"
        raise ZabaanRuntimeError(
            f"«{name}» کو کم از کم ایک دلیل درکار ہے",
            "max/min expects at least one argument",
        )
    try:
        return max(items) if want_max else min(items)
    except TypeError:
        raise ZabaanRuntimeError(
            "زیادہ/کم کا موازنہ صرف ہم قسم اقدار پر ہو سکتا ہے",
            "Cannot compare values of different types in max/min",
        )


def b_max(interp, args):
    return b_minmax(interp, args, True)


def b_min(interp, args):
    return b_minmax(interp, args, False)


def b_random(interp, args):
    if len(args) == 0:
        return _random.random()
    if len(args) == 1:
        n = as_int(args[0])
        if n <= 0:
            raise ZabaanRuntimeError("رینڈم کی حد مثبت ہونی چاہیے", "random(n) needs n > 0")
        return _random.randrange(n)
    a = as_int(args[0])
    b = as_int(args[1])
    if a > b:
        a, b = b, a
    return _random.randint(a, b)


def b_contains(interp, args):
    container = args[0]
    needle = args[1]
    if isinstance(container, list):
        return any(values_equal(needle, x) for x in container)
    if isinstance(container, ZDict):
        return container.has(needle)
    if isinstance(container, str):
        if not isinstance(needle, str):
            raise ZabaanRuntimeError("متن میں تلاش کی چیز متن ہونی چاہیے", "substring must be a string")
        return needle in container
    raise ZabaanRuntimeError(
        "موجود صرف فہرست، ڈکشنری یا متن پر کام کرتا ہے",
        "contains() expects a list, dict or string",
    )


# ---------------------------------------------------------------------------
# Dictionary / error built-ins
# ---------------------------------------------------------------------------
def _need_dict(args: list[Any], idx: int = 0) -> ZDict:
    v = args[idx]
    if not isinstance(v, ZDict):
        raise ZabaanRuntimeError(
            f"دلیل نمبر {idx + 1} ایک ڈکشنری ہونی چاہیے، ملا {type_name(v)}",
            f"Argument {idx + 1} must be a dict, got {type_name(v)}",
        )
    return v


def b_keys(interp, args):
    return _need_dict(args, 0).keys()


def b_values(interp, args):
    return _need_dict(args, 0).values()


def b_items(interp, args):
    return _need_dict(args, 0).items()


def b_delete(interp, args):
    d = _need_dict(args, 0)
    d.delete(args[1])
    return d


def b_merge(interp, args):
    d = _need_dict(args, 0)
    other = _need_dict(args, 1)
    d.merge(other)
    return d


def b_throw(interp, args):
    value = args[0] if args else "غلطی"
    if not isinstance(value, ZDict):
        value = ZDict([
            ("قسم", "throw"),
            ("پیغام", display_value(value)),
            ("قدر", value),
        ])
    raise ZabaanThrow(value)


def b_translate(interp, args):
    code = args[0]
    if not isinstance(code, str):
        raise ZabaanRuntimeError(
            "ترجمہ کا پہلا دلیل ایک متن (کوڈ) ہونا چاہیے",
            "translate(code, to?) expects a source-code string",
        )
    to = args[1] if len(args) > 1 else "auto"
    if not isinstance(to, str):
        to = display_value(to)
    include_builtins = True
    if len(args) > 2:
        include_builtins = bool(args[2])
    # Lazy import to avoid an import cycle at module load time.
    from .translator import translate

    return translate(code, to=to, include_builtins=include_builtins)


# ---------------------------------------------------------------------------
# File I/O and JSON (stdlib additions from the design review)
# ---------------------------------------------------------------------------
def _zab_to_py(v: Any) -> Any:
    """Convert a Zabān value (lists / ZDict / primitives) to plain Python."""
    if isinstance(v, ZDict):
        return {k: _zab_to_py(v.get(k)) for k in v.keys()}
    if isinstance(v, list):
        return [_zab_to_py(x) for x in v]
    return v


def _py_to_zab(v: Any) -> Any:
    """Convert plain Python data (dict / list / primitives) to Zabān."""
    if isinstance(v, dict):
        d = ZDict()
        for k, val in v.items():
            d.set(k, _py_to_zab(val))
        return d
    if isinstance(v, list):
        return [_py_to_zab(x) for x in v]
    return v


def _need_str_path(args: list[Any], idx: int = 0) -> str:
    v = args[idx]
    if not isinstance(v, str):
        raise ZabaanRuntimeError(
            f"فائل کا نام متن ہونا چاہیے، لیکن {type_name(v)}",
            f"File path must be a string, got {type_name(v)}",
        )
    return v


def b_read_file(interp, args: list[Any]) -> Any:
    path = _need_str_path(args, 0)
    from pathlib import Path

    p = Path(path)
    if not p.exists():
        raise ZabaanRuntimeError(
            f"فائل موجود نہیں: {path}",
            f"File not found: {path}",
        )
    return p.read_text(encoding="utf-8")


def b_write_file(interp, args: list[Any]) -> Any:
    if len(args) < 2:
        raise ZabaanRuntimeError(
            "فائل_لکھو کے لیے مسداد (مسداد 1) ضروری ہے",
            "write_file needs (path, content)",
        )
    path = _need_str_path(args, 0)
    content = args[1]
    if not isinstance(content, str):
        raise ZabaanRuntimeError(
            "فائل میں متن لکھنا ہے، لیکن دیا گیا متن متن نہیں",
            "write_file writes text, content must be a string",
        )
    from pathlib import Path

    Path(path).write_text(content, encoding="utf-8")
    return None


def b_json_load(interp, args: list[Any]) -> Any:
    if not args:
        raise ZabaanRuntimeError(
            "جے_پڑھو کے لیے متن ضروری ہے",
            "json load needs a text argument",
        )
    text = args[0]
    if not isinstance(text, str):
        raise ZabaanRuntimeError(
            "JSON متن متن ہونا چاہیے، لیکن متن نہیں",
            "JSON input must be a string",
        )
    import json as _json

    try:
        data = _json.loads(text)
    except Exception as exc:
        raise ZabaanRuntimeError(
            f"جے نامکمل ہے: {exc}",
            f"Invalid JSON: {exc}",
        )
    return _py_to_zab(data)


def b_json_dump(interp, args: list[Any]) -> Any:
    if not args:
        raise ZabaanRuntimeError(
            "جے_لکھو کے لیے قدرت چاہیے",
            "json dump needs a value argument",
        )
    import json as _json

    data = _zab_to_py(args[0])
    return _json.dumps(data, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Number-to-words (English for now; Urdu number words can follow later)
# ---------------------------------------------------------------------------
_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
         "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _int_to_words(n: int) -> str:
    if n < 0:
        return "minus " + _int_to_words(-n)
    if n == 0:
        return ""
    parts: list[str] = []
    for div, word in ((1000000000, "billion"), (1000000, "million"), (1000, "thousand")):
        if n >= div:
            g, n = divmod(n, div)
            parts.append(f"{_int_to_words(g)} {word}")
    if n >= 100:
        parts.append(f"{_ONES[n // 100]} hundred")
        n %= 100
    if n >= 20:
        parts.append(f"{_TENS[n // 10]}-{_ONES[n % 10]}")
    elif n > 0:
        parts.append(_ONES[n])
    return " ".join(x for x in parts if x)


def b_num_to_words(interp, args: list[Any]) -> Any:
    if not args:
        raise ZabaanRuntimeError(
            "الفاظ_میں کے لیے عدد لازمی ہے",
            "num_to_words needs a number argument",
        )
    n = args[0]
    if not is_integer(n):
        raise ZabaanRuntimeError(
            "الفاظ_میں ایک صحیح عدد (integer) لازمی ہے، لیکن دیا گیا متغیر متن ہے",
            "num_to_words expects an integer, got " + type_name(n),
        )
    return _int_to_words(int(n))


# ---------------------------------------------------------------------------
# Registration table: (names, arity, implementation)
# arity: int = exact; (min, max) with max=None = unbounded above
# ---------------------------------------------------------------------------
SPECS: list[tuple[list[str], "int | tuple[int, int | None]", Callable]] = [
    (["پوچھو", "poochho", "poocho", "input", "read"], (0, 1), b_input),
    (["لمبائی", "lambai", "len", "length"], 1, b_len),
    (["قسم", "qisam", "type", "typeof"], 1, b_type),
    (["متن", "matn", "str", "string"], 1, b_str),
    (["عدد", "adad", "num", "number", "int"], 1, b_num),
    (["شامل", "shamil", "append", "push"], 2, b_append),
    (["نکالو", "nikalo", "pop"], (1, 2), b_pop),
    (["حد", "hadd", "range"], (1, 2), b_range),
    (["جوڑو", "jodo", "join"], (1, 2), b_join),
    (["ٹکڑے", "tukde", "split"], (1, 2), b_split),
    (["بدلو", "badlo", "replace"], 3, b_replace),
    (["اوپری", "upper"], 1, b_upper),
    (["نیچے", "lower"], 1, b_lower),
    (["ٹرم", "strip", "trim"], 1, b_strip),
    (["مطلق", "mutlaq", "abs"], 1, b_abs),
    (["گول", "gol", "round"], (1, 2), b_round),
    (["فرش", "floor"], 1, b_floor),
    (["چھت", "ceil"], 1, b_ceil),
    (["طاقت", "taqat", "pow"], 2, b_pow),
    (["زیادہ", "zyada", "max"], (1, None), b_max),
    (["کم", "kam", "min"], (1, None), b_min),
    (["رینڈم", "random"], (0, 2), b_random),
    (["موجود", "mojood", "contains", "includes"], 2, b_contains),
    (["چابیاں", "chabiyan", "keys"], 1, b_keys),
    (["اقدار", "aqdar", "values"], 1, b_values),
    (["جوڑے", "jore", "items", "entries"], 1, b_items),
    (["حذف", "hazf", "delete", "remove_key"], 2, b_delete),
    (["ضم", "zam", "merge", "extend_dict"], 2, b_merge),
    (["پھینکو", "phenko", "throw", "raise_error"], (0, 1), b_throw),
    (["ترجمہ", "tarjuma", "translate", "convert_code"], (1, 3), b_translate),
    (["فائل_پڑھو", "filepadho", "read_file"], 1, b_read_file),
    (["فائل_لکھو", "fileladho", "write_file"], 2, b_write_file),
    (["جے_پڑھو", "jepadho", "json_parse", "parse_json"], 1, b_json_load),
    (["جے_لکھو", "jeldho", "json_stringify", "stringify_json"], 1, b_json_dump),
    (["الفاظ_میں", "لفظ_میں", "num_to_words", "number_to_words"], 1, b_num_to_words),
]


def install_builtins(env) -> None:
    for names, arity, fn in SPECS:
        canonical = names[0]
        builtin = BuiltinFunction(name=canonical, fn=fn, arity=arity)
        for n in names:
            env.define(fold_word(n), builtin)


# ---------------------------------------------------------------------------
# Member access: "text".طریقہ()  and  list.طریقہ()
# ---------------------------------------------------------------------------
# property name -> (accepted types, value function)
_PROPERTIES = {
    fold_word("لمبائی"): (lambda o: isinstance(o, (str, list, ZDict)), lambda o: len(o)),
    fold_word("length"): (lambda o: isinstance(o, (str, list, ZDict)), lambda o: len(o)),
    fold_word("len"): (lambda o: isinstance(o, (str, list, ZDict)), lambda o: len(o)),
}

# method name -> (accepted types, arity, implementation(interp, args, obj))
def _m_append(interp, args, obj):
    obj.append(args[0])
    return obj


def _m_pop(interp, args, obj):
    idx = as_int(args[0]) if args else -1
    try:
        return obj.pop(idx)
    except IndexError:
        raise ZabaanRuntimeError("انڈیکس حد سے باہر ہے", "pop index out of range")


def _m_reverse(interp, args, obj):
    obj.reverse()
    return obj


def _m_sort(interp, args, obj):
    try:
        obj.sort()
    except TypeError:
        raise ZabaanRuntimeError(
            "فہرست کو ترتیب دینے کے لیے تمام عناصر ایک قسم کے ہونے چاہییں",
            "Cannot sort a list with incomparable mixed types",
        )
    return obj


def _m_upper(interp, args, obj):
    return obj.upper()


def _m_lower(interp, args, obj):
    return obj.lower()


def _m_split(interp, args, obj):
    if not args:
        return obj.split()
    sep = args[0]
    if sep == "":
        return list(obj)
    return obj.split(sep)


def _m_replace(interp, args, obj):
    return obj.replace(args[0], args[1])


def _m_strip(interp, args, obj):
    return obj.strip()


def _m_starts(interp, args, obj):
    return obj.startswith(args[0])


def _m_ends(interp, args, obj):
    return obj.endswith(args[0])


def _m_contains(interp, args, obj):
    if isinstance(obj, list):
        return any(values_equal(args[0], x) for x in obj)
    return args[0] in obj


def _m_dkeys(interp, args, obj):
    return obj.keys()


def _m_dvalues(interp, args, obj):
    return obj.values()


def _m_ditems(interp, args, obj):
    return obj.items()


def _m_ddelete(interp, args, obj):
    obj.delete(args[0])
    return obj


def _m_dmerge(interp, args, obj):
    other = args[0]
    if not isinstance(other, ZDict):
        raise ZabaanRuntimeError("ضم کے لیے دوسری دلیل ڈکشنری ہونی چاہیے", "merge expects a dict")
    obj.merge(other)
    return obj


def _m_dcontains(interp, args, obj):
    return obj.has(args[0])


# name -> list of (accepted_types, arity, implementation); first type match wins
_METHODS: dict[str, list[tuple[tuple[type, ...], "int | tuple[int, int | None]", Callable]]] = {}


def _reg_method(names, types, arity, fn):
    for n in names:
        _METHODS.setdefault(fold_word(n), []).append((types, arity, fn))


_reg_method(["شامل", "append", "push"], (list,), 1, _m_append)
_reg_method(["نکالو", "pop"], (list,), (0, 1), _m_pop)
_reg_method(["الٹ", "reverse"], (list,), 0, _m_reverse)
_reg_method(["ترتیب", "sort"], (list,), 0, _m_sort)
_reg_method(["موجود", "contains", "includes"], (list, str), 1, _m_contains)
_reg_method(["اوپری", "upper"], (str,), 0, _m_upper)
_reg_method(["نیچے", "lower"], (str,), 0, _m_lower)
_reg_method(["ٹکڑے", "split"], (str,), (0, 1), _m_split)
_reg_method(["بدلو", "replace"], (str,), 2, _m_replace)
_reg_method(["ٹرم", "strip", "trim"], (str,), 0, _m_strip)
_reg_method(["شروع", "starts_with", "startsWith"], (str,), 1, _m_starts)
_reg_method(["اختتام", "ends_with", "endsWith"], (str,), 1, _m_ends)

# dictionary methods
_reg_method(["چابیاں", "keys"], (ZDict,), 0, _m_dkeys)
_reg_method(["اقدار", "values"], (ZDict,), 0, _m_dvalues)
_reg_method(["جوڑے", "items", "entries"], (ZDict,), 0, _m_ditems)
_reg_method(["حذف", "delete", "remove"], (ZDict,), 1, _m_ddelete)
_reg_method(["ضم", "merge", "update"], (ZDict,), 1, _m_dmerge)
_reg_method(["موجود", "contains", "has"], (ZDict,), 1, _m_dcontains)


def get_member(interp, obj: Any, name: str, line: int) -> Any:
    key = fold_word(name)

    if key in _PROPERTIES:
        ok, getter = _PROPERTIES[key]
        if ok(obj):
            return getter(obj)

    candidates = _METHODS.get(key)
    if candidates:
        for types, arity, fn in candidates:
            if isinstance(obj, types):

                def bound(interp2, args, _obj=obj, _fn=fn):
                    return _fn(interp2, args, _obj)

                return BuiltinFunction(name=name, fn=bound, arity=arity)
        raise ZabaanRuntimeError(
            f"طریقہ «{name}» اس قسم پر نہیں چلتا",
            f"Method {name!r} is not available on {type_name(obj)}",
            line=line,
        )

    raise ZabaanRuntimeError(
        f"«{type_name(obj)}» میں خاصیت یا طریقہ «{name}» موجود نہیں",
        f"No property or method {name!r} on {type_name(obj)}",
        line=line,
    )
