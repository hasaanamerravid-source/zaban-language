#!/usr/bin/env python3
"""Generate editor syntax files for Zabān from the live language tables.

Run from the project root or editors/ directory:

    python3 editors/build_editors.py

Outputs:
  editors/vscode/syntaxes/zaban.tmLanguage.json
  editors/textmate/Zaban.tmbundle/Syntaxes/Zaban.tmLanguage (XML)
  editors/textmate/Zaban.tmbundle/info.plist
  editors/sublime/Zaban.sublime-syntax
  editors/vim/syntax/zaban.vim
  editors/emacs/zaban-mode.el

The keyword/builtin lists come directly from zaban.lexer / zaban.builtins, so
the highlighters always match the interpreter.
"""

from __future__ import annotations

import json
import plistlib
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from zaban.lexer import _RAW_KEYWORDS  # noqa: E402
from zaban.tokens import TT  # noqa: E402
from zaban.builtins import SPECS  # noqa: E402

# Single source of truth for the editor bundle version.
VERSION = json.loads((HERE / "vscode" / "package.json").read_text(encoding="utf-8"))["version"]

# ---------------------------------------------------------------------------
# Collect word lists
# ---------------------------------------------------------------------------
by_tt: dict[str, list[str]] = defaultdict(list)
for word, tt in _RAW_KEYWORDS.items():
    by_tt[tt].append(word)

CONTROL_TT = {
    TT.IF, TT.ELSE, TT.WHILE, TT.FOR, TT.IN, TT.RETURN,
    TT.BREAK, TT.CONTINUE, TT.IMPORT, TT.AS, TT.TRY, TT.CATCH,
    TT.FINALLY, TT.PRINT, TT.ELIF, TT.MATCH, TT.CASE,
}
DECL_TT = {TT.LET, TT.FUNC, TT.CLASS}
CONST_TT = {TT.TRUE, TT.FALSE, TT.NULL}
LOGIC_TT = {TT.AND, TT.OR, TT.NOT}


def words_for(group: set[str]) -> list[str]:
    out: list[str] = []
    for tt in group:
        out.extend(by_tt.get(tt, []))
    return sorted(set(out), key=lambda w: (-len(w), w))


CONTROL = words_for(CONTROL_TT)
DECL = words_for(DECL_TT)
CONST = words_for(CONST_TT)
LOGIC = words_for(LOGIC_TT)
BUILTINS = sorted({n for _names, _a, _f in SPECS for n in _names},
                  key=lambda w: (-len(w), w))

URDU_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"

# Unicode-aware word boundary (TextMate/Oniguruma + Sublime/Boost).
LB = r"(?<![\p{L}\p{N}_])"
RB = r"(?![\p{L}\p{N}_])"


def alt(words: list[str]) -> str:
    return "|".join(words)


def jstr(s: str) -> str:
    """JSON/YAML-safe double-quoted string (valid in both)."""
    return json.dumps(s, ensure_ascii=False)


# ===========================================================================
# 1) TextMate grammar (JSON dict -> JSON + XML plist)
# ===========================================================================
def build_tmlanguage() -> dict:
    return {
        "$schema": "https://raw.githubusercontent.com/martinring/tmlanguage/master/tmlanguage.json",
        "name": "Zabān",
        "scopeName": "source.zaban",
        "fileTypes": ["zb", "zaban"],
        "patterns": [
            {"include": "#comments"},
            {"include": "#strings"},
            {"include": "#numbers"},
            {"include": "#function-def"},
            {"include": "#declarations"},
            {"include": "#logic"},
            {"include": "#constants"},
            {"include": "#control"},
            {"include": "#builtins"},
            {"include": "#operators"},
            {"include": "#punctuation"},
        ],
        "repository": {
            "comments": {
                "patterns": [
                    {"name": "comment.line.number-sign.zaban", "match": "#.*$"},
                    {"name": "comment.line.double-slash.zaban", "match": "//.*$"},
                    {"name": "comment.block.zaban", "begin": r"/\*", "end": r"\*/"},
                ]
            },
            "strings": {
                "patterns": [
                    {
                        "name": "string.interpolated.zaban",
                        "begin": r'[fFق]?"',
                        "end": '"',
                        "patterns": [
                            {"name": "variable.interpolation.zaban",
                             "match": r"\{[^{}\n]*\}"},
                            {"include": "#escapes"},
                        ],
                    },
                    {
                        "name": "string.quoted.single.zaban",
                        "begin": r"[fFق]?'",
                        "end": "'",
                        "patterns": [{"include": "#escapes"}],
                    },
                    {"name": "string.quoted.double.curly.zaban",
                     "begin": "“", "end": "”"},
                    {"name": "string.quoted.single.curly.zaban",
                     "begin": "‘", "end": "’"},
                ]
            },
            "escapes": {
                "patterns": [
                    {"name": "constant.character.escape.zaban",
                     "match": r"\\(?:[nrt0\\\"']|u[0-9a-fA-F]{4})"}
                ]
            },
            "numbers": {
                "patterns": [
                    {"name": "constant.numeric.zaban",
                     "match": (
                         LB + r"(?:\d+(?:\.\d+)?|"
                         + URDU_DIGITS + r"+(?:[.٫][" + URDU_DIGITS + r"]+)?|"
                         + ARABIC_DIGITS + r"+(?:[.٫][" + ARABIC_DIGITS + r"]+)?)"
                         + RB
                     )}
                ]
            },
            "function-def": {
                "match": (
                    LB + r"(" + alt(by_tt[TT.FUNC]) + r")\s+"
                    r"([\p{L}_][\p{L}\p{N}_‌‍]*)" + RB
                ),
                "captures": {
                    "1": {"name": "keyword.declaration.function.zaban"},
                    "2": {"name": "entity.name.function.zaban"},
                },
            },
            "declarations": {
                "name": "keyword.declaration.zaban",
                "match": LB + r"(?:" + alt(DECL) + r")" + RB,
            },
            "logic": {
                "name": "keyword.operator.logical.zaban",
                "match": LB + r"(?:" + alt(LOGIC) + r")" + RB,
            },
            "constants": {
                "name": "constant.language.zaban",
                "match": LB + r"(?:" + alt(CONST) + r")" + RB,
            },
            "control": {
                "name": "keyword.control.zaban",
                "match": LB + r"(?:" + alt(CONTROL) + r")" + RB,
            },
            "builtins": {
                "name": "support.function.builtin.zaban",
                "match": LB + r"(?:" + alt(BUILTINS) + r")" + RB,
            },
            "operators": {
                "name": "keyword.operator.zaban",
                "match": r"\.\.|\+=|-=|\*=|/=|==|!=|<=|>=|[-+*/%=<>!]",
            },
            "punctuation": {
                "name": "punctuation.zaban",
                "match": r"[{}()\[\],.:;،؛۔]",
            },
        },
    }


def write_textmate() -> None:
    grammar = build_tmlanguage()
    vs_dir = HERE / "vscode" / "syntaxes"
    vs_dir.mkdir(parents=True, exist_ok=True)
    (vs_dir / "zaban.tmLanguage.json").write_text(
        json.dumps(grammar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    bundle = HERE / "textmate" / "Zaban.tmbundle"
    syn_dir = bundle / "Syntaxes"
    syn_dir.mkdir(parents=True, exist_ok=True)
    with (syn_dir / "Zaban.tmLanguage").open("wb") as fh:
        plistlib.dump(grammar, fh, fmt=plistlib.FMT_XML, sort_keys=False)
    info = {
        "CFBundleName": "Zabān",
        "CFBundleIdentifier": "org.zaban-lang.textmate",
        "CFBundleVersion": VERSION,
        "Name": "Zabān",
    }
    with (bundle / "info.plist").open("wb") as fh:
        plistlib.dump(info, fh, fmt=plistlib.FMT_XML)


# ===========================================================================
# 2) Sublime Text syntax (YAML; JSON-quoted regexes are valid YAML)
# ===========================================================================
def write_sublime() -> None:
    def m(regex: str, scope: str) -> str:
        return f"      - match: {jstr(regex)}\n        scope: {scope}\n"

    lines = [
        "%YAML 1.2",
        "---",
        "name: Zabān",
        "file_extensions: [zb, zaban]",
        "scope: source.zaban",
        "contexts:",
        "  main:",
        "    - include: comments",
        "    - include: strings",
        "    - include: numbers",
        "    - include: function-def",
        "    - include: keywords",
        "    - include: builtins",
        "    - include: operators",
        "  comments:",
        "    - match: '#.*$'",
        "      scope: comment.line.number-sign.zaban",
        "    - match: '//.*$'",
        "      scope: comment.line.double-slash.zaban",
        "    - match: '/\\*'",
        "      scope: punctuation.definition.comment.begin.zaban",
        "      push:",
        "        - meta_scope: comment.block.zaban",
        "        - match: '\\*/'",
        "          pop: true",
        "  strings:",
        "    - match: '[fFق]?\"'",
        "      scope: punctuation.definition.string.begin.zaban",
        "      push: double_string",
        "    - match: \"[fFق]?'\"",
        "      scope: punctuation.definition.string.begin.zaban",
        "      push: single_string",
        "  double_string:",
        "    - meta_include_prototype: false",
        "    - meta_scope: string.quoted.double.zaban",
        "    - match: '\\{'",
        "      scope: punctuation.section.interpolation.begin.zaban",
        "      push: interpolation",
        "    - match: '\"'",
        "      scope: punctuation.definition.string.end.zaban",
        "      pop: true",
        "    - match: '\\\\.'",
        "      scope: constant.character.escape.zaban",
        "  single_string:",
        "    - meta_scope: string.quoted.single.zaban",
        "    - match: \"'\"",
        "      scope: punctuation.definition.string.end.zaban",
        "      pop: true",
        "    - match: '\\\\.'",
        "      scope: constant.character.escape.zaban",
        "  interpolation:",
        "    - meta_scope: variable.interpolation.zaban",
        "    - match: '\\}'",
        "      scope: punctuation.section.interpolation.end.zaban",
        "      pop: true",
        "  numbers:",
        m(LB + r"\d+(?:\.\d+)?" + RB, "constant.numeric.zaban").rstrip("\n"),
        m(LB + "[" + URDU_DIGITS + ARABIC_DIGITS + r"]+(?:[.٫][" + URDU_DIGITS + ARABIC_DIGITS + r"]+)?" + RB,
          "constant.numeric.zaban").rstrip("\n"),
        "  function-def:",
        "    - match: " + jstr(LB + r"(" + alt(by_tt[TT.FUNC]) + r")\s+([\p{L}_][\p{L}\p{N}_‌‍]*)" + RB),
        "      captures:",
        "        1: keyword.declaration.function.zaban",
        "        2: entity.name.function.zaban",
        "  keywords:",
        m(LB + r"(?:" + alt(DECL) + r")" + RB, "keyword.declaration.zaban").rstrip("\n"),
        m(LB + r"(?:" + alt(CONTROL) + r")" + RB, "keyword.control.zaban").rstrip("\n"),
        m(LB + r"(?:" + alt(LOGIC) + r")" + RB, "keyword.operator.logical.zaban").rstrip("\n"),
        m(LB + r"(?:" + alt(CONST) + r")" + RB, "constant.language.zaban").rstrip("\n"),
        "  builtins:",
        m(LB + r"(?:" + alt(BUILTINS) + r")" + RB, "support.function.builtin.zaban").rstrip("\n"),
        "  operators:",
        "    - match: '\\.\\.|\\+\\=|\\-\\=|\\*\\=|/\\=|==|!=|<=|>=|[-+*/%=<>!]'",
        "      scope: keyword.operator.zaban",
        "",
    ]
    (HERE / "sublime").mkdir(parents=True, exist_ok=True)
    (HERE / "sublime" / "Zaban.sublime-syntax").write_text("\n".join(lines), encoding="utf-8")


# ===========================================================================
# 3) Vim / Neovim syntax
# ===========================================================================
def _vim_chunks(words: list[str], per_line: int = 30) -> list[str]:
    return [" ".join(words[i:i + per_line]) for i in range(0, len(words), per_line)]


def write_vim() -> None:
    lines = [
        '" Zabān (زبان) syntax file — generated by editors/build_editors.py',
        '" Language: Urdu / Roman-Urdu programming language.',
        'if exists("b:current_syntax")',
        "  finish",
        "endif",
        "",
        "setlocal iskeyword+=_,+,",
        "",
        "syn match zabanComment /#.*/",
        "syn match zabanComment /\\/\\/.*/",
        "syn region zabanComment start=/\\/\\*/ end=/\\*\\//",
        "",
        "syn region zabanString start=/\"/ end=/\"/ contains=zabanEscape,zabanInterp",
        "syn region zabanString start=/'/ end=/'/ contains=zabanEscape",
        "syn match zabanEscape /\\\\[nrt0\"'\\\\]/ contained",
        "syn match zabanInterp /{[^}]*}/ contained",
        "",
        "syn match zabanNumber /\\v<(\\d+(\\.\\d+)?|[" + URDU_DIGITS + ARABIC_DIGITS + "]+)>/",
        "",
    ]
    for group, words, hl in [
        ("zabanDecl", DECL, "Keyword"),
        ("zabanControl", CONTROL, "Keyword"),
        ("zabanLogic", LOGIC, "Operator"),
        ("zabanConst", CONST, "Constant"),
        ("zabanBuiltin", BUILTINS, "Function"),
    ]:
        for chunk in _vim_chunks(words):
            lines.append(f"syn keyword {group} {chunk}")
    lines += [
        "",
        "hi def link zabanComment Comment",
        "hi def link zabanString String",
        "hi def link zabanEscape SpecialChar",
        "hi def link zabanInterp Special",
        "hi def link zabanNumber Number",
        "hi def link zabanDecl Keyword",
        "hi def link zabanControl Keyword",
        "hi def link zabanLogic Operator",
        "hi def link zabanConst Constant",
        "hi def link zabanBuiltin Function",
        "",
        "let b:current_syntax = 'zaban'",
        "",
    ]
    vim_dir = HERE / "vim" / "syntax"
    vim_dir.mkdir(parents=True, exist_ok=True)
    (vim_dir / "zaban.vim").write_text("\n".join(lines), encoding="utf-8")

    ft = HERE / "vim" / "ftdetect"
    ft.mkdir(parents=True, exist_ok=True)
    (ft / "zaban.vim").write_text(
        '" Zabān filetype detection\n'
        "autocmd BufRead,BufNewFile *.zb,*.zaban setfiletype zaban\n",
        encoding="utf-8",
    )
    fp = HERE / "vim" / "ftplugin"
    fp.mkdir(parents=True, exist_ok=True)
    (fp / "zaban.vim").write_text(
        '" Zabān buffer settings\n'
        "setlocal commentstring=#\\ %s\n"
        "setlocal expandtab shiftwidth=4 tabstop=4\n",
        encoding="utf-8",
    )


# ===========================================================================
# 4) Emacs major mode
# ===========================================================================
def _elisp_list(words: list[str]) -> str:
    return "'(" + " ".join(json.dumps(w, ensure_ascii=False) for w in words) + ")"


def write_emacs() -> None:
    content = f''';;; zaban-mode.el --- Major mode for Zabān (Urdu) code  -*- lexical-binding: t; -*-
;; Generated by editors/build_editors.py

(defvar zaban-decl-keywords {_elisp_list(DECL)})
(defvar zaban-control-keywords {_elisp_list(CONTROL)})
(defvar zaban-logic-keywords {_elisp_list(LOGIC)})
(defvar zaban-const-keywords {_elisp_list(CONST)})
(defvar zaban-builtins {_elisp_list(BUILTINS)})

(defvar zaban-mode-syntax-table
  (let ((st (make-syntax-table)))
    (modify-syntax-entry ?\\" "\\"" st)
    (modify-syntax-entry ?# "<" st)
    (modify-syntax-entry ?\\n ">" st)
    st)
  "Syntax table for `zaban-mode'.")

(defvar zaban-font-lock-keywords
  (list
   (cons (regexp-opt zaban-decl-keywords 'symbols) font-lock-keyword-face)
   (cons (regexp-opt zaban-control-keywords 'symbols) font-lock-keyword-face)
   (cons (regexp-opt zaban-logic-keywords 'symbols) font-lock-operator-face)
   (cons (regexp-opt zaban-const-keywords 'symbols) font-lock-constant-face)
   (cons (regexp-opt zaban-builtins 'symbols) font-lock-builtin-face)
   (list "\\\\b[0-9]+\\\\(?:\\\\.[0-9]+\\\\)?\\\\b" 0 font-lock-constant-face)
   (list "#.*$" 0 font-lock-comment-face)
   (list "//.*$" 0 font-lock-comment-face)))

(defun zaban-indent-line ()
  "Very small brace-aware indentation for Zabān."
  (interactive)
  (let ((indent 0))
    (save-excursion
      (beginning-of-line)
      (when (looking-at "^[ \\t]*}}")
        (setq indent (max 0 (- indent 4))))
      (when (and (previous-line-p)
                 (save-excursion (previous-line)
                                (looking-at ".*{{[ \\t]*$")))
        (setq indent (+ indent 4))))
    (indent-line-to indent)))

;;;###autoload
(define-derived-mode zaban-mode prog-mode "Zabān"
  "Major mode for editing Zabān (Urdu programming language) files."
  :syntax-table zaban-mode-syntax-table
  (setq-local font-lock-defaults '(zaban-font-lock-keywords))
  (setq-local comment-start "# ")
  (setq-local comment-end "")
  (setq-local indent-line-function #'zaban-indent-line))

;;;###autoload
(add-to-list 'auto-mode-alist '("\\\\.zban\\\\'" . zaban-mode))
;;;###autoload
(add-to-list 'auto-mode-alist '("\\\\.zb\\\\'" . zaban-mode))

(provide 'zaban-mode)
;;; zaban-mode.el ends here
'''
    em_dir = HERE / "emacs"
    em_dir.mkdir(parents=True, exist_ok=True)
    (em_dir / "zaban-mode.el").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    write_textmate()
    write_sublime()
    write_vim()
    write_emacs()
    print("Editor files generated under:", HERE)
    for p in [
        HERE / "vscode" / "syntaxes" / "zaban.tmLanguage.json",
        HERE / "textmate" / "Zaban.tmbundle" / "Syntaxes" / "Zaban.tmLanguage",
        HERE / "sublime" / "Zaban.sublime-syntax",
        HERE / "vim" / "syntax" / "zaban.vim",
        HERE / "emacs" / "zaban-mode.el",
    ]:
        print(" -", p.relative_to(ROOT))
