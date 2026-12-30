"""Built-in documentation used by hover and completion in the LSP/editors.

The public helper is :func:`documentation_for`; the :data:`DOCS` map is keyed
by the *folded* spelling so every Urdu/Roman/English alias shows the same
help.
"""

from __future__ import annotations

from .lexer import _RAW_KEYWORDS
from .tokens import TT
from .builtins import SPECS
from .urdu import fold_word


def _md(title: str, body: str, example: str | None = None) -> str:
    out = f"**{title}**\n\n{body}"
    if example:
        out += f"\n\n```zaban\n{example}\n```"
    return out


# ---------------------------------------------------------------------------
# Keyword documentation, keyed by token type
# ---------------------------------------------------------------------------
KEYWORD_DOCS: dict[str, tuple[str, str, str | None]] = {
    TT.IF: ("اگر / agar / if", "شرطی بیان۔ شرط سچ ہو تو بلاک چلتا ہے۔", "اگر عمر >= 18 {\n    کہو \"بالغ\"\n}"),
    TT.ELSE: ("ورنہ / warna / else", "اگر کی شرط غلط ہو تو یہ بلاک چلتا ہے۔", "اگر سچ { کہو \"ہاں\" } ورنہ { کہو \"نہیں\" }"),
    TT.WHILE: ("جب / jab / while", "جب تک شرط سچ ہے، بلاک دہراتا ہے۔", "رکھو i = 0\nجب i < 3 {\n    کہو i\n    i += 1\n}"),
    TT.FOR: ("ہر / har / for", "for-each لوپ؛ کسی فہرست، ڈکشنری، متن یا عدد پر چلتا ہے۔", "ہر نام میں [\"علی\", \"سارا\"] {\n    کہو نام\n}"),
    TT.IN: ("میں / mein / in", "لوپ کا حصہ (ہر x میں ...) یا رکنیت کا آپریٹر (x میں فہرست)۔", "کہو 2 میں [1, 2, 3]   # سچ"),
    TT.PRINT: ("کہو / kaho / print", "اقدار کو آؤٹ پٹ پر چھاپتا ہے؛ متعدد اقدار کو کوما سے جدا کریں۔", 'کہو "نام:", نام'),
    TT.LET: ("رکھو / rakho / let", "نیا متغیر بناتا ہے (اختیاری ابتدائی قدر کے ساتھ)۔", "رکھو عمر = 20"),
    TT.FUNC: ("فنکشن / function / fn", "نیا فنکشن تعریف کرتا ہے۔", "فنکشن جمع(a, b) {\n    واپس a + b\n}"),
    TT.RETURN: ("واپس / wapis / return", "فنکشن سے قدر واپس کرتا ہے۔", "واپس n * 2"),
    TT.TRUE: ("سچ / sach / true", "منطقی قدر true۔", None),
    TT.FALSE: ("جھوٹ / jhoot / false", "منطقی قدر false۔", None),
    TT.NULL: ("خالی / khali / null", "خالی/null قدر۔", None),
    TT.AND: ("اور / aur / and", "منطقی AND (شارٹ سرکٹ)۔", "اگر عمر > 0 اور نام != \"\" { ... }"),
    TT.OR: ("یا / ya / or", "منطقی OR (شارٹ سرکٹ)۔", None),
    TT.NOT: ("نہیں / nahi / not", "منطقی نفی۔", "اگر نہیں مکمل { ... }"),
    TT.BREAK: ("توڑو / toro / break", "موجودہ لوپ فوراً ختم کرتا ہے۔", None),
    TT.CONTINUE: ("چھوڑو / chhodo / continue", "لوپ کی موجودہ تکرار چھوڑ کر اگلی پر جاتا ہے۔", None),
    TT.IMPORT: ("درآمد / import", "دوسری .zb فائل کا کوڈ درآمد کرتا ہے۔", 'درآمد "ریاضی.zb" بطور ریاضی\nکہو ریاضی.جمع(2, 3)'),
    TT.AS: ("بطور / as", "درآمد شدہ ماڈیول کا نام مقرر کرتا ہے۔", 'درآمد "ریاضی.zb" بطور ریاضی'),
    TT.TRY: ("کوشش / try", "خطرناک کوڈ کا بلاک؛ غلطی پکڑی جا سکتی ہے۔", "کوشش {\n    کہو 1 / 0\n} پکڑو غ {\n    کہو غ.پیغام\n}"),
    TT.CATCH: ("پکڑو / catch", "کوشش بلاک کی غلطی سنبھالتا ہے؛ غلطی کی قدر ایک ڈکشنری ہے۔", "پکڑو غ { کہو غ.پیغام }"),
    TT.FINALLY: ("آخرکار / finally", "ہمیشہ چلنے والا بلاک، خواہ غلطی آئے یا نہ۔", "آخرکار { کہو \"صفائی\" }"),
}

# ---------------------------------------------------------------------------
# Built-in documentation, keyed by the canonical (first) name in SPECS
# ---------------------------------------------------------------------------
BUILTIN_DOCS: dict[str, tuple[str, str, str | None]] = {
    "پوچھو": ("پوچھو([سوال]) -> متن", "صارف سے ایک سطر ان پٹ لیتی ہے۔", 'رکھو نام = پوچھو("نام؟ ")'),
    "لمبائی": ("لمبائی(x) -> عدد", "متن، فہرست یا ڈکشنری کے عناصر کی تعداد۔", "لمبائی(\"اردو\")  # 4"),
    "قسم": ("قسم(x) -> متن", "قدر کی قسم کا نام: عدد/متن/منطقی/فہرست/ڈکشنری/فنکشن/خالی۔", None),
    "متن": ("متن(x) -> متن", "قدر کو متن میں بدلتی ہے۔", None),
    "عدد": ("عدد(x) -> عدد", "متن/قدر کو عدد میں بدلتی ہے؛ اردو ہندسے بھی سمجھتی ہے۔", 'عدد("۱۲۳")  # 123'),
    "شامل": ("شامل(فہرست, چیز) -> فہرست", "فہرست کے آخر میں چیز شامل کرتی ہے (append)۔", None),
    "نکالو": ("نکالو(فہرست, انڈیکس?) -> قدر", "انڈیکس (ڈیفالٹ آخری) سے عنصر نکال کر واپس دیتی ہے۔", None),
    "حد": ("حد(آخر) / حد(شروع, آخر) -> فہرست", "اعداد کی فہرست؛ آخری حد خارجی ہے۔ inclusive رینج کے لیے .. استعمال کریں۔", "حد(1, 6)  # [1,2,3,4,5]"),
    "جوڑو": ("جوڑو(فہرست, جداکنندہ?) -> متن", "فہرست کے عناصر کو جوڑ کر متن بناتی ہے۔", 'جوڑو(["ا","ب"], "-")  # "ا-ب"'),
    "ٹکڑے": ("ٹکڑے(متن, جدا?) -> فہرست", "متن کو جداکنندہ پر توڑتی ہے؛ خالی جدا ہر حرف الگ کرتا ہے۔", 'ٹکڑے("a,b", ",")'),
    "بدلو": ("بدلو(متن, پرانا, نیا) -> متن", "پرانے حصے کو نئے سے بدلتی ہے۔", None),
    "اوپری": ("اوپری(متن) -> متن", "انگریزی حروف بڑے (UPPERCASE) کرتی ہے۔", None),
    "نیچے": ("نیچے(متن) -> متن", "انگریزی حروف چھوٹے (lowercase) کرتی ہے۔", None),
    "ٹرم": ("ٹرم(متن) -> متن", "آغاز و انتہا کی خالی جگہ ہٹاتی ہے۔", None),
    "مطلق": ("مطلق(x) -> عدد", "absolute value |x|۔", None),
    "گول": ("گول(x, رقوم?) -> عدد", "عدد کو گول کرتی ہے۔", None),
    "فرش": ("فرش(x) -> عدد", "floor (نیچے والا صحیح عدد)۔", None),
    "چھت": ("چھت(x) -> عدد", "ceil (اوپر والا صحیح عدد)۔", None),
    "طاقت": ("طاقت(a, b) -> عدد", "a کی b طاقت (a**b)۔", None),
    "زیادہ": ("زیادہ(...) -> قدر", "سب سے بڑی قدر؛ فہرست بھی دے سکتے ہیں۔", "زیادہ(3, 9, 2)  # 9"),
    "کم": ("کم(...) -> قدر", "سب سے چھوٹی قدر۔", None),
    "رینڈم": ("رینڈم() / رینڈم(n) / رینڈم(a,b)", "بےترتیب عدد: [0,1)، 0..n-1، یا a..b (شامل)۔", "رینڈم(1, 100)"),
    "موجود": ("موجود(کنٹینر, چیز) -> منطقی", "رکنیت/تلاش؛ فہرست، ڈکشنری یا متن پر۔", 'موجود([1,2], 2)  # سچ'),
    "چابیاں": ("چابیاں(ڈکشنری) -> فہرست", "ڈکشنری کی تمام کلیدیں۔", None),
    "اقدار": ("اقدار(ڈکشنری) -> فہرست", "ڈکشنری کی تمام قدریں۔", None),
    "جوڑے": ("جوڑے(ڈکشنری) -> فہرست", "ہر [کلید, قدر] جوڑے کی فہرست۔", None),
    "حذف": ("حذف(ڈکشنری, کلید) -> ڈکشنری", "کلید اور اس کی قدر حذف کرتی ہے۔", None),
    "ضم": ("ضم(ڈکشنری, دوسری) -> ڈکشنری", "دوسری ڈکشنری کے جوڑے پہلی میں ملاتی ہے۔", None),
    "پھینکو": ("پھینکو(قدر?)", "ایک غلطی/استثنا پھینکتی ہے جسے پکڑو سے سنبھالا جا سکتا ہے۔", 'پھینکو("غلط پیغام")'),
    "ترجمہ": (
        "ترجمہ(کوڈ, سمت?) -> متن",
        "انگریزی/رومن کوڈ کو اردو میں یا اردو کوڈ کو انگریزی میں بدلتی ہے۔ سمت: \"ur\"، \"en\"، \"roman\" یا \"auto\" (خودکار)۔",
        'رکھو نیا = ترجمہ(\'kaho "ہیلو"\', "ur")\nکہو نیا',
    ),
}

# Method docs keyed by folded method name (aliases share the folded key only
# when they fold equal; English aliases get their own entries below).
METHOD_DOCS: dict[str, str] = {
    "append": _md("فہرست.شامل(x)", "فہرست کے آخر میں x شامل کریں۔"),
    "push": _md("فہرست.push(x)", "append کا عرفی نام۔"),
    "pop": _md("فہرست.نکالو(i?)", "عنصر نکال کر واپس کریں۔"),
    "reverse": _md("فہرست.الٹ()", "فہرست کو الٹ دیں (in place)۔"),
    "sort": _md("فہرست.ترتیب()", "فہرست کو ترتیب دیں (in place)۔"),
    "contains": _md("کنٹینر.موجود(x)", "کیا x موجود ہے؟"),
    "upper": _md("متن.اوپری()", "بڑے حروف۔"),
    "lower": _md("متن.نیچے()", "چھوٹے حروف۔"),
    "split": _md("متن.ٹکڑے(جدا?)", "جداکنندہ پر تقسیم۔"),
    "replace": _md("متن.بدلو(پرانا, نیا)", "حصہ تبدیل کریں۔"),
    "strip": _md("متن.ٹرم()", "خالی جگہ ہٹائیں۔"),
    "trim": _md("متن.trim()", "strip کا عرفی نام۔"),
    "starts_with": _md("متن.شروع(حصہ)", "کیا متن حصہ سے شروع ہوتا ہے؟"),
    "ends_with": _md("متن.اختتام(حصہ)", "کیا متن حصہ پر ختم ہوتا ہے؟"),
    "keys": _md("ڈکشنری.چابیاں()", "تمام کلیدیں۔"),
    "values": _md("ڈکشنری.اقدار()", "تمام قدریں۔"),
    "items": _md("ڈکشنری.جوڑے()", "[کلید, قدر] جوڑے۔"),
    "delete": _md("ڈکشنری.حذف(کلید)", "کلید حذف کریں۔"),
    "merge": _md("ڈکشنری.ضم(دوسری)", "دوسری ڈکشنری ضم کریں۔"),
}


def _build_docs() -> dict[str, str]:
    docs: dict[str, str] = {}

    # Keywords: every spelling (Urdu + aliases) maps to its token-type doc.
    for raw, tt in _RAW_KEYWORDS.items():
        info = KEYWORD_DOCS.get(tt)
        if info is None:
            continue
        title, body, example = info
        docs[fold_word(raw)] = _md(title, body, example)

    # Built-ins: every registered alias maps to the canonical documentation.
    for names, _arity, _fn in SPECS:
        canonical = names[0]
        info = BUILTIN_DOCS.get(fold_word(canonical))
        if info is None:
            markdown = _md(canonical, "بلٹ ان فنکشن۔")
        else:
            sig, body, example = info
            markdown = _md(sig, body, example)
        for name in names:
            docs[fold_word(name)] = markdown

    # Methods (English + the common Urdu names).
    for raw, markdown in METHOD_DOCS.items():
        docs[fold_word(raw)] = markdown
    urdu_methods = {
        "شامل": METHOD_DOCS["append"],
        "نکالو": METHOD_DOCS["pop"],
        "الٹ": METHOD_DOCS["reverse"],
        "ترتیب": METHOD_DOCS["sort"],
        "موجود": METHOD_DOCS["contains"],
        "اوپری": METHOD_DOCS["upper"],
        "نیچے": METHOD_DOCS["lower"],
        "ٹکڑے": METHOD_DOCS["split"],
        "بدلو": METHOD_DOCS["replace"],
        "ٹرم": METHOD_DOCS["strip"],
        "شروع": METHOD_DOCS["starts_with"],
        "اختتام": METHOD_DOCS["ends_with"],
        "چابیاں": METHOD_DOCS["keys"],
        "اقدار": METHOD_DOCS["values"],
        "جوڑے": METHOD_DOCS["items"],
        "حذف": METHOD_DOCS["delete"],
        "ضم": METHOD_DOCS["merge"],
    }
    for raw, markdown in urdu_methods.items():
        docs[fold_word(raw)] = markdown

    return docs


DOCS: dict[str, str] = _build_docs()


def documentation_for(word: str) -> str | None:
    if not word:
        return None
    return DOCS.get(fold_word(word))
