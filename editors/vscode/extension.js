// Zabān for VS Code — thin, dependency-free LSP client.
// The language server is the Python module `zaban.lsp` (or a `zaban-lsp`
// executable).  Syntax highlighting comes from the TextMate grammar.

"use strict";

const vscode = require("vscode");
const cp = require("child_process");
const path = require("path");
const fs = require("fs");

function toRange(r) {
  if (!r) return new vscode.Range(0, 0, 0, 0);
  return new vscode.Range(
    r.start.line,
    r.start.character,
    r.end.line,
    r.end.character
  );
}

class ZabaanClient {
  constructor(context, output) {
    this.context = context;
    this.output = output;
    this.proc = null;
    this.buffer = Buffer.alloc(0);
    this.nextId = 1;
    this.pending = new Map();
    this.diagnosticsEmitter = new vscode.EventEmitter();
    this.onDiagnostics = this.diagnosticsEmitter.event;
    this.readyResolve = null;
    this.ready = new Promise((resolve) => {
      this.readyResolve = resolve;
    });
  }

  resolveServer() {
    const config = vscode.workspace.getConfiguration("zaban.lsp");
    const explicit = (config.get("command") || "").trim();
    const pythonPath = (config.get("pythonPath") || "python3").trim();

    // Resolve the real extension path (the installer symlinks this folder).
    let extensionRoot = this.context.extensionPath;
    try {
      extensionRoot = fs.realpathSync(this.context.extensionPath);
    } catch (_) {
      /* keep the non-real path */
    }

    // 1) Bundled copy shipped inside the .vsix (works standalone).
    const bundledDir = path.join(extensionRoot, "bundled");
    const hasBundled = fs.existsSync(path.join(bundledDir, "zaban", "lsp.py"));
    // 2) Repo checkout (when installed via editors/install.sh symlink).
    const repoRoot = path.resolve(extensionRoot, "..", "..");
    const hasRepo = !hasBundled && fs.existsSync(path.join(repoRoot, "zaban", "lsp.py"));

    const sourceDir = hasBundled ? bundledDir : (hasRepo ? repoRoot : null);
    const env = Object.assign({}, process.env);
    if (sourceDir) {
      env.PYTHONPATH = sourceDir + path.delimiter + (env.PYTHONPATH || "");
    }

    if (explicit) {
      return { command: explicit, args: [], cwd: sourceDir || undefined, env };
    }
    return {
      command: pythonPath,
      args: ["-m", "zaban.lsp"],
      cwd: sourceDir || undefined,
      env,
    };
  }

  start() {
    const server = this.resolveServer();
    this.output.appendLine(
      `[zaban] starting language server: ${server.command} ${server.args.join(" ")}` +
        (server.cwd ? ` (cwd ${server.cwd})` : "")
    );

    this.proc = cp.spawn(server.command, server.args, {
      cwd: server.cwd,
      env: server.env,
    });

    this.proc.stdout.on("data", (chunk) => {
      this.buffer = Buffer.concat([this.buffer, chunk]);
      this._parse();
    });
    this.proc.stderr.on("data", (d) => {
      this.output.append(d.toString());
    });
    this.proc.on("error", (err) => {
      this.output.appendLine(`[zaban] server error: ${err.message}`);
      vscode.window.showWarningMessage(
        "Zabān language server could not start. Install Python 3 or set zaban.lsp.pythonPath. Highlighting still works."
      );
    });
    this.proc.on("exit", (code) => {
      this.output.appendLine(`[zaban] server exited with code ${code}`);
      for (const { reject } of this.pending.values()) {
        reject(new Error("language server exited"));
      }
      this.pending.clear();
    });

    this.request("initialize", {
      processId: process.pid,
      rootUri:
        vscode.workspace.workspaceFolders &&
        vscode.workspace.workspaceFolders[0]
          ? vscode.workspace.workspaceFolders[0].uri.toString()
          : null,
      capabilities: {},
    })
      .then(() => this.notify("initialized", {}))
      .then(() => this.readyResolve())
      .catch((err) => this.output.appendLine(`[zaban] init failed: ${err}`));
  }

  _parse() {
    for (;;) {
      const headerEnd = this.buffer.indexOf("\r\n\r\n");
      if (headerEnd === -1) {
        // Tolerate LF-only headers.
        const lfEnd = this.buffer.indexOf("\n\n");
        if (lfEnd === -1) return;
        this._consume(lfEnd, 2);
        continue;
      }
      this._consume(headerEnd, 4);
    }
  }

  _consume(headerEnd, sepLen) {
    const header = this.buffer.slice(0, headerEnd).toString("ascii");
    const match = /Content-Length:\s*(\d+)/i.exec(header);
    if (!match) {
      this.buffer = this.buffer.slice(headerEnd + sepLen);
      return;
    }
    const length = parseInt(match[1], 10);
    const bodyStart = headerEnd + sepLen;
    if (this.buffer.length < bodyStart + length) return;
    const body = this.buffer
      .slice(bodyStart, bodyStart + length)
      .toString("utf8");
    this.buffer = this.buffer.slice(bodyStart + length);
    let msg;
    try {
      msg = JSON.parse(body);
    } catch (_) {
      return;
    }
    this._handle(msg);
  }

  _handle(msg) {
    if (msg.id != null && this.pending.has(msg.id)) {
      const { resolve, reject } = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      if (msg.error) reject(new Error(msg.error.message));
      else resolve(msg.result);
      return;
    }
    if (msg.method === "textDocument/publishDiagnostics") {
      this.diagnosticsEmitter.fire(msg.params);
    }
  }

  request(method, params) {
    const id = this.nextId++;
    const result = new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
    });
    this._send({ jsonrpc: "2.0", id, method, params });
    return result;
  }

  notify(method, params) {
    this._send({ jsonrpc: "2.0", method, params });
  }

  _send(message) {
    if (!this.proc || !this.proc.stdin.writable) return;
    const body = JSON.stringify(message);
    const header = `Content-Length: ${Buffer.byteLength(body, "utf8")}\r\n\r\n`;
    this.proc.stdin.write(header + body);
  }

  stop() {
    try {
      this.notify("shutdown", null);
      this.notify("exit", null);
    } catch (_) {}
    if (this.proc) {
      try {
        this.proc.kill();
      } catch (_) {}
    }
  }
}

function activate(context) {
  const config = vscode.workspace.getConfiguration("zaban.lsp");
  const output = vscode.window.createOutputChannel("Zabān");
  context.subscriptions.push(output);

  if (!config.get("enabled", true)) {
    output.appendLine("[zaban] language server disabled by configuration.");
    return;
  }

  const client = new ZabaanClient(context, output);
  client.start();
  context.subscriptions.push({ dispose: () => client.stop() });

  const diagnostics = vscode.languages.createDiagnosticCollection("zaban");
  context.subscriptions.push(diagnostics);
  client.onDiagnostics((params) => {
    const uri = vscode.Uri.parse(params.uri);
    const list = (params.diagnostics || []).map((d) => {
      const diag = new vscode.Diagnostic(
        toRange(d.range),
        d.message,
        typeof d.severity === "number" ? d.severity - 1 : 0
      );
      diag.source = d.source || "zaban";
      return diag;
    });
    diagnostics.set(uri, list);
  });

  // ---- document synchronization (full sync) ----
  const syncOne = (doc) => {
    if (doc.languageId !== "zaban") return;
    client.notify("textDocument/didOpen", {
      textDocument: {
        uri: doc.uri.toString(),
        languageId: doc.languageId,
        version: doc.version,
        text: doc.getText(),
      },
    });
  };
  vscode.workspace.textDocuments.forEach(syncOne);

  context.subscriptions.push(
    vscode.workspace.onDidOpenTextDocument(syncOne),
    vscode.workspace.onDidChangeTextDocument((event) => {
      const doc = event.document;
      if (doc.languageId !== "zaban") return;
      client.notify("textDocument/didChange", {
        textDocument: { uri: doc.uri.toString(), version: doc.version },
        contentChanges: [{ text: doc.getText() }],
      });
    }),
    vscode.workspace.onDidCloseTextDocument((doc) => {
      if (doc.languageId !== "zaban") return;
      client.notify("textDocument/didClose", {
        textDocument: { uri: doc.uri.toString() },
      });
      diagnostics.delete(doc.uri);
    })
  );

  // ---- hover ----
  context.subscriptions.push(
    vscode.languages.registerHoverProvider("zaban", {
      provideHover: async (doc, position) => {
        await client.ready;
        const result = await client.request("textDocument/hover", {
          textDocument: { uri: doc.uri.toString() },
          position: { line: position.line, character: position.character },
        });
        if (!result || !result.contents || !result.contents.value) return null;
        return new vscode.Hover(
          new vscode.MarkdownString(result.contents.value)
        );
      },
    })
  );

  // ---- completion ----
  context.subscriptions.push(
    vscode.languages.registerCompletionItemProvider(
      "zaban",
      {
        provideCompletionItems: async (doc, position) => {
          await client.ready;
          const result = await client.request("textDocument/completion", {
            textDocument: { uri: doc.uri.toString() },
            position: { line: position.line, character: position.character },
          });
          if (!result || !result.items) return [];
          return result.items.map((item) => {
            const completion = new vscode.CompletionItem(
              item.label,
              item.kind
            );
            if (item.detail) completion.detail = item.detail;
            if (item.documentation && item.documentation.value) {
              completion.documentation = new vscode.MarkdownString(
                item.documentation.value
              );
            }
            if (item.insertText) completion.insertText = item.insertText;
            return completion;
          });
        },
      },
      "."
    )
  );

  // ---- document symbols (outline / breadcrumbs) ----
  context.subscriptions.push(
    vscode.languages.registerDocumentSymbolProvider("zaban", {
      provideDocumentSymbols: async (doc) => {
        await client.ready;
        const result = await client.request("textDocument/documentSymbol", {
          textDocument: { uri: doc.uri.toString() },
        });
        if (!result) return [];
        return result.map(
          (s) =>
            new vscode.SymbolInformation(
              s.name,
              s.kind,
              s.containerName || "",
              new vscode.Location(vscode.Uri.parse(s.location.uri), toRange(s.location.range))
            )
        );
      },
    })
  );
}

function deactivate() {}

module.exports = { activate, deactivate };
