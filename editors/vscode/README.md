# زبان · Zabān for VS Code

Syntax highlighting, snippets, and a built-in **Language Server** for the
Zabān Urdu / Roman-Urdu / English programming language.

The extension bundles the Python language server (`zaban.lsp`), so diagnostics,
completion, hover docs and document outline work with just **Python 3.10+**
installed — no `pip install` required.

## Features

- Urdu word highlighting plus Roman-Urdu and English keyword aliases, Urdu
  numerals (`۰۱۲۳`), strings, comments and interpolation.
- Snippets for `اگر`, `جب`, `ہر`, `فنکشن`, `کوشش`, `درآمد`, dictionaries, FizzBuzz.
- Live syntax diagnostics with line and column.
- Completion for all keywords, built-ins, and names in your file.
- Hover documentation in Urdu + English.
- Document outline (functions and variables).

## Settings

| Setting | Default | Description |
|---|---|---|
| `zaban.lsp.enabled` | `true` | Turn the language server on/off. |
| `zaban.lsp.pythonPath` | `python3` | Python executable used to run the server. |
| `zaban.lsp.command` | `""` | Optional explicit server command (e.g. `/usr/local/bin/zaban-lsp`). |

## Quick start

```zaban
فنکشن سلام(نام) {
    واپس "السلام علیکم، " + نام
}
کہو سلام("علی")
```

Run it with `python3 -m zaban file.zb`, or translate it with
`python3 -m zaban translate --to en file.zb`.

Project: https://github.com/hasaanamerravid-source/zaban-language · MIT License
