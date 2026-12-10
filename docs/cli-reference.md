# CLI reference

## Usage

```bash
nexvora                                       # interactive session
nexvora "build a landing page for a bakery"   # one-shot: plan → scaffold → build → scan
nexvora --plan "redesign the checkout flow"   # plan mode: read-only, no writes
nexvora --no-network "fix the failing tests"  # shell/web tools cannot reach the network
nexvora --resume my-session                   # pick a saved session back up
nexvora --rewind [id]                         # list conversation checkpoints, or rewind messages + files to one and fork
nexvora --json "add a login form"             # one-shot with JSON output (below)
nexvora --output-format json "add a login form"        # same as --json
nexvora --output-format stream-json "add a login form" # one-shot, NDJSON events (below)
nexvora --review [base]                       # review the current diff and exit
nexvora --review 123 --post                   # review PR #123 and post the review as a comment
nexvora --automate "check PRs every 15m"      # design + save an automation
nexvora --run-automations                     # run every due automation once (for cron)
nexvora run --detach "refactor the auth module" # start a task in the background and return its run id (see below)
nexvora runs list                             # list detached background runs (logs / attach / stop)
nexvora config validate                       # check .nexvora.json without starting a session
nexvora doctor                                  # run the setup checkup without starting a session (see below)
nexvora sessions export my-session            # render a saved session as Markdown (see below)
nexvora completions bash                      # print a bash completion script (zsh and fish also available)
nexvora mcp login remote                      # OAuth login for a remote MCP server (nexvora mcp logout remote removes the token)
nexvora sessions search bakery menu           # search saved sessions by message text (see below)
```

Run `nexvora --help` for the same flag list from the shell. This
reference is checked against the code by the selftest
(`TestCliReferenceSync`): a flag, REPL command, config key or
environment variable that exists in `nexvora.py` but not here fails
the suite.

## Command-line flags

Positional argument: `prompt` — the one-shot task. Omit it for an
interactive session.

| Flag | Argument | Default | Effect |
|------|----------|---------|--------|
| `--help` | — | — | Print the argparse help text and exit 0. |
| `--output-format` | `text`, `json` or `stream-json` | `text` | One-shot output format. `text` is the human-readable output (unchanged). `json` prints a single JSON result object at exit; `stream-json` prints NDJSON events as they happen (see Headless output formats). Non-text formats need a one-shot prompt — without one they are a usage error (exit 2). |
| `--json` | — | off | Alias for `--output-format json`. Combining it with `--output-format text` or `--output-format stream-json` is a usage error (exit 2); `--json --output-format json` is fine. |
| `--provider` | one of `anthropic`, `openai`, `openai-compatible`, `compatible`, `gemini`, `moonshot`, `groq`, `openrouter`, `mistral`, `ollama`, `lmstudio`, `llamacpp`, `vllm` | auto-detected from the API keys present | Select the model provider. Overrides the `provider` config key and `NEXVORA_PROVIDER`. |
| `--model` | model name | provider default (see docs/providers.md) | Select the model. Overrides the `model` config key and `NEXVORA_MODEL`. |
| `--small-model` | model name | the main model | Cheap model for compaction summaries and sub-agent turns (see docs/providers.md). Overrides the `small_model` config key and `NEXVORA_SMALL_MODEL`. |
| `--cwd` | path | `.` (current directory) | Project root the agent works in. Also accepted by `nexvora config validate`. |
| `--yes` | — | off | Auto-approve shell commands instead of asking. Same effect as `auto_yes: true` in `.nexvora.json`. |
| `--no-network` | — | off | Block outbound network access for shell commands, hooks and the web tools (`read_url`, `web_search`, `site_info`, `make_audio` are refused; remote MCP servers are skipped). Shell commands run in a fresh network namespace (`unshare -n`, falling back to `unshare -rn`) on Linux or under a `sandbox-exec` profile denying network operations on macOS; where neither works (e.g. Windows, or Linux without usable unshare) shell commands are **refused** rather than run online. The model provider call itself is not blocked — pair with a local preset (Ollama, LM Studio, llama.cpp, vLLM) for a fully offline run. Same effect as `no_network: true` in `.nexvora.json`. |
| `--allow-shell-env` | environment variable `NAME` | — | Let child processes (shell commands, hooks, …) see the named environment variable even though its name looks secret. Repeatable; adds to `shell_env_allowlist` in `.nexvora.json`. By default, secret-looking variables (names containing a `KEY` / `TOKEN` / `SECRET` / `PASSWORD` / … word, plus known names like `DATABASE_URL`) are scrubbed from every child process environment. |
| `--plan` | — | off | Start in plan mode: read-only until you approve a plan. |
| `--resume` | session name | `last` when resuming | Resume a saved session by name. Mutually exclusive with `--continue`. |
| `--continue` | — | off | Resume the most recent session for this project directory. Mutually exclusive with `--resume`. |
| `--rewind` | optional checkpoint `ID` | — | List conversation checkpoints in the saved session (`--resume NAME` picks another, default `last`); with an `ID`, restore messages and files to that checkpoint, save the result as a new fork session, and exit. |
| `--max-steps` | integer | `40` | Max model/tool steps per turn, counting sub-agents spawned during the turn and their descendants. Overrides the `max_steps` config key. |
| `--max-sub-agent-depth` | integer 0-10 | `2` | How deep sub-agents may nest below the main agent: `2` lets a sub-agent spawn its own sub-agent (a three-level delegation counting the main agent), `1` is the old single level, `0` disables spawning. At the cap, `spawn_agent` returns a clear depth-cap error to the parent instead of recursing. Overrides the `max_sub_agent_depth` config key. |
| `--max-budget-usd` | number (USD) | none | Hard spending cap for the session: the run stops cleanly with outcome `budget_cap` (exit 3) when estimated spend reaches it. Overrides the `max_budget_usd` config key. |
| `--session-token-budget` | positive integer (tokens) | none | Hard cap on cumulative session input+output tokens: the user is warned at the warn threshold (default 80%, shown in the per-turn tokens line) and the run stops cleanly with outcome `token_limit` (exit 3) when usage reaches the budget; the saved session stays resumable. Overrides the `session_token_budget` config key. |
| `--token-budget-warn-threshold` | number, greater than 0 and less than 1 | `0.8` | Fraction of the session token budget at which to warn. Overrides the `token_budget_warn_threshold` config key. |
| `--shell-timeout` | integer (seconds) | `300` | Shell command timeout in seconds. Overrides the `shell_timeout` config key. |
| `--scanner` | path | auto-detected | Path to `loophalt.py` for the built-in security scan. Overrides `LOOPHALT_SCANNER`. |
| `--system-prompt` | `TEXT` | built-in prompt | Replace the built-in system prompt with `TEXT` (project memory, skills and any appended prompt still follow it). Mutually exclusive with `--system-prompt-file`. |
| `--system-prompt-file` | `PATH` | — | Replace the built-in system prompt with the contents of `PATH`. Mutually exclusive with `--system-prompt`. |
| `--append-system-prompt` | `TEXT` | — | Append `TEXT` after the project memory file and skills catalogue. Mutually exclusive with `--append-system-prompt-file`. |
| `--append-system-prompt-file` | `PATH` | — | Append the contents of `PATH` after the project memory file and skills catalogue. Mutually exclusive with `--append-system-prompt`. |
| `--allowed-tools` | comma-separated tool names | all tools | Expose only these tools to the model (sub-agents included). Unknown names are rejected with exit 2. |
| `--disallowed-tools` | comma-separated tool names | none | Remove these tools from the full set. MCP tools are named by their full name, e.g. `mcp__docs__search`. Unknown names are rejected with exit 2. |
| `--review` | optional base ref, PR number, or PR URL | working-tree diff | Review the current diff (optionally against a base ref, e.g. `--review main`) or a pull request by number or URL for the current repo (e.g. `--review 123`), reviewing the PR's diff against its base, and exit. |
| `--post` | — | off | With `--review <PR number\|URL>`, publish the review as a PR comment after showing it locally. Without a PR target it is a usage error; without this flag nothing is written to GitHub. Posting needs `GITHUB_TOKEN` (or `GH_TOKEN`). |
| `--automate` | `INSTRUCTION` | — | Design one automation from a plain instruction using the model, save it, print the spec and exit. |
| `--run-automations` | — | off | Run every due automation once (meant for cron / Task Scheduler) and exit. |
| `--debug-file` | `PATH` | — | Append timestamped debug logs (provider requests/responses, retries, tool calls, compaction) to `PATH`; secrets are redacted. |
| `--verbose` | — | off | Write debug events to stderr (see `--debug-file`). |
| `--version` | — | — | Print `nexvora <version>` and exit 0. |

## Subcommands

| Subcommand | Flags | Effect |
|------------|-------|--------|
| `nexvora config validate` | `--cwd PATH` (default `.`) | Validate `<cwd>/.nexvora.json` without starting a session. Exit 0 when the config is valid (or no config file exists — defaults are valid); exit 2 when validation errors are found. Unknown keys warn but do not fail. |
| `nexvora doctor` | `--cwd PATH` (default `.`) | Run the setup checkup without starting a session (see Doctor below). Exit 0 when every check passes (warnings allowed); exit 1 when any check fails, so it can gate scripts. |
| `nexvora run <task...>` | `--detach`, `--cwd PATH` (default `.`) | Run one task: in the foreground exactly like a bare one-shot prompt, or detached in the background with `--detach` (see Detached background runs below). Exit 2 when no provider can be built. |
| `nexvora runs list` | `--cwd PATH` (default `.`) | List detached background runs, newest first, with status, start time and task. |
| `nexvora runs logs <id>` | `--cwd PATH` (default `.`), `--tail` `N` | Print a run's log — the same events the REPL shows. `--tail` `N` prints only the last `N` lines. Exit 2 for an unknown run id. |
| `nexvora runs attach <id>` | `--cwd PATH` (default `.`) | Print a run's log and follow it until the run finishes, then print the stop reason and the session name. Ctrl-C stops following; the run keeps going. Exit 2 for an unknown run id. |
| `nexvora runs stop <id>` | `--cwd PATH` (default `.`) | Stop a running detached run (signals its whole process group). Stopping a finished run just reports its status. Exit 2 for an unknown run id. |
| `nexvora sessions export [name]` | `--output PATH` | Render a saved session (default `last`) as a Markdown transcript to stdout, or to `PATH` with `--output`. Exit 2 when no such saved session exists. See Session export below. |
| `nexvora completions <shell>` | — | Print an installable completion script for `bash`, `zsh` or `fish` (exit 2 for any other shell). It completes subcommands, flags, provider names (`--provider`) and saved session names (`--resume`, `sessions export`), reading session names from `~/.nexvora/sessions` at completion time; it completes both `hukix` and `nexvora`. Install with `eval "$(nexvora completions bash)"` (bash), after `compinit` (zsh — or save the output as `_nexvora` on `$fpath`), or `nexvora completions fish | source` (fish — or save it to `~/.config/fish/completions/nexvora.fish`). |
| `nexvora mcp login <server>` | `--cwd PATH` (default `.`), `--no-browser` | Run the OAuth authorisation-code flow (PKCE) for a remote MCP server whose `.nexvora.json` entry has an `oauth` block (`client_id`, `authorization_url`, `token_url`, optional `scope`, `client_secret_env`, `redirect_port`). Opens the authorisation page in the browser (`--no-browser` prints the URL instead) and waits on a loopback redirect. The token is stored in `~/.nexvora/credentials.json` (mode 0600, never in project config) and sent as a Bearer header; a 401 triggers one refresh attempt, then a clear "run `nexvora mcp login <server>` again" error. Exit 0 on success, 1 when login fails, 2 for an unknown server or missing `oauth` config. |
| `nexvora mcp logout <server>` | `--cwd PATH` (default `.`) | Remove the stored OAuth token for a remote MCP server. Exit 0 whether or not a token was stored. |
| `nexvora sessions search <query...>` | `--limit N` (default 20) | Search message text across saved sessions (case-insensitive; every query word must appear in a session). Prints matching session names with context snippets and the `--resume` command that reopens each one. See Session search below. |

## REPL commands

Typed inside an interactive session. `/help` lists them in the
session itself.

| Command | Effect |
|---------|--------|
| `/help` | List all REPL commands with one-line descriptions. |
| `/doctor` | Run the setup checkup (same checks as `nexvora doctor` below). |
| `/clear` | Forget the conversation (memory file and skills re-applied). |
| `/model [name]` | Show the current model (with a local preset — `ollama`, `lmstudio`, `llamacpp`, `vllm` — also list the models the runtime reports from `GET /models`), or switch to a named model. |
| `/plan` | Toggle plan mode (read-only until a plan is approved). |
| `/undo` | Revert the last file change. |
| `/diff` | Show everything this session has changed (unified diff per file, with added/removed line counts). |
| `/rewind [id]` | List conversation checkpoints, or rewind messages and files to one. |
| `/compact [focus]` | Summarise old context into a short summary. |
| `/skills` | List project skills. |
| `/agents` | List sub-agent definitions (`.hukix/agents/*.md`, user-level `~/.hukix/agents/*.md`; legacy `.nexvora/agents/` also works) with their tool restrictions and source. |
| `/memory` | List auto-memory facts (`.nexvora/memory.md`) and their origin. |
| `/init` | Scan the project (layout, stack signals, test/build commands, conventions found in existing config) and draft a starter memory file. Shows the draft and writes `NEXVORA.md` only after confirmation; when a memory file already exists, proposes additions to it instead of overwriting. See Project memory and `/init` below. |
| `/scan [path]` | Run the Loophalt security scan on a path. |
| `/save [name]` | Save the session (default name: `last`). |
| `/resume [name]` | Resume a saved session (default name: `last`). If the live conversation has changes that are not in that session's saved copy, `/resume` asks for confirmation before replacing it. Resuming restores the session's checkpoint stacks, so `/undo` cannot reach into the previous session's files. |
| `/export [name]` | Export a session transcript to Markdown (`<name>.md` in the project root; default exports the live session as `last.md`). |
| `/sessions` | List saved sessions with name, last-updated time, message count and model used. |
| `/sessions search <query>` | Search saved sessions by message text; results name the `/resume` command that reopens each match. |
| `/exit` | Save the session and quit (also `/quit`). |

## Configuration file (`.nexvora.json`)

Read from the project root (`--cwd`). Unknown keys warn; malformed
values are an error (exit 2) before any provider startup. Check a
file with `nexvora config validate`.

| Key | Type | Default | Effect |
|-----|------|---------|--------|
| `provider` | string, one of the `--provider` choices | auto-detected from the API keys present | Model provider for the project. The `--provider` flag overrides it. |
| `model` | non-empty string | provider default | Model name for the project. The `--model` flag overrides it. |
| `small_model` | non-empty string | the main model | Cheap model for compaction summaries and sub-agent turns. The `--small-model` flag overrides it. |
| `max_steps` | positive integer | `40` | Max model/tool steps per turn, counting sub-agents spawned during the turn and their descendants. The `--max-steps` flag overrides it. |
| `max_sub_agent_depth` | integer 0-10 | `2` | How deep sub-agents may nest below the main agent (`1` = single level, `0` = no spawning). Depth is shown in sub-agent log lines, and steps/tokens/spend roll up from descendants into the parent's totals and budgets. The `--max-sub-agent-depth` flag overrides it. |
| `max_budget_usd` | positive number (USD) | none | Hard spending cap for the session, priced from the session's token usage. The `--max-budget-usd` flag overrides it. |
| `session_token_budget` | positive integer (tokens) | none | Hard cap on cumulative session input+output tokens (restored on resume, so a resumed session keeps counting against it). The `--session-token-budget` flag overrides it. |
| `token_budget_warn_threshold` | number, greater than 0 and less than 1 | `0.8` | Fraction of `session_token_budget` at which the user is warned. The `--token-budget-warn-threshold` flag overrides it. |
| `shell_timeout` | positive integer (seconds) | `300` | Shell command timeout in seconds. The `--shell-timeout` flag overrides it. |
| `max_tool_output_chars` | positive integer | `8000` | Max characters of a tool result kept in the transcript; longer output is spilled to a file and only its head and tail reach the model. |
| `auto_yes` | boolean | `false` | Auto-approve shell commands. The `--yes` flag has the same effect. |
| `allow_shell` | array of non-empty strings | `[]` | Shell command prefixes that are pre-approved without asking. |
| `shell_env_allowlist` | array of environment variable names | `[]` | Exact variable names child processes may see even though they look secret (see `--allow-shell-env`). Everything secret-looking that is not listed is scrubbed. |
| `no_network` | boolean | `false` | Block outbound network access for shell commands, hooks and web tools (see `--no-network` for exactly what is and is not blocked). |
| `hooks` | object mapping hook names to non-empty command strings | `{}` | Commands run at agent lifecycle hook points. |
| `mcp_servers` | object mapping server names to server objects (`command`: non-empty array of strings, `env`: object of string values, `timeout`: positive number; remote servers use `url`, `transport`, `headers` and an optional `oauth` block — see `nexvora mcp login`) | `{}` | MCP servers to connect to at startup. |
| `require_prior_read` | boolean | `true` | Require a file to be read before it can be edited. |

## Environment variables

The code reads `NEXVORA_*` names (the agent's internal name), not
`HUKIX_*` — there are no `HUKIX_*` variables. Provider API keys are
also listed per provider in docs/providers.md.

| Variable | Default | Effect |
|----------|---------|--------|
| `NEXVORA_PROVIDER` | auto-detected | Provider to use when neither `--provider` nor the `provider` config key is set. |
| `LOOPHALT_AGENT_PROVIDER` | — | Fallback provider name, used when `NEXVORA_PROVIDER` is unset. |
| `NEXVORA_MODEL` | provider default | Model name override when neither `--model` nor the `model` config key is set. |
| `LOOPHALT_AGENT_MODEL` | — | Fallback model name, used when `NEXVORA_MODEL` is unset. |
| `NEXVORA_SMALL_MODEL` | the main model | Cheap model for compaction summaries and sub-agent turns when neither `--small-model` nor the `small_model` config key is set. |
| `LOOPHALT_AGENT_SMALL_MODEL` | — | Fallback small-model name, used when `NEXVORA_SMALL_MODEL` is unset. |
| `NEXVORA_CONTEXT_BUDGET` | `150000` (or the provider's own budget) | Token budget the context guard enforces; a positive integer overrides the default. |
| `NEXVORA_CREDENTIALS_FILE` | `~/.nexvora/credentials.json` | Where MCP OAuth tokens are stored (see `nexvora mcp login`). |
| `NEXVORA_DEBUG` | unset | When set, retry and debug diagnostics are also written to stderr. |
| `LOOPHALT_SCANNER` | auto-detected | Path to `loophalt.py`; the `--scanner` flag overrides it. |
| `REELFORGE_PATH` | auto-detected | Path to `reelforge.py` for the video tool. |
| `YEP_API_KEY` | — | API key for the web-search tool (free key: platform.yep.com). Without it (and without a connected Yep account) `web_search` falls back to keyless DuckDuckGo Lite. |
| `NEXVORA_DDG_LITE_URL` | `https://lite.duckduckgo.com/lite/` | Override the DuckDuckGo Lite endpoint used by the `web_search` fallback (test hook for a local fake endpoint). |
| `ANTHROPIC_API_KEY` | — | API key for the `anthropic` provider. |
| `OPENAI_API_KEY` | — | API key for the `openai`, `openai-compatible` and `compatible` providers. |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Base URL for OpenAI-compatible endpoints (OpenRouter, NVIDIA NIM, LM Studio, …). With a local preset it overrides the preset's default base URL (the per-preset variable below overrides it). |
| `GEMINI_API_KEY` | — | API key for the `gemini` provider. |
| `GOOGLE_API_KEY` | — | Alternative API key for the `gemini` provider. |
| `MOONSHOT_API_KEY` | — | API key for the `moonshot` provider. |
| `GROQ_API_KEY` | — | API key for the `groq` provider. |
| `OPENROUTER_API_KEY` | — | API key for the `openrouter` provider. |
| `MISTRAL_API_KEY` | — | API key for the `mistral` provider. |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Base URL of the local Ollama server for the `ollama` preset (no API key needed). |
| `LMSTUDIO_BASE_URL` | `http://localhost:1234/v1` | Base URL of the LM Studio server for the `lmstudio` preset (no API key needed). |
| `LLAMACPP_BASE_URL` | `http://localhost:8080/v1` | Base URL of the llama.cpp server for the `llamacpp` preset (no API key needed). |
| `VLLM_BASE_URL` | `http://localhost:8000/v1` | Base URL of the vLLM server for the `vllm` preset (no API key needed). |

## Project memory and `/init`

The project memory file (`NEXVORA.md`, or `AGENTS.md` / `CLAUDE.md`
— the first found wins) is loaded into every session, so it is the
place for standing instructions: stack, commands, conventions,
gotchas. `/init` drafts one for a project that does not have one
yet. It scans the project — top-level layout, stack signals from
manifests (`pyproject.toml`, `package.json`, `Cargo.toml`,
`go.mod`, …), the test/build/lint commands those manifests and CI
workflows actually declare, and conventions found in existing
config (ruff/black/mypy sections, `.editorconfig`) — and shows a
concise draft containing only facts the scan verified on disk.

`/init` never writes without confirmation, not even under `--yes`:
the memory file is standing instructions to every future session,
so the draft is shown and a `y` is required. When a memory file
already exists, `/init` never overwrites it; it proposes an
additions block containing only the scan facts the file does not
already state, and appends it on confirmation. Run `/init` again
after the project changes shape to pick up new commands or layout.

## Session export

`nexvora sessions export <name>` renders a saved session as a clean
Markdown transcript instead of the raw session JSON: a header (date,
provider, model, project, token usage), then user turns, assistant
text, tool calls with their arguments, and tool results. Long tool
results and arguments are truncated with a note saying how much was
cut. Secrets are redacted with the same redactor the debug log uses
(environment values whose names look secret, plus `Authorization` /
`Bearer` values), and untrusted-content markers are stripped the
same way the terminal display strips them.

- `nexvora sessions export [name]` — session name, default `last`.
  Prints the transcript to stdout; exit 2 when no such saved session
  exists.
- `--output PATH` — write the transcript to `PATH` instead of
  stdout.
- `/export [name]` in the REPL — writes `<name>.md` into the project
  root and prints the path. With no name it exports the current live
  session as `last.md`; with a name it exports that saved session.

Sessions saved before provider/model/usage were recorded export with
`unknown` / `not recorded` header fields. Token totals are reported
as recorded; the header also shows the estimated session spend in USD
when the session recorded one (priced from the token usage), and
`not recorded` for sessions saved before that.

## Session search

`nexvora sessions search <query...>` searches message text across all
saved sessions, locally — no index is built or kept. Matching is
case-insensitive, and a multi-word query is an AND: every word must
appear somewhere in a session's messages. Sessions are scanned
newest first and the scan stops once `--limit` matches (default 20)
are collected, so it stays fast with hundreds of saved sessions;
corrupt session files are skipped. Each match prints the session
name, up to three one-line context snippets (secrets redacted, as in
session export), and the `/resume <name>` / `nexvora --resume <name>`
command that reopens it. Exit 0 whether or not anything matched.
`/sessions search <query>` is the REPL equivalent; bare `/sessions`
lists every saved session with its last-updated time, message count
and model instead of searching.

## Doctor

`nexvora doctor` (or `/doctor` inside a session) turns setup problems
into a checklist with fixes, without starting a session:

- **Config** — `.nexvora.json` parses and its values validate
  (malformed JSON or an invalid value fails with the same errors as
  `nexvora config validate`).
- **Provider credential** — the configured (or auto-detected)
  provider's API key is present. Only the variable name is printed,
  never the key value; local presets (`ollama`, `lmstudio`, `llamacpp`,
  `vllm`) need no key and pass.
- **Endpoint** — a minimal request to the provider (`GET /models` for
  OpenAI-compatible endpoints and local runtimes, the models list for
  Anthropic and Gemini) proves the endpoint is reachable and the
  credential is accepted. A 401/403 names the key as the likely cause;
  any other failure names the network or the endpoint URL. Skipped when
  there is no provider to check.
- **MCP servers** — every configured server starts (a server that fails
  to start fails the check with its startup error). In a session the
  check reports on the servers connected at startup instead of starting
  a second set.
- **Scanner** — the Loophalt scanner is found (`--scanner`,
  `LOOPHALT_SCANNER`, a bundled `loophalt.py`, or `loophalt` on
  `PATH`). Missing is a warning, not a failure: scans just report it
  missing.

Each failing check prints a `fix:` line with the concrete next step.
Exit 0 when every check passes (warnings allowed); exit 1 when any
check fails, so `nexvora doctor` can gate scripts.
## Detached background runs

Long tasks (big refactors, full test-fix loops) hold the terminal
hostage. `nexvora run --detach "<task>"` starts the session in the
background and returns its run id at once; the work continues while
you do something else.

- A run lives in `.nexvora/runs/<id>/`: `run.json` is the report
  (status, `stop_reason` — the verbatim structured reason below, e.g.
  `provider_error` or `malformed_call`, never a generic `error` —
  steps, token usage, summary) and `log.txt` is
  the same event stream the REPL shows — agent text, tool notices,
  token counts — written as it happens.
- The run also writes the standard session as `run-<id>`, resumable
  with `nexvora --resume run-<id>`, so attaching later shows the full
  history and the stop reason.
- `nexvora runs list` lists runs newest first. A run whose worker died
  without writing a report (killed, crashed, reboot) is listed as
  `error` instead of `running` forever.
- `nexvora runs logs <id>` prints the log (`--tail` `N` for the last
  `N` lines). `nexvora runs attach <id>` prints the log and follows
  it until the run finishes; Ctrl-C stops following and the run keeps
  going. `nexvora runs stop <id>` signals the worker's whole process
  group; stopping a finished run just reports its status.
- Detached runs are unattended, so shell commands are auto-approved
  (the `--yes` semantics — a run that stopped to ask would wait
  forever) and `ask_user` takes its no-user fallback. Run ids look
  like `run-20261209-091500-a1b2`.

## Shell hardening: environment scrubbing and `--no-network`

Child processes do not inherit the agent's full environment.
Variables whose names look secret — a `KEY`, `TOKEN`, `SECRET`,
`PASSWORD`, `PASSWD`, `CREDENTIAL(S)`, `AUTH`, `PRIVATE`, `SESSION`,
`COOKIE` or `BEARER` word in the name (so `ANTHROPIC_API_KEY`,
`GITHUB_TOKEN` and `SSH_AUTH_SOCK` match, but `MONKEY` and `AUTHOR`
do not), plus known credential-bearing names such as `DATABASE_URL`
— are removed before spawning foreground and background shell
commands, hooks, the scanner, git, the media tools and stdio MCP
servers. A stdio MCP server's own configured `env` entries are still
applied, since you wrote those for that server. To let a command see
one specific secret anyway (for example a test suite that needs
`DATABASE_URL`), name it in `shell_env_allowlist` or pass
`--allow-shell-env DATABASE_URL`. This is name-based scrubbing: a
secret stored under an innocuous name is not detected.

`--no-network` (or `no_network: true`) goes further: shell commands
and hooks run with outbound network blocked — a fresh network
namespace via `unshare -n` (falling back to `unshare -rn`, where the
command sees uid 0 inside its user namespace) on Linux, or a
`sandbox-exec` profile denying network operations on macOS. The web
tools are refused and remote MCP servers are skipped; stdio MCP
servers get the same network block as shell commands. Where the
platform cannot block (Windows, or a Linux host without a working
unshare), shell commands are refused with an explanation instead of
running with network access. The model provider call itself is not
blocked — that is how the agent runs — so use a local provider such
as Ollama for a fully offline run.

## Conversation checkpoints

Every user turn snapshots the message state together with the file
state, and the snapshots are saved with the session. `/rewind` in the
REPL lists them and `/rewind <id>` restores messages and files to
that point. `nexvora --rewind` does the same from the shell for the
saved session (`--resume NAME` picks another one, default `last`):
it lists the checkpoints, prompts for an id when none is given,
undoes the file changes made after it, and saves the rewound state
as a new `fork-<id>-<timestamp>` session — continue from there with
`--resume fork-<id>-<timestamp>`. The original session is untouched.

## Exit codes (one-shot mode)

Exit status is part of the CLI contract: shell scripts and CI must be able
to tell success from failure without parsing output.

| Code | Outcome | Meaning |
|------|---------|---------|
| 0 | `completed` | The agent completed its turn normally. |
| 1 | `provider_error` | The provider call failed (network error, API error, or the response stream was cut off). |
| 1 | `malformed_call` | The model kept emitting tool calls with unparseable arguments after the requeries were spent. |
| 2 | — | Usage or config error (bad flag, invalid `.nexvora.json`, missing API key). |
| 3 | `step_cap` | The turn stopped after `--max-steps` without finishing. Raise `--max-steps` or split the task and retry. |
| 3 | `budget_cap` | The turn stopped because estimated spend reached `--max-budget-usd` / `max_budget_usd`. The work done so far is preserved; raise the cap or split the task and retry. |
| 3 | `token_limit` | The turn stopped because cumulative session tokens reached `--session-token-budget` / `session_token_budget` (warned first at the warn threshold, default 80%). The work done so far is preserved and the session stays resumable; raise the budget or split the task and retry. |
| 130 | `interrupted` | The user pressed Ctrl-C during the run (the usual shell convention for SIGINT). |

Interactive sessions always exit 0 on a clean `/exit` or EOF; these codes
apply to one-shot runs (a prompt given on the command line). `nexvora
doctor` exits 1 when any of its checks fails (warnings allowed), so it
can gate scripts.

## Headless output formats

`--output-format` (one-shot only for the non-text formats) selects how a
run reports itself, for scripts and CI:

- `text` (the default) — the human-readable output, exactly as without
  the flag.
- `json` — exactly one JSON object printed to stdout at exit and
  nothing else, so it is safe to parse. `--json` is an alias.
- `stream-json` — newline-delimited JSON (NDJSON): one event object per
  line on stdout, flushed as each event happens.

Using a non-text format without a prompt, or combining `--json` with
`--output-format text` / `stream-json`, is a usage error (exit 2). In
both machine formats the human-readable output (the banner, the agent's
working notes, error messages) goes to stderr, and the result object is
emitted on every path — completed, step/budget/token cap, provider error and
interrupted alike.

The `json` result object (also the final `result` event in
`stream-json`):

```json
{"outcome": "completed", "exit_code": 0, "text": "Done — added the login form.", "stop_reason": "completed", "session_id": "last", "usage": {"input": 1200, "output": 340}, "cost_usd": 0.0087, "steps": 3, "requeries": 0}
```

Every run ends with exactly one structured stop reason, from the
enumerated set `completed`, `step_cap`, `provider_error`,
`interrupted`, `malformed_call`, `budget_cap`, `token_limit`
(see the exit-code table above). `outcome` carries that reason and
`stop_reason` repeats it verbatim; `exit_code` is the matching numeric
code and `text` is the agent's final message (empty when the run failed
before producing one). `session_id` is the session name for the run
(`last` unless `--resume NAME` was given). `usage` is the turn's token
usage (`input` / `output`), `cost_usd` the estimated cost of the turn
in USD (0.0 when nothing was spent), `steps` the number of provider
calls made this turn, and `requeries` how many malformed-call
requeries were spent. In plain (non-JSON) one-shot mode a
non-completed run's stderr message also names the reason verbatim,
e.g. `(stop_reason: step_cap)`. Automation run history and log lines
and detached run records carry the same verbatim `stop_reason`
alongside their separate `status` field.

`stream-json` events, in order:

```json
{"type": "turn_start", "session_id": "last", "provider": "anthropic", "model": "claude-sonnet-4-5"}
{"type": "tool_call", "name": "read_file", "args": {"path": "app.py"}, "id": "toolu_1"}
{"type": "tool_result", "name": "read_file", "id": "toolu_1", "content": "..."}
{"type": "result", "outcome": "completed", "exit_code": 0, "text": "Done.", "stop_reason": "completed", "session_id": "last", "usage": {"input": 1200, "output": 340}, "cost_usd": 0.0087, "steps": 2, "requeries": 0}
```

`turn_start` fires before the first provider call and never carries the
prompt text. Every tool call — malformed ones included, with an extra
`args_error` field on the `tool_call` event — is followed by its
`tool_result` (the same redacted, size-bounded content sent back to the
model). The stream always ends with exactly one `result` event carrying
the fields above, including on provider error and interruption.
