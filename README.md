# زبان · Zabān

### ایک پروگرامنگ زبان جو اردو میں چلتی ہے — a programming language that runs in Urdu.

[![Zabān preview](docs/assets/preview.png)](docs/index.html)

🌐 **Website:** https://hasaanamerravid-source.github.io/zaban-language/ &nbsp;·&nbsp;
📦 **Latest release:** [v1.1.0 + VS Code `.vsix`](https://github.com/hasaanamerravid-source/zaban-language/releases/latest)

**زبان (Zabān)** is a small but *real* programming language with a full
implementation — lexer, parser, tree-walking interpreter, REPL, standard
library, examples and a test suite. You can write it in **Urdu script**
(`اگر`, `کہو`, `رکھو`, `فنکشن`, `واپس` …) **or** in **Roman Urdu / English**
(`agar`, `kaho`, `rakho`, `fn`, `wapis` …). Urdu identifiers, Urdu numerals
(`۰۱۲۳`) and Urdu punctuation (`، ؛ ۔`) all work.

```
⁦فنکشن⁩ ⁦جمع⁩(a, b) {
    ⁦واپس⁩ a + b
}

⁦رکھو⁩ ⁦نام⁩ = "علی"
⁦کہو⁩ "ہیلو،", ⁦نام⁩, "! 3 + 4 =", ⁦جمع⁩(3, 4)

⁦ہر⁩ i ⁦میں⁩ 1..5 {
    ⁦کہو⁩ i, "کا مربع", i * i
}
```

```
⁦ہیلو⁩، ⁦علی⁩ ! 3 + 4 = 7
1 ⁦کا⁩ ⁦مربع⁩ 1
2 ⁦کا⁩ ⁦مربع⁩ 4
3 ⁦کا⁩ ⁦مربع⁩ 9
4 ⁦کا⁩ ⁦مربع⁩ 16
5 ⁦کا⁩ ⁦مربع⁩ 25
```

---

## فہرست / Table of contents

- [خصوصیات / Features](#خصوصیات--features)
- [فوری آغاز / Quick start](#فوری-آغاز--quick-start)
- [پہلا پروگرام / Your first program](#پہلا-پروگرام--your-first-program)
- [زبان کی سیر / Language tour](#زبان-کی-سیر--language-tour)
- [مطلوبہ الفاظ / Keywords](#مطلوبہ-الفاظ--keywords)
- [آپریٹرز اور رموز / Operators & punctuation](#آپریٹرز-اور-رموز--operators--punctuation)
- [بلٹ ان فنکشنز / Built-in functions](#بلٹ-ان-فنکشنز--built-in-functions)
- [طریقے / Methods](#طریقے--methods)
- [ڈکشنری، غلطیاں، ماڈیولز، انٹرپولیشن](#زبان-کی-سیر--language-tour)
- [کوڈ کا ترجمہ / Translation](#کوڈ-کا-ترجمہ--translation)
- [REPL](#repl)
- [ایڈیٹر سپورٹ / Editor support](#ایڈیٹر-سپورٹ--editor-support)
- [مثالیں / Examples](#مثالیں--examples)
- [ٹیسٹ / Tests](#ٹیسٹ--tests)
- [پروجیکٹ کی ساخت / Project structure](#پروجیکٹ-کی-ساخت--project-structure)
- [اندرونِ زبان / How it works](#اندرونِ-زبان--how-it-works)
- [حدود اور روڈ میپ / Limitations & roadmap](#حدود-اور-روڈمیپ)
- [لائسنس / License](#لائسنس--license)

---

## خصوصیات / Features

- **دو لسانی نحو / bilingual syntax** — every keyword has an Urdu form and a
  Roman-Urdu/English alias. Mix them freely.
- **اردو شناخت کنندگان / Urdu identifiers** — variable and function names can
  be Urdu (`رکھو عمر = 20`).
- **اردو ہندسے / Urdu numerals** — `۰۱۲۳۴۵۶۷۸۹` *and* `٠١٢٣٤٥٦٧٨٩` are parsed
  as numbers, alongside `0-9`.
- **اردو اوقاف / Urdu punctuation** — `،` works as a comma, `؛` and `۔` as
  statement terminators.
- **کی بورڈ کی معافی / keyboard forgiving** — different Urdu keyboard variants
  of ہ/ه and ی/ي, plus diacritics and kashida, are folded to the same word.
- **حقیقی زبان کے اجزاء / real language features**:
  - variables, assignment and compound assignment (`+= -= *= /=`)
  - numbers, strings, booleans, null, lists
  - arithmetic, comparison, logical operators, inclusive `..` range, `in`
  - `if / else if / else`, `while`, `for-each`, `break`, `continue`
  - `match` / `صورت` with an optional default
  - multi-line strings: `"""..."""` (plain or `f"""..."""` with interpolation)
  - destructuring: `رکھو [a، b] = [1, 2]` and `رکھو {x: a} = {...}`
  - file I/O (`فائل_پڑھو` / `فائل_لکھو`) and JSON (`جے_پڑھو` /
    `جے_لکھو`) built-ins
  - **classes** via `کلاس` blocks: fields, methods, `یہ` (this),
    instantiation by calling the class name
  - number-to-words (`الفاظ_میں`), circular import detection and
    explicit import export lists (`درآمد "x.zb" بطور [a, b]`)
  - functions, parameters, return values, recursion, **closures**
  - list indexing (including negative indices) and index assignment
  - **dictionaries / objects** (`{نام: "علی"}`) with dot & bracket access,
    keys/values/items, merge and delete
  - **error handling** with `کوشش / پکڑو / آخرکار` (try/catch/finally) and
    `پھینکو` (throw)
  - **modules** via `درآمد "file.zb" بطور نام` (import … as) with caching
  - **string interpolation** with `f"..."` / `ق"..."`
  - string/list/dict methods and a rich built-in library
  - lexical block scoping
- **کوڈ ترجمہ / code translation** — `ترجمہ(code, "ur"|"en"|"roman"|"auto")`
  converts English/Roman-Urdu code to Urdu and back; also a CLI
  (`zaban translate`) and an auto-detect mode.
- **ہر ایڈیٹر / every editor** — a dependency-free **LSP server**
  (`zaban-lsp`: diagnostics, completion, hover, outline) plus a VS Code
  extension and Vim/Neovim/Emacs/Sublime/TextMate/JetBrains/Helix support.
- **دوستانہ غلطیاں / friendly errors** — every error has an Urdu message, an
  English explanation and a line/column number.
- **انٹرایکٹو REPL** with multi-line block entry and persistent variables.
- **قابلِ انسٹال / installable** — `pip install -e .` provides the
  `zaban`, `zaban-lsp` and `zaban-translate` commands.
- **صفر انحصار / zero runtime dependencies** — standard-library Python only.

> **نوٹ برائے اردو رسم الخط:** کوڈ ایڈیٹر میں اردو کبھی کبھی right-to-left
> وجہ سے ملا جلا نظر آتا ہے مگر فائل مکمل UTF-8 ہے اور زبان بالکل درست چلتی
> ہے۔ اگر آپ کے ایڈیٹر/ٹرمینل میں اردو کوڈ اچھا نہ لگے تو **Roman-Urdu
> aliases** استعمال کریں — زبان اسی طرح چلے گی۔

---

## فوری آغاز / Quick start

آپ کو صرف **Python 3.10+** چاہیے (ٹیسٹ Python 3.13 پر ہوئے)۔ کوئی پیکج
انسٹال کرنے کی ضرورت نہیں۔

```bash
cd zaban-language

# REPL (interactive)
python3 -m zaban

# run a file
python3 -m zaban examples/01_hello.zb

# run a one-liner
python3 -m zaban -c 'کہو "ہیلو زبان"'

# or use the launcher
python3 run.py examples/06_fizzbuzz.zb

# check syntax only (editors/CI)
python3 -m zaban --check examples/12_modules.zb

# translate English/Roman code <-> Urdu
python3 -m zaban translate --to ur  mycode.zb
python3 -m zaban translate --to en  mycode.zb

# install the `zaban`, `zaban-lsp`, `zaban-translate` commands
python3 -m pip install -e .

# install editor support (VS Code family + Vim/Neovim)
bash editors/install.sh

# run the test suite (180 tests)
python3 -m unittest discover -s tests -v
```

> **ایڈیٹرز:** VS Code/Cursor/VSCodium کے لیے `bash editors/install.sh`
> کافی ہے۔ Neovim, Emacs, Sublime, Helix اور JetBrains کی تفصیلات
> [editors/README.md](editors/README.md) میں ہیں۔

---

## پہلا پروگرام / Your first program

فائل `hello.zb` بنائیں:

```
# یہ تبصرہ ہے / this is a comment
⁦رکھو⁩ ⁦نام⁩ = "دنیا"
⁦کہو⁩ "ہیلو،", ⁦نام⁩, "!"
```

چلائیں:

```bash
python3 -m zaban hello.zb
```

```
⁦ہیلو⁩، ⁦دنیا⁩ !
```

نیا سطر بیان ختم کرتی ہے؛ متبادل کے طور پر `;`، `؛` یا `۔` استعمال کر سکتے
ہیں۔ متعدد اقدار کو `,` یا `،` سے جدا کریں۔

---

## زبان کی سیر / Language tour

### متغیرات اور حساب / Variables & arithmetic

```
⁦رکھو⁩ ⁦عمر⁩ = 25
⁦رکھو⁩ ⁦اگلا⁩ = ⁦عمر⁩ + 1
⁦عمر⁩ += 1
⁦کہو⁩ "عمر", ⁦عمر⁩, "اور اگلا سال", ⁦اگلا⁩

⁦کہو⁩ 7 / 2        # 3.5
⁦کہو⁩ 17 % 5       # 2
⁦کہو⁩ ۱۰ + ۵       # 15  (Urdu digits)
```

### شرائط / Conditions

```
⁦اگر⁩ ⁦عمر⁩ >= 18 {
    ⁦کہو⁩ "آپ بالغ ہیں"
} ⁦ورنہ⁩ ⁦اگر⁩ ⁦عمر⁩ >= 13 {
    ⁦کہو⁩ "نوعمر"
} ⁦ورنہ⁩ {
    ⁦کہو⁩ "بچے"
}
```

`ورنہ` کو `}` کے بعد اگلی سطر پر بھی رکھ سکتے ہیں۔

### لوپس / Loops

```
# while
⁦رکھو⁩ ⁦گنتی⁩ = 3
⁦جب⁩ ⁦گنتی⁩ > 0 {
    ⁦کہو⁩ ⁦گنتی⁩
    ⁦گنتی⁩ -= 1
}

# for-each over a list
⁦ہر⁩ ⁦پھل⁩ ⁦میں⁩ ["سیب", "کیلا", "آم"] {
    ⁦کہو⁩ ⁦پھل⁩
}

# indexed for: (item، index)
⁦ہر⁩ (⁦i⁩، ⁦قدر⁩) ⁦میں⁩ [10, 20, 30] {
    ⁦کہو⁩ i، قدر
}

# inclusive range 1..5
⁦ہر⁩ i ⁦میں⁩ 1..5 {
    ⁦اگر⁩ i == 3 { ⁦چھوڑو⁩ }   # continue
    ⁦اگر⁩ i == 5 { ⁦توڑو⁩ }    # break
    ⁦کہو⁩ i
}
```

### فنکشنز / Functions

```
⁦فنکشن⁩ ⁦فیکٹوریل⁩(n) {
    ⁦اگر⁩ n <= 1 { ⁦واپس⁩ 1 }
    ⁦واپس⁩ n * ⁦فیکٹوریل⁩(n - 1)
}
⁦کہو⁩ ⁦فیکٹوریل⁩(5)     # 120
```

Functions close over their defining scope, so counters and private state work:

```
⁦فنکشن⁩ ⁦کاؤنٹر_بناؤ⁩() {
    ⁦رکھو⁩ x = 0
    ⁦فنکشن⁩ ⁦اضافہ⁩() { x += 1; ⁦واپس⁩ x }
    ⁦واپس⁩ ⁦اضافہ⁩
}
⁦رکھو⁩ c = ⁦کاؤنٹر_بناؤ⁩()
⁦کہو⁩ c()    # 1
⁦کہو⁩ c()    # 2
```

### کلاس / Classes

```
کلاس شخص {
    رکھو نام = "علی"
    فنکشن نماں(ن) { واپس ن }
}
رکھو p = شخص()
کہو p.نام
کہو p.نماں("ہارون")
```

کلاس بلاک میں صرف `رکھو` (fields) اور `فنکشن` (methods) ہیں۔
instance بنانے کے لیے کلاس کا نام `()` کال کر دیں؛
مثلاً تھارے میں `یہ` (this) current instance کو دکھائے گا۔

```
کلاس کلہ {
    رکھو x = 5
    فنکشن اضافہ(ن) { واپس یہ.x + ن }
}
رکھو o = کلہ()
کہو o.اضافہ(3)    # 8
```

### فہرستیں اور متن / Lists & strings

```
⁦رکھو⁩ ⁦ل⁩ = [10, 20, 30]
⁦ل⁩[1] = 25
⁦شامل⁩(⁦ل⁩, 40)
⁦کہو⁩ ⁦ل⁩                 # [10, 25, 30, 40]
⁦کہو⁩ ⁦ل⁩[-1]             # 40
⁦کہو⁩ ⁦لمبائی⁩(⁦ل⁩)         # 4

⁦رکھو⁩ ⁦نام⁩ = "  اردو  "
⁦کہو⁩ ⁦نام⁩.⁦ٹرم⁩().⁦اوپری⁩()
⁦کہو⁩ "a,b,c".⁦ٹکڑے⁩(",")
⁦کہو⁩ "زبان" ⁦میں⁩ "اردو زبان"   # سچ
```

### ان پٹ / Input

```
⁦رکھو⁩ ⁦نام⁩ = ⁦پوچھو⁩("آپ کا نام؟ ")
⁦کہو⁩ "خوش آمدید", ⁦نام⁩
⁦رکھو⁩ ⁦عمر⁩ = ⁦عدد⁩(⁦پوچھو⁩("عمر؟ "))
⁦کہو⁩ "اگلے سال", ⁦عمر⁩ + 1
```

اسکرپٹ کے بعد آنے والے arguments `دلائل` (یا `args`) فہرست میں دستیاب ہیں:

```bash
python3 -m zaban script.zb ⁦علی⁩ 20
```

### ڈکشنری / Dictionaries (objects)

```
⁦رکھو⁩ ⁦شخص⁩ = {⁦نام⁩: "علی", ⁦عمر⁩: 20}
⁦کہو⁩ ⁦شخص⁩.⁦نام⁩                 # علی  (dot access)
⁦کہو⁩ ⁦شخص⁩["عمر"]              # 20   (bracket access)

⁦شخص⁩.⁦عمر⁩ = 21                # update
⁦شخص⁩["شہر"] = "لاہور"        # add new key

⁦کہو⁩ ⁦چابیاں⁩(⁦شخص⁩)             # [نام, عمر, شہر]
⁦کہو⁩ ⁦اقدار⁩(⁦شخص⁩)              # [علی, 21, لاہور]
⁦کہو⁩ "شہر" ⁦میں⁩ ⁦شخص⁩           # سچ (membership)

⁦ہر⁩ ⁦کلید⁩ ⁦میں⁩ ⁦شخص⁩ { ⁦کہو⁩ ⁦کلید⁩ }   # iterate over keys
```

Keys are keyboard-folded just like identifiers, so `شخص.نام` and
`شخص["نام"]` always agree. `حذف(d, k)` removes a key, `ضم(d, other)` merges,
and `.چابیاں()/.اقدار()/.جوڑے()` methods also work.

### غلطیوں کا انتظام / Error handling

```
⁦کوشش⁩ {
    ⁦کہو⁩ 10 / 0
} ⁦پکڑو⁩ ⁦غلطی⁩ {
    ⁦کہو⁩ "مسئلہ:", ⁦غلطی⁩.⁦پیغام⁩     # error message
} ⁦آخرکار⁩ {
    ⁦کہو⁩ "یہ ہمیشہ چلتا ہے"
}

# own errors:
⁦پھینکو⁩("غلط پیغام")
```

The caught value is a dictionary with `پیغام`, `قسم`, `سطر` (and `انگریزی`
for built-in errors). `آخرکار` runs even when `واپس` leaves a function.

### ماڈیولز / Modules

```
⁦درآمد⁩ "ریاضی.zb" ⁦بطور⁩ ⁦ریاضی⁩
⁦کہو⁩ ⁦ریاضی⁩.⁦جمع⁩(2, 3)

⁦درآمد⁩ "ریاضی.zb"        # star import: names become direct
⁦کہو⁩ ⁦جمع⁩(2, 3)
```

Paths are relative to the importing file; modules are cached and get their
own scope. The file extension `.zb` may be omitted.

### انٹرپولیشن / String interpolation

Only `f"..."` / `ق"..."` interpolate `{expr}`; ordinary strings stay literal.

```
⁦رکھو⁩ ⁦نام⁩ = "سارا"
⁦کہو⁩ f"ہیلو {نام}!"          # ہیلو سارا!
⁦کہو⁩ f"جواب {2 + 3 * 4}"     # جواب 14
```

---

## کوڈ کا ترجمہ / Translation

زبان includes a **code translator** that converts the language's vocabulary
between Urdu script, English keywords and Roman Urdu — without touching text
inside strings or comments.

**Inside the language:**

```
⁦رکھو⁩ ⁦اردو⁩ = ⁦ترجمہ⁩('print 2 + 3', "ur")     # کہو ۲ + ۳
⁦کہو⁩ ⁦ترجمہ⁩('کہو "ہیلو"', "en")              # print "ہیلو"
⁦کہو⁩ ⁦ترجمہ⁩("کہو سچ")                         # auto: Urdu -> print true
```

`ترجمہ(code, to)` where `to` is `"ur"`, `"en"`, `"roman"` or `"auto"`
(default). `auto` detects the script of the keywords and flips direction.

**On the command line:**

```bash
python3 -m zaban translate --to ur  src.zb > src_ur.zb
python3 -m zaban translate --to en  src_ur.zb
python3 -m zaban translate --to roman src.zb
echo 'kaho 1' | python3 -m zaban translate      # auto -> Urdu
```

The translator maps keywords **and** built-in names (`len` ↔ `لمبائی`,
`append` ↔ `شامل`, …), converts numerals (`123` ↔ `۱۲۳`) and punctuation
(`,` ↔ `،`, `;` ↔ `؛`). Pass `--no-builtins`, `--no-digits` or
`--no-punctuation` to limit what is converted. User-defined variable and
function names are never renamed. Translated code is guaranteed to use valid
keywords, and the test suite verifies English ↔ Urdu round-trips produce
identical output.

---

## مطلوبہ الفاظ / Keywords

ہر اردو لفظ کے رومن/انگریزی متبادل بھی ہیں۔

| اردو | Roman / English aliases | مطلب / Meaning |
|---|---|---|
| `اگر` | `agar`, `if` | شرط / if |
| `ورنہ` | `warna`, `else` | وَرنہ / else |
| `جب` | `jab`, `while` | جب تک / while |
| `ہر` | `har`, `for` | ہر ایک / for-each |
| `میں` | `mein`, `men`, `in` | میں / in (loop & membership) |
| `کہو`, `لکھو` | `kaho`, `likho`, `bolo`, `print` | پرنٹ / print |
| `رکھو`, `بناؤ` | `rakho`, `banao`, `let`, `var` | متغیر بنانا / declare |
| `فنکشن`, `کام` | `function`, `fun`, `fn`, `kaam` | فنکشن / function |
| `واپس` | `wapis`, `return` | واپسی / return |
| `سچ` | `sach`, `true` | true |
| `جھوٹ` | `jhoot`, `false` | false |
| `خالی` | `khali`, `null`, `none` | null |
| `اور` | `aur`, `and` | logical and |
| `یا` | `ya`, `or` | logical or |
| `نہیں` | `nahi`, `nahin`, `not` | logical not |
| `توڑو`, `روکو` | `toro`, `roko`, `break` | break loop |
| `چھوڑو`, `اگلا` | `chhodo`, `skip`, `agla`, `continue` | continue loop |
| `ورنہ_اگر` | `warna_agar`, `elif` | ورنہ اگر / else if |
| `کلاس` | `class` | کلاس تعریف |
| `ملائیں` | `match`, `milayein` | موڈ / match |
| `صورت` | `case`, `surat` | صورت / case |
| `پرنٹ` | `print`, `bol` | پرنٹ / print |
| `بولو` | `print` | پرنٹ / print (roman-urdu) |
| `صحیح` | `true` | صحیح / true |
| `کوئی_نہیں` | `null`, `none` | کوئی_نہیں / null |
| `ختم` | `break` | ختم / break |
| `جاری_رکھو` | `continue` | جاری_رکھو / continue |

> `جاری` کو **continue** کا لفظ نہیں بنایا گیا تاکہ یہ عام لفظ متغیر کے نام
> کے لیے آزاد رہے۔ continue کے لیے `چھوڑو`، `اگلا` یا `جاری_رکھو` استعمال
> کریں۔

---

## آپریٹرز اور رموز / Operators & punctuation

| قسم | علامات |
|---|---|
| حساب | `+` `-` `*` `/` `%` |
| مرکب تفویض | `=` `+=` `-=` `*=` `/=` |
| موازنہ | `==` `!=` `<` `>` `<=` `>=` |
| منطقی | `اور`/`and`, `یا`/`or`, `نہیں`/`not` |
| حد / range | `..` (دونوں سرے شامل / inclusive) |
| رکنیت | `میں` / `in` |
| انڈیکس / خاصیت | `l[0]`, `text.طریقہ()` |
| فہرست | `[1, 2, 3]` |
| بلاک | `{ ... }` (indentation غیر اہم ہے) |
| کوما | `,` یا `،` (U+060C) |
| بیان ختم | نئی سطر، `;`، `؛` (U+061B) یا `۔` (U+06D4) |
| تبصرہ | `# ...` یا `// ...` |
| اردو ہندسے | `۰۱۲۳۴۵۶۷۸۹` (U+06F0–F9), `٠١٢٣٤٥٦٧٨٩` (U+0660–69) |
| اعشاریہ | `.` یا `٫` (U+066B) |
| فیصد | `%` یا `٪` (U+066A) |

**اقسام / Types:** `عدد` (number: int/float), `متن` (string), `منطقی`
(bool), `فہرست` (list), `فنکشن` (function), `خالی` (null).

سچائی کے اصول: `false`, `خالی`, `0`, `""` اور خالی فہرست `[]` جھوٹے ہیں؛
باقی سب سچے ہیں۔ نوٹ: زبان میں `1 == سچ` **غلط** ہے — بولین اور عدد الگ
اقسام ہیں۔

---

## بلٹ ان فنکشنز / Built-in functions

| اردو نام | Aliases | کام |
|---|---|---|
| `پوچھو(سوال?)` | `input`, `poochho`, `read` | ایک سطر ان پٹ لیں |
| `لمبائی(x)` | `len`, `length` | متن/فہرست کی لمبائی |
| `قسم(x)` | `type`, `typeof` | قسم کا نام |
| `متن(x)` | `str`, `string` | متن میں تبدیل |
| `عدد(x)` | `num`, `number`, `int` | عدد میں تبدیل (اردو ہندسے سمیت) |
| `شامل(ل, x)` | `append`, `push` | فہرست میں شامل (بدل دیتی ہے) |
| `نکالو(ل, i?)` | `pop` | انڈیکس نکال کر واپس |
| `حد(...)` | `range` | `حد(آخر)` یا `حد(شروع, آخر)` — آخر خارجی |
| `جوڑو(ل, جدا?)` | `join` | فہرست کو متن میں جوڑو |
| `ٹکڑے(متن, جدا?)` | `split` | متن کو فہرست میں توڑو |
| `بدلو(متن, پرانا, نیا)` | `replace` | substring تبدیل |
| `اوپری(متن)` | `upper` | بڑے حروف |
| `نیچے(متن)` | `lower` | چھوٹے حروف |
| `ٹرم(متن)` | `strip`, `trim` | اضافی خالی جگہ ہٹاؤ |
| `مطلق(x)` | `abs` | absolute value |
| `گول(x, ڈی?)` | `round` | round |
| `فرش(x)` | `floor` | floor |
| `چھت(x)` | `ceil` | ceiling |
| `طاقت(a, b)` | `pow` | a^b |
| `زیادہ(...)` | `max` | سب سے بڑا |
| `کم(...)` | `min` | سب سے چھوٹا |
| `رینڈم(...)` | `random` | `random()`, `random(n)`, `random(a,b)` |
| `موجود(container, x)` | `contains`, `includes` | رکنیت (membership) |
| `چابیاں(d)` | `keys` | ڈکشنری کی کلیدیں |
| `اقدار(d)` | `values` | ڈکشنری کی قدریں |
| `جوڑے(d)` | `items`, `entries` | `[کلید, قدر]` جوڑے |
| `حذف(d, k)` | `delete`, `remove_key` | کلید حذف کریں |
| `ضم(d, other)` | `merge` | ڈکشنری ضم کریں |
| `پھینکو(v)` | `throw` | استثنا پھینکیں |
| `ترجمہ(code, to?)` | `translate` | کوڈ کا ترجمہ (اردو/انگریزی/رومن) |
| `فائل_پڑھو(مسداد)` | `read_file` | فائل کا مواد (متن) |
| `فائل_لکھو(مسداد, متن)` | `write_file` | فائل میں متن لکھیں |
| `جے_پڑھو(متن)` | `json_parse`, `parse_json` | JSON متن پڑھیں (ڈکشنری/فہرست/اعداد) |
| `جے_لکھو(قدر)` | `json_stringify`, `stringify_json` | قدر کو JSON متن بنائیں |
| `الفاظ_میں(n)` | `num_to_words`, `number_to_words` | عدد کے الفاظ (انگریزی) |

---

## طریقے / Methods

```
⁦رکھو⁩ ⁦ل⁩ = [3, 1, 2]
⁦ل⁩.⁦ترتیب⁩()          # sort in place
⁦ل⁩.⁦الٹ⁩()            # reverse in place
⁦ل⁩.⁦شامل⁩(9)          # append
⁦ل⁩.⁦نکالو⁩()          # pop
⁦ل⁩.⁦موجود⁩(2)         # contains

"اردو".⁦لمبائی⁩       # property -> 4
"  hi ".⁦ٹرم⁩()       # strip
"hi".⁦اوپری⁩()        # HI
"a,b".⁦ٹکڑے⁩(",")     # split
"abc".⁦بدلو⁩("b", "B")
"hello".⁦شروع⁩("he")  # starts_with
"hello".⁦اختتام⁩("lo")# ends_with
```

---

## REPL

بغیر فائل کے چلائیں تو انٹرایکٹو REPL ملتا ہے (TTY پر):

```
$ python3 -m zaban
⁦زبان⁩ ❯ ⁦رکھو⁩ x = 10
⁦زبان⁩ ❯ ⁦کہو⁩ x * 2
20
⁦زبان⁩ ❯ ⁦اگر⁩ x > 5 {
   …    ⁦کہو⁩ "بڑا"
   … }
⁦بڑا⁩
```

REPL کمانڈز:

| کمانڈ | کام |
|---|---|
| `مدد` / `help` / `?` | فوری رہنما |
| `نیا` / `reset` / `صاف` | نیا صاف ماحول |
| `خروج` / `exit` / `quit` | باہر نکلیں |

`{ } ( ) [ ]` کھلے ہوں تو REPL خود بخود اگلی سطر کا انتظار کرتا ہے۔ پائپ
سے ان پٹ دینے پر پورا stdin ایک پروگرام سمجھ کر چلایا جاتا ہے۔

---

## ایڈیٹر سپورٹ / Editor support

زبان ships first-class editor tooling in [`editors/`](editors/README.md):

* **Language Server (`zaban-lsp`)** — a zero-dependency LSP server providing
  live diagnostics (with line/column), completion, hover docs and document
  symbols. Any LSP editor can use it.
* **VS Code / Cursor / VSCodium extension** — TextMate highlighting, snippets
  and a bundled LSP client. Install with:

  ```bash
  bash editors/install.sh            # extension + Vim files
  bash editors/install.sh --with-pip # also put zaban-lsp on PATH
  ```

* **Vim/Neovim** syntax + filetype + a ready
  [`zaban.lua`](editors/neovim/zaban.lua) LSP config.
* **Emacs** major mode ([`zaban-mode.el`](editors/emacs/zaban-mode.el)) with
  eglot instructions.
* **Sublime Text** syntax + LSP-package config.
* **TextMate bundle**, **JetBrains** (TextMate + LSP4IJ) and a **Helix**
  `languages.toml` snippet.
* A root [`.editorconfig`](.editorconfig) keeps UTF-8/LF/indentation consistent.

Keyword lists in all highlighters are generated from the live interpreter
tables by [`editors/build_editors.py`](editors/build_editors.py), so they never
drift from the language.

**RTL display:** mixed Urdu/Latin code can reorder visually in LTR code
views (GitHub, plain editors). The shipped `.zb` files and README code blocks
wrap each Urdu word in invisible Unicode bidi isolates (`U+2066 … U+2069`)
so they display in logical order; the lexer ignores those control characters.
Run `python3 editors/bidi_wrap.py` to apply this to your own files.

---

## مثالیں / Examples

`examples/` فولڈر میں تیرہ نمبر والی مثالیں اور ایک ماڈیول (`riyazi.zb`) ہے:

| فائل | موضوع |
|---|---|
| `01_hello.zb` | پہلا پروگرام، اردو اوقاف |
| `02_variables.zb` | متغیرات، حساب، اردو ہندسے، قسمیں |
| `03_control_flow.zb` | if/else، while، for، break/continue |
| `04_functions.zb` | فنکشنز، recursion، first-class functions |
| `05_lists_strings.zb` | فہرستیں، طریقے، membership |
| `06_fizzbuzz.zb` | روایتی FizzBuzz |
| `07_quiz.zb` | انٹرایکٹو اردو کوئز (input + scoring) |
| `08_number_game.zb` | random عدد پہچاننے کا کھیل |
| `09_roman_urdu.zb` | مکمل Roman-Urdu/English نحو |
| `10_dictionaries.zb` | ڈکشنری/آبجیکٹ، dot/bracket access |
| `11_error_handling.zb` | کوشش/پکڑو/آخرکار + پھینکو |
| `12_modules.zb` + `riyazi.zb` | ماڈیول import/as |
| `13_translation.zb` | `ترجمہ()` سے کوڈ کا ترجمہ |
| `14_classes.zb` | کلاس، fields، methods، `یہ` (this) |

انٹرایکٹو مثالوں کو خود چلائیں:

```bash
python3 -m zaban examples/07_quiz.zb
python3 -m zaban examples/08_number_game.zb
```

یا سب مثالیں ایک نظر دیکھنے کے لیے:

```bash
bash demo.sh
```

---

## ٹیسٹ / Tests

`tests/` میں **180 ٹیسٹ** پانچ فائلوں میں ہیں:

* `test_language.py` — بنیادی زبان (لفظیات، نحو، تشریح، غلطیاں، مثالیں، CLI)
* `test_advanced.py` — ڈکشنری، try/catch/finally، ماڈیولز، انٹرپولیشن
* `test_translator.py` — اردو ↔ انگریزی/رومن ترجمہ اور semantic round-trips
* `test_lsp.py` — JSON-RPC پر لینگویج سرور کا end-to-end ٹیسٹ
* `test_examples_extended.py` — تمام نئی مثالوں کا اجرا
* `test_phase1.py` — Phase 1: multi-line strings، destructuring، elif،
  match/case، indexed for، keyword aliases، فائل I/O اور JSON
* `test_classes.py` — کلاس، fields، methods، `یہ` (this)
* `test_phase2.py` — number-to-words، circular import، export lists

```bash
python3 -m unittest discover -s tests -v
```

ٹیسٹ میں شامل ہیں: اردو/رومن/انگریزی کلیدی الفاظ، کی بورڈ ویرینٹ فولڈنگ،
اردو ہندسے، حساب، اسٹرنگ/فہرست/ڈکشنری طریقے، اسکوپنگ، closure، recursion،
break/continue، رینجز، بلٹ انز، ماڈیول امپورٹ، غلطیوں کا انتظام، ترجمے کے
round-trips، درست غلطی لائن/کالم نمبرز، ہر مثال کا end-to-end اجرا، LSP
ڈائیگناسٹکس/کمپلیشن/ہوور، اور CLI کے subprocess ٹیسٹ۔

---

## پروجیکٹ کی ساخت / Project structure

```
zaban-language/
├── zaban/
│   ├── __init__.py        # public API
│   ├── __main__.py        # python -m zaban
│   ├── cli.py             # CLI + REPL + help + translate/check subcommands
│   ├── lexer.py           # Unicode tokenizer, keywords, Urdu numerals
│   ├── tokens.py          # token types
│   ├── urdu.py            # word folding, digit conversion, formatting
│   ├── ast_nodes.py       # AST dataclasses
│   ├── parser.py          # recursive-descent parser
│   ├── values.py          # Environment, ZDict, functions, equality/display
│   ├── builtins.py        # built-in functions & methods
│   ├── translator.py      # Urdu <-> English/Roman code translator
│   ├── docs.py            # hover/completion documentation tables
│   ├── lsp.py             # dependency-free Language Server (stdio JSON-RPC)
│   └── interpreter.py     # tree-walking evaluator
├── editors/               # VS Code ext, Vim/Neovim, Emacs, Sublime, TextMate,
│   ├── vscode/            #   JetBrains/Helix configs + installer + generator
│   ├── vim/  emacs/  sublime/  textmate/  neovim/  helix/
│   ├── build_editors.py   # regenerates highlighters from live keyword tables
│   └── install.sh
├── examples/              # 13 numbered programs (.zb) + riyazi.zb module
├── tests/                 # unittest suite (180 tests, 6 files)
├── run.py                 # launcher: python3 run.py file.zb
├── demo.sh                # run all examples with sample input
├── pyproject.toml         # pip install -e .  -> zaban / zaban-lsp / zaban-translate
├── .editorconfig
├── LICENSE
└── README.md
```

---

## اندرونِ زبان / How it works

زبان کا پائپ لائن روایتی ہے:

```
source (.zb)
   │  lexer.py + urdu.py
   ▼
Token stream  ──►  parser.py (recursive descent)
   │
   ▼
AST (ast_nodes.py)
   │  interpreter.py (tree-walking)
   ▼
result / side effects (print, input, lists…)
```

1. **Lexer** UTF-8 متن کو ٹوکنز میں توڑتا ہے۔ یہ اردو ہندسوں کو ASCII میں
   نارمل کرتا ہے، `، ؛ ۔ ٪ ٫` کو ان کے کوڈ پوائنٹس پر پہچانتا ہے، اور ہر
   شناخت کنندہ/کلیدی لفظ کو `fold_word()` سے گھماتا ہے تاکہ ہ/ه، ی/ي،
   حرکات اور کشیدہ کے فرق ختم ہو جائیں۔
2. **Parser** ٹوکنز سے AST بناتا ہے۔ نحو میں بلاکس `{}` سے ہیں، نئی سطر
   بیان جدا کرتی ہے، اور `ورنہ` سے پہلے نئی سطر کی اجازت ہے۔
3. **Interpreter** AST پر چلتا ہے۔ `Environment` زنجیر lexical scoping
   دیتی ہے؛ `واپس`/`توڑو`/`چھوڑو` اندرونی signals (exceptions) سے لوپ/فنکشن
   کو کھولتے ہیں۔
4. **Builtins** اور طریقے Python میں لکھے گئے ہیں مگر اردو/انگریزی دونوں
   ناموں سے رجسٹرڈ ہیں۔

### زبان میں اضافہ کرنا / Extending

- نیا کلیدی لفظ: `lexer.py` کے `_RAW_KEYWORDS` میں شامل کریں، `tokens.py`
  میں ٹائپ بنائیں، `parser.py` میں پارس کریں، `interpreter.py` میں عمل
  کریں۔
- نیا بلٹ ان: `builtins.py` کے `SPECS` میں نام/alias، arity اور فنکشن دیں۔
- نیا طریقہ: `builtins.py` میں `_reg_method(...)` سے رجسٹر کریں۔

---

## حدود اور روڈمیپ / Limitations & roadmap

یہ زبان سیکھنے اور استعمال کے لیے مکمل ہے مگر ابھی چھوٹی ہے۔ موجودہ حدود:

- inheritance اور user-defined types نہیں (کلاس موجود ہیں لیکن
  inheritance کی حمایت نہیں)۔
- strings عام طور پر ایک سطر کی ہیں؛ ملتوں کے لیے `"""..."""` استعمال کریں
- انٹرپریٹر tree-walking ہے، رفتار پر توجہ نہیں۔
- Helix کے لیے tree-sitter grammar ابھی نہیں (LSP سپورٹ موجود ہے)۔
- translator صرف زبان کے الفاظ/بلٹ انز/ہندسے بدلتا ہے؛ صارف کے رکھے نام اور
  قدرتی زبان کے تبصروں کا ترجمہ نہیں کرتا۔

ممکنہ اگلے قدم: inheritance، optional type annotations، tree-sitter grammar،
مزید stdlib، اور WebAssembly/JS پورٹ تاکہ براؤزر میں چل سکے۔

---

## لائسنس / License

MIT — دیکھیں [LICENSE](LICENSE)۔

---

بنایا گیا تاکہ اردو میں پروگرامنگ صرف ممکن نہیں، **خوشگوار** بھی ہو۔ 🌱
