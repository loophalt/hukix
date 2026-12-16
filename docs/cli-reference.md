# CLI reference

## Usage

```bash
hukix                                       # interactive session
hukix "build a landing page for a bakery"   # one-shot: plan → scaffold → build → scan
hukix --plan "redesign the checkout flow"   # plan mode: read-only, no writes
hukix --dry-run "rename the auth module"    # dry-run: preview plan + diffs, write nothing
hukix --no-network "fix the failing tests"  # shell/web tools cannot reach the network
hukix --resume my-session                   # pick a saved session back up
hukix --rewind [id]                         # list conversation checkpoints, or rewind messages + files to one and fork
hukix --json "add a login form"             # one-shot with JSON output (below)
hukix --output-format json "add a login form"        # same as --json
hukix --output-format stream-json "add a login form" # one-shot, NDJSON events (below)
hukix --review [base]                       # review the current diff and exit
hukix --review 123 --post                   # review PR #123 and post the review as a comment
hukix --automate "check PRs every 15m"      # design + save an automation
hukix --run-automations                     # run every due automation once (for cron)
hukix run --detach "refactor the auth module" # start a task in the background and return its run id (see below)
hukix runs list                             # list detached background runs (logs / attach / stop)
hukix config validate                       # check every config layer without starting a session
hukix config show                           # print the effective config with each value's source layer
hukix doctor                                  # run the setup checkup without starting a session (see below)
hukix dream                                   # build the nightly repo improvement list (see below)
hukix wiki [build|ask|status]               # generate the repo wiki: overview + one page per top-level module under .hukix/wiki/ (ask takes a question; see below)
hukix sessions export my-session            # render a saved session as Markdown (see below)
hukix completions bash                      # print a bash completion script (zsh and fish also available)
hukix mcp login remote                      # OAuth login for a remote MCP server (hukix mcp logout remote removes the token)
hukix trust                                 # show whether this folder is trusted (allow / revoke to change it)
hukix mcp add docs -- npx -y some-mcp-server # add a stdio MCP server to .mcp.json (list / get / remove manage entries)
hukix mcp list                              # list configured MCP servers and where each is defined
hukix plugins validate ./my-plugin          # check a plugin bundle folder (hukix plugins list shows installed plugins)
hukix sessions search bakery menu           # search saved sessions by message text (see below)
hukix sessions rename draft final           # rename a saved session (refuses an existing name; see below)
hukix sessions delete old-run               # delete one saved session (see below)
hukix skills install https://github.com/me/my-skills  # clone a skill pack into ~/.hukix/skills/ (--project for this project)
hukix skills list                           # list installed skill packs and their source URLs (update / remove manage them)
hukix diary                                 # list the error diary (issue #362; see below)
hukix diary weekly                          # weekly review: promote recurring lessons to auto-memory
```

Run `hukix --help` for the same flag list from the shell. This
reference is checked against the code by the selftest
(`TestCliReferenceSync`): a flag, REPL command, config key or
environment variable that exists in `hukix.py` but not here fails
the suite.

## Command-line flags

Positional argument: `prompt` — the one-shot task. Omit it for an
interactive session.

| Flag | Argument | Default | Effect |
|------|----------|---------|--------|
| `--help` | — | — | Print the argparse help text and exit 0. |
| `--output-format` | `text`, `json` or `stream-json` | `text` | One-shot output format. `text` is the human-readable output (unchanged). `json` prints a single JSON result object at exit; `stream-json` prints NDJSON events as they happen (see Headless output formats). Non-text formats need a one-shot prompt — without one they are a usage error (exit 2). |
| `--json` | — | off | Alias for `--output-format json`. Combining it with `--output-format text` or `--output-format stream-json` is a usage error (exit 2); `--json --output-format json` is fine. |
| `--provider` | one of `anthropic`, `openai`, `openai-compatible`, `compatible`, `gemini`, `moonshot`, `groq`, `openrouter`, `mistral`, `deepseek`, `cerebras`, `fireworks`, `iteracompute`, `ollama`, `lmstudio`, `llamacpp`, `vllm` | auto-detected from the API keys present | Select the model provider. Overrides the `provider` config key and `HUKIX_PROVIDER`. |
| `--model` | model name | provider default (see docs/providers.md) | Select the model. Overrides the `model` config key and `HUKIX_MODEL`. |
| `--small-model` | model name | the main model | Cheap model for compaction summaries and sub-agent turns (see docs/providers.md). Overrides the `small_model` config key and `HUKIX_SMALL_MODEL`. |
| `--cwd` | path | `.` (current directory) | Project root the agent works in. Also accepted by `hukix config validate` and `hukix config show`. |
| `--yes` | — | off | Auto-approve shell commands instead of asking. Same effect as `auto_yes: true` in `.hukix.json`. |
| `--no-network` | — | off | Block outbound network access for shell commands, hooks and the web tools (`read_url`, `web_search`, `site_info`, `make_audio` are refused; remote MCP servers are skipped). Shell commands run in a fresh network namespace (`unshare -n`, falling back to `unshare -rn`) on Linux or under a `sandbox-exec` profile denying network operations on macOS; where neither works (e.g. Windows, or Linux without usable unshare) shell commands are **refused** rather than run online. The model provider call itself is not blocked — pair with a local preset (Ollama, LM Studio, llama.cpp, vLLM) for a fully offline run. Same effect as `no_network: true` in `.hukix.json`. |
| `--allow-shell-env` | environment variable `NAME` | — | Let child processes (shell commands, hooks, …) see the named environment variable even though its name looks secret. Repeatable; adds to `shell_env_allowlist` in `.hukix.json`. By default, secret-looking variables (names containing a `KEY` / `TOKEN` / `SECRET` / `PASSWORD` / … word, plus known names like `DATABASE_URL`) are scrubbed from every child process environment. |
| `--plan` | — | off | Start in plan mode: read-only until you approve a plan. |
| `--dry-run` | — | off | Dry-run mode: every mutating tool call is previewed (unified diff for writes/edits/deletes, a would-run line for shell/scaffold/spawn/MCP) and nothing is written or executed; reads still work, tool hooks do not run. Toggle in the REPL with `/dry-run`. |
| `--resume` | session name | `last` when resuming | Resume a saved session by name. Mutually exclusive with `--continue`. |
| `--continue` | — | off | Resume the most recent session for this project directory. Mutually exclusive with `--resume`. |
| `--rewind` | optional checkpoint `ID` | — | List conversation checkpoints in the saved session (`--resume NAME` picks another, default `last`); with an `ID`, restore messages and files to that checkpoint, save the result as a new fork session, and exit. |
| `--max-steps` | integer | `40` | Max model/tool steps per turn, counting sub-agents spawned during the turn and their descendants. Overrides the `max_steps` config key. |
| `--max-sub-agent-depth` | integer 0-10 | `2` | How deep sub-agents may nest below the main agent: `2` lets a sub-agent spawn its own sub-agent (a three-level delegation counting the main agent), `1` is the old single level, `0` disables spawning. At the cap, `spawn_agent` returns a clear depth-cap error to the parent instead of recursing. Overrides the `max_sub_agent_depth` config key. |
| `--max-budget-usd` | number (USD) | none | Hard spending cap for the session: the run stops cleanly with outcome `budget_cap` (exit 3) when estimated spend reaches it. Overrides the `max_budget_usd` config key. |
| `--session-token-budget` | positive integer (tokens) | none | Hard cap on cumulative session input+output tokens: the user is warned at the warn threshold (default 80%, shown in the per-turn tokens line) and the run stops cleanly with outcome `token_limit` (exit 3) when usage reaches the budget; the saved session stays resumable. Overrides the `session_token_budget` config key. |
| `--task-token-budget` | positive integer (tokens) | none | Hard cap on input+output tokens for each single task (one turn, sub-agents included), reset for every new task: warned at the warn threshold (default 80%) and the task stops cleanly with outcome `token_limit` (exit 3) when its usage reaches the budget; the session stays usable for the next task. Overrides the `task_token_budget` config key. |
| `--task-budget-usd` | number (USD) | none | Hard spending cap for each single task (one turn, sub-agents included), reset for every new task: the task stops cleanly with outcome `budget_cap` (exit 3) when its estimated spend reaches it. Overrides the `task_budget_usd` config key. |
| `--token-budget-warn-threshold` | number, greater than 0 and less than 1 | `0.8` | Fraction of the session / task token budget at which to warn. Overrides the `token_budget_warn_threshold` config key. |
| `--text-tool-calls` | — | off | The model has no native function calling: tools are presented in the system prompt as a documented text protocol (one fenced `tool_call` JSON block per call) and calls are parsed back from its replies; history and results are rendered in the same text form. Same effect as `text_tool_calls: true` in `.hukix.json` or `HUKIX_TEXT_TOOL_CALLS=1`. Native-tool models are unaffected. |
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
| `--version` | — | — | Print `hukix <version>` and exit 0. |

## Subcommands

| Subcommand | Flags | Effect |
|------------|-------|--------|
| `hukix config validate` | `--cwd PATH` (default `.`) | Validate every config layer (see Configuration file below) and a project `<cwd>/.mcp.json` (when present) without starting a session. Exit 0 when the config is valid (or no config file exists — defaults are valid); exit 2 when validation errors are found. Unknown keys warn but do not fail. |
| `hukix config show` | `--cwd PATH` (default `.`) | Print the effective config with each value's source layer annotated (`user`, `project`, `project-local` — or several, when a list or dict was merged from more than one layer). Exit 2 when any layer is invalid. |
| `hukix doctor` | `--cwd PATH` (default `.`) | Run the setup checkup without starting a session (see Doctor below). Exit 0 when every check passes (warnings allowed); exit 1 when any check fails, so it can gate scripts. |
| `hukix dream` | `--cwd PATH` (default `.`), `--path PATH` (default `.`), `--limit N` (default `10`), `--output PATH` | Build the nightly repo improvement list (Dreaming Agent, issue #361): stale TODO/FIXME/HACK/XXX markers, Python modules no test file mentions, and files over 500 lines, ranked markers first (see Dream below). Prints the Markdown report; with `--output` also writes it to `PATH`. Exit 0 on success, 2 for a bad path or limit. |
| `hukix wiki [build\|ask\|status]` | `--cwd PATH` (default `.`) | Generate the repo wiki (issue #299): index the tree, manifests, entry points and per-directory summaries, cached under `.hukix/wiki/` keyed by git HEAD, and write `.hukix/wiki/overview.md` plus `.hukix/wiki/modules/<module>.md` (one page per top-level module, with a mermaid architecture diagram from the import graph). Steering in `.hukix/wiki.json` excludes paths (`exclude` globs) and forces top-level pages (`top_level` paths). `ask <question>` answers from the index, citing real file paths (and lines for symbols); an answer with no matching source is labelled inference. `status` reports whether the cached index matches the current HEAD. Exit 0 on success, 2 for a usage error. |
| `hukix run <task...>` | `--detach`, `--cwd PATH` (default `.`) | Run one task: in the foreground exactly like a bare one-shot prompt, or detached in the background with `--detach` (see Detached background runs below). Exit 2 when no provider can be built. |
| `hukix runs list` | `--cwd PATH` (default `.`) | List detached background runs, newest first, with status, start time and task. |
| `hukix runs logs <id>` | `--cwd PATH` (default `.`), `--tail` `N` | Print a run's log — the same events the REPL shows. `--tail` `N` prints only the last `N` lines. Exit 2 for an unknown run id. |
| `hukix runs attach <id>` | `--cwd PATH` (default `.`) | Print a run's log and follow it until the run finishes, then print the stop reason and the session name. Ctrl-C stops following; the run keeps going. Exit 2 for an unknown run id. |
| `hukix runs stop <id>` | `--cwd PATH` (default `.`) | Stop a running detached run (signals its whole process group). Stopping a finished run just reports its status. Exit 2 for an unknown run id. |
| `hukix sessions export [name]` | `--output PATH` | Render a saved session (default `last`) as a Markdown transcript to stdout, or to `PATH` with `--output` (parent directories are created). Exit 2 when no such saved session exists or `PATH` cannot be written. See Session export below. |
| `hukix completions <shell>` | — | Print an installable completion script for `bash`, `zsh` or `fish` (exit 2 for any other shell). It completes subcommands, flags, provider names (`--provider`) and saved session names (`--resume`, `sessions export`), reading session names from `~/.hukix/sessions` at completion time; it completes both `hukix` and `hukix`. Install with `eval "$(hukix completions bash)"` (bash), after `compinit` (zsh — or save the output as `_hukix` on `$fpath`), or `hukix completions fish | source` (fish — or save it to `~/.config/fish/completions/hukix.fish`). |
| `hukix mcp login <server>` | `--cwd PATH` (default `.`), `--no-browser` | Run the OAuth authorisation-code flow (PKCE) for a remote MCP server whose `.hukix.json` entry has an `oauth` block (`client_id`, `authorization_url`, `token_url`, optional `scope`, `client_secret_env`, `redirect_port`). Opens the authorisation page in the browser (`--no-browser` prints the URL instead) and waits on a loopback redirect. The token is stored in `~/.hukix/credentials.json` (mode 0600, never in project config) and sent as a Bearer header; a 401 triggers one refresh attempt, then a clear "run `hukix mcp login <server>` again" error. Exit 0 on success, 1 when login fails, 2 for an unknown server or missing `oauth` config. |
| `hukix mcp logout <server>` | `--cwd PATH` (default `.`) | Remove the stored OAuth token for a remote MCP server. Exit 0 whether or not a token was stored. |
| `hukix trust [status\|allow\|revoke]` | `--cwd PATH` (default `.`) | Manage folder trust (see Folder trust below). `status` (default) shows whether the folder is trusted and what it would load; `allow` trusts it; `revoke` removes trust. Exit 0. |
| `hukix mcp add <name> -- <command...>` | `--url` `URL`, `--transport` `streamable-http`\|`sse`, `--env` `KEY=VALUE` (repeatable), `--header` `"Name: value"` (repeatable), `--timeout` `SECONDS`, `--main-config`, `--force`, `--cwd` `PATH` (default `.`) | Add an MCP server: a stdio server takes its command after `--` (e.g. `hukix mcp add docs -- npx -y some-mcp-server`), a remote server takes `--url` `URL` (with `--transport` and `--header` for its HTTP setup). `--env` sets environment variables for a stdio server; `--timeout` sets the per-call timeout in seconds. Writes to the project `.mcp.json` by default (`--main-config` writes to `.hukix.json` instead). Refuses a name that already exists unless `--force` is given (which also drops a shadowed entry for the same name from the other file). Exit 0 on success, 2 for a bad flag, a missing command, or a duplicate name. |
| `hukix mcp list` | `--json`, `--cwd` `PATH` (default `.`) | List every configured MCP server (from `.mcp.json` and `.hukix.json`, merged) with its source file and transport. `--json` prints the merged servers and their sources as JSON. Exit 0, even when nothing is configured. |
| `hukix mcp get <name>` | `--cwd` `PATH` (default `.`) | Show one MCP server's entry (as stored, with the file it came from). Exit 0 on success, 2 for an unknown server. |
| `hukix mcp remove <name>` | `--cwd` `PATH` (default `.`) | Remove an MCP server from whichever file defines it (both, when it is defined in both). Exit 0 on success, 2 for an unknown server. |
| `hukix skills install <git-url>` | `--project`, `--force`, `--name` `NAME`, `--cwd` `PATH` (default `.`) | Clone a skill pack from a git URL into `~/.hukix/skills/<pack>` (the project's `.hukix/skills/<pack>` with `--project`). The pack name is the URL's last component minus a `.git` suffix, or `--name` `NAME`. The clone must contain at least one `SKILL.md` or command file (`commands/*.md`); otherwise nothing is installed. Refuses to overwrite an existing pack unless `--force` is given. The source URL is recorded in the pack's `.hukix-pack.json`. Exit 0 on success, 2 for a bad name or URL, a failed clone, an invalid pack, or an existing pack without `--force`. See Skill packs below. |
| `hukix skills list` | `--project`, `--cwd` `PATH` (default `.`) | List installed skill packs (user-level and project; `--project` lists only this project's) with each pack's source URL and skill/command counts. Exit 0, even when nothing is installed. |
| `hukix skills update <name>` | `--project`, `--cwd` `PATH` (default `.`) | Re-pull an installed pack (`git pull --ff-only`) and re-validate that it still contains `SKILL.md` or command files. Exit 0 on success, 2 for an unknown pack, a pack that is not a git clone, or a failed pull. |
| `hukix skills remove <name>` | `--project`, `--cwd` `PATH` (default `.`) | Remove an installed pack by name from `~/.hukix/skills/` (or the project's `.hukix/skills/` with `--project`). Exit 0 on success, 2 for an unknown or invalid pack name. |
| `hukix plugins validate <path>` | — | Check a plugin bundle folder (see Plugin bundles below): manifest, and the structure of its `commands/`, `agents/`, `skills/` and `hooks/` entries. Exit 0 with a summary of the namespaced entries when valid; exit 2 listing every structural error otherwise. |
| `hukix plugins list` | `--cwd PATH` (default `.`) | List the plugins a session in this project would load — from `~/.hukix/plugins/` and `<cwd>/.hukix/plugins/`, project bundles overriding user-level ones of the same name — with version, source, description and entry counts. Exit 0, even when none are installed. |
| `hukix sessions search <query...>` | `--limit N` (default 20) | Search message text across saved sessions (case-insensitive; every query word must appear in a session). Prints matching session names with context snippets and the `--resume` command that reopens each one. See Session search below. |
| `hukix sessions delete <name>` | — | Delete exactly the named saved session's file; other sessions are untouched. Exit 2 with an error when no such session exists or the name is invalid. See Session delete and rename below. |
| `hukix sessions rename <old> <new>` | — | Rename a saved session so `--resume <new>` finds it. Exit 2 when `<old>` is missing, when `<new>` already names a session (nothing is overwritten), or when either name is invalid. See Session delete and rename below. |
| `hukix diary` / `hukix diary list` | `--cwd PATH` (default `.`) | List the error diary (`.hukix/error-diary.md`): every recorded failure with its date, category, lesson and origin. Exit 0, even when the diary is empty. See Error diary below. |
| `hukix diary add <summary...>` | `--category` `NAME` (default `general`), `--lesson` `LESSON`, `--cwd PATH` (default `.`) | Record one failure by hand (flags come before the summary words). The `log_error` tool does the same from inside a session. Exit 2 when the summary is missing or looks like a secret. |
| `hukix diary weekly` | `--no-promote`, `--cwd PATH` (default `.`) | Review the past seven days of the diary: per-category counts, recurring errors (the same category and summary at least twice), and the lesson candidates. By default the lessons are promoted into auto-memory (`.hukix/memory.md`); `--no-promote` only shows the review. Exit 0. |


## Plugin bundles

A plugin is one installable folder bundling any mix of the five
extension kinds, instead of scattering files across five directories:

```
my-plugin/
  plugin.json            manifest: {"name": "my-plugin", "version": "1.0.0",
                                    "description": "What it does"}
  commands/review.md     slash command, as in .hukix/commands/
  agents/reviewer.md     sub-agent definition, as in .hukix/agents/
  skills/checklist/SKILL.md   skill, as in .hukix/skills/
                         (a flat skills/<name>.md also works)
  hooks/hooks.json       {"PreToolUse": "python3 hooks/guard.py"}
                         — the same name-to-command mapping as the
                         "hooks" object in .hukix.json; scripts the
                         commands invoke may live beside it
  tools/wordcount.json   a custom tool the model can call (below)
```

A plugin custom tool is one JSON file per tool:

```json
{"name": "wordcount",
 "description": "Count words in a project file",
 "command": "python3 $HUKIX_PLUGIN_DIR/tools/wordcount.py",
 "parameters": {"path": {"type": "string",
                         "description": "project-relative file"}},
 "required": ["path"],
 "read_only": true,
 "timeout": 30}
```

It registers for the model as `plugin__<plugin>__<tool>` (tool names
cannot carry the `<plugin>:<name>` colon, so tools follow the MCP
`mcp__` convention) and shows up in `--allowed-tools` /
`--disallowed-tools` like any dynamic tool. The command runs in the
project root with `HUKIX_PLUGIN_DIR` and `HUKIX_PROJECT_ROOT` in its
environment; the model's arguments arrive as one JSON object on
stdin — `{"plugin": ..., "tool": ..., "arguments": {...}}` — never
interpolated into the command string, so argument values cannot
become shell syntax. Stdout is the tool result; a non-zero exit,
timeout (default and cap 120s) or spawn failure returns a
model-readable error. A tool that does not declare
`"read_only": true` is blocked in plan mode and dry-run, like an
MCP tool; project plugins (and their tools) load only in a trusted
folder.

Install by dropping the folder in the project's `.hukix/plugins/`
or in `~/.hukix/plugins/` for every project; each immediate
subfolder holding a `plugin.json` is a plugin, and a project plugin
overrides a user-level plugin with the same manifest `name` — the
same precedence the standalone loaders use. The manifest needs a
slug-like `name` (lowercase letters, digits, `-` and `_`), a
`version` string like `1.0.0` and a non-empty `description`; unknown
extra fields are ignored. Every kind folder is optional, but a
plugin must contain at least one extension.

Contained extensions register through the same loaders as their
standalone equivalents, namespaced `<plugin>:<name>` so they can
never collide with a standalone entry or another plugin's: the
command is `/my-plugin:review`, the skill loads as
`my-plugin:checklist`, the agent delegates as `my-plugin:reviewer`
(or `@my-plugin:reviewer` in the REPL). `/help`, `/skills` and
`/agents` label plugin entries `plugin <name> (project|user-level)`.
Plugin hooks run after the `.hukix.json` command for the same
event (several plugins may hook one event; a `PreToolUse` plugin
hook exiting 2 blocks the call, with the plugin named in the
reason), and their JSON event carries a `plugin` field naming the
plugin. A plugin that fails validation is skipped at session load —
startup never breaks on a broken bundle — so check a bundle before
installing it with `hukix plugins validate <folder>`, which
reports each structural error (missing or malformed manifest,
missing fields, a skill or agent without a frontmatter description,
unknown hook names, …) and exits 2, or prints the namespaced entry
summary and exits 0. `hukix plugins list` shows the installed set.

## REPL commands

Typed inside an interactive session. `/help` lists them in the
session itself.

| Command | Effect |
|---------|--------|
| `/help` | List all REPL commands with one-line descriptions. |
| `/doctor` | Run the setup checkup (same checks as `hukix doctor` below). |
| `/explain <error>` | Error Teacher mode: explain why the given error text happened (what happened, why, where it was raised when named, what to try next). Deterministic pattern matching with no model call; unrecognised errors are reported as unclassified, never guessed at. The same explanation is available to the agent as the `explain_error` tool. |
| `/mcp` | List MCP servers (from `.mcp.json` and `.hukix.json`, merged) with their connection status — connected servers show tool, resource and prompt counts. |
| `/clear` | Forget the conversation (memory file and skills re-applied). |
| `/model [name]` | Show the current model (with a local preset — `ollama`, `lmstudio`, `llamacpp`, `vllm` — also list the models the runtime reports from `GET /models`), or switch to a named model. |
| `/plan` | Toggle plan mode (read-only until a plan is approved). |
| `/undo` | Revert the last file change. |
| `/undo-task` | Revert every file change from the last task in one command (creations removed, edits/deletes restored, moves moved back). The conversation is kept, unlike `/rewind`; repeat to step back one more task. |
| `/checkpoint [label]` | Mark the current file state before risky edits, optionally named. Prints the checkpoint id and the `/restore` command that reverts to it. |
| `/checkpoints` | List manual checkpoints (id, time, label). |
| `/restore [id\|label]` | Revert every file change since a manual checkpoint in one command (creations removed, edits/deletes restored, moves moved back); the latest checkpoint by default, or the one named by id or label. The conversation is kept. Files changed outside the file tools (for example by a shell command) are not checkpointed and are not restored. |
| `/diff` | Show everything this session has changed (unified diff per file, with added/removed line counts). |
| `/friendly-review [base]` | Give a friendly, plain-language review of your local changes (uncommitted changes against HEAD, or the committed range `base...HEAD` with a base ref, e.g. `/friendly-review main`): what changed, what looks good, and what is worth a second look, with the Loophalt findings on the changed files checked against the diff. Read-only: nothing is edited and the session is untouched. Local changes only (the full name leaves a custom `/review` command of your own working); for a pull request use `hukix --review <number|URL>` from the shell. |
| `/commit [hint]` | Draft a conventional commit message from the session diff (small model when configured), show it, and — only after confirmation — stage and commit just the session-changed files. Unrelated dirty files are listed and never included. |
| `/translate <file> <python\|javascript\|rust> [--write]` | Translate a Python, JavaScript or Rust file to another of those languages with the same intent (small model when configured) and print the result. With `--write`, save it as the sibling file with the target extension; an existing file is never overwritten. |
| `/weather [path]` | Code weather: forecast risk per module (sunny/cloudy/rainy/stormy, 0–100 score) from file size, TODO/FIXME markers, longest line and branch density, riskiest first. Defaults to the project root; vendored/generated directories are skipped. |
| `/guardian [path]` | Code guardian: list sensitive files (auth, secrets, payments, key material, `.env`) under the path (default: project root) and warn about any with no `CODEOWNERS` owner — code an outsider could change without a knowledgeable reviewer being asked. Vendored/generated directories are skipped; read-only and purely local. |
| `/bisect <good-ref> <bad-ref> [path]` | Time travel: plan a `git bisect` between a known-good and a known-bad ref to find which change introduced a bug. Lists the candidate commits (oldest first, optionally scoped to a path), the expected number of bisect steps, the exact midpoint commit to test next, and the `git bisect` commands to run. Read-only: nothing is checked out. Clean errors for an unknown ref, an empty range, a good ref that is not an ancestor of the bad ref, a path outside the project, and a directory that is not a git repository. |
| `/copy [code]` | Copy the last assistant response (plain text) to the clipboard using the OSC 52 terminal escape, which also works over SSH. With `code`, copy the last fenced code block instead; if there is none, print a message and copy nothing. Your terminal must allow OSC 52 clipboard writes. |
| `/rewind [id]` | List conversation checkpoints, or rewind messages and files to one. |
| `/compact [focus]` | Summarise old context into a short summary plus a structured state block (task, files read/changed, decisions, errors, todos) merged from live agent state. |
| `/cost` | Show session token usage and estimated cost so far. |
| `/skills` | List project skills. |
| `/agents` | List sub-agent definitions (`.hukix/agents/*.md`, user-level `~/.hukix/agents/*.md`; legacy `.hukix/agents/` also works) with their tool restrictions and source. |
| `/memory` | List auto-memory facts and their origin, project scope (`.hukix/memory.md`) and user scope (`~/.hukix/memory.md`, loaded in every project). |
| `/diary [weekly\|add <category> <summary>]` | List the error diary; with `weekly`, run the weekly review and promote recurring lessons to auto-memory; with `add`, record one error under a category. |
| `/intent [edit]` | Show the project intent (`INTENT.md`, or `.hukix/INTENT.md`), loaded into the system context on session start; `edit` opens it in `$VISUAL`/`$EDITOR`, creating a template first when missing. |
| `/init` | Scan the project (layout, stack signals, test/build commands, conventions found in existing config) and draft a starter memory file. Shows the draft and writes `HUKIX.md` only after confirmation; when a memory file already exists, proposes additions to it instead of overwriting. See Project memory and `/init` below. |
| `/scan [path]` | Run the Loophalt security scan on a path. |
| `/save [name]` | Save the session (default name: `last`). |
| `/resume [name]` | Resume a saved session (default name: `last`). If the live conversation has changes that are not in that session's saved copy, `/resume` asks for confirmation before replacing it. Resuming restores the session's checkpoint stacks, so `/undo` cannot reach into the previous session's files. |
| `/export [name]` | Export a session transcript to Markdown (`<name>.md` in the project root; default exports the live session as `last.md`). |
| `/sessions` | List saved sessions with name, last-updated time, message count and model used. |
| `/sessions search <query>` | Search saved sessions by message text; results name the `/resume` command that reopens each match. |
| `/sessions delete <name>` | Delete one saved session (same as `hukix sessions delete`). |
| `/sessions rename <old> <new>` | Rename a saved session; refuses an existing `<new>` (same as `hukix sessions rename`). |
| `/mcp__<server>__<prompt> [args]` | Run a connected MCP server's prompt (listed by `/help`); arguments fill the prompt's declared arguments in order, or by `name=value`. |
| `/exit` | Save the session and quit (also `/quit`). |

## Tools

Most tools are described in the README's Tools table. The `lsp` tool
asks a Python language server about a Python file: `definition` and
`references` take a `path` plus a 1-based `line`/`character` and
return `file:line:column` locations with the source line (capped at
100); `diagnostics` takes a `path` and returns the severity, message
and position of each diagnostic the server publishes for it. The
server (`pyright-langserver --stdio` when available, else
`jedi-language-server`; override with `HUKIX_LSP_PYTHON`) starts
lazily on the first `lsp` call for the project and shuts down with
the session. With no server installed the tool returns a clear error
naming what to install instead of guessing, and a hung or crashed
server times out as a tool error rather than hanging the agent. It is
a read-only tool, so it stays available in plan mode and to the
read-only sub-agent roles.

The `git_info` tool reports the project's git state without going
through `run_shell`. `action: "status"` (the default) returns the
branch line (with ahead/behind counts when an upstream is set) and the staged, modified (not staged), untracked and
conflicted files, or "Working tree clean."; `action: "log"` returns
the last `count` commits (default 10, capped at 50) as hash, date,
author and subject. It runs a fixed argument list (no shell, nothing
from the model reaches git except the validated `count`) in the
project root with the scrubbed environment, with optional index locks
and `core.fsmonitor` turned off, so a call never writes to the
repository. Outside a git repository it returns a clear error. It is
read-only, so it stays available in plan mode and to the read-only
sub-agent roles.

The `read_pdf` tool extracts the text of a local PDF (a spec, an
invoice, a paper) without adding a dependency. It reads the objects
of the file (including compressed object streams), inflates
FlateDecode streams with `zlib` (ASCII85 and ASCIIHex too), and
decodes the text-showing operators (`Tj`, `TJ`, `'`, `"`) of each
page through the font's `ToUnicode` CMap, or its single-byte
encoding when there is none. The result is the page count and one
`--- page N ---` section per page; `start_page`/`end_page` pick a
range, at most 50 pages come back per call, and the usual tool-result
size bound applies. The path is confined to the project root like
`read_file`, and files over 20 MB are refused. An encrypted PDF, a
stream filter it does not support, a PDF with only scanned images,
or fonts with no Unicode mapping produce an error that names the
limitation, never undecoded bytes presented as text. It is
read-only, so it stays available in plan mode and to the read-only
sub-agent roles.

The `explain_error` tool is Error Teacher mode: pass an error text
(traceback, build or test failure, shell error) plus optional
`context` (what was running), and it returns a plain-words
explanation in teaching order: what happened, why, where it was
raised when the text names a file, and what to try next. It is
deterministic pattern matching over the text only, read-only, and
works in plan mode and for the read-only sub-agent roles; secrets
are redacted before display. An error matching no known pattern is
reported as unclassified with its strongest signal line, never
given an invented cause. `/explain <error>` in the REPL runs the
same explanation without a model call.

The `thinking_compiler` tool predicts obvious runtime errors in Python code before it runs: it parses the code with `ast` (never executes it) and reports, with file and line, syntax errors, division by a literal zero, names loaded but never defined in the file, calls to same-file functions with the wrong number of arguments, out-of-range literal indexes, mutable default arguments, `== None`/`True`/`False` comparisons and unreachable code, each labelled certain, likely or warning. Pass `code` to check a snippet or `path` for a `.py` file or a directory of them (confined to the project root, capped at 200 files). It is read-only and deterministic, so it works in plan mode and for the read-only sub-agent roles; a clean report means no obvious error was found, not that the code is correct.

## Configuration file (`.hukix.json`)

Three layers load in precedence order — user, project, project-local —
and merge into one effective config. Later layers override scalars;
lists concatenate (duplicates removed) and dicts merge key-wise.

| Layer | File | Committed? |
|-------|------|-----------|
| `user` | `~/.hukix/config.json` | personal defaults for every project |
| `project` | `<root>/.hukix.json` | yes — checked-in project settings |
| `project-local` | `<root>/.hukix.local.json` | no — personal per-project overrides, gitignored |

CLI flags (`--provider`, `--model`, …) override all layers for that
run. `hukix config show` prints the effective config with each
value's source layer annotated; `hukix config validate` checks every
layer. Unknown keys warn; malformed values are an error (exit 2)
before any provider startup.

| Key | Type | Default | Effect |
|-----|------|---------|--------|
| `provider` | string, one of the `--provider` choices | auto-detected from the API keys present | Model provider for the project. The `--provider` flag overrides it. |
| `model` | non-empty string | provider default | Model name for the project. The `--model` flag overrides it. |
| `small_model` | non-empty string | the main model | Cheap model for compaction summaries and sub-agent turns. The `--small-model` flag overrides it. |
| `fallback_models` | array of strings | `[]` | Ordered fallback models tried in order when the primary provider fails with a rate-limit, network, model-not-found or other transient error; auth errors never fall back, and every switch is printed. Each entry is `"provider:model"` or a bare model name (same provider as the primary). Entries that cannot be constructed (e.g. a missing API key) warn and are skipped. |
| `max_steps` | positive integer | `40` | Max model/tool steps per turn, counting sub-agents spawned during the turn and their descendants. The `--max-steps` flag overrides it. |
| `max_sub_agent_depth` | integer 0-10 | `2` | How deep sub-agents may nest below the main agent (`1` = single level, `0` = no spawning). Depth is shown in sub-agent log lines, and steps/tokens/spend roll up from descendants into the parent's totals and budgets. The `--max-sub-agent-depth` flag overrides it. |
| `text_tool_calls` | boolean | `false` | Mark the model as having no native function calling; use the text tool-calling protocol (see `--text-tool-calls`). |
| `max_budget_usd` | positive number (USD) | none | Hard spending cap for the session, priced from the session's token usage. The `--max-budget-usd` flag overrides it. |
| `session_token_budget` | positive integer (tokens) | none | Hard cap on cumulative session input+output tokens (restored on resume, so a resumed session keeps counting against it). The `--session-token-budget` flag overrides it. |
| `task_token_budget` | positive integer (tokens) | none | Hard cap on input+output tokens for each single task, reset for every new task. The `--task-token-budget` flag overrides it. |
| `task_budget_usd` | positive number (USD) | none | Hard spending cap for each single task, priced from that task's token usage, reset for every new task. The `--task-budget-usd` flag overrides it. |
| `token_budget_warn_threshold` | number, greater than 0 and less than 1 | `0.8` | Fraction of `session_token_budget` / `task_token_budget` at which the user is warned. The `--token-budget-warn-threshold` flag overrides it. |
| `shell_timeout` | positive integer (seconds) | `300` | Shell command timeout in seconds. The `--shell-timeout` flag overrides it. |
| `shell_session_idle_timeout` | positive integer (seconds) | `900` | How long a persistent `shell_session` may sit idle before it is reaped. Sessions are always reaped when the agent session ends. |
| `max_tool_output_chars` | positive integer | `8000` | Max characters of a tool result kept in the transcript; longer output is spilled to a file and only its head and tail reach the model. |
| `auto_yes` | boolean | `false` | Auto-approve shell commands. The `--yes` flag has the same effect. |
| `allow_shell` | array of non-empty strings | `[]` | Shell command prefixes that are pre-approved without asking. |
| `shell_env_allowlist` | array of environment variable names | `[]` | Exact variable names child processes may see even though they look secret (see `--allow-shell-env`). Everything secret-looking that is not listed is scrubbed. |
| `no_network` | boolean | `false` | Block outbound network access for shell commands, hooks and web tools (see `--no-network` for exactly what is and is not blocked). |
| `hooks` | object mapping hook names to non-empty command strings | `{}` | Commands run at agent lifecycle hook points. |
| `mcp_servers` | object mapping server names to server objects (`command`: non-empty array of strings, `env`: object of string values, `timeout`: positive number; remote servers use `url`, `transport`, `headers` and an optional `oauth` block — see `hukix mcp login`) | `{}` | MCP servers to connect to at startup. A project `.mcp.json` declares more servers in the same shape (see Project `.mcp.json` below); when both files declare the same name, this file wins. |

## Project `.mcp.json`

A shareable, committable project-level MCP file in the ecosystem
format — `{"mcpServers": {"docs": {"command": ["npx", "-y",
"some-mcp-server"]}}}` — with the same per-server shape as
`mcp_servers` in `.hukix.json` (`command` / `env` / `timeout` for
stdio servers; `url` / `transport` / `headers` / `oauth` for remote
ones). It is loaded alongside `.hukix.json` at startup, so a team
shares its server setup by committing the file; `hukix mcp add`
writes new entries here by default. Precedence: a name declared in
`.hukix.json` wins over the same name in `.mcp.json` — the main
config is the explicit override, the shared file is the default.
`$VAR` and `${VAR}` in a server's command, URL, headers and env
values are expanded from the environment when the servers are
loaded (an unset variable is left as-is, so a shared file can
reference `$HOME` or a token variable without committing the value).
A malformed `.mcp.json` is warned about and ignored at startup
rather than failing the session; `hukix config validate` reports
its errors, and `hukix doctor` fails its Config check on them.
| `require_prior_read` | boolean | `true` | Require a file to be read before it can be edited. |
| `pricing` | object mapping `"provider/model"` or `"provider"` to `{input, output, cached_input}` USD rates per 1M tokens | built-in price table | Override the per-model prices used for cost estimates (see Cost estimates below). Rates are non-negative numbers; `cached_input` is optional and defaults to the `input` rate. |
| `project_stack` | `false` or object | auto-detected | Existing-project detection: the stack is identified from marker files (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, framework configs, monorepo workspaces), shown once at startup (`Detected: Next.js 15 + Tailwind — using npm run build`), recorded in session state, and the agent extends the project with its real build/test commands instead of scaffolding a template. An object corrects the detection (`label`, `language`, `framework`, `package_manager`, `build_command`, `test_command`, `dev_command`, `lint_command`); `false` disables detection. |

## Environment variables

The code reads `HUKIX_*` names (the agent's internal name), not
`HUKIX_*` — there are no `HUKIX_*` variables. Provider API keys are
also listed per provider in docs/providers.md.

| Variable | Default | Effect |
|----------|---------|--------|
| `HUKIX_PROVIDER` | auto-detected | Provider to use when neither `--provider` nor the `provider` config key is set. |
| `LOOPHALT_AGENT_PROVIDER` | — | Fallback provider name, used when `HUKIX_PROVIDER` is unset. |
| `HUKIX_MODEL` | provider default | Model name override when neither `--model` nor the `model` config key is set. |
| `LOOPHALT_AGENT_MODEL` | — | Fallback model name, used when `HUKIX_MODEL` is unset. |
| `HUKIX_SMALL_MODEL` | the main model | Cheap model for compaction summaries and sub-agent turns when neither `--small-model` nor the `small_model` config key is set. |
| `LOOPHALT_AGENT_SMALL_MODEL` | — | Fallback small-model name, used when `HUKIX_SMALL_MODEL` is unset. |
| `HUKIX_TEXT_TOOL_CALLS` | unset | Set to `1` to use the text tool-calling protocol for models without native function calling (see `--text-tool-calls`). |
| `HUKIX_CONTEXT_BUDGET` | `150000` (or the provider's own budget) | Token budget the context guard enforces; a positive integer overrides the default. |
| `HUKIX_CREDENTIALS_FILE` | `~/.hukix/credentials.json` | Where MCP OAuth tokens are stored (see `hukix mcp login`). |
| `HUKIX_TRUST_FILE` | `~/.hukix/trusted-folders.json` | Where folder trust is stored (see Folder trust below). |
| `HUKIX_DEBUG` | unset | When set, retry and debug diagnostics are also written to stderr. |
| `CI` | unset | When set, a run never prompts for folder trust: an unremembered folder runs untrusted, built-in tools only (see Folder trust below). |
| `LOOPHALT_SCANNER` | auto-detected | Path to `loophalt.py`; the `--scanner` flag overrides it. |
| `SHELL` | `/bin/sh` | Interactive shell started by `shell_session` when no command is given. |
| `VISUAL` | — | Editor opened by `/intent edit`; takes precedence over `EDITOR`. |
| `EDITOR` | — | Editor opened by `/intent edit` when `VISUAL` is unset; with neither set, `/intent edit` prints the path to edit instead. |
| `REELFORGE_PATH` | auto-detected | Path to `reelforge.py` for the video tool. |
| `YEP_API_KEY` | — | API key for the web-search tool (free key: platform.yep.com). Without it (and without a connected Yep account) `web_search` falls back to keyless DuckDuckGo Lite. |
| `HUKIX_DDG_LITE_URL` | `https://lite.duckduckgo.com/lite/` | Override the DuckDuckGo Lite endpoint used by the `web_search` fallback (test hook for a local fake endpoint). |
| `HUKIX_LSP_PYTHON` | auto-detected (`pyright-langserver --stdio`, then `jedi-language-server`) | Command line for the Python language server the `lsp` tool talks to, e.g. `pyright-langserver --stdio`. When neither server is installed the tool returns an error naming what to install (`pip install pyright` or `pip install jedi-language-server`). |
| `ANTHROPIC_API_KEY` | — | API key for the `anthropic` provider. |
| `OPENAI_API_KEY` | — | API key for the `openai`, `openai-compatible` and `compatible` providers. |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Base URL for OpenAI-compatible endpoints (OpenRouter, NVIDIA NIM, LM Studio, …). With a local preset it overrides the preset's default base URL (the per-preset variable below overrides it). |
| `GEMINI_API_KEY` | — | API key for the `gemini` provider. |
| `GOOGLE_API_KEY` | — | Alternative API key for the `gemini` provider. |
| `MOONSHOT_API_KEY` | — | API key for the `moonshot` provider. |
| `GROQ_API_KEY` | — | API key for the `groq` provider. |
| `OPENROUTER_API_KEY` | — | API key for the `openrouter` provider. |
| `MISTRAL_API_KEY` | — | API key for the `mistral` provider. |
| `DEEPSEEK_API_KEY` | — | API key for the `deepseek` provider. |
| `CEREBRAS_API_KEY` | — | API key for the `cerebras` provider. |
| `FIREWORKS_API_KEY` | — | API key for the `fireworks` provider. |
| `ITERACOMPUTE_API_KEY` | — | API key for the `iteracompute` provider. |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Base URL of the local Ollama server for the `ollama` preset (no API key needed). |
| `LMSTUDIO_BASE_URL` | `http://localhost:1234/v1` | Base URL of the LM Studio server for the `lmstudio` preset (no API key needed). |
| `LLAMACPP_BASE_URL` | `http://localhost:8080/v1` | Base URL of the llama.cpp server for the `llamacpp` preset (no API key needed). |
| `VLLM_BASE_URL` | `http://localhost:8000/v1` | Base URL of the vLLM server for the `vllm` preset (no API key needed). |

## Project memory and `/init`

The project memory file (`HUKIX.md`, or `AGENTS.md` / `CLAUDE.md`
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

`INTENT.md` (Memory Code v1, issue #343) is the companion statement
of *why* the project exists and what must not change. The root file
loads with the project memory (above); a `.hukix/INTENT.md`
fallback loads into the system context on session start instead —
after project memory, before planning — and either way a one-line
notice is shown. A missing file is a silent no-op. `/intent` shows
it and `/intent edit` opens it in your editor (creating a template
first when missing), applying edits to the running session.

### `INTENT.md` and the intent drift alarm

`INTENT.md` in the project root loads into every session after the
memory files (and, like them, not at all for an untrusted folder).
Two kinds of bullet rules are checked deterministically, with no
model call:

- Under a `Do not touch` heading, each bullet is a path glob
  (fnmatch against the project-relative path; `secrets/`,
  `secrets` and `secrets/**` all cover `secrets/key.txt`).
- Under a `Must keep` heading, each bullet is
  `<path> contains <text>`, `<path> must not contain <text>`, or
  `<path> exists` (a bare path also means exists).

The same rules can be written anywhere in the file as
`- forbid: <glob>` and `- require: <rule>`. All other text is prose
for the model and is ignored by the checker.

After a successful `write_file`, `edit_file`, `delete_file` or
`move_file` that conflicts with a rule, the alarm is appended to the
tool result as `[intent drift alarm] ...` and printed as
`warning: intent drift: ...`. The change is kept, not blocked:
fix the change, or update `INTENT.md`. A `Must keep` rule is only
re-checked when its own path changed, so pre-existing drift does not
re-alarm on unrelated edits, and editing `INTENT.md` itself never
alarms. Changes made through `run_shell` are not checked at run
time; `hukix doctor` re-checks the `Must keep` rules against the
files on disk whenever `INTENT.md` exists and reports drift as a
warning (a `Do not touch` glob needs an actual change, so it only
counts toward the rule total there).

## Session export

`hukix sessions export <name>` renders a saved session as a clean
Markdown transcript instead of the raw session JSON: a header (date,
provider, model, project, token usage), then user turns, assistant
text, tool calls with their arguments, and tool results. A session
with a recorded todo plan gets a task-list section (`- [x]` done,
`- [ ]` pending or in progress) between the header and the turns.
Structured content blocks render as their text, and image payloads
become `[image: <media-type>]` placeholders naming the type without
embedding the image data. Long tool
results and arguments are truncated with a note saying how much was
cut. Secrets are redacted with the same redactor the debug log uses
(environment values whose names look secret, plus `Authorization` /
`Bearer` values), and untrusted-content markers are stripped the
same way the terminal display strips them.

- `hukix sessions export [name]` — session name, default `last`.
  Prints the transcript to stdout; exit 2 when no such saved session
  exists.
- `--output PATH` — write the transcript to `PATH` instead of
  stdout, creating parent directories as needed; exit 2 with a clean
  error (no traceback) when `PATH` cannot be written.
- `/export [name]` in the REPL — writes `<name>.md` into the project
  root and prints the path. With no name it exports the current live
  session as `last.md`; with a name it exports that saved session.

Sessions saved before provider/model/usage were recorded export with
`unknown` / `not recorded` header fields. Token totals are reported
as recorded, with the estimated cost next to them (see Cost estimates
below); a provider/model with no known price exports `not recorded`
for the cost instead of an invented figure.

## Cost estimates

Every turn prints its token usage with the estimated cost next to
it, for example `[tokens: 1234 in (89 cached) / 567 out · est. cost
$0.0123]`; `/cost` shows the running session totals in the same
form, and the session summary printed on exit does too. The dollar
figure is always labelled an estimate: it comes from a small
built-in price table of per-provider/model list prices (USD per 1M
tokens — see `hukix.py`, `DEFAULT_PRICES`), and providers change
prices, so treat it as a budgeting aid, not a bill. Cached input
tokens are billed at the cheaper cached rate, not the full input
rate. Costs accumulate across compaction (the summariser call is
counted) and sub-agent runs (a child's spend rolls into the parent
session total), and are saved with the session, so `/export` and
`hukix sessions export` show the recorded estimate in the
transcript header. Local providers (`ollama`, `lmstudio`,
`llamacpp`, `vllm`) are priced at $0. A provider/model with no
known price reports `est. cost unknown (some usage unpriced)`
instead of an invented figure, and a session mixing priced and
unpriced usage shows the priced part with a `+` and the same note.

Override prices in `.hukix.json` with the `pricing` key — one
entry per model (`"provider/model"`) or per provider (every model
of that provider):

```json
{
  "pricing": {
    "anthropic/claude-sonnet-4-5": {"input": 3.0, "output": 15.0, "cached_input": 0.30},
    "openai": {"input": 2.0, "output": 8.0, "cached_input": 0.50}
  }
}
```

## Session search

`hukix sessions search <query...>` searches message text across all
saved sessions, locally — no index is built or kept. Matching is
case-insensitive, and a multi-word query is an AND: every word must
appear somewhere in a session's messages. Sessions are scanned
newest first and the scan stops once `--limit` matches (default 20)
are collected, so it stays fast with hundreds of saved sessions;
corrupt session files are skipped. Each match prints the session
name, up to three one-line context snippets (secrets redacted, as in
session export), and the `/resume <name>` / `hukix --resume <name>`
command that reopens it. Exit 0 whether or not anything matched.
`/sessions search <query>` is the REPL equivalent; bare `/sessions`
lists every saved session with its last-updated time, message count
and model instead of searching.

## Session delete and rename

`hukix sessions delete <name>` removes the file for that one saved
session and nothing else. A missing session is an error (exit 2), not
a traceback.

`hukix sessions rename <old> <new>` moves a saved session to a new
name, so `--resume <new>` reopens it. It refuses (exit 2) to overwrite
an existing session named `<new>`, and a missing `<old>` is an error.

Both commands accept only plain names made of letters, digits, `_`,
`-` and `.`, not starting with a dot. A name containing a path
separator or `..` is rejected with an error, so these commands can
never touch a file outside `~/.hukix/sessions/`. The REPL forms
`/sessions delete <name>` and `/sessions rename <old> <new>` behave
the same way.

## Skill packs

`hukix skills install <git-url>` clones a repository of skills and
custom commands into the user-level skills directory
(`~/.hukix/skills/<pack>`), or into the project's
`.hukix/skills/<pack>` with `--project`, so a pack can be shared
with everyone who clones the project. The pack name comes from the
URL's last component (a trailing `.git` is dropped); `--name NAME`
overrides it. Installing over an existing pack is refused unless
`--force` is given, and the clone is validated before it is moved
into place: a repository with no `SKILL.md` and no command files
(`commands/*.md`) installs nothing.

Inside a pack, the loaders look a few levels deep, so the common
repository layouts all work without rearranging files:
`<skill>/SKILL.md`, `skills/<skill>/SKILL.md`,
`.hukix/skills/<skill>/SKILL.md`, a `SKILL.md` at the pack root,
and `commands/<name>.md` (or `.hukix/commands/<name>.md`) for
custom slash commands. Project entries still override user-level
entries of the same name, and a loose skill or command file wins
over a pack entry of the same name in the same scope.

The source URL is recorded in the pack's `.hukix-pack.json`.
`hukix skills list` shows every installed pack with its source
URL (`--project` limits it to this project's packs),
`hukix skills update <name>` re-pulls a pack with
`git pull --ff-only` and re-validates it, and
`hukix skills remove <name>` deletes it; `update` and `remove`
take `--project` for project packs. A pack cloned by hand into a
skills directory is recognised too — its source is read from the
clone's `origin` remote.

## Doctor

`hukix doctor` (or `/doctor` inside a session) turns setup problems
into a checklist with fixes, without starting a session:

- **Config** — every config layer (and a project `.mcp.json`, when
  present) parses and its values validate (malformed JSON or an
  invalid value fails with the same errors as
  `hukix config validate`).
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
  to start fails the check with its startup error; servers from
  `.mcp.json` count too, merged with `.hukix.json`). In a session the
  check reports on the servers connected at startup instead of starting
  a second set.
- **Scanner** — the Loophalt scanner is found (`--scanner`,
  `LOOPHALT_SCANNER`, a bundled `loophalt.py`, or `loophalt` on
  `PATH`). Missing is a warning, not a failure: scans just report it
  missing.

Each failing check prints a `fix:` line with the concrete next step.
Exit 0 when every check passes (warnings allowed); exit 1 when any
check fails, so `hukix doctor` can gate scripts.

## Error diary and weekly review

The error diary (`.hukix/error-diary.md`, plain Markdown you can read,
edit or delete lines from) is the Self Teacher ledger of mistakes:
one line per failure, dated and categorised, with the lesson learned
when there is one.

- Failed tool calls are recorded automatically (category: the tool
  name, source: the tool), best-effort, without touching the `/undo`
  stack. Plan-mode blocks, permission refusals and hook blocks are
  not agent mistakes and are not recorded.
- `log_error` (tool) and `hukix diary add` (shell) record a failure
  together with its lesson. Secret-looking text (the same denylist
  and redactor as auto-memory) is refused on these paths and skipped
  on the automatic one; nothing secret is stored.
- `/diary` and `hukix diary` list the diary. `/diary add <category>
  <summary>` records one entry in the REPL.
- `hukix diary weekly` (or `/diary weekly`) reviews the past seven
  days: counts by category, recurring errors (same category and
  summary at least twice), and lesson candidates. It then promotes
  those lessons into auto-memory under the usual remember rules
  (duplicates are skipped, secrets refused, the store cap applies),
  so the next session loads the lesson instead of re-learning it.
  `--no-promote` shows the review without saving anything. Running
  `hukix diary weekly` from cron once a week is the intended rhythm;
  the shipped `self-teacher` skill (`.hukix/skills/self-teacher/`)
  tells the agent when to log an error and how to phrase the lesson.

## Dream

`hukix dream` builds the nightly repo improvement list (Dreaming Agent,
issue #361) without starting a session: it scans the tree
deterministically — no model, no network — and ranks the candidates
markers first, then untested modules, then oversized files:

- **Markers** — comment lines (or list items) with `TODO`, `FIXME`,
  `HACK` or `XXX`, ranked `FIXME` first, then `TODO`, `HACK`, `XXX`,
  with file and line. The word inside code, a string or mid-prose is
  not a marker.
- **Untested modules** — a `.py` file outside `tests/` whose name no
  test file mentions.
- **Oversized files** — text files over 500 lines, largest first.

`--path` scans a subdirectory instead of the whole project, `--limit`
caps how many candidates the report shows (default `10`), and
`--output` also writes the Markdown report to a file. Point cron at
`hukix dream --output DREAMING.md` for the nightly run: the report
file `DREAMING.md` is never scanned, so re-running never re-lists its
own quoted markers. Exit 0 on success, 2 for a bad path or limit.

## Folder trust

Cloning a stranger's repo and running Hukix in it used to execute that
repo's hooks and MCP server commands without a word — arbitrary code
execution by configuration. A project is trusted only when you say so.

On the first run in a project that wants to load anything
project-supplied, Hukix lists what would load — hooks with their
commands (including plugin hooks), MCP servers with their commands or
URLs (including any declared in a project `.mcp.json`), project memory
files, project slash commands, skills, sub-agents and plugin bundles,
and any auto-approval the project asks for (`auto_yes`, `allow_shell`,
`permissions.json` "allow" rules, `shell_env_allowlist`) — and asks
`Trust <folder>? [y/N]`. Answering yes remembers the folder; anything
else runs the session untrusted: hooks, MCP servers, `auto_yes`,
`allow_shell` and `shell_env_allowlist` are dropped from the project
config, project memory, commands, skills, agents and plugins are not
loaded, and `permissions.json` "allow" rules do not auto-approve
anything (deny rules still apply). User-level commands, skills,
agents and plugins still load. The session still works, with built-in
tools only. A project with nothing project-supplied to load never
prompts.

Trust is remembered per directory in `~/.hukix/trusted-folders.json`
(mode 0600, outside the project, so a cloned repo cannot grant itself
trust; `HUKIX_TRUST_FILE` overrides the path). Manage it with:

- `hukix trust` — show whether the folder is trusted and what it would load.
- `hukix trust allow` — trust the folder.
- `hukix trust revoke` — remove trust for the folder.

`--yes` trusts the folder for that session only and never remembers
it. A run that cannot ask — stdin is not a terminal, `--output-format
json` / `stream-json`, or `CI` set — stays untrusted unless the folder
is already remembered. Detached runs (`hukix run --detach`) cannot
ask either, so they load project-supplied config only in an already
trusted folder. `hukix doctor`, `hukix mcp login` and `hukix
config validate` are explicit diagnostics you run on purpose, so they
are not gated.

## Detached background runs

Long tasks (big refactors, full test-fix loops) hold the terminal
hostage. `hukix run --detach "<task>"` starts the session in the
background and returns its run id at once; the work continues while
you do something else.

- A run lives in `.hukix/runs/<id>/`: `run.json` is the report
  (status, `stop_reason` — the verbatim structured reason below, e.g.
  `provider_error` or `malformed_call`, never a generic `error` —
  steps, token usage, summary) and `log.txt` is
  the same event stream the REPL shows — agent text, tool notices,
  token counts — written as it happens.
- The run also writes the standard session as `run-<id>`, resumable
  with `hukix --resume run-<id>`, so attaching later shows the full
  history and the stop reason.
- `hukix runs list` lists runs newest first. A run whose worker died
  without writing a report (killed, crashed, reboot) is listed as
  `error` instead of `running` forever.
- `hukix runs logs <id>` prints the log (`--tail` `N` for the last
  `N` lines). `hukix runs attach <id>` prints the log and follows
  it until the run finishes; Ctrl-C stops following and the run keeps
  going. `hukix runs stop <id>` signals the worker's whole process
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
secret stored under an innocuous name is not detected. git's
`GIT_CONFIG_COUNT` / `GIT_CONFIG_KEY_<n>` / `GIT_CONFIG_VALUE_<n>`
variables are kept or removed as one set: `GIT_CONFIG_KEY_<n>` looks
secret, and a count left without its keys would make every git
command fail, so the whole set is removed unless all of it is
allowlisted.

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
that point. `hukix --rewind` does the same from the shell for the
saved session (`--resume NAME` picks another one, default `last`):
it lists the checkpoints, prompts for an id when none is given,
undoes the file changes made after it, and saves the rewound state
as a new `fork-<id>-<timestamp>` session — continue from there with
`--resume fork-<id>-<timestamp>`. The original session is untouched.
`/undo-task` is the lighter form: it reverts only the files the last
task changed, keeps the conversation as it is, and each repeat steps
back one more task. `/checkpoint [label]` is the explicit form for
risky edits: take a named checkpoint first, work, and `/restore`
(or `/restore <id|label>`, listed by `/checkpoints`) reverts every
file change since it in one command, conversation kept.

## Run reports

If a run ends abnormally — step/budget/token cap, loop detection,
provider outage, crash, malformed-call stop, or Ctrl-C — Hukix writes a
run report next to the session (`~/.hukix/sessions/<name>.run-report.json`) with the
task, the stop reason, the files changed in the session with a diff
summary (created / modified / deleted / moved, with added and removed
line counts), and the last known todo state, and saves the transcript
so far with the session. The next `--resume` / `--continue` (or
`/resume` in the REPL) surfaces it before the new turn starts:

```
Last run ended abnormally (step_cap) — run report available: /home/you/.hukix/sessions/last.run-report.json
Task: rewrite the thing
Files changed: hello.txt (modified)
Still to do: finish the thing [in_progress]
```

A provisional report (`stop_reason: "in_progress"`) is written
before the turn runs and refreshed after every tool step, so even a
SIGKILL mid-turn — which no handler can observe — leaves a report
behind with the last known state. Normal completions write no
failure report (and clear a stale one). Files changed outside the
file tools (for example by a shell command) are not checkpointed and
do not appear in the report; the file list is the session's net
change via its file checkpoints. Secrets are redacted from the
report the same way they are from saved sessions. In the machine-readable
formats the report path is reported as the `run_report` field
(`null` when no report was written).

## Exit codes (one-shot mode)

Exit status is part of the CLI contract: shell scripts and CI must be able
to tell success from failure without parsing output.

| Code | Outcome | Meaning |
|------|---------|---------|
| 0 | `completed` | The agent completed its turn normally. |
| 1 | `provider_error` | The provider call failed (network error, API error, or the response stream was cut off). |
| 1 | `malformed_call` | The model kept emitting tool calls with unparseable arguments after the requeries were spent. |
| 2 | — | Usage or config error (bad flag, invalid `.hukix.json`, missing API key). |
| 3 | `step_cap` | The turn stopped after `--max-steps` without finishing. Raise `--max-steps` or split the task and retry. |
| 3 | `budget_cap` | The turn stopped because estimated spend reached `--max-budget-usd` / `max_budget_usd` (session) or `--task-budget-usd` / `task_budget_usd` (this task). The work done so far is preserved; raise the cap or split the task and retry. |
| 3 | `token_limit` | The turn stopped because tokens reached `--session-token-budget` / `session_token_budget` (cumulative session) or `--task-token-budget` / `task_token_budget` (this task; warned first at the warn threshold, default 80%). The work done so far is preserved and the session stays resumable; raise the budget or split the task and retry. |
| 3 | `loop_detected` | The turn stopped because the model repeated the identical tool call (same tool, same arguments) 5 times in one run; the 3rd repeat already carried a corrective observation. Change approach or split the task and retry. |
| 130 | `interrupted` | The user pressed Ctrl-C during the run (the usual shell convention for SIGINT). |

Interactive sessions always exit 0 on a clean `/exit` or EOF; these codes
apply to one-shot runs (a prompt given on the command line). `hukix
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
emitted on every path — completed, step/budget/token/loop cap, provider error and
interrupted alike.

The `json` result object (also the final `result` event in
`stream-json`):

```json
{"outcome": "completed", "exit_code": 0, "text": "Done — added the login form.", "stop_reason": "completed", "session_id": "last", "usage": {"input": 1200, "output": 340}, "cost_usd": 0.0087, "steps": 3, "run_report": null, "requeries": 0}
```

Every run ends with exactly one structured stop reason, from the
enumerated set `completed`, `step_cap`, `provider_error`,
`interrupted`, `malformed_call`, `budget_cap`, `token_limit`,
`loop_detected`
(see the exit-code table above). `outcome` carries that reason and
`stop_reason` repeats it verbatim; `exit_code` is the matching numeric
code and `text` is the agent's final message (empty when the run failed
before producing one). `session_id` is the session name for the run
(`last` unless `--resume NAME` was given). `usage` is the turn's token
usage (`input` / `output`), `cost_usd` the estimated cost of the turn
in USD (0.0 when nothing was spent), `steps` the number of provider
calls made this turn, and `requeries` how many malformed-call
requeries were spent. `run_report` is the path of the run report
written for an abnormal ending (see Run reports above), or `null`
when the run completed normally. In plain (non-JSON) one-shot mode a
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
