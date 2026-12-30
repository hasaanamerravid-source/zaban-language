# Zabān in your editor / ایڈیٹر سپورٹ

زبان (Zabān) is designed to work in **every major code editor**. There are two
independent layers:

1. **Syntax highlighting** — a TextMate grammar plus native Vim/Emacs/Sublime
   files (all generated from the live keyword tables by
   [`build_editors.py`](build_editors.py)).
2. **Language intelligence (LSP)** — the built-in, dependency-free
   `zaban-lsp` server provides **live diagnostics, auto-completion, hover
   docs and document symbols/outline** to any LSP client.

## Feature matrix

| Editor | Highlighting | Snippets | Diagnostics | Completion | Hover | Outline |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **VS Code / Cursor / VSCodium / code-server** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Neovim (0.8+)** | ✅ | — | ✅ | ✅ | ✅ | via LSP |
| **Vim** | ✅ | — | via coc/vim-lsp | via coc/vim-lsp | — | — |
| **Emacs** | ✅ | — | via eglot/lsp-mode | ✅ | ✅ | via imenu/lsp |
| **Sublime Text** | ✅ | — | via LSP package | ✅ | ✅ | — |
| **Helix** | ⚠️ LSP only¹ | — | ✅ | ✅ | ✅ | — |
| **JetBrains (IDEA/PyCharm/WebStorm)** | ✅ TextMate | — | ✅ LSP4IJ | ✅ | ✅ | — |
| **TextMate / other TextMate hosts** | ✅ | — | — | — | — | — |

¹ Helix highlighting needs a tree-sitter grammar (not yet bundled); the LSP
features still work.

---

## One-command install (VS Code family + Vim/Neovim)

```bash
cd zaban-language
bash editors/install.sh            # links the extension + Vim files
bash editors/install.sh --with-pip # also installs `zaban-lsp` on PATH
```

The installer symlinks [`editors/vscode`](vscode) into the extensions folder
of every detected VS Code-family editor and copies the Vim/Neovim files.
Restart the editor and open a `.zb` file.

To test the installer without touching your real home directory:

```bash
HOME=/tmp/zaban-fakehome bash editors/install.sh --all
```

---

## VS Code, Cursor, VSCodium

**Easiest:** `bash editors/install.sh`, then restart the editor.

**Manual:** symlink (or copy) the `editors/vscode` folder into your extensions
directory using the folder name `zaban-lang.zaban-1.1.0`:

```bash
ln -s "$PWD/editors/vscode" ~/.vscode/extensions/zaban-lang.zaban-1.1.0
# Cursor:  ~/.cursor/extensions/...
# VSCodium: ~/.vscode-oss/extensions/...
```

The extension starts the language server automatically:

* if `zaban-lsp` is on `PATH` it uses it; otherwise
* it runs `python3 -m zaban.lsp` from the repository (the extension resolves
  the checkout automatically when symlinked).

Settings: `zaban.lsp.enabled`, `zaban.lsp.pythonPath`, `zaban.lsp.command`.

You can also package a `.vsix` with `npx @vscode/vsce package` from
[`editors/vscode`](vscode) (no build step is required; the extension is plain
JavaScript).

---

## Neovim

1. Syntax files (the installer does this): copy
   [`vim/syntax/zaban.vim`](vim/syntax/zaban.vim),
   [`vim/ftdetect/zaban.vim`](vim/ftdetect/zaban.vim) and
   [`vim/ftplugin/zaban.vim`](vim/ftplugin/zaban.vim) into
   `~/.config/nvim/` (same relative paths).
2. LSP: copy [`neovim/zaban.lua`](neovim/zaban.lua) to
   `~/.config/nvim/plugin/zaban.lua`. It uses the built-in `vim.lsp` client —
   no plugins required.
3. Make the server importable, either:
   * `pip install -e .` from the project root (installs `zaban-lsp`), **or**
   * set `cmd_env = { PYTHONPATH = "/absolute/path/to/zaban-language" }` in the
     Lua config.

Completion/hover/diagnostics then work through Neovim's standard LSP
bindings (`K` hover, `gd`, `:lua vim.lsp.buf.completion()` etc.).

---

## Vim

The generated files give highlighting and filetype detection:

```bash
mkdir -p ~/.vim/{syntax,ftdetect,ftplugin}
cp editors/vim/syntax/zaban.vim   ~/.vim/syntax/
cp editors/vim/ftdetect/zaban.vim ~/.vim/ftdetect/
cp editors/vim/ftplugin/zaban.vim ~/.vim/ftplugin/
```

For diagnostics/completion in Vim, install
[coc.nvim](https://github.com/neoclide/coc.nvim) or
[vim-lsp](https://github.com/prabirshrestha/vim-lsp) and register the server
command `zaban-lsp` (or `python3 -m zaban.lsp`).

---

## Emacs

[`emacs/zaban-mode.el`](emacs/zaban-mode.el) provides a major mode with
highlighting and `.zb`/`.zaban` auto-detection:

```elisp
(add-to-list 'load-path "/absolute/path/to/zaban-language/editors/emacs")
(require 'zaban-mode)
```

For LSP features, use **eglot** (built into Emacs 29+) or **lsp-mode**:

```elisp
;; eglot
(with-eval-after-load 'eglot
  (add-to-list 'eglot-server-programs
               '(zaban-mode . ("zaban-lsp"))))
(add-hook 'zaban-mode-hook #'eglot-ensure)
```

If not pip-installed, replace `"zaban-lsp"` with
`"python3" "-m" "zaban.lsp"` and set `PYTHONPATH` to the checkout.

---

## Sublime Text

1. Copy [`sublime/Zaban.sublime-syntax`](sublime/Zaban.sublime-syntax) into
   `Packages/User/` (or your `Packages/Zabān/` folder).
2. For LSP features, install the **LSP** package via Package Control, then add
   a server in `Preferences → Package Settings → LSP → Settings`:

```jsonc
{
  "clients": {
    "zaban-lsp": {
      "enabled": true,
      "command": ["zaban-lsp"],
      "selector": "source.zaban"
    }
  }
}
```

---

## Helix

Add the contents of
[`helix/languages.toml.snippet`](helix/languages.toml.snippet) to
`~/.config/helix/languages.toml`, then ensure `zaban-lsp` is on `PATH`
(`pip install -e .`). Diagnostics, completion and hover work; syntax
highlighting awaits a tree-sitter grammar.

---

## JetBrains IDEs (IntelliJ, PyCharm, WebStorm…)

* **Highlighting:** install the *TextMate Bundles* plugin (bundled in recent
  versions) and add
  [`textmate/Zaban.tmbundle`](textmate/Zaban.tmbundle) as a bundle path.
* **LSP:** install **LSP4IJ** and register a language server for `*.zb` using
  the command `zaban-lsp` (or `python3 -m zaban.lsp`).

---

## TextMate

Open [`textmate/Zaban.tmbundle`](textmate/Zaban.tmbundle) with TextMate, or
copy it to `~/Library/Application Support/TextMate/Bundles/`.

---

## Any other LSP editor

The server speaks standard JSON-RPC/LSP over stdio:

```bash
zaban-lsp                       # after pip install -e .
# or
PYTHONPATH=/path/to/zaban-language python3 -m zaban.lsp
```

Point your client at that command for language id `zaban` and file extensions
`zb`, `zaban`. The server implements `initialize`, document sync,
`textDocument/completion`, `textDocument/hover`,
`textDocument/documentSymbol`, and `textDocument/publishDiagnostics`.

---

## Regenerating the highlighters

The Vim, Emacs, Sublime and TextMate files are generated from the live
interpreter tables so keyword lists never drift:

```bash
python3 editors/build_editors.py
```
