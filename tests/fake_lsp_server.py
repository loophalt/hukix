#!/usr/bin/env python3
"""A minimal LSP server used only by the selftest (issue #20).

Speaks Content-Length framed JSON-RPC on stdio, like pyright /
jedi-language-server, but answers deterministically from the fixture
project on disk instead of analysing anything:

- initialize: minimal capabilities.
- textDocument/didOpen: publishes one error diagnostic for every
  occurrence of the name `undefined_name_xyz` in the opened text.
- textDocument/definition: the `def <word>` / `class <word>` line for
  the word at the requested position, searched across the project's
  .py files (so a use in main.py resolves cross-file to helper.py).
- textDocument/references: every `<word>(` call site in the project,
  excluding the definition line itself.
- textDocument/hover: markdown naming the word and its definition line.
- textDocument/rename: a WorkspaceEdit replacing every whole-word
  occurrence in the project. FAKE_LSP_RENAME_OUTSIDE=1 adds one edit
  for a file outside the project root, so tests can prove the client
  refuses the whole rename and writes nothing.
- shutdown / exit: the polite LSP goodbye.

Lifecycle events (started / shutdown / exit) are appended to the file
named by FAKE_LSP_MARKER when set, so tests can prove the client
starts the server lazily and shuts it down with the session.
FAKE_LSP_HANG=1 makes definition never answer, so a short client
timeout can be shown to fire instead of hanging the agent.
"""
import json
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = None
OPEN_DOCS = {}  # uri -> text


def mark(event):
    marker = os.environ.get("FAKE_LSP_MARKER")
    if marker:
        with open(marker, "a", encoding="utf-8") as fh:
            fh.write(event + "\n")


def send(payload):
    body = json.dumps(payload).encode("utf-8")
    sys.stdout.buffer.write(
        b"Content-Length: %d\r\n\r\n" % len(body) + body)
    sys.stdout.buffer.flush()


def read_message():
    headers = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            break
        name, _, value = line.partition(b":")
        headers[name.strip().lower()] = value.strip()
    length = int(headers.get(b"content-length") or 0)
    if length <= 0:
        return {}
    return json.loads(sys.stdin.buffer.read(length).decode("utf-8"))


def uri_to_path(uri):
    return Path(urllib.parse.unquote(urllib.parse.urlparse(uri).path))


def location(path, line, character):
    return {"uri": path.as_uri(),
            "range": {"start": {"line": line, "character": character},
                      "end": {"line": line, "character": character}}}


def word_at(uri, position):
    lines = OPEN_DOCS.get(uri, "").splitlines()
    if position["line"] >= len(lines):
        return ""
    text = lines[position["line"]]
    for match in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", text):
        if match.start() <= position["character"] < match.end():
            return match.group(0)
    return ""


def project_files():
    return sorted(ROOT.rglob("*.py")) if ROOT else []


def publish_diagnostics(uri, text):
    diagnostics = []
    for lno, line in enumerate(text.splitlines()):
        col = line.find("undefined_name_xyz")
        if col >= 0:
            diagnostics.append({
                "range": {"start": {"line": lno, "character": col},
                          "end": {"line": lno,
                                  "character": col + 18}},
                "severity": 1,
                "source": "fake-lsp",
                "code": "undefined-name",
                "message": '"undefined_name_xyz" is not defined',
            })
    send({"jsonrpc": "2.0",
          "method": "textDocument/publishDiagnostics",
          "params": {"uri": uri, "diagnostics": diagnostics}})


mark("started")
while True:
    msg = read_message()
    if msg is None:
        break
    method = msg.get("method", "")
    rid = msg.get("id")
    params = msg.get("params") or {}
    if method == "initialize":
        root_uri = params.get("rootUri") or ""
        ROOT = uri_to_path(root_uri) if root_uri else Path.cwd()
        send({"jsonrpc": "2.0", "id": rid, "result": {
            "capabilities": {"definitionProvider": True,
                             "referencesProvider": True,
                             "hoverProvider": True,
                             "renameProvider": True},
            "serverInfo": {"name": "fake-lsp", "version": "0"}}})
    elif method == "textDocument/didOpen":
        doc = params.get("textDocument") or {}
        OPEN_DOCS[doc.get("uri", "")] = doc.get("text", "")
        publish_diagnostics(doc.get("uri", ""), doc.get("text", ""))
    elif method == "textDocument/didClose":
        OPEN_DOCS.pop((params.get("textDocument") or {}).get("uri", ""),
                      None)
    elif method == "textDocument/definition":
        if os.environ.get("FAKE_LSP_HANG"):
            time.sleep(30)  # never answers within the client timeout
        word = word_at((params.get("textDocument") or {}).get("uri", ""),
                       params.get("position") or {})
        found = None
        pattern = re.compile(r"^(?:def|class)\s+(%s)\b" % re.escape(word))
        for path in project_files():
            for lno, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines()):
                match = pattern.match(line)
                if match:
                    found = location(path, lno, match.start(1))
                    break
            if found:
                break
        send({"jsonrpc": "2.0", "id": rid, "result": found})
    elif method == "textDocument/references":
        word = word_at((params.get("textDocument") or {}).get("uri", ""),
                       params.get("position") or {})
        pattern = re.compile(r"\b(%s)\s*\(" % re.escape(word))
        found = []
        for path in project_files():
            for lno, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines()):
                if re.match(r"(?:def|class)\s", line):
                    continue  # the declaration is not a call site
                for match in pattern.finditer(line):
                    found.append(location(path, lno, match.start(1)))
        send({"jsonrpc": "2.0", "id": rid, "result": found})
    elif method == "textDocument/hover":
        word = word_at((params.get("textDocument") or {}).get("uri", ""),
                       params.get("position") or {})
        definition = ""
        pattern = re.compile(r"^(?:def|class)\s+%s\b" % re.escape(word))
        for path in project_files():
            for line in path.read_text(encoding="utf-8").splitlines():
                if pattern.match(line):
                    definition = line.strip()
                    break
            if definition:
                break
        result = None
        if word:
            value = "```python\n%s\n```\n\nFake hover for `%s`." % (
                definition or word, word)
            result = {"contents": {"kind": "markdown", "value": value}}
        send({"jsonrpc": "2.0", "id": rid, "result": result})
    elif method == "textDocument/rename":
        word = word_at((params.get("textDocument") or {}).get("uri", ""),
                       params.get("position") or {})
        new_name = params.get("newName") or ""
        changes = {}
        if word and new_name:
            pattern = re.compile(r"\b%s\b" % re.escape(word))
            for path in project_files():
                edits = []
                lines = path.read_text(encoding="utf-8").splitlines()
                for lno, line in enumerate(lines):
                    for match in pattern.finditer(line):
                        edits.append({
                            "range": {
                                "start": {"line": lno,
                                          "character": match.start()},
                                "end": {"line": lno,
                                        "character": match.end()}},
                            "newText": new_name})
                if edits:
                    changes[path.as_uri()] = edits
            if os.environ.get("FAKE_LSP_RENAME_OUTSIDE"):
                outside = ROOT.parent / "outside-rename-target.py"
                changes[outside.as_uri()] = [{
                    "range": {"start": {"line": 0, "character": 0},
                              "end": {"line": 0, "character": 1}},
                    "newText": new_name}]
        send({"jsonrpc": "2.0", "id": rid,
              "result": {"changes": changes}})
    elif method == "shutdown":
        mark("shutdown")
        send({"jsonrpc": "2.0", "id": rid, "result": None})
    elif method == "exit":
        mark("exit")
        break
    elif rid is not None:
        send({"jsonrpc": "2.0", "id": rid, "error": {
            "code": -32601, "message": "unknown method %s" % method}})
