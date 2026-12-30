#!/usr/bin/env python3
"""End-to-end test for the Zabān language server over stdio JSON-RPC."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def frame(message: dict) -> bytes:
    body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body


def parse_frames(data: bytes) -> list[dict]:
    messages: list[dict] = []
    pos = 0
    while True:
        header_end = data.find(b"\r\n\r\n", pos)
        if header_end == -1:
            break
        header_block = data[pos:header_end].decode("ascii", errors="replace")
        length = 0
        for line in header_block.split("\r\n"):
            if line.lower().startswith("content-length:"):
                length = int(line.split(":", 1)[1].strip())
        body_start = header_end + 4
        body = data[body_start:body_start + length]
        if len(body) < length:
            break
        messages.append(json.loads(body.decode("utf-8")))
        pos = body_start + length
    return messages


class LspTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "zaban.lsp"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    @classmethod
    def tearDownClass(cls):
        try:
            cls.proc.stdin.close()
        except Exception:
            pass
        try:
            cls.proc.wait(timeout=5)
        except Exception:
            cls.proc.kill()

    def test_server_conversation(self):
        uri_bad = "file:///bad.zb"
        bad_text = 'کہو "ہائے"\nاگر سچ { کہو "بلاک"\n'
        good_text = (
            'کہو "ہائے"\n'
            "فنکشن سلام(نام) {\n"
            "    کہو نام\n"
            "}\n"
            "رکھو x = 1\n"
        )
        uri_good = "file:///good.zb"

        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"capabilities": {}}},
            {"jsonrpc": "2.0", "method": "initialized", "params": {}},
            {"jsonrpc": "2.0", "method": "textDocument/didOpen",
             "params": {"textDocument": {"uri": uri_bad, "text": bad_text}}},
            {"jsonrpc": "2.0", "method": "textDocument/didOpen",
             "params": {"textDocument": {"uri": uri_good, "text": good_text}}},
            {"jsonrpc": "2.0", "method": "textDocument/didChange",
             "params": {"textDocument": {"uri": uri_bad},
                        "contentChanges": [{"text": 'کہو "ٹھیک"\n'}]}},
            {"jsonrpc": "2.0", "id": 2, "method": "textDocument/completion",
             "params": {"textDocument": {"uri": uri_good},
                        "position": {"line": 0, "character": 0}}},
            {"jsonrpc": "2.0", "id": 3, "method": "textDocument/hover",
             "params": {"textDocument": {"uri": uri_good},
                        "position": {"line": 0, "character": 2}}},
            {"jsonrpc": "2.0", "id": 4, "method": "textDocument/documentSymbol",
             "params": {"textDocument": {"uri": uri_good}}},
            {"jsonrpc": "2.0", "id": 5, "method": "shutdown", "params": None},
            {"jsonrpc": "2.0", "method": "exit", "params": None},
        ]

        payload = b"".join(frame(m) for m in messages)
        out, err = self.proc.communicate(input=payload, timeout=15)
        frames = parse_frames(out)

        by_id = {f.get("id"): f for f in frames if "id" in f}

        # initialize
        self.assertIn(1, by_id)
        caps = by_id[1]["result"]["capabilities"]
        self.assertTrue(caps["hoverProvider"])
        self.assertTrue(caps["documentSymbolProvider"])
        self.assertIn("completionProvider", caps)

        # diagnostics: bad open produced an error; the later change cleared it
        diag_notifications = [
            f for f in frames
            if f.get("method") == "textDocument/publishDiagnostics"
        ]
        self.assertGreaterEqual(len(diag_notifications), 2)
        first_bad = diag_notifications[0]["params"]["diagnostics"]
        self.assertEqual(len(first_bad), 1)
        self.assertEqual(first_bad[0]["severity"], 1)
        # the final diagnostics for bad.zb (after didChange) must be empty
        bad_updates = [
            f for f in diag_notifications
            if f["params"]["uri"] == uri_bad
        ]
        self.assertEqual(bad_updates[-1]["params"]["diagnostics"], [])

        # completion contains the Urdu print keyword and a builtin
        comp = by_id[2]["result"]["items"]
        labels = {i["label"] for i in comp}
        self.assertIn("کہو", labels)
        self.assertIn("فنکشن", labels)
        self.assertIn("لمبائی", labels)

        # hover over کہو returns markdown
        hover = by_id[3]["result"]
        self.assertIsNotNone(hover)
        self.assertIn("کہو", hover["contents"]["value"])

        # symbols include the function and variable
        syms = by_id[4]["result"]
        names = {s["name"] for s in syms}
        self.assertIn("سلام", names)
        self.assertIn("x", names)

        # shutdown
        self.assertIn(5, by_id)
        self.assertIsNone(by_id[5]["result"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
