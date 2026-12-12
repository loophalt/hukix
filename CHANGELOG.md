# Changelog

## Unreleased

- New read-only `setup_manual` tool (fixes #298): derives a per-OS
  setup runbook from the repo's own evidence files only (README,
  CONTRIBUTING, manifests, Dockerfile, `.env.example`, lockfiles) —
  licence, runtimes with versions and their source file, package
  manager from the lockfile, databases/services from compose images
  and declared dependencies, required env var names (values are
  never read into the output), and ordered setup steps for the
  current OS (brew/winget installers, `npm ci`/`pip install -r`,
  compose services, env-file copy, declared dev/test scripts).
  Commands documented in README/CONTRIBUTING are quoted with
  secrets redacted; anything the files do not say is reported as
  unknown instead of guessed, and nothing is written or run.
  Pattern learned from gitmanual (MIT); implementation is Hukix's
  own. 5 new selftests (770 total).
- New read-only `repo_digest` tool: packs a project directory (or one
  subdirectory, optionally glob-filtered) into a single prompt-ready
  text digest — summary with file count, bytes and estimated tokens,
  the directory tree, then each text file under a clear delimiter.
  Respects `.gitignore`, skips binary and secret-looking files
  (`.env`, `*.pem`, `*.key`, credentials) and names what it skipped,
  and honours a `max_chars` budget by listing omitted files instead
  of truncating silently. Pattern learned from gitingest (MIT);
  implementation is Hukix's own. Follow-ups filed as #297 (architecture
  diagram), #298 (setup manual), #299 (repo wiki), #300 (remote
  digest by URL). 2 new selftests.
- Renamed Nexvora to Hukix everywhere: `hukix` command, `hukix.py`, `.hukix/` project folder, `HUKIX.md`, `HUKIX_*` env vars, docs and VS Code extension.

- Trusted-folder prompt before loading project config, hooks and MCP servers (fixes #86). On first run in a project that wants to load anything project-supplied — hooks, MCP servers, memory files, commands, skills, agents — Hukix lists what would load and asks whether to trust the folder. Trust is remembered per directory in `~/.hukix/trusted-folders.json` (mode 0600, outside the project) and revocable with `hukix trust revoke`; `hukix trust` shows the status, `hukix trust allow` trusts the folder. `--yes` trusts the folder for that session only, and runs that cannot ask (non-tty, machine-readable output, `CI` set, detached runs) stay untrusted unless the folder is already remembered. Untrusted projects still work with built-in tools only: hooks, MCP servers, `auto_yes` and `allow_shell` are dropped from the project config and project memory, commands, skills, agents and plugin bundles are not loaded, MCP servers declared in a project `.mcp.json` are gated the same way, `permissions.json` "allow" rules do not auto-approve anything, and `shell_env_allowlist` is dropped. 21 new selftests (758 total).
- DeepSeek provider preset (fixes #277). `hukix --provider deepseek`
  now resolves with only `DEEPSEEK_API_KEY` set, following the
  moonshot/groq/mistral pattern: `https://api.deepseek.com/v1` with
  default model `deepseek-chat` (`deepseek-reasoner` via `--model`
  for reasoning, noting it does not support tool calling), a
  `DEEPSEEK_API_KEY` entry in `PROVIDER_KEY_ENVS` so `/doctor`
  reports the key, the VS Code extension provider enum, and a
  `docs/providers.md` guide section. 1 new selftest (737 total).

- Persistent shell sessions: `shell_session` + `write_stdin`
  (fixes #18). Every `run_shell` call used to start a fresh process,
  so the agent could not drive interactive programs. `shell_session`
  now opens a process once and keeps it alive across calls — a
  Python REPL, a database console, a debugger, a dev server that
  asks questions — defaulting to an interactive shell whose cwd and
  environment persist between inputs; `write_stdin` sends input
  verbatim (a line, a bare newline, or Ctrl+C to interrupt the
  running program without killing the session; empty input polls)
  and returns the output produced since the last read, settling when
  output goes quiet. On POSIX the process runs on a pseudo-terminal
  claimed as its controlling terminal, so prompts, echo and SIGINT
  behave exactly as they do for a human; where no PTY is available
  it falls back to pipes and Ctrl+C becomes an interrupt signal.
  Opening a session is approved exactly like a `run_shell` command
  (the approval flow is now shared), permission deny rules for
  `run_shell` are checked against the open command and each input
  line, and plan mode blocks both tools. Sessions idle longer than
  `shell_session_idle_timeout` (default 900s) are reaped lazily, and
  `finish_background_tasks` always reaps whatever is left at
  session end, summarising it into the transcript. 11 new selftests
  drive a real Python REPL end to end (state across writes, Ctrl+C
  interrupting a sleep, cwd/env persistence, idle and session-end
  reaping) (713 total).

- Skill packs from a git URL (fixes #68). `hukix skills install
  <git-url>` clones a repository into `~/.hukix/skills/<pack>`
  (or the project's `.hukix/skills/<pack>` with `--project`),
  validating before anything is moved into place that the clone
  actually contains `SKILL.md` or `commands/*.md` files — an
  invalid repository installs nothing. Inside a pack the skill and
  command loaders look a few levels deep (`<skill>/SKILL.md`,
  `skills/<skill>/SKILL.md`, `.hukix/skills/…`, a root
  `SKILL.md`, `commands/<name>.md`), with the usual
  project-over-user precedence and loose files winning over pack
  entries in the same scope. The source URL is recorded in the
  pack's `.hukix-pack.json`; `hukix skills list` shows each
  pack with its source, `update` re-pulls with `git pull
  --ff-only` and re-validates, and `remove` deletes by name.
  Installing over an existing pack is refused without `--force`,
  and pack names are validated so they cannot escape the skills
  directory. 10 new selftests install from local `file://` fixture
  repositories and cover discovery, listing, refusal/`--force`,
  update, removal, invalid packs and name traversal (681 total).

- Plugin bundles: commands, agents, skills and hooks in one
  installable folder (fixes #70). A plugin is a folder with a
  `plugin.json` manifest (`name`, `version`, `description`) plus
  optional `commands/`, `agents/`, `skills/` and `hooks/` folders
  (hooks in `hooks/hooks.json`, the same name-to-command mapping as
  `.hukix.json`), installed in the project's `.hukix/plugins/`
  or `~/.hukix/plugins/` — a project plugin overrides a user-level
  one of the same name. Contained extensions register through the
  same loaders as their standalone equivalents, namespaced
  `<plugin>:<name>` (`/demo:review`, the skill `demo:checklist`,
  `@demo:reviewer`), so they never collide with standalone entries
  or built-in agents; plugin hooks run after the configured hook
  for the same event, carry a `plugin` field in their JSON event,
  and a blocking `PreToolUse` plugin hook names its plugin.
  `hukix plugins validate <folder>` reports structural errors
  (missing/malformed manifest, missing fields, description-less
  skills/agents, unknown hook names) with exit 2, or a namespaced
  entry summary with exit 0; `hukix plugins list` shows the
  installed set, and shell completions cover both. A broken bundle
  is skipped at session load instead of breaking startup. 11 new
  selftests load a fixture plugin exercising all four kinds through
  the real loaders, discovery/precedence, collision namespacing and
  the validate error cases (692 total).

- LSP tool (fixes #20). The new read-only `lsp` tool asks a Python
  language server — pyright (`pyright-langserver --stdio`) or
  jedi-language-server, whichever is on PATH, or the command in
  `HUKIX_LSP_PYTHON` — for the definition or references of the
  symbol at a 1-based line/column, or a file's published diagnostics,
  returning `file:line:column` locations with the source line (capped
  at 100). The server starts lazily on the first call for a project,
  is reused for the session, and shuts down with it; with no server
  installed the tool returns a clear error naming what to install
  (`pip install pyright` / `pip install jedi-language-server`), and a
  hung or crashed server times out as a tool error instead of hanging
  the agent loop. 10 new selftests drive a fake LSP server
  (`tests/fake_lsp_server.py`) against a fixture project with a known
  cross-file reference, covering lazy start/reuse/shutdown, the
  missing-server error, discovery order and the hang timeout
  (702 total).

- Built-in sub-agent roles: explore, plan and general (fixes #61).
  The three roles ship with the agent and appear in the sub-agents
  catalogue (and `/agents`, labelled `built-in`) alongside user
  definitions, so the common delegations need no setup: `explore`
  searches read-only and reports back with file:line findings,
  `plan` explores read-only and produces a numbered step plan, and
  `general` has the full tool set. Explore and plan physically
  cannot write — their allowed list is exactly the new
  `READ_ONLY_TOOLS` set (no `run_shell`, no file writes) and their
  deny list names every write tool, so the dispatcher refuses a
  write attempt. A same-named file in `~/.hukix/agents/` or
  `.hukix/agents/` overrides the built-in. 8 new selftests verify
  each role's tool surface (including the dispatcher blocking every
  write tool for explore/plan), the override behaviour and the
  catalogue listing (671 total).

- Prompt caching for the Anthropic and Gemini providers (fixes #28).
  The Anthropic provider sends the system prompt as a cached text
  block and puts a cache breakpoint on the last tool spec and on the
  last message, so the stable prefix is served from the cache on the
  next turn; the Gemini provider creates one explicit `cachedContents`
  entry holding the system instruction and tool declarations (reused
  while they match, 3600s TTL) and sends only the conversation with
  it, falling back to plain requests when the model does not support
  explicit caching, the prefix is under the model's minimum cache
  size, or the create fails. Per-turn usage now distinguishes cached
  input tokens (`[tokens: N in (M cached) / K out]`, `cached_input`
  in the usage dict, session totals and exports) from the providers'
  `cache_read_input_tokens` / `cachedContentTokenCount` fields when
  reported. 11 new selftests (647 total).
- MCP server management commands and a project `.mcp.json` (fixes
  #66). `hukix mcp add/list/remove/get` manages server entries
  from the CLI instead of hand-editing config: `mcp add <name> --
  <command...>` (or `--url` for a remote server, with `--transport`,
  `--header`, `--env` and `--timeout`) writes to a shareable project
  `.mcp.json` in the ecosystem `{"mcpServers": {...}}` format
  (`--main-config` writes to `.hukix.json` instead; `--force`
  replaces a duplicate), `mcp list` shows every server with the file
  it came from, `mcp get` shows one entry, and `mcp remove` deletes
  it from whichever file defines it. Both files load at startup with
  documented precedence — a name in `.hukix.json` wins over the
  same name in `.mcp.json` — and `$VAR` / `${VAR}` expand in server
  commands, URLs, headers and env values when the servers load (an
  unset variable is left as-is). `/mcp` in the REPL lists each
  server's connection status with tool/resource/prompt counts, and a
  malformed `.mcp.json` is warned about and ignored at startup while
  `hukix config validate` and `hukix doctor` report its errors.
  16 new selftests drive the add→list→remove round-trip, precedence
  and env expansion (663 total).
- Four new scaffold templates (fixes #93): `portfolio` (selected-work
  write-ups, about, contact), `blog` (post listing, two full post
  pages, about page), `dashboard` (sidebar layout, stat cards, a
  canvas revenue chart fed by sample data, orders table) and `docs`
  (sidebar navigation with overview, getting-started, configuration
  and FAQ pages). All four are static and follow the html template's
  SEO-ready conventions — unique title/meta per page, Open Graph,
  canonical, JSON-LD, sitemap.xml, robots.txt — with realistic copy
  throughout (no lorem ipsum), selectable by name in the
  `scaffold_project` schema. 7 new selftests scaffold each template,
  assert the structure each one promises, run the standard
  `site_check` scan clean, and serve the blog over HTTP (720 total).
- Compaction carries a structured state block (fixes #53). The
  compacted message now appends a fixed-shape block — task, files
  read, files changed, decisions with their reasons, errors with
  resolutions, and the todo list with its open items — merged from
  live agent state (`ctx.todos`, `ctx.read_registry`, the checkpoint
  stack) plus a structural scan of the compacted slice, never from
  the summariser model. The structural-digest fallback (summariser
  unavailable) emits the same block shape, and compaction never
  modifies the todo list or read-registry themselves: they survive
  exactly, the block only mirrors them into the transcript. A
  render/parse pair proves every field round-trips. 5 new selftests
  compact a scripted session and assert each field, the exact
  survival of todos/registry, and the fallback shape (725 total).
- MCP resources and prompts support (fixes #65). A connected MCP
  server's resources are listed and read through
  `mcp__<server>__list_resources` and `mcp__<server>__read_resource`
  (content converted to the message format: text verbatim, binary
  content labelled with mime type and size, and wrapped as untrusted
  external content like other MCP output), and its prompts appear in
  the REPL as `/mcp__<server>__<prompt>` slash commands with their
  declared arguments (positional, or `name=value`; a missing required
  argument is an error, not a half-filled server call), listed by
  `/help`. A server that publishes a new resource or prompt sends a
  `notifications/*list_changed` notification and the listings are
  re-fetched on the main thread, so the new resource or prompt works
  without a restart; a server without resources/prompts support
  answers those list calls with an error, which simply means "none".
  Resource reads are reads, so plan mode leaves them available while
  MCP tool calls stay blocked. 13 new selftests drive the stdio and
  both HTTP transports end to end against the stub servers, including
  the notification refresh (622 total).
- `view_image` tool: let the model inspect screenshots and image files (fixes #19). `view_image` loads a local image (png, jpg, gif, webp) inside the project root and sends it to the model in the provider's native image format — an Anthropic image block, an OpenAI `image_url` part, or Gemini `inlineData`. Providers without vision support (the scripted fake provider, and local presets whose default models are text-only) get a clear model-readable error instead of a failed turn. Images over 5 MB or with a long edge over 1568 px are downscaled when Pillow is installed, otherwise refused with the stated limit; `read_file` on an image now points at `view_image`. 18 new selftests (591 total).
- Worktree-isolated sub-agents for safe parallel edits (fixes #62).
  `spawn_agent` and `spawn_agents` accept `isolation: "worktree"`,
  which runs each child in a temporary git worktree on a scratch
  branch instead of the shared working tree, so parallel children
  editing the same file cannot corrupt each other. On completion the
  child's changes are summarised (diff stat) and returned as a patch
  for the parent to apply (`on_complete: "patch"`, the default) or
  reported and discarded (`on_complete: "discard"`); the worktree and
  its scratch branch are removed on success, failure and
  interruption, so nothing is ever silently left behind. The child
  starts from the committed HEAD. 7 new selftests, including two
  children editing the same file in isolation with no
  cross-contamination (573 total).
- `/diff` command: show everything the session has changed (fixes
  #39). After a long session `/diff` prints a unified diff per
  changed file with added/removed line counts, using `git diff` in a
  repo (so shell-driven edits show up too) and the checkpoint
  snapshots with difflib otherwise. Untracked new files are
  included, renames are reported instead of a full-file add, binary
  files get a one-line summary, and the output is truncated past 200
  lines. 5 new selftests cover the empty, create/edit/delete,
  rename, truncation and git-repo paths (528 total).
- Structured stop reasons for every run (fixes #57). `agent_turn` now
  returns a `TurnResult` — the final text as a string, carrying the
  stop reason from the enumerated set (`completed`, `step_cap`,
  `provider_error`, `interrupted`, `malformed_call`, `budget_cap`,
  `token_limit`),
  steps used (provider calls), usage totals and estimated cost — and
  records it on the context on every exit path, provider errors and
  Ctrl-C included (both still raise). One-shot `--json` gains
  `stop_reason` (verbatim, same value as `outcome`), `steps` and
  `usage`; plain one-shot stderr names the reason for non-completed
  runs; automation run history/log lines and detached run records
  carry the verbatim `stop_reason` instead of a generic `error`,
  keeping their separate `status` field. 13 new selftests (553 total).
- `serve_site` tool: preview a built site (fixes #95). The web pipeline
  ended at "build passed", and the user then had to find and start a
  server to see the result. `serve_site` starts a static server for a
  directory of built pages (`path`, default the project root) on a free
  loopback port in the background, waits until the URL answers, and
  returns the URL with the port that is actually bound — the next free
  port, reported as such, when the preferred one (`port`, default 8000)
  is taken. The server is an ordinary background task, so `task_output`
  reads its log, `task_stop` stops it, and it is stopped when the session
  ends. It refuses a directory without an `index.html`, and it is refused
  in `--no-network` mode, where a preview could not be reached. A
  framework dev server (`npm run dev`) still goes through `run_shell` with
  `run_in_background`, because the framework picks its own port. 7 new
  selftests build a fixture site, fetch it over HTTP, take the port case
  and stop the server at session end (629 total).

- `/init` command: generate a starter memory file from a codebase
  scan (fixes #46). `/init` scans the project — top-level layout,
  stack signals from manifests (`pyproject.toml`, `package.json`,
  `Cargo.toml`, `go.mod`, …), the test/build/lint commands those
  manifests and CI workflows actually declare, and conventions
  found in existing config (ruff/black/mypy, `.editorconfig`) — and
  drafts a concise `HUKIX.md` containing only facts the scan
  verified on disk. The draft is shown and written only after an
  explicit confirmation (not even `--yes` skips it: the memory
  file is standing instructions to every future session). When a
  memory file already exists, `/init` never overwrites it; it
  proposes an additions block with only the facts the file does
  not already state, and appends on confirmation. 8 new selftests
  run `/init` against Python and Node fixture projects, including
  the decline, EOF, and existing-file paths (519 total).

- MCP OAuth authentication for remote servers (fixes #64). A remote
  `mcp_servers` entry can declare an `oauth` block (`client_id`,
  `authorization_url`, `token_url`, optional `scope`,
  `client_secret_env`, `redirect_port`) instead of a static
  `Authorization` header. `hukix mcp login <name>` runs the
  authorisation-code flow with PKCE and state in the browser
  (loopback redirect; `--no-browser` prints the URL) and stores the
  token in the credential store at `~/.hukix/credentials.json`
  (mode 0600, overridable with `HUKIX_CREDENTIALS_FILE`, never in
  project config). Requests carry the token as a Bearer header on
  both HTTP transports; a 401 triggers exactly one refresh attempt
  and retry, then a clear "run `hukix mcp login <name>` again"
  error. `hukix mcp logout <name>` removes the stored token.
  Config validation covers the new block, and shell completions
  know the `mcp` subcommand. 8 new selftests mock the token
  endpoint and verify header injection and refresh behaviour
  (499 total).

- Sub-agent definition files (fixes #58). Agent definitions load from `.hukix/agents/*.md` in the project and `~/.hukix/agents/*.md` for the user (legacy `.hukix/agents/` still works), with frontmatter for name, description and tool restrictions (`tools` / `allowed_tools`, `disallowed_tools`). The main agent sees the catalogue in its system prompt and spawns a named agent with `spawn_agent` (`agent` argument); the REPL can force one turn with `@name`, and `/agents` lists the loaded definitions. A definition's tool restrictions are enforced in the dispatcher (`run_tool` refuses disallowed calls), not just requested in prose. A read-only `reviewer` example ships in `.hukix/agents/`, and `docs/agents.md` documents the format, precedence and limits. 14 new selftests (479 total).
- `--max-budget-usd` hard spending cap for unattended runs (fixes #41). A `--max-budget-usd` flag (and matching `max_budget_usd` config key) stops the run cleanly when estimated session spend reaches the cap, using per-model USD estimates priced from the session's token usage (published list prices for the provider defaults; local runtimes cost $0; unlisted models use the highest listed rates so the cap errs on the safe side). Hitting the cap is a distinct `budget_cap` stop reason, reported in text and `--json` output with exit code 3, and partial work is preserved like other stops; the per-turn display warns at 80% of the cap, sub-agents share the remaining budget, and the estimated spend is saved with the session so a resumed run keeps counting against the same cap. 9 new selftests (488 total).

- `/doctor` is now a real checkup, and `hukix doctor` runs it without starting a session (fixes #47). It reports config validity, provider credential presence (variable name only — a key value never reaches the terminal), endpoint reachability with a minimal request (`GET /models`, with an auth-specific fix on 401/403), MCP server startup, and scanner availability; each failing check prints the likely cause and the concrete fix, and `hukix doctor` exits 1 when any check fails so it can gate scripts (warnings, e.g. a missing optional scanner, do not fail it). 14 new selftests, covering the malformed-config and missing-credential cases (465 total).

- Detached background runs (fixes #83). `hukix run --detach "<task>"` starts a session in the background and returns its id at once; `hukix runs list / logs <id> / attach <id> / stop <id>` manage it. A run keeps its report (`status`, stop reason, steps, token usage, summary) in `.hukix/runs/<id>/run.json` and the same event stream the REPL shows in `log.txt`, and writes the standard session as `run-<id>` (resumable with `--resume run-<id>`), so attaching later shows the full history and stop reason. Detached runs auto-approve shell commands (nobody is at the terminal to ask) and `ask_user` takes its no-user fallback; `runs stop` signals the worker's whole process group, and a run whose worker died without a report is listed as `error` instead of `running` forever. 12 new selftests drive the full lifecycle with the scripted provider, including the real child subprocess's provider-error path (511 total).

- Session picker in the REPL (fixes #38). Bare `/sessions` lists saved sessions with name, last-updated time, message count and model used (newest first; corrupt files skipped); `/sessions search <query>` still searches message text. `/resume <name>` now asks for confirmation before replacing a live conversation whose changes are not in that session's saved copy, and resuming restores the session's checkpoint stacks wholesale so `/undo` cannot reach into the previous session's files. 8 new selftests (451 total).

- Auto-memory (fixes #50). The agent can save a distilled project fact with the `remember` tool to `.hukix/memory.md` (plain Markdown the user can read, edit or delete, with the source session recorded); stored facts load into context in later sessions, `/memory` lists them with their origin, and secret-looking facts are refused by a denylist plus the secret redactor. 6 new selftests.

- Mid-stream provider errors are surfaced instead of swallowed (fixes #171). A provider error event arriving mid-stream now raises `ToolError` instead of returning the partial text as if the turn had completed; covered for Anthropic, OpenAI and Gemini. 3 new selftests (284 total).

- `grep` rejects nested-quantifier patterns that hang the search (fixes #169). A hand-rolled scanner catches a quantifier applied to a group that itself contains a quantifier and fails fast with a clear message, while exact-count quantifiers like `(a{2})+` and everyday patterns pass through. 2 new selftests (281 total).

- Editing a non-UTF-8 file no longer silently corrupts it (fixes #132). `edit_file` round-trips bytes outside the edit via latin-1 instead of replacing them with U+FFFD. 3 new selftests (178 total).

- `run_shell` allowlist matching is now a first-word exact match (fixes #129). A command starting with an allowlisted word no longer slips chained commands past approval; unquoted chaining after the first word still asks. 5 new selftests (175 total).

- Documented hook recipes (fixes #72). `docs/hooks.md` documents the
  hook event contract in one page (stdin JSON, exit codes, environment,
  which events can block and which are observe-only), and three complete,
  tested recipes ship as real files in `examples/hooks/`: a PreToolUse
  dangerous-command validator (blocks `rm -rf /`, piping a download
  into a shell, fork bombs, and other destructive commands with exit 2;
  malformed input never blocks), a PostToolUse auto-format-on-edit hook
  (formatter from `HOOK_FORMATTER`, default `black -q`), and a
  PostToolUse scan-on-write hook wiring the Loophalt scanner after file
  changes. 11 new selftests run each recipe as a real subprocess
  (361 total).

- Shell completions for bash and zsh (fixes #45). `hukix completions
  bash|zsh` prints an installable script completing subcommands, flags,
  provider names and saved session names (`--resume`, `sessions
  export`); the flag lists are derived from the live argument parsers,
  so a flag added in code shows up in the scripts without a second
  edit. Both scripts complete `hukix` and `hukix`. 7 new selftests
  drive the generated bash script in a clean shell and syntax-check the
  zsh script (378 total).

- Automations keep their last 50 runs with timing, outcome, steps, token
  usage, and a summary. Use `list_automations` to see the last outcome or
  pass `history_for` to view a job's recorded runs (fixes #99).

- `run_shell` hardening (fixes #14). Child processes no longer inherit
  the agent's full environment: secret-looking variables (a `KEY` /
  `TOKEN` / `SECRET` / `PASSWORD` / … word in the name, plus known
  names like `DATABASE_URL`) are scrubbed from foreground and
  background shell commands, hooks, the scanner, git, the media tools
  and stdio MCP servers (whose own configured `env` still applies),
  unless the user allowlists the exact name via `shell_env_allowlist`
  in `.hukix.json` or `--allow-shell-env NAME`. New `--no-network`
  run mode (or `"no_network": true`) blocks outbound network access
  for shell commands and hooks via an `unshare` network namespace on
  Linux or a `sandbox-exec` profile on macOS, refuses the web tools
  and skips remote MCP servers; where the platform cannot block
  (e.g. Windows), shell commands are refused rather than run online.
  The model provider call itself is not blocked. Sub-agents inherit
  both settings; project confinement is unchanged. 16 new selftests
  (334 total).
- Lifecycle hooks (fixes #71). Config-defined command hooks now fire
  at `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop` and
  `SessionStart`, receiving a JSON event on stdin. A `PreToolUse` hook
  exiting with code 2 blocks the call and its stderr is shown to the
  model as the reason; any other hook failure is warned about once and
  never crashes the loop. Unknown hook names warn at config validation.
  7 new selftests (303 total).
- Hierarchical memory files (fixes #51). `load_memory` no longer stops
  at the first memory file in the project root: a user-level file
  (`~/.hukix/HUKIX.md`, or `AGENTS.md` / `CLAUDE.md`) loads for
  every project, then one file per parent directory from the filesystem
  root down to the project root, nearer directories later so they win
  on conflicts; a file reached twice loads once. The loaded set and
  order show in the startup banner, in `/doctor`, and in verbose
  output, and `build_system_prompt` composes them in load order. The
  README documents the hierarchy. 7 new selftests (286 total).
- Distinct provider error classes (fixes #82). Provider failures are
  classified into auth, rate-limit, context-overflow, model-not-found,
  network and unknown — from the HTTP status and the provider's own
  error payload (Anthropic, OpenAI and Gemini recorded shapes) — and
  reported as one line with the concrete next step (check the key,
  wait, /compact, pick another model). A context-overflow compacts the
  conversation and retries the call once instead of ending the turn at
  a dead end. `docs/providers.md` documents the classes. 9 new
  selftests (305 total).
- MCP remote transports (fixes #63). `mcp_servers` entries can now
  use a `url` instead of a `command`: streamable HTTP (plain JSON
  replies or SSE frames) by default, or the legacy SSE transport
  (`"transport": "sse"`), with optional `headers` and the same
  per-call `timeout`. Remote tools register as
  `mcp__<server>__<tool>` exactly like stdio ones; a non-200 response
  or a connection failure at startup skips the server with a
  per-server error naming the URL and the status. A local stub HTTP
  MCP server drives the full list-tools/call-tool flow in the
  selftest. 6 new selftests (264 total).
- Stale-write protection (fixes #102). The prior-read registry now
  stores a SHA-256 of the content read (hashed in bounded chunks) and
  the file's device/inode next to mtime and size, so `edit_file` and
  `write_file` also refuse same-size changes with a preserved mtime and
  swapped-in replacements, and `write_file` no longer silently recreates
  a file deleted since it was read. Both tools accept `force=true` to
  override a changed (or, for `write_file`, deleted) file; it does not
  waive the prior-read rule, and `"require_prior_read": false` still
  disables all of these checks. This is a check-then-write guard, not a
  lock: a change landing between the check and the write is still
  overwritten. 16 new selftests (250 total).
- `site_info` finally has selftest coverage (fixes #174). 7 new
  tests drive the real tool against stubbed homepage / sitemap.xml /
  robots.txt responses (no real HTTP): title, meta description,
  Open Graph site name and page language; WordPress / Next.js tech
  signatures; the internal vs social link split; sitemap page count;
  robots.txt present vs missing; plus a direct `_meta_map` test for
  reversed and single-quoted attributes, the helper whose earlier
  bug (#130) shipped unnoticed for lack of coverage. 7 new selftests
  (234 total).
- README Tools table now lists every tool (fixes #175). `make_audio`,
  `make_video`, `spawn_agent` and `use_skill` were missing from the
  table even though they are in `TOOL_SPECS`; all four rows are added,
  and a new selftest fails if the table ever drifts from the tool
  specs in code again. 1 new selftest (235 total).
- Provider setup guides (fixes #77). New `docs/providers.md` covers
  every provider (Anthropic, OpenAI and OpenAI-compatible endpoints,
  Gemini, Moonshot, Groq, OpenRouter, Mistral, Ollama/local): where to
  get a key, the env vars or connected account it uses, endpoint and
  default model, known limitations (billing gates, free-tier caps,
  the Gemini thought-signature and Groq/Cloudflare user-agent quirks),
  and auth / rate-limit / model-not-found troubleshooting per
  provider. A summary table lists env var, default model,
  tool-calling support and vision support (text-only today) for all
  providers, and the selection rules are written down: only
  Anthropic/OpenAI/Gemini keys auto-detect, the rest need an explicit
  `--provider`. The README links the guide from the model-setup
  section, and a new `/doctor` REPL command prints the provider,
  model, endpoint and key-variable presence (never the value) with a
  link to the guide. 3 new selftests (227 total), including one that
  fails if the guide drifts from the providers, env vars or default
  models in code.
- Background shell commands (fixes #17). `run_shell` accepts
  `run_in_background` and returns a task id at once instead of blocking
  the turn, so a dev server, long build or test watcher no longer stalls
  the agent; new tools `task_output` (incremental reads via a character
  offset, reports the exit code when finished) and `task_stop` (kills
  the task's process group, returns its final output) manage it. Tasks
  still running when the session ends are killed and their final output
  is summarised into the saved session transcript, so the work is never
  lost silently. 5 new selftests (224 total).
- `--allowed-tools` and `--disallowed-tools` restrict the tool set per run
  (fixes #42). `--allowed-tools` takes a comma-separated list and exposes
  only those tools to the model; `--disallowed-tools` removes the named
  tools from the full set. MCP tools are addressed by full name
  (`mcp__<server>__<tool>`). Both flags apply to sub-agents too, and a
  call to a hidden tool is refused. Unknown names exit with status 2.
  9 new selftests.
- The context guard budget follows the provider (fixes #135). The
  150k budget was hard-coded in `_guard_context`, `_compact_context` and
  `agent_turn`, so small-window models such as Ollama's qwen2.5-coder
  overflowed before anything was trimmed. The Ollama provider now uses a
  24k budget, and hosted providers keep 150k. Behaviour change: Ollama
  users with a larger configured context get trimming at 24k; set
  `HUKIX_CONTEXT_BUDGET` to override. `HUKIX_DEBUG=1` prints the
  budget in force. 1 new selftest (170 total).
- A non-JSON 200 response from a provider no longer crashes the session
  (fixes #133). `_http_json` raised the raw `json.JSONDecodeError`
  from a bare `json.loads`, so an HTML error page from a proxy killed
  the REPL with a traceback and aborted a whole `--run-automations`
  run. It now raises a clean `ToolError` ("provider returned invalid
  JSON"), which the REPL and one-shot mode already handle, and
  `run_due_automations` also records any unexpected per-job exception
  as an error instead of aborting the remaining due jobs; the failed
  job's `last_run` is still stamped. 3 new selftests (166 total).
- VS Code extension provider list now covers every CLI provider (fixes
  #138). The `hukix.provider` setting enum was missing moonshot, groq,
  openrouter and mistral, so users on those providers could not select
  them in VS Code and the extension silently launched with the agent
  default. The enum now lists all ten CLI providers plus the empty
  default, and a new selftest fails if the enum and `CONFIG_PROVIDERS`
  ever drift apart again. 1 new selftest (169 total).
- Skill-authoring guide (fixes #78). `docs/writing-skills.md` explains
  the SKILL.md format (frontmatter fields, folder vs flat layouts,
  supporting files), when the model loads a skill vs when the user runs
  a slash command, how to test a skill locally, and common mistakes
  (oversized descriptions, missing triggers). Two complete worked
  examples ship in the repo — `release-notes` and `test-writing` under
  `.hukix/skills/` — and are exercised by selftests; the README links
  the guide from the skills section. 3 new selftests.
- New tool: `spawn_agents` (fixes #60). Runs several independent
  sub-tasks concurrently — one fresh sub-agent per task, each with its
  own isolated context (own messages, todos and checkpoint stack),
  with a configurable concurrency cap (`max_concurrent`, default 3,
  max 5) and at most 8 tasks per call. Results come back as one
  aggregated block labelled per task, in task order; a child whose
  turn fails reports its error in its own slot without failing the
  others. The single-child `spawn_agent` now shares the same child
  runner, so behaviour is identical either way. 4 new selftests.
- New tool: `read_many_files` (fixes #24). Reads several files — each
  optionally a line range — in one call, so exploring a feature spread
  over many files no longer burns one step of the turn budget per file.
  Each file gets its own clearly delimited section; missing, unreadable
  or out-of-root files produce a per-file error section instead of
  failing the whole call. At most 20 files per call and the combined
  result respects the standard tool-result size bound. 7 new selftests.
- REPL commands `/help`, `/clear` and `/model` completed (fixes #36).
  `/help` now lists every command with a one-line description instead
  of a terse one-liner; `/clear` resets the conversation and re-applies
  the memory file and project skills, so edits made mid-session take
  effect; `/model <name>` switches models for the rest of the session
  (bare `/model` still just shows the current provider and model).
  The slash-command handling moved out of `main()` into a testable
  `handle_repl_command` dispatch, so the commands are covered by
  selftests through the real dispatch path. 10 new selftests.
- New tools: `delete_file` and `move_file` (fixes #27). Delete snapshots
  the file first, so `/undo` restores it; move/rename works for files
  and directories and a single `/undo` moves it back. Both refuse paths
  outside the project root and are blocked in plan mode, like the other
  write tools. Checkpoints now snapshot raw bytes, so undo restores
  binary files exactly too.
- 6 new selftests (delete+undo, move+undo incl. directories, refusals,
  plan-mode block).
- MCP resilience (#67): every MCP call has a configurable per-call
  timeout (default 60s, set `timeout` per server in `.hukix.json`);
  a timeout returns a model-readable error naming the server and tool.
  A crashed stdio server is restarted once automatically and the call
  retried; a second crash marks the server down and withdraws its tools
  with a user-visible note. Server stderr is captured to a per-server
  temp log instead of the terminal. 4 new selftests (114 total).

## 0.10.7 — Mistral provider

- New provider: `--provider mistral` runs the agent on Mistral AI's
  OpenAI-compatible API (`https://api.mistral.ai/v1`, default model
  `codestral-latest`, their coding model). The key comes from
  `MISTRAL_API_KEY` or, inside the Muse environment, the connected
  Mistral account.
- Verified live: the connected key authenticates and lists its models
  (codestral, mistral-medium, ministral families). Generation
  currently stops at Mistral's billing gate (HTTP 402, no API
  subscription or budget configured on the account) — the agent
  surfaces the error honestly. A full run follows once the account
  has a subscription.
- 80 selftests (1 new: Mistral provider construction).

## 0.10.6 — OpenRouter provider

- New provider: `--provider openrouter` runs the agent through
  OpenRouter's OpenAI-compatible API (`https://openrouter.ai/api/v1`)
  — one key, 431 models. The key comes from `OPENROUTER_API_KEY` or,
  inside the Muse environment, the connected OpenRouter account.
  Default model: `nvidia/nemotron-3-ultra-550b-a55b:free`, a free
  agentic model the connected key can actually run; override with
  `--model` for any paid model.
- Verified live end to end on the free tier: a one-shot task completes
  cleanly — the agent created the file and verified it by reading it
  back (exit 0). The key is a free-tier key (50 free-model requests a
  day, no credits), so paid models need a top-up on the account.
- 79 selftests (1 new: OpenRouter provider construction).

## 0.10.5 — Groq provider

- New provider: `--provider groq` runs the agent on Groq's
  OpenAI-compatible API (`https://api.groq.com/openai/v1`, default
  model `openai/gpt-oss-120b`). The key comes from `GROQ_API_KEY` or,
  inside the Muse environment, the connected Groq account.
- Provider HTTP calls now send a browser user agent. Groq sits behind
  Cloudflare, which bans the default Python user agent outright
  (error 1010); the same fix keeps every other provider reachable.
- Verified live end to end on Groq's free tier: a one-shot task
  completes cleanly — the agent created the file and verified it by
  reading it back (exit 0).
- 78 selftests (1 new: Groq provider construction).

## 0.10.4 — Kimi (Moonshot) provider

- New provider: `--provider moonshot` runs the agent on Moonshot AI's
  Kimi models through their OpenAI-compatible API
  (`https://api.moonshot.ai/v1`, default model `kimi-k3`). The key
  comes from `MOONSHOT_API_KEY` or, inside the Muse environment, the
  connected Moonshot account.
- Verified live: the connected key authenticates and lists its models
  (`kimi-k3`, `kimi-k3.1-pro`). Generation currently stops at
  Moonshot's billing gate (HTTP 429, account suspended for
  insufficient balance) — the account needs a recharge; the agent
  surfaces the error honestly. A full run follows once it is topped up.
- 77 selftests (1 new: Moonshot provider construction).

## 0.10.3 — OpenAI via connected account

- The OpenAI provider now falls back to a connected OpenAI account
  inside the Muse environment when `OPENAI_API_KEY` is not set —
  only for the plain `openai` provider with no custom base URL, since
  the credential surrogate is valid only on api.openai.com.
- Verified live: the connected key authenticates and lists models
  (gpt-4.1, gpt-5 family). Generation currently stops at OpenAI's
  billing gate (HTTP 429, credit balance exhausted) — the account has
  no credits; OpenAI has no free tier. The agent surfaces the error
  honestly. A full run follows once credits are added.
- 76 selftests.

## 0.10.2 — Gemini 3 thought signatures

- Fix: Gemini 3 models attach a `thoughtSignature` to every function
  call and reject the next turn without it (HTTP 400). The provider now
  captures the signature when parsing a response and echoes it back,
  as a sibling of `functionCall` in the part, when converting history.
  Found by the first full live agent run on a free AI Studio key: the
  file write succeeded and the follow-up turn failed until this fix.
- Verified live end to end: a one-shot task on `gemini-3-flash-preview`
  completes cleanly (file created, summary reported, exit 0).
- 76 selftests (1 new: thought-signature round trip).

## 0.10.1 — Gemini via connected account

- The Gemini provider now falls back to a connected Gemini account
  inside the Muse environment when `GEMINI_API_KEY` /
  `GOOGLE_API_KEY` are not set. The fallback uses a credential
  surrogate — the real key is swapped in at egress and never seen by
  the agent. Outside Muse the behaviour is unchanged.
- Verified live: the connected AI Studio key authenticates and lists
  models (including the default `gemini-3-flash-preview`), and an agent
  run reaches the API through the fallback. Generation on that key's
  project currently returns 403 (free tier not available for the
  project) — a project billing state, not a code path failure. The
  agent surfaces the provider error honestly and stops.
- 75 selftests (1 new: unknown connector names resolve to no key).

## 0.10.0 — Web Search (Yep)

- `web_search` tool: ranked web results (title, URL, description) from
  the Yep Search API, built on Ahrefs' 100B+ page index. The agent can
  now look up current information, documentation and references instead
  of only reading URLs it is handed.
- Key from the `YEP_API_KEY` environment variable (free key at
  platform.yep.com), or a connected Yep account inside the Muse
  environment. Without a key the tool fails honestly and says how to
  configure it — it never invents results.
- Contract notes (verified live): the API accepts a `query` field only;
  result count is clamped client-side (default 8, max 20); the endpoint
  sits behind Cloudflare, so the tool sends a browser user agent.
- 74 selftests (3 new: registration, empty-query rejection, result
  formatting + limit clamp with a stubbed transport).

## 0.9.0 — Automation Creation

- `make_automation` / `list_automations` / `remove_automation` tools:
  the agent creates its own scheduled jobs. A job is a JSON spec in
  `.nexvora/automations/<name>.json` (name, schedule, task, enabled,
  created_at, last_run), confined to the project root like every file
  tool. Schedules are an interval (`15m`, `1h`, `2h`, `1d`) or a daily
  local time (`09:30`); names are validated slug-safe.
- `--automate "<instruction>"`: the configured model designs one
  automation from a plain instruction and saves it through the same
  validation path; with no provider configured it fails honestly and
  saves nothing.
- `--run-automations`: executes every due job once through the normal
  agent loop (for cron / Task Scheduler / systemd timers), appends a
  line to `.nexvora/automations/logs/<name>.log` and stamps `last_run`
  — also on failure, so a broken job cannot hot-loop. Disabled jobs
  never run.
- 71 selftests (15 new automation tests: validation, list/remove,
  interval + daily due calculation, disabled jobs, a stubbed due-run
  with log write, plan-mode blocking, `--automate` design parsing).

## 0.8.0 — Media tools

- `make_audio` (edge-tts narration) and `make_video` (ReelForge render:
  script → subtitled vertical MP4) tools.

## 0.7.0 — Review mode

- `--review [base]`: read-only review of the current diff with Loophalt
  scanner findings, a verdict, and plan mode forced on.

## 0.6.0 — Skills

- Project skills in `.nexvora/skills/`, catalogued in the system prompt
  and loaded on demand with `use_skill`.

## 0.5.0 — Streaming

- Streaming responses on all providers, with a plain-call fallback when
  a stream dies before producing text.

## 0.4.1 — Gemini provider

- Native Gemini provider (default model `gemini-3-flash-preview`).

## 0.4.0 — MCP client

- MCP client (stdio, JSON-RPC): servers from `.nexvora.json` register
  their tools alongside the built-ins; tool-spec normaliser so both
  spec shapes work with every provider.

## 0.3.2 — Sub-agents

- `spawn_agent`: delegate a self-contained sub-task to a fresh
  sub-agent (depth cap 1); only its final summary returns.

## 0.3.1 — Real context compaction

- Long sessions are compacted by summarising the middle of the
  transcript instead of dropping messages; orphan tool results are
  never left behind.

## 0.3.0 — One-prompt builds, web reading

- One-prompt build mode (plan → scaffold → write → build → fix →
  scan), `read_url` and `site_info` web-reading tools, plan mode,
  `NEXVORA.md` project memory, named sessions, slash commands and
  checkpoint/undo.
