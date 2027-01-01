#!/usr/bin/env bash
# Package the Zabān VS Code extension (.vsix) with the Python server bundled.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"

# Version comes from package.json so the artifact name always matches.
VERSION="$(python3 -c "import json; print(json.load(open('$HERE/package.json'))['version'])")"

echo "== Bundling zaban/ language server =="
rm -rf "$HERE/bundled"
mkdir -p "$HERE/bundled"
cp -R "$ROOT/zaban" "$HERE/bundled/zaban"
find "$HERE/bundled" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true

echo "== Packaging .vsix (v$VERSION) =="
cd "$HERE"
npx --yes @vscode/vsce package --no-dependencies --allow-missing-repository
if [ -f "zaban-$VERSION.vsix" ]; then
  mv "zaban-$VERSION.vsix" "zaban-language-$VERSION.vsix"
fi
echo "== Done: $HERE/zaban-language-$VERSION.vsix =="
