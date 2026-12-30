"""Language Server Protocol implementation for زبان (Zabān).

A small, dependency-free JSON-RPC server over stdio.  It gives *any*
LSP-capable editor (VS Code, Neovim, Emacs, Sublime, Helix, ...):

* live syntax diagnostics (with line/column),
* keyword / built-in / document completion,
* hover documentation,
* document symbols (functions & variables).

Run it as ``zaban-lsp`` or ``python3 -m zaban.lsp``.
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any

from . import __version__
from .docs import documentation_for
from .errors import ZabaanError
from .lexer import _RAW_KEYWORDS
from .parser import parse_source
from .builtins import SPECS

_WORD_RE = re.compile(r"[\w\u0600-\u06ff\u200c\u200d]+", re.UNICODE)
_WORD_CHAR_RE = re.compile(r"[\w\u0600-\u06ff\u200c\u200d]", re.UNICODE)


def _log(*parts: Any) -> None:
    if os.environ.get("ZABAN_LSP_DEBUG"):
        print("[zaban-lsp]", *parts, file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# Position helpers (LSP uses 0-based line/character; Urdu is in the BMP so
# Python character offsets == UTF-16 offsets for our purposes).
# ---------------------------------------------------------------------------
def _is_word_char(ch: str) -> bool:
    return bool(ch) and bool(_WORD_CHAR_RE.fullmatch(ch))


def word_at(text: str, line: int, character: int) -> str:
    lines = text.split("\n")
    if line < 0 or line >= len(lines):
        return ""
    src = lines[line]
    pos = max(0, min(character, len(src)))
    start = pos
    while start > 0 and _is_word_char(src[start - 1]):
        start -= 1
    end = pos
    while end < len(src) and _is_word_char(src[end]):
        end += 1
    return src[start:end]


def _diagnostics_for(text: str) -> list[dict]:
    try:
        parse_source(text)
        return []
    except ZabaanError as err:
        lines = text.split("\n")
        line0 = max(0, (err.line or 1) - 1)
        if line0 >= len(lines):
            line0 = max(0, len(lines) - 1)
        src_line = lines[line0] if lines else ""

        if err.col:
            col0 = max(0, err.col - 1)
            col0 = min(col0, len(src_line))
            start = col0
            if start >= len(src_line) and len(src_line) > 0:
                start = len(src_line) - 1
            end = start
            while end < len(src_line) and _is_word_char(src_line[end]):
                end += 1
            if end <= start:
                end = min(len(src_line), start + 1)
        else:
            start, end = 0, len(src_line)

        message = err.ur
        if err.en:
            message += f"  —  {err.en}"

        return [
            {
                "range": {
                    "start": {"line": line0, "character": start},
                    "end": {"line": line0, "character": max(end, start + 1) if start == end else end},
                },
                "severity": 1,  # Error
                "source": "zaban",
                "message": message,
            }
        ]


def _symbols_for(text: str, uri: str) -> list[dict]:
    try:
        program = parse_source(text)
    except ZabaanError:
        return []
    lines = text.split("\n")
    symbols: list[dict] = []
    for stmt in program.statements:
        kind = None
        name = None
        if hasattr(stmt, "name") and stmt.name and type(stmt).__name__ in ("FuncDef", "VarDecl"):
            name = stmt.name
            kind = 12 if type(stmt).__name__ == "FuncDef" else 13  # Function / Variable
        if not name:
            continue
        line0 = max(0, (getattr(stmt, "line", 1) or 1) - 1)
        length = len(lines[line0]) if line0 < len(lines) else 0
        symbols.append(
            {
                "name": name,
                "kind": kind,
                "location": {
                    "uri": uri,
                    "range": {
                        "start": {"line": line0, "character": 0},
                        "end": {"line": line0, "character": length},
                    },
                },
            }
        )
    return symbols


def _build_completion_items() -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()

    for raw in _RAW_KEYWORDS:
        if raw in seen:
            continue
        seen.add(raw)
        doc = documentation_for(raw)
        item: dict[str, Any] = {
            "label": raw,
            "kind": 14,  # Keyword
            "detail": "کلیدی لفظ / keyword",
            "insertText": raw,
        }
        if doc:
            item["documentation"] = {"kind": "markdown", "value": doc}
        items.append(item)

    for names, _arity, _fn in SPECS:
        for name in names:
            if name in seen:
                continue
            seen.add(name)
            doc = documentation_for(name)
            item = {
                "label": name,
                "kind": 3,  # Function
                "detail": "بلٹ ان فنکشن / built-in",
                "insertText": name,
            }
            if doc:
                item["documentation"] = {"kind": "markdown", "value": doc}
            items.append(item)

    return items


_COMPLETION_ITEMS = _build_completion_items()


def _document_words(text: str) -> list[str]:
    return sorted(set(_WORD_RE.findall(text)))


class LanguageServer:
    def __init__(self) -> None:
        self.documents: dict[str, str] = {}
        self.shutdown_requested = False

    # -- framing -----------------------------------------------------------
    def _read_message(self) -> dict | None:
        headers: dict[str, str] = {}
        while True:
            raw = sys.stdin.buffer.readline()
            if not raw:
                return None
            line = raw.decode("ascii", errors="replace").strip()
            if line == "":
                break
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
        try:
            length = int(headers.get("content-length", "0"))
        except ValueError:
            return None
        if length <= 0:
            return None
        body = sys.stdin.buffer.read(length)
        try:
            return json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            _log("bad JSON")
            return None

    def _send(self, message: dict) -> None:
        data = json.dumps(message, ensure_ascii=False).encode("utf-8")
        header = f"Content-Length: {len(data)}\r\n\r\n".encode("ascii")
        sys.stdout.buffer.write(header + data)
        sys.stdout.buffer.flush()

    def _respond(self, msg_id: Any, result: Any) -> None:
        self._send({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def _respond_error(self, msg_id: Any, code: int, message: str) -> None:
        self._send(
            {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": code, "message": message},
            }
        )

    def _publish_diagnostics(self, uri: str) -> None:
        text = self.documents.get(uri, "")
        self._send(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/publishDiagnostics",
                "params": {
                    "uri": uri,
                    "diagnostics": _diagnostics_for(text) if text else [],
                },
            }
        )

    # -- request dispatch --------------------------------------------------
    def handle(self, msg: dict) -> None:
        method = msg.get("method")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        if method == "initialize":
            self._respond(
                msg_id,
                {
                    "serverInfo": {"name": "zaban-lsp", "version": __version__},
                    "capabilities": {
                        "textDocumentSync": {"openClose": True, "change": 1},
                        "completionProvider": {
                            "triggerCharacters": ["."],
                            "resolveProvider": False,
                        },
                        "hoverProvider": True,
                        "documentSymbolProvider": True,
                    },
                },
            )
            return

        if method == "initialized":
            return

        if method == "shutdown":
            self.shutdown_requested = True
            self._respond(msg_id, None)
            return

        if method == "exit":
            raise SystemExit(0 if self.shutdown_requested else 1)

        if method == "textDocument/didOpen":
            doc = params.get("textDocument", {})
            uri, text = doc.get("uri", ""), doc.get("text", "")
            self.documents[uri] = text
            self._publish_diagnostics(uri)
            return

        if method == "textDocument/didChange":
            doc = params.get("textDocument", {})
            uri = doc.get("uri", "")
            changes = params.get("contentChanges") or []
            if changes:
                # Full sync (change == 1): last change carries full text.
                self.documents[uri] = changes[-1].get("text", "")
            self._publish_diagnostics(uri)
            return

        if method == "textDocument/didClose":
            uri = params.get("textDocument", {}).get("uri", "")
            self.documents.pop(uri, None)
            self._send(
                {
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {"uri": uri, "diagnostics": []},
                }
            )
            return

        if method == "textDocument/completion":
            uri = params.get("textDocument", {}).get("uri", "")
            items = list(_COMPLETION_ITEMS)
            existing = {i["label"] for i in items}
            for word in _document_words(self.documents.get(uri, "")):
                if word not in existing:
                    existing.add(word)
                    items.append(
                        {"label": word, "kind": 6, "detail": "دستاویز میں نام / document name"}
                    )
            self._respond(msg_id, {"isIncomplete": False, "items": items})
            return

        if method == "textDocument/hover":
            doc = params.get("textDocument", {})
            uri = doc.get("uri", "")
            pos = params.get("position", {})
            word = word_at(
                self.documents.get(uri, ""),
                pos.get("line", 0),
                pos.get("character", 0),
            )
            doc_md = documentation_for(word)
            if doc_md:
                self._respond(
                    msg_id,
                    {"contents": {"kind": "markdown", "value": doc_md}},
                )
            else:
                self._respond(msg_id, None)
            return

        if method == "textDocument/documentSymbol":
            uri = params.get("textDocument", {}).get("uri", "")
            self._respond(msg_id, _symbols_for(self.documents.get(uri, ""), uri))
            return

        # Unknown request vs notification.
        if msg_id is not None:
            self._respond_error(msg_id, -32601, f"Method not found: {method}")

    def serve(self) -> int:
        _log("zaban-lsp started")
        while True:
            msg = self._read_message()
            if msg is None:
                return 0
            try:
                self.handle(msg)
            except SystemExit:
                raise
            except Exception as err:  # never crash the editor integration
                _log("handler error:", repr(err))
                msg_id = msg.get("id")
                if msg_id is not None:
                    self._respond_error(msg_id, -32603, f"Internal error: {err}")


def main() -> int:
    try:
        return LanguageServer().serve()
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
