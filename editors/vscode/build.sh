#!/usr/bin/env bash
# Package the Zabān VS Code extension (.vsix) with the Python server bundled.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"

echo "== Bundling zaban/ language server =="
rm -rf "$HERE/bundled"
mkdir -p "$HERE/bundled"
cp -R "$ROOT/zaban" "$HERE/bundled/zaban"
find "$HERE/bundled" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true

echo "== Packaging .vsix =="
cd "$HERE"
npx --yes @vscode/vsce package --no-dependencies --allow-missing-repository
if [ -f zaban-1.1.0.vsix ]; then
  mv zaban-1.1.0.vsix zaban-language-1.1.0.vsix
fi
echo "== Done: $HERE/zaban-language-1.1.0.vsix =="
