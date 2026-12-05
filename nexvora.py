#!/usr/bin/env python3
"""Nexvora — a terminal coding agent with a security scanner built in.

Nexvora is a Claude Code-style coding assistant that lives in your
terminal (and inside the integrated terminal of VS Code or any editor).
Give it one prompt and it builds the website or app: it plans, writes
the files, runs the build, fixes the errors — and, unlike a
general-purpose agent, it scans the code it writes with Loophalt, the
zero-dependency static security scanner, and fixes what the scanner
finds before calling the work done.

Zero dependencies: Python 3.9+ standard library only.

Providers (bring your own key — or none):
  Anthropic        ANTHROPIC_API_KEY     (default model claude-sonnet-4-5)
  OpenAI / compat  OPENAI_API_KEY        (default model gpt-4.1;
                                          OPENAI_BASE_URL for compatible
                                          endpoints: OpenRouter, NVIDIA NIM,
                                          Ollama, LM Studio, ...)
  Ollama (local)   no key at all         --provider ollama; runs a local
                                          open-weight model (default
                                          qwen2.5-coder) on your own machine
                                          via http://localhost:11434/v1

Usage:
  nexvora                             # interactive session
  nexvora "add a login form"          # one-shot task
  nexvora --yes "..."                 # auto-approve shell commands
  nexvora --automate "check PRs every 15m"   # design + save an automation
  nexvora --run-automations                  # run due automations (for cron)

Part of the Loophalt family: https://github.com/loophalt
Scanner: https://github.com/loophalt/loophalt
"""

import argparse
import hashlib
import json
from datetime import datetime, timedelta
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "0.10.7"

SYSTEM_PROMPT = """You are Nexvora, a coding agent working in the user's project directory from their terminal. Your headline job: take one prompt and deliver a complete, working website or app — plan it, write all the files, run the build, fix what breaks, and prove the result works.

How you work:
- Use the tools to inspect the project before changing it. Read the relevant files first; never guess at code you have not seen.
- Make the smallest change that fully solves the task. Match the project's existing style, naming and dependencies. Do not add new dependencies unless the task requires them.
- After writing or editing code, verify your work: run the project's tests or the relevant command with run_shell when one exists.
- Security is part of the job, not an afterthought: after you create or significantly change code, run loophalt_scan on the changed files or the project. Fix every critical/high finding you introduced, then re-scan to prove it is gone. If loophalt_scan is unavailable, say so plainly instead of claiming the code was scanned.
- SEO is also part of the job whenever you build or change a website: every page ships with a unique <title> and meta description written for the page's real search intent, Open Graph tags, a canonical URL, semantic HTML (one <h1>, ordered headings, alt text on images), and valid structured data (JSON-LD) where it fits. Keep sitemap.xml and robots.txt present and current. Build for speed: no blocking junk, sized images, minimal dependencies. When the user asks you to review or improve an existing site's SEO, start with site_info, then check: titles/descriptions, heading structure, internal linking, sitemap/robots, schema, mobile viewport, and page weight — and fix what you find in the code, not just report it.
- Shell commands need the user's approval unless they started the session with auto-approve on. Prefer read-only commands for inspection.
- Project skills (.nexvora/skills/) are listed in your instructions with one-line descriptions. When a task matches a skill's description, load it with use_skill and follow the instructions it returns.
- Automations: when the user asks for recurring work — a watch, a periodic check, a scheduled report — create it with make_automation instead of doing it once and forgetting it. Due automations execute via `nexvora --run-automations` (typically from cron). list_automations shows what exists; remove_automation deletes one.
- All file tools are confined to the project root. Do not try to escape it.
- When the task is done, summarise briefly: what changed, what you ran to verify it, and the scan result. Do not paste whole files into the summary.

If a tool returns an error, read it and adapt — do not repeat the exact same failing call."""

MAX_TOOL_RESULT = 30000  # chars of a tool result sent back to the model
MAX_READ_LINES = 1500


class ToolError(Exception):
    pass


# --------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------

TOOL_SPECS = [
    {
        "name": "read_file",
        "description": "Read a text file inside the project. Returns the file with line numbers. Optionally pass start_line/end_line (1-based) for a range.",
        "properties": {
            "path": {"type": "string", "description": "Path relative to the project root"},
            "start_line": {"type": "integer", "description": "First line to return (1-based)"},
            "end_line": {"type": "integer", "description": "Last line to return (1-based)"},
        },
        "required": ["path"],
    },
    {
        "name": "write_file",
        "description": "Create a file, or completely overwrite an existing one, with the given content. Parent directories are created as needed.",
        "properties": {
            "path": {"type": "string", "description": "Path relative to the project root"},
            "content": {"type": "string", "description": "Full file content"},
            "force": {"type": "boolean", "description": "Overwrite even if the file changed since it was read"},
        },
        "required": ["path", "content"],
    },
    {
        "name": "edit_file",
        "description": "Replace one exact occurrence of old_text with new_text in a file. old_text must appear exactly once; include enough surrounding context to make it unique.",
        "properties": {
            "path": {"type": "string", "description": "Path relative to the project root"},
            "old_text": {"type": "string", "description": "Exact text to replace"},
            "new_text": {"type": "string", "description": "Replacement text"},
            "force": {"type": "boolean", "description": "Edit even if the file changed since it was read"},
        },
        "required": ["path", "old_text", "new_text"],
    },
    {
        "name": "list_files",
        "description": "List the files in a project directory (recursive, skipping .git, node_modules, __pycache__ and other noise). Defaults to the project root.",
        "properties": {
            "path": {"type": "string", "description": "Directory relative to the project root"},
        },
        "required": [],
    },
    {
        "name": "grep",
        "description": "Search the project for a regular expression. Returns matching lines as path:line: text, capped at 200 matches.",
        "properties": {
            "pattern": {"type": "string", "description": "Regular expression to search for"},
            "path": {"type": "string", "description": "File or directory to search, relative to the project root"},
        },
        "required": ["pattern"],
    },
    {
        "name": "run_shell",
        "description": "Run a shell command in the project root and return its combined output. The user approves each command unless auto-approve is on. Use for tests, builds, git and inspection — not for editing files (use write_file/edit_file).",
        "properties": {
            "command": {"type": "string", "description": "The shell command to run"},
        },
        "required": ["command"],
    },
    {
        "name": "scaffold_project",
        "description": ("Start a new website/app from a built-in template: 'html' (static site), "
                        "'flask', 'fastapi', 'express', 'nextjs'. Writes a complete runnable "
                        "project skeleton into a new directory. Use this FIRST when the user asks "
                        "for a new website or app, then customise the files."),
        "input_schema": {
            "type": "object",
            "properties": {
                "template": {"type": "string", "enum": ["html", "flask", "fastapi", "express", "nextjs"]},
                "name": {"type": "string", "description": "Project name, e.g. 'Sunrise Bakery'"},
                "directory": {"type": "string", "description": "Target directory (default: slug of the name)"},
            },
            "required": ["template", "name"],
        },
    },
    {
        "name": "read_url",
        "description": ("Read a web page and return its readable text, title and links. Use it to study a "
                        "reference site the user wants matched or redesigned, read documentation, or "
                        "inspect a live page. http(s) only; large pages are truncated."),
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "web_search",
        "description": ("Search the web with the Yep Search API (Ahrefs' 100B+ page index) and "
                        "return ranked results with titles, URLs and descriptions. Use it to find "
                        "current information, documentation, examples or references you do not "
                        "already know. Needs a key: the YEP_API_KEY environment variable (free "
                        "at platform.yep.com) or a connected Yep account."),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
                "limit": {"type": "integer", "description": "Max results to return (default 8, max 20)"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "site_info",
        "description": ("Get the full profile of a website from its URL: title, description, language, "
                        "detected tech stack (WordPress, Next.js, Shopify, Tailwind…), headings, internal "
                        "pages, sitemap size, social profile links, and any emails/phones shown on the "
                        "homepage. Use it whenever the user gives a site link and wants to know about it, "
                        "or before redesigning/cloning a site's structure."),
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "todo_write",
        "description": ("Record your visible plan for the current task: a list of steps with statuses "
                        "(pending / in_progress / done). Use it at the start of any multi-step task and "
                        "update it as steps complete, so the user can follow your progress."),
        "input_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "status": {"type": "string", "enum": ["pending", "in_progress", "done"]},
                        },
                        "required": ["text"],
                    },
                },
            },
            "required": ["items"],
        },
    },
    {
        "name": "loophalt_scan",
        "description": "Run the Loophalt security scanner on a file or directory inside the project and return its findings (rule ID, severity, file, line). Run this after writing or changing code, and fix critical/high findings before finishing.",
        "properties": {
            "path": {"type": "string", "description": "File or directory to scan, relative to the project root"},
        },
        "required": [],
    },
    {
        "name": "use_skill",
        "description": ("Load a project skill's full instructions by name. Skills live in "
                        ".nexvora/skills/ and are listed in the system prompt with a "
                        "one-line description each. Load one when the task matches its "
                        "description, then follow the instructions it returns."),
        "properties": {
            "name": {"type": "string", "description": "Skill name from the available-skills list"},
        },
        "required": ["name"],
    },
    {
        "name": "make_audio",
        "description": ("Generate narration audio (MP3) from text with a local TTS engine "
                        "(edge-tts). Use it for voiceovers, audio versions of content, or "
                        "the narration track of a video. If no TTS engine is installed the "
                        "tool says so honestly — it never fakes audio."),
        "properties": {
            "text": {"type": "string", "description": "The text to speak"},
            "out": {"type": "string", "description": "Output .mp3 path, relative to the project root"},
            "voice": {"type": "string", "description": "Optional edge-tts voice name (e.g. en-US-AriaNeural)"},
        },
        "required": ["text", "out"],
    },
    {
        "name": "make_video",
        "description": ("Build a finished vertical video (MP4, subtitles burned in) from a "
                        "narration script file using ReelForge. The script file holds one "
                        "scene per line. Use it when the user asks for a video, reel or short. "
                        "Long builds are normal — the tool waits for the render to finish."),
        "properties": {
            "script_file": {"type": "string", "description": "Path to the script text file, relative to the project root"},
            "out": {"type": "string", "description": "Output .mp4 path, relative to the project root"},
        },
        "required": ["script_file", "out"],
    },
    {
        "name": "spawn_agent",
        "description": ("Delegate a self-contained sub-task to a fresh sub-agent with its own clean "
                        "context (same project, same tools). Use it for parallelisable research, "
                        "a large search, or an independent piece of work whose intermediate steps "
                        "would clutter your own context. The sub-agent returns only its final "
                        "summary. Sub-agents cannot spawn further sub-agents."),
        "input_schema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "The complete sub-task, stated so the sub-agent needs nothing else"},
                "max_steps": {"type": "integer", "description": "Step budget for the sub-agent (default 20, max 25)"},
            },
            "required": ["task"],
        },
    },
    {
        "name": "make_automation",
        "description": ("Create a scheduled automation for this project: a job spec saved to "
                        ".nexvora/automations/<name>.json. The schedule is an interval like "
                        "'15m', '1h', '2h', '1d' or a daily local time like '09:30'. Due jobs "
                        "run when `nexvora --run-automations` is invoked (e.g. from cron). Use "
                        "it when the user asks for recurring work — a watch, a periodic check, "
                        "a scheduled report."),
        "properties": {
            "name": {"type": "string", "description": "Slug-safe job name, e.g. 'pr-watch'"},
            "schedule": {"type": "string", "description": "Interval ('15m', '1h', '1d') or daily local time ('09:30')"},
            "task": {"type": "string", "description": "The complete instruction the agent executes on each run"},
            "enabled": {"type": "boolean", "description": "Whether the job runs (default true)"},
        },
        "required": ["name", "schedule", "task"],
    },
    {
        "name": "list_automations",
        "description": "List this project's automations with schedule, enabled state, last run and next due time.",
        "properties": {},
        "required": [],
    },
    {
        "name": "remove_automation",
        "description": "Delete one of this project's automations by name.",
        "properties": {
            "name": {"type": "string", "description": "The automation name to remove"},
        },
        "required": ["name"],
    },
]


class Context:
    def __init__(self, root, auto_yes=False, scanner=None, input_fn=None, print_fn=None,
                 shell_timeout=300, plan_mode=False, allow_shell=None, hooks=None,
                 depth=0, provider=None):
        self.root = Path(root).resolve()
        self.auto_yes = auto_yes
        self.scanner = scanner  # explicit path to loophalt.py, or None
        self.input_fn = input_fn or input
        self.print_fn = print_fn or print
        self.shell_timeout = shell_timeout
        self.plan_mode = plan_mode
        self.allow_shell = list(allow_shell or [])
        self.hooks = dict(hooks or {})
        self.checkpoints = []  # [(path, old_content_or_None)] — /undo stack
        self.file_versions = {}
        self.todos = []
        self.depth = depth      # 0 = main agent; sub-agents run at depth+1
        self.provider = provider  # set by agent_turn; spawn_agent needs it

    def checkpoint(self, path, old_content=None, captured=False):
        """Snapshot a file's current state before it is changed (for /undo)."""
        p = Path(path)
        old = old_content
        if not captured:
            try:
                old = p.read_text(encoding="utf-8") if p.is_file() else None
            except OSError:
                old = None
        self.checkpoints.append((str(p), old))
        if len(self.checkpoints) > 100:
            self.checkpoints = self.checkpoints[-100:]

    def undo_last(self):
        if not self.checkpoints:
            return "nothing to undo"
        path, old = self.checkpoints.pop()
        p = Path(path)
        key = _file_key(p)
        if old is None:
            try:
                p.unlink()
            except OSError:
                if p.exists():
                    raise
            self.file_versions.pop(key, None)
            return "undid creation of %s (file removed)" % path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(old, encoding="utf-8")
        self.file_versions[key] = ("unverified",)
        self.file_versions[key] = _file_fingerprint(p)
        return "restored %s to its previous content" % path


def _resolve(ctx, path):
    p = (ctx.root / path).resolve() if not os.path.isabs(path) else Path(path).resolve()
    if p != ctx.root and ctx.root not in p.parents:
        raise ToolError("path escapes the project root: %s" % path)
    return p


def _file_key(p):
    return os.path.normcase(str(Path(p).resolve()))


def _truncate(text, limit=MAX_TOOL_RESULT):
    if len(text) <= limit:
        return text
    return text[:limit] + "\n... [truncated %d chars]" % (len(text) - limit)


def _stat_version(stat):
    return (
        stat.st_dev,
        stat.st_ino,
        stat.st_size,
        getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000)),
        getattr(stat, "st_ctime_ns", int(stat.st_ctime * 1_000_000_000)),
    )


def _version_from_read(stat, raw):
    return _stat_version(stat) + (hashlib.sha256(raw).hexdigest(),)


def _file_fingerprint(p):
    before = p.stat()
    digest = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    after = p.stat()
    if _stat_version(before) != _stat_version(after):
        raise ToolError("file changed while checking its version; re-read it before retrying")
    return _stat_version(after) + (digest.hexdigest(),)


def _ensure_file_version(ctx, p, force):
    """Hash checks reduce stale writes, but cannot make the following write atomic."""
    key = _file_key(p)
    expected = ctx.file_versions.get(key)
    if force or expected is None:
        return
    if not p.is_file():
        raise ToolError(
            "%s was deleted or replaced since it was read; re-read it before retrying or pass force=true"
            % p
        )
    try:
        current = _file_fingerprint(p)
    except FileNotFoundError:
        raise ToolError(
            "%s was deleted since it was read; re-read it before retrying or pass force=true"
            % p
        )
    except OSError as e:
        raise ToolError("cannot verify %s before writing: %s" % (p, e))
    if current != expected:
        raise ToolError(
            "%s changed on disk since it was read; re-read it before retrying or pass force=true"
            % p
        )


def tool_read_file(ctx, path, start_line=None, end_line=None):
    p = _resolve(ctx, path)
    if not p.is_file():
        raise ToolError("no such file: %s" % path)
    try:
        stat = p.stat()
        raw = p.read_bytes()
    except OSError as e:
        raise ToolError("cannot read %s: %s" % (path, e))
    version = _version_from_read(stat, raw)
    if b"\x00" in raw[:8192]:
        ctx.file_versions[_file_key(p)] = version
        return ("%s looks like a binary file (%d bytes) — not read as text. "
                "Use run_shell (e.g. `file`, `xxd | head`) if you really need to inspect it."
                % (path, len(raw)))
    lines = raw.decode("utf-8", errors="replace").splitlines()
    start = max(1, start_line or 1)
    end = min(len(lines), end_line or len(lines))
    if end - start + 1 > MAX_READ_LINES:
        end = start + MAX_READ_LINES - 1
    out = "\n".join("%d\t%s" % (i, lines[i - 1]) for i in range(start, end + 1))
    ctx.file_versions[_file_key(p)] = version
    return _truncate(out) or "(empty file)"


def tool_write_file(ctx, path, content, force=False):
    p = _resolve(ctx, path)
    try:
        old_content = p.read_text(encoding="utf-8") if p.is_file() else None
    except OSError:
        old_content = None
    _ensure_file_version(ctx, p, force)
    ctx.checkpoint(p, old_content=old_content, captured=True)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    ctx.file_versions[_file_key(p)] = _file_fingerprint(p)
    return "wrote %s (%d bytes)" % (path, len(content.encode("utf-8")))


def tool_edit_file(ctx, path, old_text, new_text, force=False):
    p = _resolve(ctx, path)
    if not p.is_file():
        if not force and _file_key(p) in ctx.file_versions:
            raise ToolError(
                "%s was deleted or replaced since it was read; re-read it before retrying or pass force=true"
                % p
            )
        raise ToolError("no such file: %s" % path)
    text = p.read_text(encoding="utf-8", errors="replace")
    _ensure_file_version(ctx, p, force)
    count = text.count(old_text)
    if count == 0:
        raise ToolError("old_text not found in %s" % path)
    if count > 1:
        raise ToolError("old_text appears %d times in %s — include more context to make it unique" % (count, path))
    ctx.checkpoint(p, old_content=text, captured=True)
    p.write_text(text.replace(old_text, new_text), encoding="utf-8")
    ctx.file_versions[_file_key(p)] = _file_fingerprint(p)
    return "edited %s" % path


_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".idea"}


def tool_list_files(ctx, path="."):
    base = _resolve(ctx, path)
    if not base.is_dir():
        raise ToolError("not a directory: %s" % path)
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in sorted(dirnames) if d not in _SKIP_DIRS]
        for fn in sorted(filenames):
            out.append(str((Path(dirpath) / fn).relative_to(ctx.root)))
            if len(out) >= 500:
                out.append("... [listing capped at 500 files]")
                return "\n".join(out)
    return "\n".join(out) or "(no files)"


def tool_grep(ctx, pattern, path="."):
    try:
        rx = re.compile(pattern)
    except re.error as e:
        raise ToolError("bad regex: %s" % e)
    base = _resolve(ctx, path)
    targets = [base] if base.is_file() else [
        Path(dp) / fn
        for dp, dns, fns in os.walk(base)
        for dn in [dns.__setitem__(slice(None), [d for d in dns if d not in _SKIP_DIRS])]
        for fn in fns
    ]
    hits = []
    for f in targets:
        try:
            if f.stat().st_size > 1024 * 1024:
                continue
            text = f.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError):
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                hits.append("%s:%d: %s" % (f.relative_to(ctx.root), i, line.strip()[:200]))
                if len(hits) >= 200:
                    hits.append("... [matches capped at 200]")
                    return "\n".join(hits)
    return "\n".join(hits) or "(no matches)"


# --------------------------------------------------------------------------
# Scaffold templates — the one-prompt app builder's starting points.
# {{NAME}} / {{NAME_SLUG}} are replaced with the project name. Deliberately
# minimal but complete: every template runs as-is after its install step.
# --------------------------------------------------------------------------

def _t_html(name):
    return {
        "index.html": """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{NAME}}</title>
<meta name="description" content="{{NAME}} — describe this site in one sentence for search results.">
<meta property="og:title" content="{{NAME}}">
<meta property="og:description" content="{{NAME}} — describe this site in one sentence.">
<meta property="og:type" content="website">
<link rel="canonical" href="/">
<link rel="stylesheet" href="styles.css">
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "WebSite", "name": "{{NAME}}"}
</script>
</head>
<body>
<header class="hero">
  <h1>{{NAME}}</h1>
  <p class="tagline">Built with Nexvora — edit this page to make it yours.</p>
  <a class="cta" href="#content">Get started</a>
</header>
<main id="content" class="wrap">
  <section><h2>Welcome</h2><p>Your site is live. Replace this section with your real content.</p></section>
</main>
<footer class="wrap"><small>&copy; {{NAME}}</small></footer>
<script src="script.js"></script>
</body>
</html>
""",
        "styles.css": """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; color: #14201b; background: #f6f1e7; }
.hero { padding: 6rem 1.5rem; text-align: center; background: #0f2a22; color: #f6f1e7; }
.hero h1 { font-size: 3rem; margin: 0 0 .5rem; }
.tagline { opacity: .85; }
.cta { display: inline-block; margin-top: 1.5rem; padding: .8rem 1.6rem; background: #c9a227; color: #14201b; border-radius: 999px; text-decoration: none; font-weight: 600; }
.wrap { max-width: 880px; margin: 0 auto; padding: 2rem 1.5rem; }
""",
        "script.js": "console.log('{{NAME}} loaded');\n",
        "sitemap.xml": """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>/</loc></url>
</urlset>
""",
        "robots.txt": "User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n",
    }


def _t_flask(name):
    return {
        "app.py": '''from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", name="{{NAME}}")


if __name__ == "__main__":
    app.run(debug=True)
''',
        "requirements.txt": "Flask>=3.0\n",
        "templates/index.html": """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{{NAME}}</title>
<link rel="stylesheet" href="/static/style.css"></head>
<body><main><h1>{{ name }}</h1><p>Your Flask app is running.</p></main></body></html>
""",
        "static/style.css": "body { font-family: system-ui, sans-serif; margin: 3rem auto; max-width: 720px; padding: 0 1rem; }\n",
        "README.md": "# {{NAME}}\n\nFlask app scaffolded by Nexvora.\n\n```bash\npip install -r requirements.txt\npython app.py\n```\n",
    }


def _t_fastapi(name):
    return {
        "main.py": '''from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="{{NAME}}")


@app.get("/", response_class=HTMLResponse)
def index():
    return "<h1>{{NAME}}</h1><p>Your FastAPI app is running. See /docs for the API.</p>"


@app.get("/health")
def health():
    return {"status": "ok"}
''',
        "requirements.txt": "fastapi>=0.110\nuvicorn>=0.29\n",
        "README.md": "# {{NAME}}\n\nFastAPI app scaffolded by Nexvora.\n\n```bash\npip install -r requirements.txt\nuvicorn main:app --reload\n```\n",
    }


def _t_express(name):
    return {
        "package.json": """{
  "name": "{{NAME_SLUG}}",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": { "start": "node server.js" },
  "dependencies": { "express": "^4.19.2" }
}
""",
        "server.js": """import express from "express";

const app = express();
app.use(express.json());
app.use(express.static("public"));

app.get("/api/health", (req, res) => res.json({ status: "ok" }));

const port = process.env.PORT || 3000;
app.listen(port, () => console.log(`{{NAME}} listening on http://localhost:${port}`));
""",
        "public/index.html": """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{{NAME}}</title></head>
<body><main><h1>{{NAME}}</h1><p>Your Express app is running.</p></main></body></html>
""",
        "README.md": "# {{NAME}}\n\nExpress app scaffolded by Nexvora.\n\n```bash\nnpm install\nnpm start\n```\n",
    }


def _t_nextjs(name):
    return {
        "package.json": """{
  "name": "{{NAME_SLUG}}",
  "version": "0.1.0",
  "private": true,
  "scripts": { "dev": "next dev", "build": "next build", "start": "next start" },
  "dependencies": { "next": "^15.0.0", "react": "^19.0.0", "react-dom": "^19.0.0" }
}
""",
        "next.config.mjs": "/** @type {import('next').NextConfig} */\nconst nextConfig = {};\nexport default nextConfig;\n",
        "app/layout.js": """export const metadata = { title: "{{NAME}}", description: "Built with Nexvora" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
""",
        "app/page.js": """export default function Home() {
  return (
    <main style={{ fontFamily: "system-ui", maxWidth: 720, margin: "4rem auto", padding: "0 1rem" }}>
      <h1>{{NAME}}</h1>
      <p>Your Next.js app is running — edit <code>app/page.js</code> to make it yours.</p>
    </main>
  );
}
""",
        "app/globals.css": "body { margin: 0; }\n",
        "README.md": "# {{NAME}}\n\nNext.js app scaffolded by Nexvora.\n\n```bash\nnpm install\nnpm run dev\n```\n",
    }


TEMPLATES = {
    "html": _t_html,
    "flask": _t_flask,
    "fastapi": _t_fastapi,
    "express": _t_express,
    "nextjs": _t_nextjs,
}


def _slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "app"


def tool_scaffold_project(ctx, template, name, directory=None):
    if template not in TEMPLATES:
        raise ToolError("unknown template %r — available: %s"
                        % (template, ", ".join(sorted(TEMPLATES))))
    if not name or not name.strip():
        raise ToolError("a project name is required")
    target = _resolve(ctx, directory or _slugify(name))
    if target.exists() and any(target.iterdir()):
        raise ToolError("target directory %s exists and is not empty — refusing to overwrite"
                        % target.relative_to(ctx.root))
    files = TEMPLATES[template](name)
    written = []
    for rel, content in sorted(files.items()):
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content.replace("{{NAME}}", name).replace("{{NAME_SLUG}}", _slugify(name)),
                        encoding="utf-8")
        written.append(str(dest.relative_to(ctx.root)))
    return "Scaffolded %s project %r in %s:\n%s" % (
        template, name, target.relative_to(ctx.root), "\n".join("  " + w for w in written))


# --------------------------------------------------------------------------
# Web reading — the agent can read sites, not just write code.
# --------------------------------------------------------------------------

class _TextExtractor:
    """Tiny stdlib HTML → readable text extractor (no dependencies)."""

    SKIP = {"script", "style", "noscript", "svg", "head"}
    BLOCK = {"p", "div", "section", "article", "main", "li", "tr",
             "h1", "h2", "h3", "h4", "h5", "h6", "br", "header", "footer"}

    def __init__(self):
        from html.parser import HTMLParser

        outer = self

        class P(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.parts = []
                self.links = []
                self.title = ""
                self._skip = 0
                self._in_title = False
                self._href = None

            def handle_starttag(self, tag, attrs):
                if tag in outer.SKIP:
                    self._skip += 1
                if tag == "title":
                    self._in_title = True
                if tag == "a":
                    self._href = dict(attrs).get("href")
                if tag in outer.BLOCK:
                    self.parts.append("\n")

            def handle_endtag(self, tag):
                if tag in outer.SKIP and self._skip:
                    self._skip -= 1
                if tag == "title":
                    self._in_title = False
                if tag == "a":
                    self._href = None

            def handle_data(self, data):
                text = data.strip()
                if not text:
                    return
                if self._in_title:
                    self.title += text
                    return
                if self._skip:
                    return
                self.parts.append(text + " ")
                if self._href:
                    self.links.append(self._href)

        self.parser = P()

    def extract(self, html_text):
        self.parser.feed(html_text)
        text = "".join(self.parser.parts)
        lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
        text = "\n".join(ln for ln in lines if ln)
        links, seen = [], set()
        for href in self.parser.links:
            if href and href not in seen and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                seen.add(href)
                links.append(href)
        return self.parser.title.strip(), text, links[:40]


def _fetch_raw(url, limit=2 * 1024 * 1024):
    """Fetch a URL, return (raw_bytes, content_type, headers_dict, final_url)."""
    if not re.match(r"^https?://", url or ""):
        raise ToolError("only http(s) URLs can be read: %r" % url)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; Nexvora/%s; +https://github.com/loophalt/nexvora)" % VERSION,
        "Accept": "text/html,application/json,text/plain,*/*",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return (resp.read(limit), resp.headers.get_content_type(),
                    dict(resp.headers), resp.geturl())
    except urllib.error.HTTPError as e:
        raise ToolError("HTTP %d reading %s" % (e.code, url))
    except urllib.error.URLError as e:
        raise ToolError("cannot reach %s: %s" % (url, e.reason))


def fetch_url_text(url, max_chars=12000):
    """Fetch a URL and return (title, readable_text, links, final_url)."""
    raw, ctype, _headers, final_url = _fetch_raw(url)
    if ctype in ("text/html", "application/xhtml+xml"):
        title, text, links = _TextExtractor().extract(raw.decode("utf-8", errors="replace"))
        out = text[:max_chars]
        if len(text) > max_chars:
            out += "\n[page text truncated at %d chars]" % max_chars
        return title, out, links, final_url
    if ctype in ("application/json", "text/plain", "text/markdown"):
        text = raw.decode("utf-8", errors="replace")
        return "", text[:max_chars], [], final_url
    raise ToolError("%s is %s (%d bytes) — not readable text" % (url, ctype, len(raw)))


def tool_read_url(ctx, url):
    title, text, links, final_url = fetch_url_text(url)
    head = "URL: %s" % final_url
    if title:
        head += "\nTitle: %s" % title
    if links:
        head += "\nLinks on page: %s" % ", ".join(links[:20])
    return "%s\n\n%s" % (head, text)


def tool_web_search(ctx, query, limit=8):
    """Search the web via the Yep Search API (Ahrefs index).

    Key sources, in order: the YEP_API_KEY environment variable, or —
    inside the Muse environment — the user's connected Yep account.
    """
    query = (query or "").strip()
    if not query:
        raise ToolError("web_search needs a non-empty query")
    try:
        limit = max(1, min(int(limit), 20))
    except (TypeError, ValueError):
        limit = 8
    payload = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        "https://platform.yep.com/api/search", data=payload, method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            # platform.yep.com sits behind Cloudflare, which refuses the
            # default Python user agent (error 1010; verified 2026-12-04).
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        })
    key = os.environ.get("YEP_API_KEY")
    if key:
        req.add_header("Authorization", "Bearer %s" % key)
    else:
        try:
            sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
            from dynamic_credentials import add_surrogate_to_request
            add_surrogate_to_request(req, "custom.yep",
                                     allowed_hosts=["platform.yep.com"])
        except Exception:
            raise ToolError("web_search is not configured: set the YEP_API_KEY "
                            "environment variable (free key: platform.yep.com)")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise ToolError("Yep search failed: HTTP %d" % e.code)
    except urllib.error.URLError as e:
        raise ToolError("Yep search failed: %s" % e.reason)
    results = data.get("results") or []
    if not results:
        return "No results for %r." % query
    lines = ["Web search results for %r (via Yep / Ahrefs index):" % query]
    for i, r in enumerate(results[:limit], 1):
        lines.append("%d. %s\n   %s\n   %s" % (
            i, r.get("title") or "(untitled)", r.get("url") or "",
            (r.get("description") or "")[:300]))
    return "\n".join(lines)


_TECH_SIGNATURES = [
    ("WordPress", ("wp-content", "wp-includes", "generator\" content=\"WordPress")),
    ("Shopify", ("cdn.shopify.com", "Shopify.theme")),
    ("Wix", ("wixstatic.com", "_wixCssSegments")),
    ("Squarespace", ("squarespace.com", "Static.SQUARESPACE_CONTEXT")),
    ("Webflow", ("webflow.io", "data-wf-page")),
    ("Next.js", ("__next", "_next/static")),
    ("Nuxt", ("__nuxt", "_nuxt/")),
    ("React", ("react-root", "data-reactroot")),
    ("Angular", ("ng-version", "<app-root")),
    ("Vue", ("data-v-", "vue-router")),
    ("Tailwind CSS", ("tailwind",)),
    ("Bootstrap", ("bootstrap.min.css", "bootstrap.bundle")),
    ("jQuery", ("jquery",)),
    ("Drupal", ("Drupal.settings", "/sites/default/files")),
    ("Joomla", ("/media/jui/", "Joomla!")),
    ("Ghost", ("ghost.io", "generator\" content=\"Ghost")),
    ("Framer", ("framer.com", "framerusercontent.com")),
]


def _meta_map(html_text):
    metas = {}
    for m in re.finditer(r'<meta[^>]+(?:name|property)\s*=\s*"([^"]+)"[^>]+content\s*=\s*"([^"]*)"', html_text, re.I):
        metas[m.group(1).lower()] = m.group(2)
    return metas


def _site_pages(base_url):
    """Best-effort page list from /sitemap.xml (first level only)."""
    try:
        raw, _ct, _h, _f = _fetch_raw(base_url.rstrip("/") + "/sitemap.xml", limit=512 * 1024)
        locs = re.findall(r"<loc>([^<]+)</loc>", raw.decode("utf-8", errors="replace"))
        pages = [u for u in locs if not u.endswith(".xml")]
        return len(locs), pages[:25]
    except ToolError:
        return 0, []


def tool_site_info(ctx, url):
    """Full profile of a website from its homepage + sitemap + robots."""
    raw, ctype, headers, final_url = _fetch_raw(url)
    if ctype not in ("text/html", "application/xhtml+xml"):
        raise ToolError("%s did not return an HTML page (got %s)" % (url, ctype))
    html_text = raw.decode("utf-8", errors="replace")
    title, text, links = _TextExtractor().extract(html_text)
    metas = _meta_map(html_text)
    low = html_text.lower()

    tech = [name for name, sigs in _TECH_SIGNATURES if any(s.lower() in low for s in sigs)]
    server_bits = [headers.get("Server"), headers.get("X-Powered-By")]
    tech_note = ", ".join(x for x in server_bits if x)

    headings = re.findall(r"<h([12])[^>]*>(.*?)</h\1>", html_text, re.I | re.S)
    headings = ["H%s %s" % (lvl, re.sub(r"<[^>]+>|\s+", " ", h).strip()[:110])
                for lvl, h in headings[:14] if h.strip()]

    from urllib.parse import urljoin, urlparse
    host = urlparse(final_url).netloc
    internal, social = [], []
    social_hosts = ("facebook.com", "instagram.com", "twitter.com", "x.com",
                    "linkedin.com", "youtube.com", "tiktok.com", "github.com")
    for href in links:
        full = urljoin(final_url, href)
        if any(s in full for s in social_hosts):
            if full not in social:
                social.append(full)
        elif urlparse(full).netloc == host and full not in internal:
            internal.append(full)

    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)))[:8]
    phones = sorted(set(re.findall(r"\+?\d[\d\s().-]{7,}\d", text)))[:5]

    sm_count, sm_pages = _site_pages(final_url)
    try:
        _fetch_raw(final_url.rstrip("/") + "/robots.txt", limit=64 * 1024)
        robots = "yes"
    except ToolError:
        robots = "not found"

    out = ["Site: %s" % final_url]
    if title:
        out.append("Title: %s" % title)
    if metas.get("description"):
        out.append("Description: %s" % metas["description"])
    if metas.get("og:site_name"):
        out.append("Site name (og): %s" % metas["og:site_name"])
    lang = re.search(r'<html[^>]+lang\s*=\s*"([^"]+)"', html_text, re.I)
    if lang:
        out.append("Language: %s" % lang.group(1))
    if tech:
        out.append("Detected tech: %s" % ", ".join(tech))
    if tech_note:
        out.append("Server headers: %s" % tech_note)
    out.append("robots.txt: %s · sitemap URLs: %s" % (robots, sm_count or "none found"))
    if headings:
        out.append("\nHeadings:\n" + "\n".join("  " + h for h in headings))
    if internal:
        out.append("\nInternal pages (from homepage links):\n" + "\n".join("  " + u for u in internal[:20]))
    if sm_pages:
        out.append("\nPages (from sitemap):\n" + "\n".join("  " + u for u in sm_pages))
    if social:
        out.append("\nSocial profiles:\n" + "\n".join("  " + u for u in social[:10]))
    if emails:
        out.append("\nEmails found on page: %s" % ", ".join(emails))
    if phones:
        out.append("Phone-like numbers: %s" % ", ".join(phones))
    out.append("\nHomepage text (first part):\n%s" % text[:3000])
    return "\n".join(out)


def tool_run_shell(ctx, command):
    allowed = any(command.strip().startswith(prefix) for prefix in ctx.allow_shell)
    if not ctx.auto_yes and not allowed:
        ctx.print_fn("[shell] %s" % command)
        try:
            answer = ctx.input_fn("Allow this command? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            return "user declined to run this command"
    if allowed and not ctx.auto_yes:
        ctx.print_fn("[shell · allowlisted] %s" % command)
    try:
        proc = subprocess.run(command, shell=True, cwd=str(ctx.root),
                              capture_output=True, text=True, timeout=ctx.shell_timeout)
    except subprocess.TimeoutExpired:
        raise ToolError("command timed out after %ds" % ctx.shell_timeout)
    out = (proc.stdout or "") + (proc.stderr or "")
    return _truncate("exit code %d\n%s" % (proc.returncode, out.strip() or "(no output)"))


def _find_scanner(ctx):
    if ctx.scanner:
        return ctx.scanner
    env = os.environ.get("LOOPHALT_SCANNER")
    if env and Path(env).is_file():
        return env
    sibling = Path(__file__).resolve().parent / "loophalt.py"
    if sibling.is_file():
        return str(sibling)
    exe = shutil.which("loophalt")
    if exe:
        return exe
    return None


def tool_loophalt_scan(ctx, path="."):
    scanner = _find_scanner(ctx)
    if not scanner:
        return ("Loophalt scanner not found. Install it with "
                "`pip install loophalt` or set LOOPHALT_SCANNER to the "
                "path of loophalt.py. The code was NOT scanned.")
    target = _resolve(ctx, path)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tmp = tf.name
    try:
        if scanner.endswith(".py"):
            cmd = [sys.executable, scanner, "scan", str(target), "--json", tmp]
        else:
            cmd = [scanner, "scan", str(target), "--json", tmp]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600, cwd=str(ctx.root))
        if not Path(tmp).is_file() or Path(tmp).stat().st_size == 0:
            raise ToolError("scanner produced no report (exit %d): %s"
                            % (proc.returncode, (proc.stderr or proc.stdout or "")[:500]))
        data = json.loads(Path(tmp).read_text(encoding="utf-8"))
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    findings = data.get("findings", data) if isinstance(data, dict) else data
    if not isinstance(findings, list):
        raise ToolError("unexpected scanner report shape")
    if not findings:
        return "Loophalt scan of %s: 0 findings. Clean." % path
    lines = ["Loophalt scan of %s: %d finding(s)" % (path, len(findings))]
    for f in findings[:100]:
        lines.append("- %s [%s] %s:%s — %s" % (
            f.get("rule_id", "?"), f.get("severity", "?"),
            f.get("path", "?"), f.get("line", "?"), f.get("title", "")))
    if len(findings) > 100:
        lines.append("... and %d more" % (len(findings) - 100))
    return "\n".join(lines)


def tool_todo_write(ctx, items):
    """The agent's own visible plan (Claude Code's TodoWrite equivalent)."""
    if not isinstance(items, list):
        raise ToolError("items must be a list of {text, status}")
    cleaned = []
    for it in items:
        if not isinstance(it, dict) or "text" not in it:
            raise ToolError("each todo item needs a 'text' field")
        status = it.get("status", "pending")
        if status not in ("pending", "in_progress", "done"):
            status = "pending"
        cleaned.append({"text": str(it["text"]), "status": status})
    ctx.todos = cleaned
    marks = {"pending": "[ ]", "in_progress": "[~]", "done": "[x]"}
    lines = ["Plan:"]
    for t in cleaned:
        lines.append("  %s %s" % (marks[t["status"]], t["text"]))
        ctx.print_fn("  %s %s" % (marks[t["status"]], t["text"]))
    return "\n".join(lines)


def tool_spawn_agent(ctx, task, max_steps=20):
    """Delegate a sub-task to a fresh sub-agent (own context, same project).

    Depth is capped at 1: a sub-agent cannot spawn its own sub-agents.
    The child inherits the parent's locks (plan mode, shell allowlist,
    approval mode) and gets its own checkpoint stack. Only its final
    summary comes back — the intermediate steps stay out of the parent's
    context, which is the point.
    """
    if ctx.depth >= 1:
        return "error: sub-agents cannot spawn sub-agents (depth cap reached)"
    provider = ctx.provider
    if provider is None:
        return "error: no provider is attached to this session"
    try:
        steps = max(1, min(int(max_steps or 20), 25))
    except (TypeError, ValueError):
        steps = 20

    def child_print(text):
        ctx.print_fn("  [sub-agent] %s" % text)

    child = Context(ctx.root, auto_yes=ctx.auto_yes, scanner=ctx.scanner,
                    input_fn=ctx.input_fn, print_fn=child_print,
                    shell_timeout=ctx.shell_timeout, plan_mode=ctx.plan_mode,
                    allow_shell=list(ctx.allow_shell), hooks=dict(ctx.hooks),
                    depth=ctx.depth + 1, provider=provider)
    system = (SYSTEM_PROMPT + "\n\nYou are a SUB-AGENT handling one delegated "
              "sub-task. Work only on that sub-task, use tools as needed, and "
              "finish with a concise summary of what you found or did — that "
              "summary is all the main agent will see.")
    child_messages = []
    final = agent_turn(provider, child, child_messages, task,
                       max_steps=steps, system=system)
    return _truncate("[sub-agent result]\n%s" % (final or "(no summary produced)"),
                     8000)


def tool_make_audio(ctx, text, out, voice=None):
    engine = shutil.which("edge-tts")
    if not engine:
        return ("error: no TTS engine available — looked for `edge-tts` on PATH. "
                "Install it (pip install edge-tts) or build the video with make_video, "
                "whose engine (ReelForge) has its own voice chain.")
    target = _resolve(ctx, out)
    cmd = [engine, "--text", text, "--write-media", str(target)]
    if voice:
        cmd += ["--voice", voice]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=max(ctx.shell_timeout, 120))
    if proc.returncode != 0 or not target.is_file():
        return "error: TTS failed: %s" % (proc.stderr.strip()[:400] or "no output file")
    return "audio written: %s (%d bytes)" % (out, target.stat().st_size)


def _find_reelforge(ctx):
    """Locate ReelForge: REELFORGE_PATH, a sibling checkout, or PATH."""
    env = os.environ.get("REELFORGE_PATH")
    if env and Path(env).is_file():
        return [sys.executable, env]
    for cand in (ctx.root.parent / "reelforge" / "reelforge.py",
                 ctx.root / "reelforge.py"):
        if cand.is_file():
            return [sys.executable, str(cand)]
    exe = shutil.which("reelforge")
    if exe:
        return [exe]
    return None


def tool_make_video(ctx, script_file, out):
    cmd_prefix = _find_reelforge(ctx)
    if not cmd_prefix:
        return ("error: ReelForge not found — set REELFORGE_PATH to reelforge.py, "
                "place a reelforge checkout next to the project, or install reelforge on PATH.")
    script = _resolve(ctx, script_file)
    if not script.is_file():
        return "error: script file not found: %s" % script_file
    target = _resolve(ctx, out)
    cmd = cmd_prefix + ["build", "--script", str(script), "--out", str(target)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    tail = (proc.stdout.strip().splitlines() or [""])[-3:]
    if proc.returncode != 0 or not target.is_file():
        return "error: video build failed: %s" % (
            (proc.stderr.strip() or "\n".join(tail))[:500])
    return "video written: %s (%d bytes)\n%s" % (
        out, target.stat().st_size, "\n".join(tail))


def tool_use_skill(ctx, name):
    skills = getattr(ctx, "skills", None) or {}
    skill = skills.get(name)
    if skill is None:
        known = ", ".join(sorted(skills)) or "(none)"
        return "error: no skill named %r — available: %s" % (name, known)
    return _truncate(skill["body"], 16000)


# --------------------------------------------------------------------------
# Automations — scheduled jobs the agent creates for itself.
#
# A job is a JSON spec in .nexvora/automations/<name>.json inside the
# project root: {name, schedule, task, enabled, created_at, last_run}.
# A schedule is an interval ("15m", "1h", "2h", "1d") or a daily local
# time ("09:30") — deliberately a tiny language, not cron syntax.
# Nexvora does not daemonise: an external scheduler (cron, Task
# Scheduler, a systemd timer) runs `nexvora --run-automations`, which
# executes every due job once through the normal agent loop, appends a
# line to .nexvora/automations/logs/<name>.log and stamps last_run.
# --------------------------------------------------------------------------

_AUTOMATION_NAME_RX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_INTERVAL_RX = re.compile(r"^(\d+)\s*([mhd])$")
_DAILY_RX = re.compile(r"^([01][0-9]|2[0-3]):([0-5][0-9])$")


def _parse_schedule(schedule):
    """Validate a schedule string.

    Returns ("interval", minutes) or ("daily", (hour, minute)).
    Raises ToolError for anything else.
    """
    if not isinstance(schedule, str) or not schedule.strip():
        raise ToolError("a schedule is required: an interval like '15m' / '1h' / '2h' / '1d' "
                        "or a daily time like '09:30'")
    s = schedule.strip().lower()
    m = _INTERVAL_RX.match(s)
    if m:
        n = int(m.group(1))
        if n <= 0:
            raise ToolError("interval must be positive: %r" % schedule)
        return "interval", n * {"m": 1, "h": 60, "d": 1440}[m.group(2)]
    m = _DAILY_RX.match(s)
    if m:
        return "daily", (int(m.group(1)), int(m.group(2)))
    raise ToolError("unrecognised schedule %r — use an interval like '15m', '1h', '2h', '1d' "
                    "or a daily time like '09:30'" % schedule)


def _schedule_label(schedule):
    """Canonical stored form of a schedule: '15m' / '2h' / '1d' / 'HH:MM'."""
    kind, value = _parse_schedule(schedule)
    if kind == "daily":
        return "%02d:%02d" % value
    if value % 1440 == 0:
        return "%dd" % (value // 1440)
    if value % 60 == 0:
        return "%dh" % (value // 60)
    return "%dm" % value


def _validate_automation_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ToolError("an automation name is required")
    name = name.strip()
    if len(name) > 64 or not _AUTOMATION_NAME_RX.match(name):
        raise ToolError("automation name must be slug-safe — lowercase letters, digits and "
                        "single hyphens, e.g. 'pr-watch' (got %r)" % name)
    return name


def _automations_dir(ctx):
    return _resolve(ctx, ".nexvora/automations")


def _automation_file(ctx, name):
    return _automations_dir(ctx) / (name + ".json")


def _load_automations(ctx):
    """All specs on disk, sorted by name. A corrupt file is skipped with
    a warning rather than crashing the run."""
    base = _automations_dir(ctx)
    if not base.is_dir():
        return []
    specs = []
    for p in sorted(base.glob("*.json")):
        try:
            spec = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print("warning: ignoring unreadable automation %s: %s" % (p, e),
                  file=sys.stderr)
            continue
        if isinstance(spec, dict) and spec.get("name"):
            specs.append(spec)
    return specs


def _save_automation(ctx, spec):
    path = _automation_file(ctx, spec["name"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    return path


def _parse_stamp(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def automation_next_due(spec, now=None):
    """When this automation is next due, as a datetime.

    Interval jobs: last_run + interval; never run means due now.
    Daily jobs: today's scheduled time if the job has not run since it,
    else tomorrow's. A disabled job still reports a time — callers
    check `enabled` themselves (automation_is_due does).
    """
    now = now or datetime.now()
    kind, value = _parse_schedule(spec.get("schedule", ""))
    last = _parse_stamp(spec.get("last_run"))
    if kind == "interval":
        if last is None:
            return now
        return last + timedelta(minutes=value)
    today = now.replace(hour=value[0], minute=value[1], second=0, microsecond=0)
    if last is not None and last >= today:
        return today + timedelta(days=1)
    if now >= today:
        return now
    return today


def automation_is_due(spec, now=None):
    if not spec.get("enabled", True):
        return False
    now = now or datetime.now()
    return automation_next_due(spec, now) <= now


def create_automation(ctx, name, schedule, task, enabled=True):
    """Validate and persist one automation spec; returns the spec dict.
    Shared by the make_automation tool and the --automate CLI mode, so
    both go through exactly the same validation."""
    name = _validate_automation_name(name)
    label = _schedule_label(schedule)
    if not isinstance(task, str) or not task.strip():
        raise ToolError("the automation task must be a non-empty instruction")
    if isinstance(enabled, str):
        enabled = enabled.strip().lower() in ("true", "yes", "1", "on")
    if _automation_file(ctx, name).exists():
        raise ToolError("automation %r already exists — remove it first or pick another name"
                        % name)
    spec = {
        "name": name,
        "schedule": label,
        "task": task.strip(),
        "enabled": bool(enabled),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "last_run": None,
    }
    _save_automation(ctx, spec)
    return spec


def tool_make_automation(ctx, name, schedule, task, enabled=True):
    spec = create_automation(ctx, name, schedule, task, enabled)
    return ("automation %r saved to .nexvora/automations/%s.json — schedule %s, %s. "
            "It runs when `nexvora --run-automations` is invoked (e.g. from cron) "
            "and the job is due."
            % (spec["name"], spec["name"], spec["schedule"],
               "enabled" if spec["enabled"] else "disabled"))


def tool_list_automations(ctx):
    specs = _load_automations(ctx)
    if not specs:
        return "no automations defined in this project (.nexvora/automations/ is empty)"
    now = datetime.now()
    lines = ["%d automation(s):" % len(specs)]
    for spec in specs:
        when = "DUE NOW" if automation_is_due(spec, now) else \
            "next due %s" % automation_next_due(spec, now).isoformat(timespec="minutes")
        lines.append("- %s [%s] schedule %s — %s; last run: %s"
                     % (spec["name"],
                        "enabled" if spec.get("enabled", True) else "disabled",
                        spec.get("schedule"), when, spec.get("last_run") or "never"))
    return "\n".join(lines)


def tool_remove_automation(ctx, name):
    name = _validate_automation_name(name)
    path = _automation_file(ctx, name)
    if not path.is_file():
        raise ToolError("no automation named %r" % name)
    path.unlink()
    return "automation %r removed" % name


def run_due_automations(provider, ctx, system=None, max_steps=40, now=None):
    """Execute every due automation once through the normal agent loop.

    Appends one line per run to .nexvora/automations/logs/<name>.log and
    stamps last_run in the spec — also on failure, so a broken job does
    not hot-loop on every scheduler tick. Returns a list of
    {"name", "status", "summary"} dicts, one per job that ran.
    """
    now = now or datetime.now()
    results = []
    for spec in _load_automations(ctx):
        if not automation_is_due(spec, now):
            continue
        messages = []
        try:
            final = agent_turn(provider, ctx, messages, spec["task"],
                               max_steps=max_steps, system=system)
            status, summary = "ok", (final or "").strip()
        except ToolError as e:
            status, summary = "error", str(e)
        stamp = now.isoformat(timespec="seconds")
        spec["last_run"] = stamp
        _save_automation(ctx, spec)
        log_path = _resolve(ctx, ".nexvora/automations/logs/%s.log" % spec["name"])
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write("%s [%s] schedule=%s status=%s — %s\n"
                     % (stamp, spec["name"], spec.get("schedule"), status,
                        " ".join(summary.split())[:300]))
        results.append({"name": spec["name"], "status": status, "summary": summary})
    return results


AUTOMATE_SYSTEM = """You design ONE scheduled automation for the Nexvora coding agent. The user describes a recurring job in plain words; you turn it into a job spec.

Reply with ONLY a JSON object — no prose, no code fences:
{"name": "<slug>", "schedule": "<interval or daily time>", "task": "<the instruction the agent executes on each run>", "enabled": true}

Rules:
- name: slug-safe — lowercase letters, digits, single hyphens (e.g. "pr-watch").
- schedule: an interval like "15m", "1h", "2h", "1d", OR a daily local time "HH:MM" (24-hour). Use whichever the user means; if they give no timing, default to "1h".
- task: a complete, self-contained instruction the agent can execute unattended in the project directory — name what to check, what to do with what it finds, and what to report. Do not reference this conversation.
- enabled: true unless the user asks for the job to start disabled."""


def design_automation(provider, ctx, instruction):
    """Ask the model to design one automation from a plain instruction
    and save it through the same validation path as make_automation.
    Raises ToolError — saving nothing — when the model returns no
    usable design."""
    if not instruction or not instruction.strip():
        raise ToolError("an instruction is required for --automate")
    resp = provider.chat(AUTOMATE_SYSTEM,
                         [{"role": "user", "content": instruction.strip()}])
    text = (resp or {}).get("text") or ""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ToolError("the model did not return an automation design — nothing was saved")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise ToolError("could not parse the model's automation design (%s) — nothing was saved" % e)
    if not isinstance(data, dict):
        raise ToolError("the model's automation design was not a JSON object — nothing was saved")
    return create_automation(ctx, data.get("name"), data.get("schedule"),
                             data.get("task"), data.get("enabled", True))


TOOL_FUNCS = {
    "read_file": tool_read_file,
    "write_file": tool_write_file,
    "edit_file": tool_edit_file,
    "list_files": tool_list_files,
    "grep": tool_grep,
    "run_shell": tool_run_shell,
    "scaffold_project": tool_scaffold_project,
    "read_url": tool_read_url,
    "web_search": tool_web_search,
    "site_info": tool_site_info,
    "todo_write": tool_todo_write,
    "loophalt_scan": tool_loophalt_scan,
    "spawn_agent": tool_spawn_agent,
    "use_skill": tool_use_skill,
    "make_audio": tool_make_audio,
    "make_video": tool_make_video,
    "make_automation": tool_make_automation,
    "list_automations": tool_list_automations,
    "remove_automation": tool_remove_automation,
}

WRITE_TOOLS = {"write_file", "edit_file", "run_shell", "scaffold_project",
               "make_audio", "make_video", "make_automation", "remove_automation"}


def _run_hook(ctx, hook_name):
    cmd = ctx.hooks.get(hook_name)
    if not cmd:
        return ""
    try:
        proc = subprocess.run(cmd, shell=True, cwd=str(ctx.root),
                              capture_output=True, text=True, timeout=60)
        out = ((proc.stdout or "") + (proc.stderr or "")).strip()
        return "\n[hook %s exit %d] %s" % (hook_name, proc.returncode, out[:800]) if out \
            else "\n[hook %s exit %d]" % (hook_name, proc.returncode)
    except Exception as e:
        return "\n[hook %s failed: %s]" % (hook_name, e)


def run_tool(ctx, name, args):
    if name in MCP_DISPATCH:
        if ctx.plan_mode:
            return ("error: plan mode is ON — MCP tools are blocked too, since "
                    "an external tool may change state outside the project.")
        server, remote = MCP_DISPATCH[name]
        try:
            return server.call(remote, args or {})
        except Exception as e:  # a dead server must never crash the loop
            return "error: MCP call failed: %s" % e
    fn = TOOL_FUNCS.get(name)
    if fn is None:
        return "error: unknown tool %s" % name
    if ctx.plan_mode and name in WRITE_TOOLS:
        return ("error: plan mode is ON — %s is blocked. Present your plan to the user; "
                "writes, edits, shell commands and scaffolding unlock when the user "
                "approves the plan (they toggle plan mode off)." % name)
    try:
        result = fn(ctx, **(args or {}))
    except ToolError as e:
        return "error: %s" % e
    except TypeError as e:
        return "error: bad arguments for %s: %s" % (name, e)
    except Exception as e:  # a tool must never crash the loop
        return "error: %s: %s" % (type(e).__name__, e)
    if name in ("write_file", "edit_file") and not result.startswith("error"):
        result += _run_hook(ctx, "after_write")
    return result


# --------------------------------------------------------------------------
# MCP client (stdio transport, JSON-RPC 2.0, newline-delimited)
#
# Servers are declared in .nexvora.json:
#   "mcp_servers": {"docs": {"command": ["npx", "-y", "some-mcp-server"],
#                            "env": {"KEY": "value"}}}
# Their tools appear as mcp__<server>__<tool> alongside the built-ins.
# --------------------------------------------------------------------------


class McpServer:
    def __init__(self, name, command, env=None):
        self.name = name
        self._id = 0
        full_env = dict(os.environ)
        full_env.update(env or {})
        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1, env=full_env)
        self.tools = []

    def _send(self, payload):
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()

    def _request(self, method, params=None):
        self._id += 1
        rid = self._id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method,
                    "params": params or {}})
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise ToolError("MCP server '%s' closed the connection" % self.name)
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue  # tolerate stray non-JSON lines on stdout
            if msg.get("id") != rid:
                continue  # a notification or someone else's response
            if "error" in msg:
                raise ToolError("MCP '%s' error: %s" % (self.name, msg["error"]))
            return msg.get("result") or {}

    def connect(self):
        self._request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "nexvora", "version": VERSION},
        })
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        result = self._request("tools/list")
        self.tools = result.get("tools", [])
        return self.tools

    def call(self, tool, args):
        result = self._request("tools/call", {"name": tool, "arguments": args})
        parts = []
        for block in result.get("content", []):
            if block.get("type") == "text":
                parts.append(block.get("text", ""))
            else:
                parts.append("[%s content]" % block.get("type", "unknown"))
        text = "\n".join(parts) if parts else "(no content returned)"
        if result.get("isError"):
            return "error: %s" % text
        return _truncate(text)

    def close(self):
        try:
            self.proc.terminate()
        except Exception:
            pass


def connect_mcp_servers(config, print_fn=print):
    """Spawn every configured MCP server and register its tools.

    Returns the list of live McpServer objects. A server that fails to
    start is reported and skipped — it never blocks the session.
    """
    servers = []
    for name, cfg in (config.get("mcp_servers") or {}).items():
        command = (cfg or {}).get("command")
        if not command:
            print_fn("MCP '%s': no command configured — skipped" % name)
            continue
        try:
            server = McpServer(name, command, (cfg or {}).get("env"))
            tools = server.connect()
        except Exception as e:
            print_fn("MCP '%s': failed to start (%s) — skipped" % (name, e))
            continue
        for tool in tools:
            schema = tool.get("inputSchema") or {}
            full = "mcp__%s__%s" % (name, tool["name"])
            DYNAMIC_TOOLS.append({
                "name": full,
                "description": "[MCP %s] %s" % (name, tool.get("description", "")),
                "properties": schema.get("properties", {}),
                "required": schema.get("required", []),
            })
            MCP_DISPATCH[full] = (server, tool["name"])
        servers.append(server)
        print_fn("MCP '%s': connected, %d tool(s)" % (name, len(tools)))
    return servers


# --------------------------------------------------------------------------
# Providers
#
# Neutral message format used internally:
#   {"role": "user", "content": str}
#   {"role": "assistant", "content": str, "tool_calls": [{"id", "name", "args"}]}
#   {"role": "tool", "tool_call_id": id, "name": name, "content": str}
# A provider's chat() returns {"text": str, "tool_calls": [...]}.
# --------------------------------------------------------------------------


# Some provider endpoints sit behind Cloudflare, which bans the default
# Python user agent outright (error 1010) — Groq is one. A browser user
# agent keeps every provider reachable and is accepted by the rest.
_PROVIDER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36")


def _http_json(url, payload, headers, timeout=300, retries=3):
    """POST JSON with retry on transient failures (429 / 5xx / network).

    Backoff: 1s, 2s, 4s between attempts. A 4xx other than 429 is a real
    error (bad key, bad request) and is raised immediately.
    """
    last_err = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "User-Agent": _PROVIDER_UA, **headers}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:600]
            if e.code != 429 and e.code < 500:
                raise ToolError("provider HTTP %d: %s" % (e.code, body))
            last_err = ToolError("provider HTTP %d: %s" % (e.code, body))
        except urllib.error.URLError as e:
            last_err = ToolError("provider unreachable: %s" % e.reason)
        if attempt < retries:
            time.sleep(2 ** attempt)
    raise last_err


def _http_sse(url, payload, headers, timeout=300):
    """POST JSON and yield parsed SSE `data:` events one by one."""
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "User-Agent": _PROVIDER_UA, **headers}, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:600]
        raise ToolError("provider HTTP %d: %s" % (e.code, body))
    except urllib.error.URLError as e:
        raise ToolError("provider unreachable: %s" % e.reason)
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                yield json.loads(data)
            except json.JSONDecodeError:
                continue


def _spec_schema(t):
    """Normalise a tool spec to (properties, required).

    Specs come in two shapes: flat (properties/required at top level) and
    Anthropic-style (nested under input_schema). Providers use this so
    both shapes work — without it the nested shape crashes chat().
    """
    if "input_schema" in t:
        s = t["input_schema"] or {}
        return s.get("properties", {}), s.get("required", [])
    return t.get("properties", {}), t.get("required", [])


def all_tool_specs():
    """Built-in specs plus any dynamically registered (MCP) tools."""
    return TOOL_SPECS + DYNAMIC_TOOLS


DYNAMIC_TOOLS = []   # specs registered at runtime (MCP servers)
MCP_DISPATCH = {}    # full tool name -> (McpServer, remote tool name)


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model

    def _convert(self, messages):
        out = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["content"]})
            elif m["role"] == "assistant":
                blocks = []
                if m.get("content"):
                    blocks.append({"type": "text", "text": m["content"]})
                for tc in m.get("tool_calls", []):
                    blocks.append({"type": "tool_use", "id": tc["id"],
                                   "name": tc["name"], "input": tc["args"]})
                out.append({"role": "assistant", "content": blocks})
            elif m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"],
                         "content": m["content"]}
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    def chat(self, system, messages):
        tools = [{"name": t["name"], "description": t["description"],
                  "input_schema": {"type": "object",
                                   "properties": _spec_schema(t)[0],
                                   "required": _spec_schema(t)[1]}}
                 for t in all_tool_specs()]
        data = _http_json(
            "https://api.anthropic.com/v1/messages",
            {"model": self.model, "max_tokens": 8192, "system": system,
             "messages": self._convert(messages), "tools": tools},
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"})
        text, calls = "", []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text += block.get("text", "")
            elif block.get("type") == "tool_use":
                calls.append({"id": block["id"], "name": block["name"],
                              "args": block.get("input") or {}})
        usage = data.get("usage") or {}
        return {"text": text, "tool_calls": calls,
                "usage": {"input": usage.get("input_tokens", 0),
                          "output": usage.get("output_tokens", 0)}}

    def _tools_payload(self):
        return [{"name": t["name"], "description": t["description"],
                 "input_schema": {"type": "object",
                                  "properties": _spec_schema(t)[0],
                                  "required": _spec_schema(t)[1]}}
                for t in all_tool_specs()]

    def _parse_stream(self, events, on_text):
        text, calls = "", []
        usage = {"input": 0, "output": 0}
        cur = None
        for ev in events:
            kind = ev.get("type")
            if kind == "message_start":
                u = (ev.get("message") or {}).get("usage") or {}
                usage["input"] = u.get("input_tokens", 0)
            elif kind == "content_block_start":
                block = ev.get("content_block") or {}
                if block.get("type") == "tool_use":
                    cur = {"id": block.get("id", ""), "name": block.get("name", ""),
                           "args_str": ""}
            elif kind == "content_block_delta":
                d = ev.get("delta") or {}
                if d.get("type") == "text_delta":
                    chunk = d.get("text", "")
                    text += chunk
                    on_text(chunk)
                elif d.get("type") == "input_json_delta" and cur is not None:
                    cur["args_str"] += d.get("partial_json", "")
            elif kind == "content_block_stop":
                if cur is not None:
                    try:
                        args = json.loads(cur["args_str"] or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    calls.append({"id": cur["id"], "name": cur["name"], "args": args})
                    cur = None
            elif kind == "message_delta":
                u = ev.get("usage") or {}
                if u.get("output_tokens"):
                    usage["output"] = u["output_tokens"]
        return {"text": text, "tool_calls": calls, "usage": usage}

    def chat_stream(self, system, messages, on_text):
        events = _http_sse(
            "https://api.anthropic.com/v1/messages",
            {"model": self.model, "max_tokens": 8192, "system": system,
             "messages": self._convert(messages), "tools": self._tools_payload(),
             "stream": True},
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"})
        return self._parse_stream(events, on_text)


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key, model, base_url="https://api.openai.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def _convert(self, system, messages):
        out = [{"role": "system", "content": system}]
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["content"]})
            elif m["role"] == "assistant":
                msg = {"role": "assistant", "content": m.get("content") or None}
                if m.get("tool_calls"):
                    msg["tool_calls"] = [
                        {"id": tc["id"], "type": "function",
                         "function": {"name": tc["name"],
                                      "arguments": json.dumps(tc["args"])}}
                        for tc in m["tool_calls"]]
                out.append(msg)
            elif m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"],
                            "content": m["content"]})
        return out

    def chat(self, system, messages):
        tools = [{"type": "function",
                  "function": {"name": t["name"], "description": t["description"],
                               "parameters": {"type": "object",
                                              "properties": _spec_schema(t)[0],
                                              "required": _spec_schema(t)[1]}}}
                 for t in all_tool_specs()]
        data = _http_json(
            self.base_url + "/chat/completions",
            {"model": self.model, "messages": self._convert(system, messages),
             "tools": tools},
            {"Authorization": "Bearer " + self.api_key})
        msg = (data.get("choices") or [{}])[0].get("message") or {}
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append({"id": tc.get("id", ""), "name": fn.get("name", ""), "args": args})
        usage = data.get("usage") or {}
        return {"text": msg.get("content") or "", "tool_calls": calls,
                "usage": {"input": usage.get("prompt_tokens", 0),
                          "output": usage.get("completion_tokens", 0)}}

    def _tools_payload(self):
        return [{"type": "function",
                 "function": {"name": t["name"], "description": t["description"],
                              "parameters": {"type": "object",
                                             "properties": _spec_schema(t)[0],
                                             "required": _spec_schema(t)[1]}}}
                for t in all_tool_specs()]

    def _parse_stream(self, events, on_text):
        text, usage = "", {"input": 0, "output": 0}
        pending = {}  # index -> {id, name, args_str}
        for ev in events:
            if ev.get("usage"):
                usage = {"input": ev["usage"].get("prompt_tokens", 0),
                         "output": ev["usage"].get("completion_tokens", 0)}
            choices = ev.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            if delta.get("content"):
                text += delta["content"]
                on_text(delta["content"])
            for tc in delta.get("tool_calls") or []:
                idx = tc.get("index", 0)
                slot = pending.setdefault(idx, {"id": "", "name": "", "args_str": ""})
                if tc.get("id"):
                    slot["id"] = tc["id"]
                fn = tc.get("function") or {}
                if fn.get("name"):
                    slot["name"] = fn["name"]
                if fn.get("arguments"):
                    slot["args_str"] += fn["arguments"]
        calls = []
        for idx in sorted(pending):
            slot = pending[idx]
            try:
                args = json.loads(slot["args_str"] or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append({"id": slot["id"], "name": slot["name"], "args": args})
        return {"text": text, "tool_calls": calls, "usage": usage}

    def chat_stream(self, system, messages, on_text):
        events = _http_sse(
            self.base_url + "/chat/completions",
            {"model": self.model, "messages": self._convert(system, messages),
             "tools": self._tools_payload(), "stream": True,
             "stream_options": {"include_usage": True}},
            {"Authorization": "Bearer " + self.api_key})
        return self._parse_stream(events, on_text)


def _model_env():
    return os.environ.get("NEXVORA_MODEL") or os.environ.get("LOOPHALT_AGENT_MODEL")


class GeminiProvider:
    """Google Gemini via the AI Studio generateContent API.

    Gemini matches function responses by NAME (no call ids), so calls get
    synthetic ids and results are converted back by tool name. Consecutive
    same-role contents are merged — the API expects alternating turns.
    """
    name = "gemini"

    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model

    def _convert(self, messages):
        contents = []
        for m in messages:
            if m["role"] == "user":
                role, parts = "user", [{"text": m["content"]}]
            elif m["role"] == "assistant":
                role, parts = "model", []
                if m.get("content"):
                    parts.append({"text": m["content"]})
                for tc in m.get("tool_calls", []):
                    part = {"functionCall": {"name": tc["name"],
                                             "args": tc["args"]}}
                    # Gemini 3 requires the thought signature it issued
                    # with a function call to be echoed back verbatim on
                    # the next turn, as a sibling of functionCall in the
                    # part, or it rejects the request (HTTP 400).
                    if tc.get("thought_signature"):
                        part["thoughtSignature"] = tc["thought_signature"]
                    parts.append(part)
                if not parts:
                    parts = [{"text": ""}]
            elif m["role"] == "tool":
                role = "user"
                parts = [{"functionResponse": {
                    "name": m["name"],
                    "response": {"result": m["content"]}}}]
            else:
                continue
            if contents and contents[-1]["role"] == role:
                contents[-1]["parts"].extend(parts)
            else:
                contents.append({"role": role, "parts": parts})
        return contents

    def _parse(self, data):
        cand = (data.get("candidates") or [{}])[0]
        parts = (cand.get("content") or {}).get("parts") or []
        text, calls = "", []
        for i, part in enumerate(parts):
            if "text" in part:
                text += part["text"]
            elif "functionCall" in part:
                fc = part["functionCall"]
                call = {"id": "gemini-%d" % i, "name": fc.get("name", ""),
                        "args": fc.get("args") or {}}
                if part.get("thoughtSignature"):
                    call["thought_signature"] = part["thoughtSignature"]
                calls.append(call)
        usage = data.get("usageMetadata") or {}
        return {"text": text, "tool_calls": calls,
                "usage": {"input": usage.get("promptTokenCount", 0),
                          "output": usage.get("candidatesTokenCount", 0)}}

    def chat(self, system, messages):
        decls = [{"name": t["name"], "description": t["description"],
                  "parameters": {"type": "object",
                                 "properties": _spec_schema(t)[0],
                                 "required": _spec_schema(t)[1]}}
                 for t in all_tool_specs()]
        data = _http_json(
            "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
            % self.model,
            {"system_instruction": {"parts": [{"text": system}]},
             "contents": self._convert(messages),
             "tools": [{"function_declarations": decls}]},
            {"x-goog-api-key": self.api_key})
        return self._parse(data)

    def _parse_stream(self, events, on_text):
        text, calls = "", []
        usage = {"input": 0, "output": 0}
        for ev in events:
            out = self._parse(ev)
            if out["text"]:
                text += out["text"]
                on_text(out["text"])
            calls.extend(out["tool_calls"])
            if out["usage"]["input"] or out["usage"]["output"]:
                usage = out["usage"]
        return {"text": text, "tool_calls": calls, "usage": usage}

    def chat_stream(self, system, messages, on_text):
        decls = [{"name": t["name"], "description": t["description"],
                  "parameters": {"type": "object",
                                 "properties": _spec_schema(t)[0],
                                 "required": _spec_schema(t)[1]}}
                 for t in all_tool_specs()]
        events = _http_sse(
            "https://generativelanguage.googleapis.com/v1beta/models/%s:streamGenerateContent?alt=sse"
            % self.model,
            {"system_instruction": {"parts": [{"text": system}]},
             "contents": self._convert(messages),
             "tools": [{"function_declarations": decls}]},
            {"x-goog-api-key": self.api_key})
        return self._parse_stream(events, on_text)


def _connector_key(credential_name):
    """Surrogate for a connected account inside the Muse environment.

    The surrogate is a placeholder, not the real key: Muse swaps in
    the real credential at egress on requests to the registered host.
    Returns None anywhere else (no Muse connection available).
    """
    try:
        sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
        from dynamic_credentials import dynamic_credential_entry
        entry = dynamic_credential_entry(credential_name, "access_token")
        return entry.get("surrogate") or None
    except Exception:
        return None


def make_provider(provider_name=None, model=None):
    provider_name = (provider_name or os.environ.get("NEXVORA_PROVIDER")
                     or os.environ.get("LOOPHALT_AGENT_PROVIDER") or "").lower()
    if not provider_name:
        if os.environ.get("ANTHROPIC_API_KEY"):
            provider_name = "anthropic"
        elif os.environ.get("OPENAI_API_KEY"):
            provider_name = "openai"
        elif os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            provider_name = "gemini"
    if provider_name == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ToolError("ANTHROPIC_API_KEY is not set")
        return AnthropicProvider(key, model or _model_env() or "claude-sonnet-4-5")
    if provider_name in ("openai", "openai-compatible", "compatible"):
        key = os.environ.get("OPENAI_API_KEY")
        if not key and provider_name == "openai" \
                and not os.environ.get("OPENAI_BASE_URL"):
            # Muse environment: fall back to the connected OpenAI
            # account. Never for compatible endpoints — the surrogate is
            # only valid on api.openai.com.
            key = _connector_key("custom.openai")
        if not key:
            raise ToolError("OPENAI_API_KEY is not set")
        return OpenAIProvider(key, model or _model_env() or "gpt-4.1",
                              os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1")
    if provider_name == "gemini":
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            # Muse environment: fall back to the connected Gemini account.
            key = _connector_key("custom.gemini")
        if not key:
            raise ToolError("GEMINI_API_KEY is not set")
        return GeminiProvider(key, model or _model_env() or "gemini-3-flash-preview")
    if provider_name == "moonshot":
        # Kimi (Moonshot AI) — an OpenAI-compatible API on its own host.
        key = os.environ.get("MOONSHOT_API_KEY")
        if not key:
            key = _connector_key("custom.moonshot")
        if not key:
            raise ToolError("MOONSHOT_API_KEY is not set")
        prov = OpenAIProvider(key, model or _model_env() or "kimi-k3",
                              "https://api.moonshot.ai/v1")
        prov.name = "moonshot"
        return prov
    if provider_name == "groq":
        # Groq — an OpenAI-compatible API on its own host, behind
        # Cloudflare (the browser user agent above is what lets it in).
        key = os.environ.get("GROQ_API_KEY")
        if not key:
            key = _connector_key("custom.groq")
        if not key:
            raise ToolError("GROQ_API_KEY is not set")
        prov = OpenAIProvider(key, model or _model_env() or "openai/gpt-oss-120b",
                              "https://api.groq.com/openai/v1")
        prov.name = "groq"
        return prov
    if provider_name == "openrouter":
        # OpenRouter — one key, hundreds of models, OpenAI-compatible.
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            key = _connector_key("custom.openrouter")
        if not key:
            raise ToolError("OPENROUTER_API_KEY is not set")
        prov = OpenAIProvider(key, model or _model_env()
                              or "nvidia/nemotron-3-ultra-550b-a55b:free",
                              "https://openrouter.ai/api/v1")
        prov.name = "openrouter"
        return prov
    if provider_name == "mistral":
        # Mistral AI — an OpenAI-compatible API on its own host.
        # Default is Codestral, their coding model.
        key = os.environ.get("MISTRAL_API_KEY")
        if not key:
            key = _connector_key("custom.mistral")
        if not key:
            raise ToolError("MISTRAL_API_KEY is not set")
        prov = OpenAIProvider(key, model or _model_env() or "codestral-latest",
                              "https://api.mistral.ai/v1")
        prov.name = "mistral"
        return prov
    if provider_name == "ollama":
        # Local open-weight model via Ollama — no API key exists or is needed.
        return OpenAIProvider("ollama", model or _model_env() or "qwen2.5-coder",
                              os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434/v1")
    raise ToolError(
        "no provider available — set ANTHROPIC_API_KEY or OPENAI_API_KEY "
        "(+ OPENAI_BASE_URL for an OpenAI-compatible endpoint), "
        "or use --provider ollama for a local model with no key")


# --------------------------------------------------------------------------
# Agent loop
# --------------------------------------------------------------------------


def _describe_call(name, args):
    if name == "run_shell":
        return "$ %s" % args.get("command", "")
    if name in ("read_file", "write_file", "edit_file"):
        return "%s %s" % (name, args.get("path", ""))
    if name == "grep":
        return "grep %r" % args.get("pattern", "")
    if name == "loophalt_scan":
        return "loophalt scan %s" % args.get("path", ".")
    if name == "list_files":
        return "list %s" % args.get("path", ".")
    return name


def _estimate_tokens(messages):
    """Rough token estimate (~4 chars/token) over the whole transcript."""
    total = 0
    for m in messages:
        total += len(m.get("content") or "")
        for tc in m.get("tool_calls", []):
            total += len(json.dumps(tc.get("args") or {}))
    return total // 4


def _guard_context(messages, budget=150000):
    """Keep the transcript inside a sane token budget.

    Strategy: shrink OLD tool results first (they are the bulk and the
    least needed verbatim), oldest first, replacing each with a short
    note. Never drops messages — tool-call/result pairing stays valid
    for every provider.
    """
    if _estimate_tokens(messages) <= budget:
        return
    for m in messages:
        if _estimate_tokens(messages) <= budget:
            break
        if m["role"] == "tool" and len(m.get("content") or "") > 400:
            m["content"] = ("[older tool result trimmed to save context — "
                            "original was %d chars; re-run the tool if you need it again]"
                            % len(m["content"]))


def _message_digest(messages, per_msg=500):
    """Plain-text digest of a transcript slice, for summarisation."""
    lines = []
    for m in messages:
        role = m.get("role", "?")
        content = (m.get("content") or "")[:per_msg]
        calls = ""
        if m.get("tool_calls"):
            calls = " [calls: %s]" % ", ".join(
                "%s(%s)" % (tc.get("name", "?"),
                            json.dumps(tc.get("args") or {})[:120])
                for tc in m["tool_calls"])
        lines.append("%s: %s%s" % (role, content, calls))
    return "\n".join(lines)


_COMPACT_SYSTEM = (
    "You compress a coding agent's transcript. Summarise the excerpt so the "
    "agent can continue seamlessly. Keep, in order: the task and its current "
    "state; files created or changed and what changed; key decisions and why; "
    "errors hit and how they were resolved; anything still outstanding. "
    "Drop pleasantries, raw tool output and dead ends. Be specific — name "
    "files, functions and values. Plain text, under 600 words.")


def _compact_context(provider, system, messages, budget=150000,
                     keep_head=2, keep_tail=10):
    """Real compaction: summarise the MIDDLE of the transcript, keep the
    head (original task) and the tail (recent work) verbatim.

    Boundaries are adjusted so tool-call/result pairing survives: the tail
    never starts with an orphaned tool result, and the head never ends on
    an assistant tool-call whose results were summarised away. If the
    provider call fails, a structural digest is used instead — compaction
    must never break the turn. Returns True when compaction happened.
    """
    if _estimate_tokens(messages) <= budget:
        return False
    if len(messages) <= keep_head + keep_tail + 2:
        return False
    head = list(messages[:keep_head])
    tail = list(messages[len(messages) - keep_tail:])
    middle = list(messages[keep_head:len(messages) - keep_tail])
    while tail and tail[0].get("role") == "tool":
        middle.append(tail.pop(0))
    while head and head[-1].get("role") == "assistant" and head[-1].get("tool_calls"):
        middle.insert(0, head.pop())
    if not middle:
        return False
    digest = _message_digest(middle)
    try:
        resp = provider.chat(_COMPACT_SYSTEM,
                             [{"role": "user", "content": digest}])
        summary = (resp.get("text") or "").strip()
        if not summary:
            raise ValueError("empty summary")
    except Exception:
        summary = ("(structural summary — the summariser was unavailable)\n"
                   + _message_digest(middle, per_msg=200)[:6000])
    messages[:] = head + [{
        "role": "user",
        "content": ("[context compacted — summary of %d earlier messages]\n%s"
                    % (len(middle), summary)),
    }] + tail
    return True


def agent_turn(provider, ctx, messages, user_text, max_steps=40, system=None):
    """Run one user turn (possibly many model/tool steps). Returns final text."""
    ctx.provider = provider
    messages.append({"role": "user", "content": user_text})
    final_text = ""
    usage_in = usage_out = 0
    for _ in range(max_steps):
        _guard_context(messages)
        if _estimate_tokens(messages) > 150000:
            _compact_context(provider, system or SYSTEM_PROMPT, messages)
        resp = None
        streamed = {"shown": False}
        stream_fn = getattr(ctx, "stream_fn", None)
        chat_stream = getattr(provider, "chat_stream", None)
        if chat_stream is not None and stream_fn is not None:
            def _on_text(chunk):
                streamed["shown"] = True
                stream_fn(chunk)
            try:
                resp = chat_stream(system or SYSTEM_PROMPT, messages, _on_text)
                if streamed["shown"]:
                    stream_fn("\n")
            except Exception as e:
                if streamed["shown"]:
                    raise ToolError("stream interrupted: %s" % e)
                resp = None  # nothing shown yet — fall back to a plain call
        if resp is None:
            resp = provider.chat(system or SYSTEM_PROMPT, messages)
        u = resp.get("usage") or {}
        usage_in += u.get("input", 0)
        usage_out += u.get("output", 0)
        msg = {"role": "assistant", "content": resp["text"]}
        if resp["tool_calls"]:
            msg["tool_calls"] = resp["tool_calls"]
        messages.append(msg)
        if resp["text"]:
            if not streamed["shown"]:
                ctx.print_fn(resp["text"])
            final_text = resp["text"]
        if not resp["tool_calls"]:
            break
        for tc in resp["tool_calls"]:
            ctx.print_fn("  → %s" % _describe_call(tc["name"], tc["args"]))
            result = run_tool(ctx, tc["name"], tc["args"])
            messages.append({"role": "tool", "tool_call_id": tc["id"],
                             "name": tc["name"], "content": result})
    else:
        ctx.print_fn("(stopped after %d steps)" % max_steps)
    if usage_in or usage_out:
        ctx.print_fn("[tokens: %d in / %d out]" % (usage_in, usage_out))
    return final_text


CONFIG_KEYS = {"provider", "model", "max_steps", "shell_timeout", "auto_yes",
               "allow_shell", "hooks", "mcp_servers"}

MEMORY_FILES = ("NEXVORA.md", "AGENTS.md", "CLAUDE.md")


def load_memory(root):
    """Project memory: the first of NEXVORA.md / AGENTS.md / CLAUDE.md found."""
    for name in MEMORY_FILES:
        p = Path(root) / name
        if p.is_file():
            try:
                return name, p.read_text(encoding="utf-8", errors="replace")[:12000]
            except OSError:
                continue
    return None, ""


def _session_dir():
    d = Path.home() / ".nexvora" / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_session(name, messages):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", name or "last") or "last"
    path = _session_dir() / (safe + ".json")
    path.write_text(json.dumps({"version": VERSION, "messages": messages}, indent=1),
                    encoding="utf-8")
    return path


def load_session(name):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", name or "last") or "last"
    path = _session_dir() / (safe + ".json")
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("messages") or []
    except (OSError, json.JSONDecodeError):
        return None


def load_commands(root):
    """Custom slash commands: .nexvora/commands/<name>.md — body is the prompt
    template; $ARGUMENTS is replaced with whatever follows the command."""
    cmds = {}
    d = Path(root) / ".nexvora" / "commands"
    if d.is_dir():
        for f in sorted(d.glob("*.md")):
            try:
                cmds[f.stem] = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
    return cmds


def _parse_skill(text):
    """Split a skill file into (frontmatter dict, body).

    Frontmatter is the simple `key: value` block between --- lines at the
    top (name, description). No YAML dependency — two keys are all we use.
    """
    meta = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip()
            body = text[end + 4:].lstrip("\n")
    return meta, body


def load_skills(root):
    """Project skills from .nexvora/skills/: either <name>/SKILL.md folders
    or flat <name>.md files. Returns {name: {description, body}}."""
    skills = {}
    d = Path(root) / ".nexvora" / "skills"
    if not d.is_dir():
        return skills
    candidates = []
    for sub in sorted(d.iterdir()):
        if sub.is_dir() and (sub / "SKILL.md").is_file():
            candidates.append((sub.name, sub / "SKILL.md"))
        elif sub.is_file() and sub.suffix == ".md":
            candidates.append((sub.stem, sub))
    for name, path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta, body = _parse_skill(text)
        skills[meta.get("name") or name] = {
            "description": meta.get("description", ""), "body": body}
    return skills


def skills_catalogue(skills):
    """The one-line-per-skill block appended to the system prompt. Bodies
    stay out of context until the model loads one with use_skill."""
    if not skills:
        return ""
    lines = ["", "Available project skills (load with use_skill when a task matches):"]
    for name in sorted(skills):
        desc = skills[name]["description"] or "(no description)"
        lines.append("- %s: %s" % (name, desc))
    return "\n".join(lines)


REVIEW_SYSTEM = """You are Nexvora in code-review mode. You are given a git diff and Loophalt scanner findings for the changed files. Review ONLY what the diff changes.

Output, in this order:
1. SUMMARY — two or three sentences: what this change does.
2. FINDINGS — grouped by severity (critical, high, medium, low). Each finding: file:line, what is wrong, why it matters, and the concrete fix. Security problems and correctness bugs first; style nits last and only if they are real. If the scanner reported something, verify it against the diff before repeating it — do not echo false positives.
3. VERDICT — one line: "VERDICT: approve" or "VERDICT: request changes", with the single most important reason.

Be specific and brief. Do not invent issues to fill the list: an honest "no findings" is a valid review. You cannot edit anything in this mode."""


def _git(root, args):
    proc = subprocess.run(["git", "-C", str(root)] + args,
                          capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise ToolError("git %s failed: %s" % (args[0], proc.stderr.strip()[:300]))
    return proc.stdout


def gather_review(root, base=""):
    """Collect the diff to review: uncommitted changes vs HEAD by default,
    or the committed range base...HEAD when a base ref is given."""
    _git(root, ["rev-parse", "--git-dir"])  # raises when not a repo
    if base:
        diff = _git(root, ["diff", "%s...HEAD" % base])
        names = _git(root, ["diff", "--name-only", "%s...HEAD" % base])
        untracked = ""
    else:
        diff = _git(root, ["diff", "HEAD"])
        names = _git(root, ["diff", "--name-only", "HEAD"])
        untracked = _git(root, ["ls-files", "--others", "--exclude-standard"])
    files = [f for f in names.splitlines() if f.strip()]
    return diff, files, [u for u in untracked.splitlines() if u.strip()]


def run_review(provider, ctx, base=""):
    """One read-only review turn over the current diff. Returns the text."""
    diff, files, untracked = gather_review(ctx.root, base)
    if not diff.strip() and not untracked:
        return "Nothing to review — no changes found."
    scan_notes = []
    scanner = _find_scanner(ctx)
    if scanner:
        for f in files[:20]:
            try:
                out = subprocess.run(
                    [sys.executable, scanner, str(ctx.root / f)],
                    capture_output=True, text=True, timeout=120)
                if out.stdout.strip():
                    scan_notes.append("== %s ==\n%s" % (f, out.stdout.strip()[:1500]))
            except Exception:
                continue
    prompt = ["Review this change.", "", "Changed files: %s" % (", ".join(files) or "(none)")]
    if untracked:
        prompt.append("Untracked files (not in the diff): %s" % ", ".join(untracked))
    prompt.append("")
    prompt.append("Loophalt scanner findings on the changed files:")
    prompt.append("\n".join(scan_notes) if scan_notes else "(none / scanner unavailable)")
    prompt.append("")
    prompt.append("DIFF:")
    prompt.append(_truncate(diff, 60000))
    was_plan = ctx.plan_mode
    ctx.plan_mode = True  # a review never edits
    try:
        messages = []
        return agent_turn(provider, ctx, messages, "\n".join(prompt),
                          max_steps=12, system=REVIEW_SYSTEM)
    finally:
        ctx.plan_mode = was_plan


def load_config(root):
    """Read <root>/.nexvora.json if present. Unknown keys warn."""
    p = Path(root) / ".nexvora.json"
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print("warning: ignoring unreadable config %s: %s" % (p, e), file=sys.stderr)
        return {}
    if not isinstance(data, dict):
        print("warning: ignoring config %s: top level must be an object" % p, file=sys.stderr)
        return {}
    unknown = sorted(set(data) - CONFIG_KEYS)
    if unknown:
        print("warning: unknown config key(s) in %s: %s" % (p, ", ".join(unknown)), file=sys.stderr)
    return {k: v for k, v in data.items() if k in CONFIG_KEYS}


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="nexvora",
        description="Nexvora — terminal coding agent with the Loophalt security scanner built in.")
    ap.add_argument("prompt", nargs="*", help="one-shot task; omit for an interactive session")
    ap.add_argument("--provider", choices=["anthropic", "openai", "ollama", "gemini", "moonshot", "groq", "openrouter", "mistral"], default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--cwd", default=".", help="project root (default: current directory)")
    ap.add_argument("--yes", action="store_true", help="auto-approve shell commands")
    ap.add_argument("--plan", action="store_true", help="start in plan mode (read-only until you approve a plan)")
    ap.add_argument("--resume", default=None, help="resume a saved session by name (default name: last)")
    ap.add_argument("--max-steps", type=int, default=None, help="max model/tool steps per turn (default 40)")
    ap.add_argument("--shell-timeout", type=int, default=None, help="shell command timeout in seconds (default 300)")
    ap.add_argument("--scanner", default=None, help="path to loophalt.py (or set LOOPHALT_SCANNER)")
    ap.add_argument("--review", nargs="?", const="", default=None,
                    help="review the current diff (optionally against a base ref, e.g. --review main) and exit")
    ap.add_argument("--automate", default=None, metavar="INSTRUCTION",
                    help="design one automation from a plain instruction using the model, save it, print the spec and exit")
    ap.add_argument("--run-automations", action="store_true",
                    help="run every due automation once (meant for cron / Task Scheduler) and exit")
    ap.add_argument("--version", action="version", version="nexvora %s" % VERSION)
    ns = ap.parse_args(argv)

    cfg = load_config(ns.cwd)
    ctx = Context(ns.cwd,
                  auto_yes=ns.yes or bool(cfg.get("auto_yes")),
                  scanner=ns.scanner,
                  shell_timeout=ns.shell_timeout or int(cfg.get("shell_timeout") or 300),
                  plan_mode=bool(ns.plan),
                  allow_shell=cfg.get("allow_shell") or [],
                  hooks=cfg.get("hooks") or {})

    def _stdout_stream(chunk):
        sys.stdout.write(chunk)
        sys.stdout.flush()
    ctx.stream_fn = _stdout_stream
    max_steps = ns.max_steps or int(cfg.get("max_steps") or 40)
    try:
        provider = make_provider(ns.provider or cfg.get("provider"),
                                 ns.model or cfg.get("model"))
    except ToolError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2

    mem_name, mem_text = load_memory(ctx.root)
    system = SYSTEM_PROMPT
    if mem_text:
        system += "\n\nProject memory (%s):\n%s" % (mem_name, mem_text)
    commands = load_commands(ctx.root)
    ctx.skills = load_skills(ctx.root)
    system += skills_catalogue(ctx.skills)

    mcp_servers = connect_mcp_servers(cfg)
    if mcp_servers:
        import atexit
        for _srv in mcp_servers:
            atexit.register(_srv.close)

    print("Nexvora %s — provider %s, model %s, project %s%s%s"
          % (VERSION, provider.name, provider.model, ctx.root,
             ", memory: " + mem_name if mem_name else "",
             ", PLAN MODE" if ctx.plan_mode else ""))
    messages = []
    if ns.review is not None:
        try:
            run_review(provider, ctx, ns.review)
        except ToolError as e:
            print("error: %s" % e, file=sys.stderr)
            return 2
        return 0
    if ns.automate is not None:
        try:
            spec = design_automation(provider, ctx, ns.automate)
        except ToolError as e:
            print("error: %s" % e, file=sys.stderr)
            return 2
        print("Automation saved:")
        print(json.dumps(spec, indent=2))
        return 0
    if ns.run_automations:
        ran = run_due_automations(provider, ctx, system=system, max_steps=max_steps)
        if not ran:
            print("No automations due.")
        for r in ran:
            print("%s: %s — %s" % (r["name"], r["status"],
                                   " ".join(r["summary"].split())[:200]))
        return 0
    if ns.resume is not None:
        loaded = load_session(ns.resume or "last")
        if loaded is None:
            print("error: no saved session named %r" % (ns.resume or "last"), file=sys.stderr)
            return 2
        messages = loaded
        print("Resumed session %r (%d messages)." % (ns.resume or "last", len(messages)))
    if ns.prompt:
        try:
            agent_turn(provider, ctx, messages, " ".join(ns.prompt),
                       max_steps=max_steps, system=system)
            save_session("last", messages)
        except ToolError as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
        return 0

    print("Interactive session. /help for commands.")
    while True:
        try:
            line = input("\nnexvora%s> " % (" [plan]" if ctx.plan_mode else "")).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line in ("/exit", "/quit"):
            save_session("last", messages)
            return 0
        if line == "/help":
            print("Commands: /plan (toggle plan mode) · /undo (revert last file change) · "
                  "/compact (summarise old context) · /skills (list project skills) · "
                  "/scan [path] · /clear (forget conversation) · /model · "
                  "/save [name] · /resume [name] · /exit")
            if commands:
                print("Custom commands: %s" % ", ".join("/" + c for c in sorted(commands)))
            continue
        if line == "/skills":
            if ctx.skills:
                for name in sorted(ctx.skills):
                    print("- %s: %s" % (name, ctx.skills[name]["description"] or "(no description)"))
            else:
                print("No project skills (.nexvora/skills/) in this project.")
            continue
        if line == "/plan":
            ctx.plan_mode = not ctx.plan_mode
            print("Plan mode %s." % ("ON — I can only look, not touch" if ctx.plan_mode
                                     else "OFF — writes unlocked"))
            continue
        if line == "/undo":
            print(ctx.undo_last())
            continue
        if line == "/compact":
            before = len(messages)
            if _compact_context(provider, system, messages, budget=0):
                print("Compacted %d messages into a summary (%d remain)."
                      % (before, len(messages)))
            else:
                print("Nothing to compact yet.")
            continue
        if line == "/clear":
            messages = []
            print("Conversation cleared.")
            continue
        if line == "/model":
            print("Provider %s, model %s" % (provider.name, provider.model))
            continue
        if line == "/save" or line.startswith("/save "):
            print("Saved to %s" % save_session(line[5:].strip() or "last", messages))
            continue
        if line == "/resume" or line.startswith("/resume "):
            loaded = load_session(line[7:].strip() or "last")
            if loaded is None:
                print("No such saved session.")
            else:
                messages = loaded
                print("Resumed (%d messages)." % len(messages))
            continue
        if line == "/scan" or line.startswith("/scan "):
            target = line[5:].strip() or "."
            print(run_tool(ctx, "loophalt_scan", {"path": target}))
            continue
        if line.startswith("/") and line[1:].split(" ", 1)[0] in commands:
            name, _, rest = line[1:].partition(" ")
            line = commands[name].replace("$ARGUMENTS", rest.strip())
            print("(custom command /%s)" % name)
        try:
            agent_turn(provider, ctx, messages, line, max_steps=max_steps, system=system)
            save_session("last", messages)
        except ToolError as e:
            print("error: %s" % e)
        except KeyboardInterrupt:
            print("\n(interrupted)")


if __name__ == "__main__":
    sys.exit(main())
