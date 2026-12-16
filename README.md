<p align="center">
  <img src="logo.webp" alt="Hukix logo" width="120">
</p>

# Hukix


[![Sponsor Hukix](https://img.shields.io/badge/Sponsor-Hukix-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/rootsiemen)

**One prompt in — a complete, working, SEO-ready website or app out.**

Hukix is a terminal coding agent (Claude Code-style) built around one
headline job: give it a single prompt and it plans the project, picks a
scaffold, writes the files, runs the build, fixes its own errors, scans
the result with [Loophalt](https://github.com/loophalt/loophalt) — the
zero-dependency security scanner — and only then calls the job done.
It also reads the live web: hand it any URL and it will profile the site
(tech stack, SEO signals, sitemap, contacts) before it writes a line.

Zero dependencies. Python 3.10+ standard library only. Bring your own
model key — Anthropic, any OpenAI-compatible endpoint, or a local model
via Ollama, LM Studio, llama.cpp or vLLM with no key at all.

> Hukix is the agent shell of a bigger programme: every tool in the
> Loophalt org (scanner, SEO suite, MergeGate) feeds its data into this
> agent, and that data is being distilled into a house-trained model.
> The end state is one platform where all of it lives inside one agent.

## Install

```bash
git clone https://github.com/loophalt/hukix
cd hukix
pip install .
```

For the built-in scanner, also install Loophalt (or point
`LOOPHALT_SCANNER` at a `loophalt.py`):

```bash
pip install loophalt
```

Every flag, REPL command, config key and environment variable is
documented in the [CLI reference](docs/cli-reference.md).
An install
troubleshooting page covers the errors a fresh setup hits:
[docs/troubleshooting.md](docs/troubleshooting.md).

## Configure a model

```bash
export ANTHROPIC_API_KEY=...        # Anthropic (default model: claude-sonnet-4-5)
# or
export OPENAI_API_KEY=...           # OpenAI (default model: gpt-4.1)
export OPENAI_BASE_URL=...          # optional: any OpenAI-compatible endpoint
                                    # (OpenRouter, NVIDIA NIM, Ollama, LM Studio…)
export HUKIX_MODEL=...            # optional: override the model name
```

**No key at all — run a local open-weight model.** A named preset
selects each local runtime's default endpoint; explicit `--model`,
`OPENAI_BASE_URL` or the per-preset base-URL variable overrides it:

```bash
ollama pull qwen2.5-coder
hukix --provider ollama        # http://localhost:11434/v1

hukix --provider lmstudio      # LM Studio server, http://localhost:1234/v1
hukix --provider llamacpp      # llama.cpp server, http://localhost:8080/v1
hukix --provider vllm --model <served-model-name>
                                 # vLLM server, http://localhost:8000/v1
```

Or pin a preset in `.hukix.json`: `{"provider": "lmstudio"}`. Inside
a session, bare `/model` lists the models the local runtime reports
(its OpenAI-compatible `/models` endpoint), and `/model <name>`
switches to one of them.

Anthropic and OpenAI are only two of the providers — Gemini,
Moonshot (Kimi), Groq, OpenRouter, Mistral, DeepSeek, Cerebras, Fireworks and IteraCompute are built in too, plus
the four local presets above and any OpenAI-compatible endpoint via
`OPENAI_BASE_URL`. The full
per-provider setup guides — where to get a key, which env vars each
provider reads, default models, tool-calling/vision support, known
limitations, and auth / rate-limit / model-not-found troubleshooting —
are in [docs/providers.md](docs/providers.md). Inside a session,
`/doctor` runs the setup checkup (config, credential, endpoint, MCP
servers, scanner) and links back to that guide; `hukix doctor` runs
the same checkup without starting a session.

## Use it

```bash
cd your-project
hukix                                       # interactive session
hukix "build a landing page for a bakery"   # one-shot: plan → scaffold → build → scan
hukix --plan "redesign the checkout flow"   # plan mode: read-only, no writes
hukix --dry-run "rename the auth module"    # dry-run: preview plan + diffs, write nothing
hukix --allowed-tools read_file,grep,list_files "explain the auth flow"   # exploration run, no writes or shell
hukix --disallowed-tools web_search,read_url "update the API docs"        # drop web tools (MCP: full name, e.g. mcp__docs__search)
hukix --resume my-session                   # pick a saved session back up
hukix --automate "check PRs every 15m"      # design + save an automation (see below)
hukix --run-automations                     # run every due automation once (for cron)
hukix --system-prompt "You are terse." "..."       # replace the built-in system prompt
hukix --append-system-prompt-file extra.md "..."   # append after the memory file
hukix --session-token-budget 200000 "..."  # cap cumulative session tokens (warns at 80%, stops cleanly at the budget)
hukix --task-token-budget 50000 --task-budget-usd 2 "..."  # cap each single task's tokens/spend (hard stop, resets next task)
hukix --output-format json "..."            # one-shot; single JSON result object at exit
hukix --output-format stream-json "..."     # one-shot; NDJSON events as they happen
```

For headless use, `--output-format` picks the one-shot output format:
`text` (the default human-readable output), `json` (one JSON object at
exit with the final text, token usage, cost estimate, stop reason and
session id; `--json` is an alias), or `stream-json` (newline-delimited
JSON events — `turn_start`, `tool_call`, `tool_result`, and a final
`result` — flushed as they happen). Exit codes for one-shot runs
(0 completed, 1 provider error, 3 step/budget/
token/loop cap, 130 interrupted), the structured stop reasons every
run ends with (`completed`, `step_cap`, `provider_error`,
`interrupted`, `malformed_call`, `budget_cap`, `token_limit`,
`loop_detected` — surfaced verbatim in
`--json` as `stop_reason`, in automation run logs and in detached run
records), and the exact `--output-format` / `--json` shapes are documented in
[docs/cli-reference.md](docs/cli-reference.md); `hukix --help` lists them too.

Shell completions cover subcommands, flags, provider names and saved
session names (for `--resume` and `sessions export`):

```bash
eval "$(hukix completions bash)"   # bash: add to ~/.bashrc to keep it
eval "$(hukix completions zsh)"    # zsh: add to ~/.zshrc, after compinit
```

The scripts complete both `hukix` and `hukix`. For zsh you can also
save the output as `_hukix` in a directory on `$fpath` and run
`compinit`.

Inside a session: `/help` lists every command with a one-line
description — `/doctor` (setup checkup), `/explain <error>` (Error
Teacher: explain why an error happened, no model call needed), `/plan`,
`/scan`, `/undo` / `/undo-task` (checkpoint rollback of the last
file change, or of the whole last task),
`/save` / `/resume`, `/sessions` (list saved sessions with message
count and model) and `/sessions search <query>` (full-text search over
saved sessions), `/compact`, `/skills`, `/agents`, `/exit`. `/model` shows
the current model (with a local preset it also lists the models the
runtime serves) and `/model <name>` switches models mid-session;
`/clear` forgets the conversation and re-applies the memory file and
skills and custom commands, so edits made mid-session take effect.
Custom slash commands live in `.hukix/commands/*.md` (`$ARGUMENTS`
and positional `$1`..`$9` are substituted; quoted text stays one
argument). Skills live in `.hukix/skills/`. For skills and commands
available across projects, use `~/.hukix/skills/` and
`~/.hukix/commands/*.md`. Both skill layouts work in either location;
project entries override user-level entries of the same name (the
frontmatter `name` for skills, the filename stem for commands).
`/skills` and `/help` label each entry as `project` or `user-level`.
A whole repository of skills and commands can be installed as a pack with `hukix skills install <git-url>` (into `~/.hukix/skills/`, or the project's `.hukix/skills/` with `--project`); `hukix skills list` shows each pack's source URL, and `update` / `remove` manage it by name. To write your
own, see [docs/writing-skills.md](docs/writing-skills.md), which
explains the SKILL.md format, when the model loads a skill versus when
you run a slash command, how to test a skill locally, and common
mistakes; six worked examples (`release-notes`, `test-writing`,
`backend-patterns`, the ECC backend-patterns skill adapted for
Hukix's Flask, FastAPI, Express and Next.js scaffolds,
`change-impact`, `api-connector-builder`, and
`agent-self-evaluation`) ship in the repo.
Sub-agent definitions are the same idea for reusable
agent roles. Three built-in roles ship with the agent — `explore`
(read-only search that reports back with file:line findings), `plan`
(read-only, produces a numbered step plan) and `general` (full
tools) — so the common delegations need no setup; explore and plan
physically cannot write, because the dispatcher refuses every write
tool for them. Your own roles are Markdown files with frontmatter
(`name`, `description`, tool restrictions) in `.hukix/agents/*.md`,
or `~/.hukix/agents/*.md` for every project (legacy
`.hukix/agents/` also works), and a file named `explore.md`,
`plan.md` or `general.md` overrides the built-in of the same name.
The main
agent delegates to one by name with `spawn_agent` (`agent` argument),
and the REPL can force one turn to run as one with `@name`
(`@reviewer review the auth module`); its tool restrictions are
enforced by the dispatcher. `/agents` lists the loaded definitions.
See [docs/agents.md](docs/agents.md); a read-only `reviewer` example
ships in the repo's own `.hukix/agents/`. A **plugin bundle** packages
any mix of those extensions in one installable folder: a `plugin.json`
manifest (`name`, `version`, `description`) plus optional `commands/`,
`agents/`, `skills/`, `hooks/` and `tools/` folders (hooks in
`hooks/hooks.json`, the same name-to-command mapping as `.hukix.json`;
custom tools as `tools/*.json` — a `name`, `description` and `command`
that receives the model's arguments as JSON on stdin and returns its
stdout as the tool result, registered for the model as
`plugin__<plugin>__<tool>`, blocked in plan mode/dry-run unless the
tool declares `"read_only": true`). Drop the folder in
the project's `.hukix/plugins/` or in `~/.hukix/plugins/` for every
project (a project plugin overrides a user-level one of the same name);
contained extensions register through the same loaders as their
standalone equivalents, namespaced `<plugin>:<name>` — `/demo:review`,
the skill `demo:checklist`, `@demo:reviewer` — so they never collide
with standalone entries, and plugin hooks run after the configured hook
for the same event. `hukix plugins validate <folder>` checks a bundle
and reports structural errors; `hukix plugins list` shows what a
session would load. Project memory is hierarchical: a user-level file
(`~/.hukix/HUKIX.md`, or `AGENTS.md` / `CLAUDE.md`) loads for every
project, then one memory file per parent directory from the filesystem
root down to the project root, nearer directories later so they win on
conflicts; the loaded set and order show in the startup banner, in
`/doctor`, and in verbose output. Each file is injected into every
session. A memory file can split instructions across focused files with
an `@path` line (e.g. `@testing.md`), resolved relative to the memory
file; import cycles are reported and missing files warn instead of
crashing. In a prompt, `@path` attaches a file's contents inline
(e.g. `@src/auth.py explain this`), so the model sees exactly what
you pinned without spending a tool step on `read_file`; mentions
that do not resolve to a file inside the project are left alone,
and outside-root, binary or oversized files are refused with a note.
Put the project's hard intent in `INTENT.md` in the project root and
Hukix loads it into every session like a memory file. Its
machine-readable rules also power the intent drift alarm: bullets
under a `Do not touch` heading are path globs the agent must not
change, and bullets under `Must keep` must hold after a change
(`src/auth.py contains "require_login"`,
`src/auth.py must not contain "debug_bypass"`, `LICENSE exists`; a
bare path under `Must keep` means the file must exist). The same
rules can be written anywhere with `- forbid: <glob>` or
`- require: <rule>`. After a file write, edit, delete or move that
conflicts with a rule, the tool result carries an `[intent drift
alarm]` note and the same warning is printed. The change is kept:
fix it, or update `INTENT.md` if the intent has changed. Editing
`INTENT.md` itself never alarms, prose in it is loaded for the model
but ignored by the checker, and `hukix doctor` re-checks the
`Must keep` rules against the files on disk when `INTENT.md` exists.
`--system-prompt` / `--system-prompt-file` replace the built-in base
prompt, and `--append-system-prompt` / `--append-system-prompt-file`
append extra instructions; the effective prompt is always composed in
the order base, project memory, skills catalogue, sub-agents catalogue, appended text.
The agent also keeps an error diary (`.hukix/error-diary.md`): failed
tool calls are recorded automatically, and the `log_error` tool adds
the lesson learned from fixing a failure. `/diary` lists it,
`hukix diary weekly` reviews the past seven days and promotes
recurring lessons into auto-memory, and `/diary weekly` does the
same inside a session — run it weekly (cron works) so the agent
improves instead of repeating the same mistakes.
Set `HUKIX_DEBUG=1` to print the effective system prompt to stderr
at startup and after `/clear`, for reproducibility. For a full trace,
`--debug-file <path>` appends timestamped logs (provider
requests/responses, retries, tool dispatch, compaction) to a plain-text
file, and `--verbose` writes the same events to stderr; API keys and
Authorization headers are redacted from the log.

Mistakes are logged openly, not buried in a retry: when a tool call
errors, a shell command exits non-zero, or a scan/check reports
findings, the session log prints a `(mistake: <tool>: ...)` line at
that moment, a later successful call to the same tool prints
`(fixed: ...)` once the re-run, re-scan or re-check passes, and every
turn ends by naming what is fixed (`(mistakes this turn: N fixed)`)
or what is still broken (`(unresolved mistakes this turn: ...)`).
The system prompt also requires the agent itself to admit a failure
in its reply before fixing it, to name the evidence that proves a
fix, and to list mistakes and their fixes (or anything still broken)
in its final summary rather than claiming a clean finish.

## VS Code extension

`vscode-extension/` runs the agent in VS Code's integrated terminal. It adds
three commands: **Hukix: Open Agent in Terminal**, **Hukix: Review Current
Diff** and **Hukix: Build From a Prompt…**. Install it from source or package
a `.vsix`; settings and the command list are in
[vscode-extension/README.md](vscode-extension/README.md).

## What it does on a build

1. **Detects** — in an existing project, the stack is identified from
   its marker files (`package.json`, `pyproject.toml`, `go.mod`,
   framework configs, monorepo workspaces), shown once
   (`Detected: Next.js 15 + Tailwind — using npm run build`), recorded
   in session state, and extended in place; correct it with the
   `project_stack` config key (or `"project_stack": false` to turn
   detection off)
2. **Plans** — a visible todo list (`todo_write`) before any file is touched
3. **Scaffolds** — only in a greenfield directory: deterministic
   templates (plain HTML, portfolio, blog, dashboard, docs, Flask,
   FastAPI, Express, Next.js, Vite + React); the static scaffolds ship
   SEO-ready: unique title/meta per page, Open Graph, canonical,
   JSON-LD, sitemap.xml, robots.txt
4. **Writes + builds** — runs the project's real build/test commands
   (the ones its markers declare, not template defaults); failures are
   parsed and fed back into a fix loop
5. **Scans** — Loophalt checks the generated code; critical/high
   findings go back through the fix loop, never silently passed
6. **SEO pass** — for site work it profiles first with `site_info`,
   then builds to the checklist; after the build `site_check` audits
   the generated pages (titles, meta, H1, alt text, links, oversized
   assets) and findings go back through the fix loop like scan findings

## Tools

| Tool | What it does |
|---|---|
| `read_file` / `read_many_files` / `view_image` / `write_file` / `edit_file` / `delete_file` / `move_file` | File work, confined to the project root; deletes and moves are undoable. `read_file` renders a Jupyter notebook (`.ipynb`) cell by cell, summarising cell outputs instead of dumping them, and summarises a CSV/TSV file as columns, row count and sample rows instead of dumping raw rows (a line range still shows the raw file). `read_many_files` reads several files (each optionally a line range) in one call, with a per-file error section for missing or unreadable files. `view_image` shows a local image (png/jpg/gif/webp) to the model for visual verification of a site it built. `write_file` accepts an optional one-line `purpose` when creating a new file and prepends it as a `Why: ...` comment header in the file's comment syntax — skipped for JSON, lockfiles and other files with no safe comment syntax, and never added when overwriting an existing file |
| `read_pdf` | Extract the text of a local PDF page by page with the standard library only (Flate, ASCII85 and ASCIIHex streams, object streams, `ToUnicode` CMaps), confined to the project root like `read_file`; at most 50 pages per call, with `start_page`/`end_page` for a range. Encrypted PDFs, scanned images and fonts without a Unicode mapping get an error that says so instead of garbled text |
| `remember` | Save one distilled fact to auto-memory (plain Markdown) so later sessions load it into context: `scope: "project"` (default) writes `.hukix/memory.md` for project knowledge, `scope: "user"` writes `~/.hukix/memory.md` for facts about the user that load in every project; secret-looking facts are refused, and `/memory` lists facts from both scopes with their origin |
| `log_error` | Record a failure and the lesson learned from fixing it in the error diary (`.hukix/error-diary.md`); failed tool calls are also recorded automatically, and `hukix diary weekly` promotes recurring lessons into auto-memory so later sessions start with them loaded |
| `decision_log` | Record and search the project's big choices in the decision log (`.hukix/decisions.md`, plain Markdown): `record` saves one choice with its rationale, area and alternatives considered, `search` finds past decisions by text, `list` shows the most recent — so a later session can find why something was chosen instead of undoing it by accident; secret-looking text is refused |
| `list_files` / `grep` | Project navigation and regex search; `list_files` takes an optional glob pattern (e.g. `src/**/*.py`) and respects `.gitignore` unless `include_ignored` is set |
| `repo_digest` | Pack a directory into one prompt-ready text digest: summary (files, bytes, estimated tokens), directory tree, then delimited file contents. Respects `.gitignore`, skips binary and secret-looking files (`.env`, `*.pem`, `*.key`) by name, and stops at a `max_chars` budget naming the files left out. Optional glob `pattern` |
| `repo_diagram` | Draw a Mermaid architecture diagram from the real import graph (Python `ast`, JS/TS import/require scan), grouped by top-level directory, capped at `max_components` components (default 34). Every node links to a real file/directory path, validated before rendering; paste the output into any Mermaid renderer unchanged |
| `repo_style` | Sample the repo and return a short style summary inferring naming conventions, formatting, and test placement from the existing code: layout and root files, Python naming (snake_case/mixedCase functions, UPPER_SNAKE_CASE constants), formatting config (`.editorconfig`, Black/Ruff/mypy), test placement, and CI workflows, all verified on disk. No summary when the repo is empty; the summary is also loaded into the system prompt |
| `dream` | Build the nightly repo improvement list (Dreaming Agent): stale TODO/FIXME/HACK/XXX markers, Python modules no test file mentions, and files over 500 lines, ranked markers first. Deterministic and read-only; the report file `DREAMING.md` is never scanned |
| `regret_index` | Regret Index: predict which files the team will regret — every source file scored 0–100 from size, god functions (Python, via `ast`), branch points, control nesting, stale TODO/FIXME/HACK/XXX markers, swallowed errors, duplicated and over-long lines, and whether any test file mentions it, ranked worst first with every point explained and a first step for each; the project index is the mean of the ten highest file scores. Deterministic and read-only; test, generated and minified files are not scored |
| `code_doctor` | Diagnosis / cure / prevention report over the project's Python files (ast only — nothing imported or run): syntax errors, bare excepts, swallowed exceptions, mutable default arguments, over-long functions, too many parameters, TODO/FIXME markers. Each finding names file:line, the fix, and how to stop it coming back. Respects `.gitignore`, caps files/findings stating what was elided, writes nothing |
| `repo_wiki` | Generate the repo wiki: index the tree, manifests, entry points and per-directory summaries, cached under `.hukix/wiki/` keyed by git HEAD, and write an overview plus one page per top-level module (with a mermaid architecture diagram from the import graph). Steering in `.hukix/wiki.json` excludes paths and forces top-level pages. Action `ask` answers a question over the index, citing real file paths; an answer with no matching source is labelled inference |
| `setup_manual` | Derive a per-OS setup runbook from the repo's own evidence files only (README, CONTRIBUTING, manifests, Dockerfile, `.env.example`, lockfiles): licence, runtimes with versions, package manager, databases/services, required env var names (never values), ordered setup steps for the current OS, and the repo's documented commands quoted with secrets redacted. Unknowns are stated, never guessed; read-only, writes and runs nothing |
| `project_detect` | Detect an existing project's stack from its marker files (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, framework configs): frameworks with major versions, package manager, monorepo subpackages, and the project's real build/test/dev/lint commands, so work extends the stack that is there instead of scaffolding greenfield. The detected stack is recorded in session state and shown in the system prompt at startup; a `"project"` object in `.hukix.json` (`stack`/`build_command`/`test_command`/`dev_command`/`lint_command`) corrects it. Read-only |
| `explain_error` | Error Teacher mode: explain in plain words why an error happened, from the error text alone (a traceback, build or test failure, or shell error), plus an optional note of what was running. Returns what happened, the likely cause, where it was raised when the text names a file, and what to try next. Deterministic and read-only; an error matching no known pattern is reported as unclassified instead of guessed at. Also available in the REPL as `/explain <error>` |
| `search_code` | Regex search via ripgrep (pure-Python fallback); file:line matches with one line of context, optional glob, respects `.gitignore`, capped at 100 matches |
| `lsp` | Ask a Python language server (pyright or jedi-language-server, started lazily on first use and shut down with the session) for the definition, references or hover text of the symbol at a 1-based line/column, a file's diagnostics, or a project-wide rename (`new_name`; edits are checkpointed so `/undo` reverts them and edits outside the project root are refused, and rename is blocked in plan mode); locations come back as file:line:column with the source line, capped at 100. Needs a server installed (`pip install pyright` or `pip install jedi-language-server`; override the command with `HUKIX_LSP_PYTHON`) — without one it returns a clear error naming what to install |
| `run_shell` | Shell commands — approval first unless allowed by config; on Windows runs through PowerShell and the approval shows the full PowerShell invocation; `run_in_background` starts a long command (dev server, build, watcher) and returns a task id at once. Secret-looking environment variables are scrubbed from the command's environment (allowlist by name with `shell_env_allowlist` / `--allow-shell-env`), and `--no-network` blocks outbound network access where the platform supports it |
| `task_output` / `task_stop` | Read a background shell task's output incrementally (pass back the returned offset) and stop a running one; tasks still running when the session ends are killed and their final output is summarised into the saved transcript |
| `shell_session` / `write_stdin` | Persistent interactive session that stays alive across calls — a Python REPL, a database console, a debugger, a dev server that asks questions. `shell_session` opens (default: an interactive shell, so cwd and environment persist), lists or closes a session; `write_stdin` sends input verbatim (a line, a bare newline, or Ctrl+C to interrupt without killing the session; empty input polls) and returns the output since the last read. Opening is approved like a `run_shell` command; sessions are reaped after sitting idle (`shell_session_idle_timeout`, default 900s) and always when the agent session ends |
| `scaffold_project` | Deterministic project templates (html/portfolio/blog/dashboard/docs/flask/fastapi/express/nextjs/vite-react/sveltekit/django/astro) for greenfield directories; refused when an existing project is detected in the root (extend it instead) unless `force: true` for an explicitly separate new app |
| `read_url` | Fetch a web page as clean text |
| `web_search` | Search the web via the Yep Search API (Ahrefs index); key from `YEP_API_KEY`, otherwise falls back to keyless DuckDuckGo Lite |
| `site_info` | Profile any site: title/meta/OG, tech stack, headings, sitemap, robots, contacts |
| `site_check` | Audit generated HTML pages: titles, meta, H1, alt text, internal links, oversized assets |
| `browser_qa` | Drive a real headless Chrome/Chromium for QA (standard library only, no Playwright): `dom` returns the rendered title/text/links and form/button counts after JS runs, `screenshot` saves a PNG in the project for `view_image`. Opens http(s) URLs (loopback dev servers allowed, other private addresses refused) or a project `.html` file; needs Chrome/Chromium installed or `HUKIX_BROWSER` set |
| `serve_site` | Preview a web project: start its package.json dev/preview/start script as a dev server (approved like a shell command, refused in plan mode) or serve a directory of built pages statically, on a free loopback port in the background, and report the URL and the port actually bound (the next free port when yours is taken) |
| `cost_lens` | Estimate a feature's running cost before building it: calls/day × input/output tokens per call (guessed from the description when omitted, and labelled a guess), priced per call/day/month/year on the session provider/model with the same price table and `.hukix.json` pricing overrides as `/cost`; an unpriced model reports token volume and says the cost is unknown |
| `thinking_compiler` | Thinking Compiler: predict obvious runtime errors in Python code before running it — parses with `ast`, never executes, and reports with file/line: syntax errors, division by a literal zero, names loaded but never defined in the file, wrong-arity calls to same-file functions, out-of-range literal indexes, mutable default arguments, `== None` comparisons and unreachable code; pass `code` for a snippet or `path` for a `.py` file/directory. Read-only; a clean report is a floor, not a proof |
| `silent_helper` | Quiet background error watch over project logs: scan `*.log` and `logs/*.log` (or explicit paths) for error/warning lines, fingerprint each distinct problem with timestamps/numbers/ids normalised away, and report only problems not seen on earlier checks — one short "quiet" line when nothing new broke; `status` reports watched files/remembered problems/last check without scanning, `reset` forgets remembered problems (state in `.hukix/silent-helper.json`, quoted lines redacted) |
| `silent_tests` | Silent Tests: write and run unasked probe tests for one Python module, quietly — probes derived from the module itself (imports cleanly, public functions/classes present and callable, docstring examples hold, functions with literal defaults run with them; `main()` is never called), written to `.hukix/silent-tests/` to read, keep or delete, then run in a subprocess. A clean run is one quiet line; only failures get detail. The agent runs it unasked after editing Python code; approval-gated like `run_shell` because the probes execute project code, and it complements rather than replaces the project's own tests |
| `todo_write` | The agent's visible plan |
| `ask_user` | One structured clarifying question mid-turn: 2–4 options plus free text in the REPL, answered as the tool result (question and answer land in the transcript). In one-shot/headless mode it picks no option and reports no user available instead of hanging |
| `spawn_agent` | Delegate one self-contained sub-task to a fresh sub-agent with its own clean context (same project, same tools); returns only its final summary. Sub-agents may nest up to `max_sub_agent_depth` levels below the main agent (default 2, `--max-sub-agent-depth`); depth shows in the logs and steps/tokens roll up to the parent. Pass `agent` to run it as a named sub-agent definition (see below). Pass `isolation: worktree` to run the child in a temporary git worktree on a scratch branch, so parallel children editing the same file cannot corrupt each other; its changes come back as a patch (or are discarded with `on_complete: discard`) and the worktree is removed afterwards. For several at once, use `spawn_agents` |
| `spawn_agents` | Run several independent sub-tasks concurrently, one sub-agent per task (configurable concurrency cap), and get one aggregated result back labelled per task; a failing child reports its error in its own slot without failing the others. Pass `isolation: worktree` to give each child its own temporary git worktree, as for `spawn_agent` |
| `debate` | Two Hukix debate before the final answer: a writer sub-agent drafts an answer (or pass your own `draft`), a read-only critic sub-agent attacks it (errors, missing pieces, unsupported claims, risks), and the writer revises against the critique (`rounds` capped at 2). Returns the draft, critique and revised final answer; both children are read-only and cannot spawn or debate recursively, and a failed critic/revision returns the draft with a note instead of an error |
| `loophalt_scan` | Security-scan code with Loophalt and return findings |
| `ownership_map` | Shows an ownership map of the project: which parts of the codebase are understood by which tools or components. Reports file paths, sizes, and which loophalt rules apply, giving a view of code comprehension across the project. |
| `git_info` | Read-only git state without shelling out: `status` (branch with ahead/behind its upstream, staged, modified and untracked files) or `log` (recent commits, `count` capped at 50). Runs fixed git commands only, so it stays available in plan mode and to the read-only sub-agent roles |
| `make_automation` | Create a scheduled automation (spec in `.hukix/automations/`) |
| `list_automations` | List automations and their latest outcomes, or view a job's run history |
| `remove_automation` | Delete an automation by name |
| `use_skill` | Load a skill's full instructions by name — skills live in `~/.hukix/skills/` or the project's `.hukix/skills/` (project names win) and are listed in the system prompt with a one-line description each |
| `make_audio` | Generate narration audio (MP3) from text with a local TTS engine (`edge-tts`); needs the engine installed |
| `make_video` | Build a finished vertical video (MP4, subtitles burned in) from a narration script file using ReelForge |

The table is checked against the tool specs in code by the selftest (`TestReadmeToolsTable`), so a tool added in code without a row here fails the suite.

`edit_file`, and `write_file` on an existing file, require that file to
have been read in the session. The read is recorded with a SHA-256 of
the content, so a file that was since changed, replaced or deleted is
refused until it is re-read, or `force=true` is passed (which overrides
staleness, not the requirement to read). `"require_prior_read": false`
turns these checks off. The check is not atomic with the write: a change
made by another process in between is still overwritten.

## Automations

Hukix can create its own recurring jobs. Ask in plain words — in a
session ("check for new PRs every 15 minutes and merge the verified
ones") or in one shot:

```bash
hukix --automate "check for new PRs every 15 minutes, verify each one, merge the green ones and report"
```

The model designs the job (name, schedule, task) and it is saved —
through the same validation as the `make_automation` tool — as a JSON
spec in `.hukix/automations/<name>.json`:

```json
{"name": "pr-watch", "schedule": "15m", "task": "Check for new PRs…",
 "enabled": true, "created_at": "2026-12-04T09:00:00", "last_run": null}
```

A schedule is an **interval** (`15m`, `1h`, `2h`, `1d`) or a **daily
local time** (`09:30`) — a deliberately tiny language, not cron syntax.
Names are slug-safe (`pr-watch`, `seo-crawl`).

Hukix does not daemonise. Point cron, Task Scheduler or a systemd
timer at the runner; each invocation executes every due job once
through the normal agent loop, appends a line to
`.hukix/automations/logs/<name>.log`, and stamps `last_run` (also on
failure, so a broken job cannot hot-loop):

```bash
*/15 * * * *  cd /path/to/project && hukix --run-automations
```

Each automation spec keeps its 50 most recent runs, including start and
finish times, outcome, stop reason, steps, token usage, and a short summary.
Use `list_automations` for the latest outcome or pass `history_for` with
a job name to see its recorded runs.

Disabled jobs never run. With no model provider configured,
`--automate` and `--run-automations` fail with a clear error and save
nothing — an automation is never fabricated.

Sessions auto-save (`last`) and can be named; `hukix sessions search <query>` (or `/sessions search <query>` in
the REPL) searches message text across saved sessions and prints
matching names with context snippets and the `--resume` command that
reopens each one; `hukix sessions export <name>` (or `/export` in the
REPL) renders a session as a Markdown transcript with the todo plan
and images replaced by placeholders; if a run ends abnormally — step/budget/token cap,
loop detection, provider outage, crash, malformed-call stop, or Ctrl-C — Hukix also
writes a run report (`~/.hukix/sessions/<name>.run-report.json`) with the
task, the stop reason, the files changed in the session with a diff
summary, and the last known todo state, and the next `--resume` /
`--continue` (or `/resume`) says so ("last run ended abnormally —
run report available") with the task, files, and what is still to
do. A provisional report is written before the turn runs and
refreshed after every tool step, so even a SIGKILL mid-turn leaves
one behind; normal completions write no failure report (and clear a
stale one). Files changed outside the file tools (e.g. by a shell
command) are not tracked, so they do not appear in the report.
Writes/edits also snapshot to
a checkpoint stack (`/undo`, or `/undo-task` for a whole task);
`.hukix.json` configures provider, model, shell allowlist prefixes, the shell environment allowlist,
`no_network`, after-write hooks and lifecycle hooks
(`PreToolUse` can block a call by exiting 2, `PostToolUse`,
`UserPromptSubmit`, `Stop`, `SessionStart` — each receives a JSON event
on stdin). `docs/hooks.md` documents the event contract, which events
can block, and three complete, tested recipes in `examples/hooks/`
(dangerous-command validator, auto-format on edit, scan on write). Config
loads in three layers — personal defaults in `~/.hukix/config.json`,
checked-in project settings in `.hukix.json`, and personal per-project
overrides in `.hukix.local.json` (gitignored); later layers override
scalars and merge lists, and `hukix config show` prints the effective
config with each value's source layer. Run
`hukix config validate` to check every layer without starting a
session; invalid values fail before provider or MCP startup. Every
turn prints its token usage with the estimated USD cost next to it
(`[tokens: 1234 in / 567 out · est. cost $0.0123]`); `/cost` shows
the session totals, costs accumulate across compaction and sub-agent
runs, and `pricing` in `.hukix.json` overrides the built-in
per-model price table (docs/cli-reference.md). It also declares
MCP servers (`mcp_servers`: a stdio `command` with env, or a remote
`url` with `transport` (`streamable-http`, default, or legacy `sse`)
and optional `headers`; plus an optional per-call `timeout` in
seconds, default 60). A remote server behind OAuth declares an
`oauth` block instead of a static `Authorization` header: run
`hukix mcp login <name>` once (authorisation-code flow with PKCE
in your browser) and the token is kept in
`~/.hukix/credentials.json` — never in project config — sent as a
Bearer header and refreshed once on a 401 before asking you to log
in again; `hukix mcp logout <name>` removes it. Servers are
managed from the CLI instead of by hand-editing config:
`hukix mcp add <name> -- <command...>` (or `--url` for a remote
server) writes to a shareable project `.mcp.json`
(`{"mcpServers": {...}}`, same per-server shape), and `mcp list` /
`mcp get` / `mcp remove` inspect and remove entries; `/mcp` in the
REPL shows each server's connection status. A name declared in
`.hukix.json` wins over the same name in `.mcp.json`, and `$VAR` /
`${VAR}` in server commands, URLs, headers and env values expand
from the environment when the servers load. A server's
resources are listed and read through
`mcp__<server>__list_resources` and `mcp__<server>__read_resource`
(text comes through verbatim, binary content is labelled, never
decoded), and its prompts appear as `/mcp__<server>__<prompt>` slash
commands with their declared arguments; when a server publishes a
new resource or prompt it notifies the client and the listings
refresh without a restart. a crashed stdio server is restarted once
automatically, and a server that crashes again is marked down and its
tools withdrawn, with its stderr kept in a per-server temp log. A
remote server that fails to connect or answers non-200 at startup is
skipped with a per-server error naming the URL and the status. Long sessions
are protected by a context guard that trims stale tool output instead
of dropping messages, and provider calls retry with backoff on
429/5xx. Oversized tool results (over `max_tool_output_chars` in
`.hukix.json`, default 8000 chars) are spilled in full to a file
under the session directory, with only the head and tail kept in the
transcript. The guard's budget follows the provider: 150k tokens for hosted
models, 24k for the local presets (Ollama, LM Studio, llama.cpp, vLLM).
If your local model is configured with a larger context, set `HUKIX_CONTEXT_BUDGET`
to its token count; `HUKIX_DEBUG=1` prints the budget in force.
Models without native function calling work too: `--text-tool-calls`
(or `text_tool_calls: true` in `.hukix.json`, or
`HUKIX_TEXT_TOOL_CALLS=1`) presents the tools in the system prompt
as a documented text protocol — one fenced `tool_call` JSON block
per call — and parses calls back from the model's replies, with the
same capped re-ask when a block cannot be parsed.

## The family

- **[loophalt/loophalt](https://github.com/loophalt/loophalt)** — the
  security scanner (139 checks), standalone, GitHub Action, MCP server
- **[loophalt/mergegate](https://github.com/loophalt/mergegate)** — PR
  triage for maintainers: slop scoring, duplicate-PR detection
- **[loophalt/seo-agent-tools](https://github.com/loophalt/seo-agent-tools)**
  — the SEO analyzer suite whose data trains this agent
- **Hukix** (this repo) — the agent that uses all of it

## Development

```bash
python3 -m unittest tests.selftest   # full selftest, no network or
                                     # API key — a scripted mock provider
                                     # drives the real loop end to end
```

Task-success evals live in [`evals/`](evals/README.md): five small
self-contained tasks (fix-the-bug, add-a-function, rename-across-files,
write-a-test, follow-the-spec), each with an instruction, a fixture
project and a checker that a no-op agent cannot pass.
`python3 evals/run_evals.py` runs the agent against each task in a temp
copy and reports pass/fail per task.

### Contributing

Add a changelog fragment `changes/<name>.md` with your PR (see
`changes/README.md` and `CONTRIBUTING.md`). Do not edit
`CHANGELOG.md` and do not pin test counts in the README — shared
lines like those made every merge conflict with every other open PR.

### Continuous integration

`.github/workflows/selftest.yml` runs the full selftest on every push
to `main` and on every pull request, on Python 3.10 (oldest supported)
and 3.14 (current) on Linux, plus Python 3.12 on macOS
(`macos-latest`) and Python 3.14 on Windows (`windows-latest`) so
platform-sensitive paths — shell sessions, process groups/signals,
path handling, `serve_site` port binding, and the PowerShell
`run_shell` invocation on Windows — get real coverage. The suite
needs no network, API key, or third-party packages, so the workflow installs nothing and caches
nothing; a run takes about a minute. To make failures block merge, a
maintainer enables the checks as required status checks: repo
Settings → Branches → branch protection for `main` → Require status
checks → `selftest (3.10)`, `selftest (3.14)`, `selftest-macos` and
`selftest-windows`.

## Roadmap

- Dataset mining from verified merged PRs → LoRA fine-tune of an
  open-weight coder base (the house model)

## License

MIT
