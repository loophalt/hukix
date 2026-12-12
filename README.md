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
Moonshot (Kimi), Groq, OpenRouter, Mistral and DeepSeek are built in too, plus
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
hukix --allowed-tools read_file,grep,list_files "explain the auth flow"   # exploration run, no writes or shell
hukix --disallowed-tools web_search,read_url "update the API docs"        # drop web tools (MCP: full name, e.g. mcp__docs__search)
hukix --resume my-session                   # pick a saved session back up
hukix --automate "check PRs every 15m"      # design + save an automation (see below)
hukix --run-automations                     # run every due automation once (for cron)
hukix --system-prompt "You are terse." "..."       # replace the built-in system prompt
hukix --append-system-prompt-file extra.md "..."   # append after the memory file
hukix --session-token-budget 200000 "..."  # cap cumulative session tokens (warns at 80%, stops cleanly at the budget)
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
token cap, 130 interrupted), the structured stop reasons every run ends
with (`completed`, `step_cap`, `provider_error`, `interrupted`,
`malformed_call`, `budget_cap`, `token_limit` — surfaced verbatim in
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
description — `/doctor` (setup checkup), `/plan`,
`/scan`, `/undo` (checkpoint rollback),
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
mistakes; two worked examples (`release-notes`, `test-writing`) ship
in the repo. Sub-agent definitions are the same idea for reusable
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
`agents/`, `skills/` and `hooks/` folders (hooks in `hooks/hooks.json`,
the same name-to-command mapping as `.hukix.json`). Drop the folder in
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
crashing.
`--system-prompt` / `--system-prompt-file` replace the built-in base
prompt, and `--append-system-prompt` / `--append-system-prompt-file`
append extra instructions; the effective prompt is always composed in
the order base, project memory, skills catalogue, sub-agents catalogue, appended text.
Set `HUKIX_DEBUG=1` to print the effective system prompt to stderr
at startup and after `/clear`, for reproducibility. For a full trace,
`--debug-file <path>` appends timestamped logs (provider
requests/responses, retries, tool dispatch, compaction) to a plain-text
file, and `--verbose` writes the same events to stderr; API keys and
Authorization headers are redacted from the log.

## VS Code extension

`vscode-extension/` runs the agent in VS Code's integrated terminal. It adds
three commands: **Hukix: Open Agent in Terminal**, **Hukix: Review Current
Diff** and **Hukix: Build From a Prompt…**. Install it from source or package
a `.vsix`; settings and the command list are in
[vscode-extension/README.md](vscode-extension/README.md).

## What it does on a build

1. **Plans** — a visible todo list (`todo_write`) before any file is touched
2. **Scaffolds** — deterministic templates (plain HTML, portfolio,
   blog, dashboard, docs, Flask, FastAPI, Express, Next.js); the
   static scaffolds ship SEO-ready: unique
   title/meta per page, Open Graph, canonical, JSON-LD, sitemap.xml,
   robots.txt
3. **Writes + builds** — runs the real build/tests; failures are parsed
   and fed back into a fix loop
4. **Scans** — Loophalt checks the generated code; critical/high
   findings go back through the fix loop, never silently passed
5. **SEO pass** — for site work it profiles first with `site_info`,
   then builds to the checklist; after the build `site_check` audits
   the generated pages (titles, meta, H1, alt text, links, oversized
   assets) and findings go back through the fix loop like scan findings

## Tools

| Tool | What it does |
|---|---|
| `read_file` / `read_many_files` / `view_image` / `write_file` / `edit_file` / `delete_file` / `move_file` | File work, confined to the project root; deletes and moves are undoable. `read_many_files` reads several files (each optionally a line range) in one call, with a per-file error section for missing or unreadable files. `view_image` shows a local image (png/jpg/gif/webp) to the model for visual verification of a site it built |
| `remember` | Save one distilled project fact to auto-memory (`.hukix/memory.md`, plain Markdown) so later sessions load it into context; secret-looking facts are refused, and `/memory` lists facts with their origin |
| `list_files` / `grep` | Project navigation and regex search; `list_files` takes an optional glob pattern (e.g. `src/**/*.py`) and respects `.gitignore` unless `include_ignored` is set |
| `repo_digest` | Pack a directory into one prompt-ready text digest: summary (files, bytes, estimated tokens), directory tree, then delimited file contents. Respects `.gitignore`, skips binary and secret-looking files (`.env`, `*.pem`, `*.key`) by name, and stops at a `max_chars` budget naming the files left out. Optional glob `pattern` |
| `repo_wiki` | Generate the repo wiki: index the tree, manifests, entry points and per-directory summaries, cached under `.hukix/wiki/` keyed by git HEAD, and write an overview plus one page per top-level module (with a mermaid architecture diagram from the import graph). Steering in `.hukix/wiki.json` excludes paths and forces top-level pages. Action `ask` answers a question over the index, citing real file paths; an answer with no matching source is labelled inference |
| `search_code` | Regex search via ripgrep (pure-Python fallback); file:line matches with one line of context, optional glob, respects `.gitignore`, capped at 100 matches |
| `lsp` | Ask a Python language server (pyright or jedi-language-server, started lazily on first use and shut down with the session) for the definition or references of the symbol at a 1-based line/column, or a file's diagnostics; locations come back as file:line:column with the source line, capped at 100. Needs a server installed (`pip install pyright` or `pip install jedi-language-server`; override the command with `HUKIX_LSP_PYTHON`) — without one it returns a clear error naming what to install |
| `run_shell` | Shell commands — approval first unless allowed by config; `run_in_background` starts a long command (dev server, build, watcher) and returns a task id at once. Secret-looking environment variables are scrubbed from the command's environment (allowlist by name with `shell_env_allowlist` / `--allow-shell-env`), and `--no-network` blocks outbound network access where the platform supports it |
| `task_output` / `task_stop` | Read a background shell task's output incrementally (pass back the returned offset) and stop a running one; tasks still running when the session ends are killed and their final output is summarised into the saved transcript |
| `shell_session` / `write_stdin` | Persistent interactive session that stays alive across calls — a Python REPL, a database console, a debugger, a dev server that asks questions. `shell_session` opens (default: an interactive shell, so cwd and environment persist), lists or closes a session; `write_stdin` sends input verbatim (a line, a bare newline, or Ctrl+C to interrupt without killing the session; empty input polls) and returns the output since the last read. Opening is approved like a `run_shell` command; sessions are reaped after sitting idle (`shell_session_idle_timeout`, default 900s) and always when the agent session ends |
| `scaffold_project` | Deterministic project templates (html/portfolio/blog/dashboard/docs/flask/fastapi/express/nextjs) |
| `read_url` | Fetch a web page as clean text |
| `web_search` | Search the web via the Yep Search API (Ahrefs index); key from `YEP_API_KEY`, otherwise falls back to keyless DuckDuckGo Lite |
| `site_info` | Profile any site: title/meta/OG, tech stack, headings, sitemap, robots, contacts |
| `site_check` | Audit generated HTML pages: titles, meta, H1, alt text, internal links, oversized assets |
| `serve_site` | Preview a built site: serve a directory of built pages on a free loopback port in the background and report the URL and the port actually bound (the next free port when yours is taken). A framework dev server still goes through `run_shell` + `run_in_background` |
| `todo_write` | The agent's visible plan |
| `ask_user` | One structured clarifying question mid-turn: 2–4 options plus free text in the REPL, answered as the tool result (question and answer land in the transcript). In one-shot/headless mode it picks no option and reports no user available instead of hanging |
| `spawn_agent` | Delegate one self-contained sub-task to a fresh sub-agent with its own clean context (same project, same tools); returns only its final summary. Pass `agent` to run it as a named sub-agent definition (see below). Pass `isolation: worktree` to run the child in a temporary git worktree on a scratch branch, so parallel children editing the same file cannot corrupt each other; its changes come back as a patch (or are discarded with `on_complete: discard`) and the worktree is removed afterwards. For several at once, use `spawn_agents` |
| `spawn_agents` | Run several independent sub-tasks concurrently, one sub-agent per task (configurable concurrency cap), and get one aggregated result back labelled per task; a failing child reports its error in its own slot without failing the others. Pass `isolation: worktree` to give each child its own temporary git worktree, as for `spawn_agent` |
| `loophalt_scan` | Security-scan code with Loophalt and return findings |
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
reopens each one; writes/edits snapshot to
a checkpoint stack (`/undo`); `.hukix.json` configures provider,
model, shell allowlist prefixes, the shell environment allowlist,
`no_network`, after-write hooks and lifecycle hooks
(`PreToolUse` can block a call by exiting 2, `PostToolUse`,
`UserPromptSubmit`, `Stop`, `SessionStart` — each receives a JSON event
on stdin). `docs/hooks.md` documents the event contract, which events
can block, and three complete, tested recipes in `examples/hooks/`
(dangerous-command validator, auto-format on edit, scan on write). Run
`hukix config validate` to check that file without starting a
session; invalid values fail before provider or MCP startup. It also declares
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

## The family

- **[loophalt/loophalt](https://github.com/loophalt/loophalt)** — the
  security scanner (125 checks), standalone, GitHub Action, MCP server
- **[loophalt/mergegate](https://github.com/loophalt/mergegate)** — PR
  triage for maintainers: slop scoring, duplicate-PR detection
- **[loophalt/seo-agent-tools](https://github.com/loophalt/seo-agent-tools)**
  — the SEO analyzer suite whose data trains this agent
- **Hukix** (this repo) — the agent that uses all of it

## Development

```bash
python3 -m unittest tests.selftest   # 769 tests, no network or API key —
                                     # a scripted mock provider drives the
                                     # real loop and tools end to end
```

### Continuous integration

`.github/workflows/selftest.yml` runs the full selftest on every push
to `main` and on every pull request, on Python 3.10 (oldest supported)
and 3.14 (current) on Linux. The suite needs no network, API key, or
third-party packages, so the workflow installs nothing and caches
nothing; a run takes about a minute. To make failures block merge, a
maintainer enables both matrix checks as required status checks: repo
Settings → Branches → branch protection for `main` → Require status
checks → `selftest (3.10)` and `selftest (3.14)`.

## Roadmap

- Dataset mining from verified merged PRs → LoRA fine-tune of an
  open-weight coder base (the house model)

## License

MIT
