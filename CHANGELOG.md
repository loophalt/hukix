# Changelog

## Unreleased

- Existing-project mode: detect the stack and extend it (fixes #94).
  At session start the project stack is identified from marker files
  (`package.json` with framework configs like `next.config.*` /
  `tailwind.config.*`, `pyproject.toml` / `requirements.txt` /
  `manage.py`, `go.mod`, `Cargo.toml`, and monorepo workspaces with
  their subpackages), recorded in session state (saved and restored
  with the session), and shown to the user once — `Detected: Next.js
  15 + Tailwind — using npm run build`. The plan/build pipeline gets
  the detected stack and the project's real build/test/dev/lint
  commands (package.json scripts via its package manager, `uv run
  pytest`, `go test ./...`, …) in the system prompt and extends the
  project in place; `scaffold_project` refuses to drop a greenfield
  template beside an existing project unless `force: true` marks an
  explicitly separate new app. Detection is correctable via the
  `project_stack` config key (label/language/framework/
  package_manager/*_command overrides, or `false` to disable). 8 new
  selftests cover Next.js+Tailwind, FastAPI, Go and monorepo fixtures
  (617 total).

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

- `/init` command: generate a starter memory file from a codebase
  scan (fixes #46). `/init` scans the project — top-level layout,
  stack signals from manifests (`pyproject.toml`, `package.json`,
  `Cargo.toml`, `go.mod`, …), the test/build/lint commands those
  manifests and CI workflows actually declare, and conventions
  found in existing config (ruff/black/mypy, `.editorconfig`) — and
  drafts a concise `NEXVORA.md` containing only facts the scan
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
  `Authorization` header. `nexvora mcp login <name>` runs the
  authorisation-code flow with PKCE and state in the browser
  (loopback redirect; `--no-browser` prints the URL) and stores the
  token in the credential store at `~/.nexvora/credentials.json`
  (mode 0600, overridable with `NEXVORA_CREDENTIALS_FILE`, never in
  project config). Requests carry the token as a Bearer header on
  both HTTP transports; a 401 triggers exactly one refresh attempt
  and retry, then a clear "run `nexvora mcp login <name>` again"
  error. `nexvora mcp logout <name>` removes the stored token.
  Config validation covers the new block, and shell completions
  know the `mcp` subcommand. 8 new selftests mock the token
  endpoint and verify header injection and refresh behaviour
  (499 total).

- Sub-agent definition files (fixes #58). Agent definitions load from `.hukix/agents/*.md` in the project and `~/.hukix/agents/*.md` for the user (legacy `.nexvora/agents/` still works), with frontmatter for name, description and tool restrictions (`tools` / `allowed_tools`, `disallowed_tools`). The main agent sees the catalogue in its system prompt and spawns a named agent with `spawn_agent` (`agent` argument); the REPL can force one turn with `@name`, and `/agents` lists the loaded definitions. A definition's tool restrictions are enforced in the dispatcher (`run_tool` refuses disallowed calls), not just requested in prose. A read-only `reviewer` example ships in `.hukix/agents/`, and `docs/agents.md` documents the format, precedence and limits. 14 new selftests (479 total).
- `--max-budget-usd` hard spending cap for unattended runs (fixes #41). A `--max-budget-usd` flag (and matching `max_budget_usd` config key) stops the run cleanly when estimated session spend reaches the cap, using per-model USD estimates priced from the session's token usage (published list prices for the provider defaults; local runtimes cost $0; unlisted models use the highest listed rates so the cap errs on the safe side). Hitting the cap is a distinct `budget_cap` stop reason, reported in text and `--json` output with exit code 3, and partial work is preserved like other stops; the per-turn display warns at 80% of the cap, sub-agents share the remaining budget, and the estimated spend is saved with the session so a resumed run keeps counting against the same cap. 9 new selftests (488 total).

- `/doctor` is now a real checkup, and `nexvora doctor` runs it without starting a session (fixes #47). It reports config validity, provider credential presence (variable name only — a key value never reaches the terminal), endpoint reachability with a minimal request (`GET /models`, with an auth-specific fix on 401/403), MCP server startup, and scanner availability; each failing check prints the likely cause and the concrete fix, and `nexvora doctor` exits 1 when any check fails so it can gate scripts (warnings, e.g. a missing optional scanner, do not fail it). 14 new selftests, covering the malformed-config and missing-credential cases (465 total).

- Detached background runs (fixes #83). `nexvora run --detach "<task>"` starts a session in the background and returns its id at once; `nexvora runs list / logs <id> / attach <id> / stop <id>` manage it. A run keeps its report (`status`, stop reason, steps, token usage, summary) in `.nexvora/runs/<id>/run.json` and the same event stream the REPL shows in `log.txt`, and writes the standard session as `run-<id>` (resumable with `--resume run-<id>`), so attaching later shows the full history and stop reason. Detached runs auto-approve shell commands (nobody is at the terminal to ask) and `ask_user` takes its no-user fallback; `runs stop` signals the worker's whole process group, and a run whose worker died without a report is listed as `error` instead of `running` forever. 12 new selftests drive the full lifecycle with the scripted provider, including the real child subprocess's provider-error path (511 total).

- Session picker in the REPL (fixes #38). Bare `/sessions` lists saved sessions with name, last-updated time, message count and model used (newest first; corrupt files skipped); `/sessions search <query>` still searches message text. `/resume <name>` now asks for confirmation before replacing a live conversation whose changes are not in that session's saved copy, and resuming restores the session's checkpoint stacks wholesale so `/undo` cannot reach into the previous session's files. 8 new selftests (451 total).

- Auto-memory (fixes #50). The agent can save a distilled project fact with the `remember` tool to `.nexvora/memory.md` (plain Markdown the user can read, edit or delete, with the source session recorded); stored facts load into context in later sessions, `/memory` lists them with their origin, and secret-looking facts are refused by a denylist plus the secret redactor. 6 new selftests.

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

- Shell completions for bash and zsh (fixes #45). `nexvora completions
  bash|zsh` prints an installable script completing subcommands, flags,
  provider names and saved session names (`--resume`, `sessions
  export`); the flag lists are derived from the live argument parsers,
  so a flag added in code shows up in the scripts without a second
  edit. Both scripts complete `hukix` and `nexvora`. 7 new selftests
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
  in `.nexvora.json` or `--allow-shell-env NAME`. New `--no-network`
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
  (`~/.nexvora/NEXVORA.md`, or `AGENTS.md` / `CLAUDE.md`) loads for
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
  `NEXVORA_CONTEXT_BUDGET` to override. `NEXVORA_DEBUG=1` prints the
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
  #138). The `nexvora.provider` setting enum was missing moonshot, groq,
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
  `.nexvora/skills/` — and are exercised by selftests; the README links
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
  timeout (default 60s, set `timeout` per server in `.nexvora.json`);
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
