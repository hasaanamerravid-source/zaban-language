#!/usr/bin/env bash
# ============================================================================
#  Zabān editor support installer
#  - Links the VS Code / Cursor / VSCodium extension (highlighting + LSP)
#  - Installs Vim/Neovim syntax/filetype files
#  Does NOT modify the Zabān interpreter.  Use --with-pip to also install the
#  `zaban` and `zaban-lsp` commands into the current Python environment.
#
#  Usage:  bash editors/install.sh [--with-pip] [--all]
# ============================================================================
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
EXT_FOLDER="$HERE/vscode"
EXT_LINK_NAME="zaban-lang.zaban-1.2.0"

WITH_PIP=0
FORCE_ALL=0
for arg in "$@"; do
  case "$arg" in
    --with-pip) WITH_PIP=1 ;;
    --all) FORCE_ALL=1 ;;
  esac
done

echo "== Zabān editor installer =="
echo "Repository: $ROOT"
echo

# ---------------------------------------------------------------------------
# 1) VS Code family (VS Code, Insiders, VSCodium, Cursor, code-server)
# ---------------------------------------------------------------------------
EDITOR_ROOTS=(
  "$HOME/.vscode/extensions"
  "$HOME/.vscode-insiders/extensions"
  "$HOME/.vscode-oss/extensions"
  "$HOME/.vscodium/extensions"
  "$HOME/.cursor/extensions"
  "$HOME/.vscode-server/extensions"
  "$HOME/.local/share/code-server/extensions"
)

installed_any=0
for extroot in "${EDITOR_ROOTS[@]}"; do
  editor_home="$(dirname "$extroot")"
  if [ "$FORCE_ALL" -eq 1 ] || [ -d "$editor_home" ]; then
    mkdir -p "$extroot"
    target="$extroot/$EXT_LINK_NAME"
    if [ -L "$target" ]; then
      rm -f "$target"
      ln -s "$EXT_FOLDER" "$target"
      echo "  [ok] refreshed symlink: $target"
      installed_any=1
    elif [ -e "$target" ]; then
      echo "  [skip] $target exists and is not a symlink (remove it to install)."
    else
      ln -s "$EXT_FOLDER" "$target"
      echo "  [ok] installed extension: $target"
      installed_any=1
    fi
  fi
done
[ "$installed_any" -eq 0 ] && echo "  (No VS Code-family editor config found; re-run with --all to create them.)"

# ---------------------------------------------------------------------------
# 2) Vim / Neovim syntax + filetype + ftplugin
# ---------------------------------------------------------------------------
install_vim_into() {
  local base="$1"
  mkdir -p "$base/syntax" "$base/ftdetect" "$base/ftplugin"
  cp "$HERE/vim/syntax/zaban.vim"   "$base/syntax/zaban.vim"
  cp "$HERE/vim/ftdetect/zaban.vim" "$base/ftdetect/zaban.vim"
  cp "$HERE/vim/ftplugin/zaban.vim" "$base/ftplugin/zaban.vim"
  echo "  [ok] Vim files -> $base"
}

if [ "$FORCE_ALL" -eq 1 ] || [ -d "$HOME/.vim" ]; then
  install_vim_into "$HOME/.vim"
fi
NVIM_HOME="${XDG_CONFIG_HOME:-$HOME/.config}/nvim"
if [ "$FORCE_ALL" -eq 1 ] || [ -d "$NVIM_HOME" ]; then
  install_vim_into "$NVIM_HOME"
  mkdir -p "$NVIM_HOME/plugin"
  cp "$HERE/neovim/zaban.lua" "$NVIM_HOME/plugin/zaban.lua"
  echo "  [ok] Neovim LSP config -> $NVIM_HOME/plugin/zaban.lua"
fi

# ---------------------------------------------------------------------------
# 3) Optional: install the language server / CLI on PATH
# ---------------------------------------------------------------------------
if [ "$WITH_PIP" -eq 1 ]; then
  echo
  echo "== Installing zaban-lang with pip (editable) =="
  python3 -m pip install -e "$ROOT"
  echo "  [ok] now available: zaban, zaban-lsp, zaban-translate"
else
  echo
  echo "Tip: run with --with-pip to install the 'zaban-lsp' server on PATH,"
  echo "or add this to your shell profile:"
  echo "  export PYTHONPATH=\"$ROOT:\$PYTHONPATH\""
fi

echo
echo "Done. Open any .zb file in your editor."
echo "For Emacs, Sublime, Helix and JetBrains setup see: editors/README.md"
