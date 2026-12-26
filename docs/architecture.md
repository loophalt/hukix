# Architecture overview

Hukix is a terminal coding agent shipped as one large Python module
(`hukix.py`) plus a small sibling module for architecture diagrams
(`hukix_diagram.py`), with a thin VS Code extension in
`vscode-extension/` that opens the same CLI in an integrated terminal.
There are no third-party runtime dependencies: the packaging metadata
in `pyproject.toml` lists exactly those two modules
(`py-modules = ["hukix", "hukix_diagram"]`), requires Python 3.10–3.14
(`requires-python = ">=3.10,<3.15"`), and wires the `hukix` console script to `hukix:main`.

This page is the map, not the manual. For flags, REPL commands,
config keys and environment variables see
[cli-reference.md](cli-reference.md); for provider setup see
[providers.md](providers.md).

## Overview diagram

```mermaid
flowchart TD
    user["User"]
    cron["Cron / systemd timer"]
    vscode["VS Code extension<br/>vscode-extension/extension.js<br/>opens hukix in integrated terminal"]
    cli["CLI entry point<br/>main() in hukix.py"]
    subcmd["Subcommands that exit before a session<br/>sessions, config validate, mcp, skills,<br/>trust, doctor, wiki, plugins, runs, completions"]
    config["Config load<br/>load_config() / validate_config_data()<br/>.hukix.json and .mcp.json"]
    repl["Session<br/>REPL (ReplSession) or one-shot run"]
    ctx["Context<br/>shared mutable run state:<br/>root, approvals, hooks, budgets, checkpoints"]
    system["build_system_prompt()<br/>base prompt + hierarchical memory<br/>+ skills catalogue + sub-agents catalogue"]
    turn["agent_turn()<br/>model/tool loop, context guard,<br/>compaction, structured stop reasons"]
    makeprov["make_provider()<br/>selects a provider class"]
    providers["AnthropicProvider<br/>OpenAIProvider (incl. local presets)<br/>AzureOpenAIProvider<br/>BedrockProvider<br/>GeminiProvider"]
    models["Model APIs<br/>HTTPS / SSE, bring your own key<br/>or a local OpenAI-compatible runtime"]
    dispatch["run_tool() dispatcher<br/>tool policy, permission rules,<br/>plan mode, sub-agent restrictions, hooks"]
    builtin["Built-in tools<br/>TOOL_FUNCS / tool_* functions"]
    mcpdisp["MCP dispatch<br/>MCP_DISPATCH / resource tools"]
    mcpservers["MCP servers<br/>McpServer (stdio) / McpHttpServer (HTTP)"]
    diagrammod["hukix_diagram.py<br/>build_import_graph() -> render_mermaid()<br/>used by the repo_diagram tool"]
    project["Project tree<br/>files under the project root"]
    shellproc["Shell subprocesses<br/>run_shell, background tasks,<br/>persistent shell sessions"]
    scanner["Loophalt scanner<br/>loophalt_scan subprocess"]
    lsp["Language server subprocess<br/>LspClient (pyright / jedi)"]
    webext["Web<br/>read_url, web_search, site_info, site_check"]
    state["On-disk state<br/>~/.hukix/sessions, credentials.json,<br/>trusted-folders.json; project .hukix/<br/>automations, wiki cache, memory"]
    subagents["Sub-agents<br/>spawn_agent / spawn_agents<br/>re-enter agent_turn() with a child Context"]

    user --> cli
    user --> vscode
    vscode --> cli
    cron --> cli
    cli --> subcmd
    cli --> config
    cli --> repl
    config --> repl
    repl --> ctx
    repl --> system
    system --> turn
    turn --> ctx
    turn --> makeprov
    makeprov --> providers
    providers --> models
    turn --> dispatch
    dispatch --> builtin
    dispatch --> mcpdisp
    mcpdisp --> mcpservers
    builtin --> diagrammod
    builtin --> project
    builtin --> shellproc
    builtin --> scanner
    builtin --> lsp
    builtin --> webext
    builtin --> subagents
    subagents --> turn
    ctx --> state
    subcmd --> state
```

## How a turn flows

1. **Entry.** `main()` in `hukix.py` parses the command line. A
   leading subcommand (`sessions`, `mcp`, `skills`, `trust`,
   `doctor`, `wiki`, `plugins`, `runs`, `config validate`, ...)
   returns before any session starts; anything else builds a
   `Context` for the project root, loads config, connects any
   configured MCP servers, and starts either the interactive REPL
   (`ReplSession`, slash commands in `handle_repl_command()`) or a
   one-shot run. Detached `run` jobs re-enter through
   `_detached-run` and `execute_detached_run()`.
2. **Prompt assembly.** `build_system_prompt()` composes, in order:
   the built-in base prompt (or the `--system-prompt` replacement),
   hierarchical project memory, the skills catalogue, the sub-agents
   catalogue, and any appended instructions. `/clear` rebuilds it.
3. **The loop.** `agent_turn()` drives the provider (`chat()` /
   `chat_stream()`, returning text plus tool calls), guards the
   context budget (trimming stale tool output, then compacting via
   `_compact_context()`), and stops with one structured stop reason
   (`completed`, `step_cap`, `provider_error`, `interrupted`,
   `malformed_call`, `budget_cap`, `token_limit`).
4. **Dispatch.** Every tool call goes through `run_tool()`, the
   single enforcement point. It checks, in order: named sub-agent
   tool restrictions, the per-run tool policy
   (`--allowed-tools` / `--disallowed-tools`), permission rules
   (`.hukix/permissions.json`), `PreToolUse` lifecycle hooks, and
   plan mode (write tools refused). Built-ins then run from
   `TOOL_FUNCS`; MCP tools route to `MCP_DISPATCH` instead. Finally
   `PostToolUse` hooks run. A tool raising or returning an error
   string never crashes the loop.
5. **Results return to the model** as tool messages (oversized
   results spill to a file under the session directory, keeping head
   and tail in the transcript), and the loop continues until the
   model answers without tool calls or a cap stops the turn.
6. **Sub-agents and automations reuse the same loop.**
   `spawn_agent` / `spawn_agents` call `_run_child_agent()`, which
   runs `agent_turn()` again with a child `Context` (optionally in a
   temporary git worktree). Due automations (`--run-automations`,
   normally driven by cron) create a spec via `design_automation()`
   and execute it through the same path.

## Module map

| Path | What lives there |
|---|---|
| `hukix.py` | The whole agent in one module: CLI and REPL (`main()`, `ReplSession`), the loop (`agent_turn()`), the shared state object (`Context`), providers (`AnthropicProvider`, `OpenAIProvider`, `AzureOpenAIProvider`, `BedrockProvider`, `GeminiProvider`, `FakeProvider`), the dispatcher (`run_tool()`) and every built-in tool (`tool_*` functions registered in `TOOL_FUNCS`/`TOOL_SPECS`), MCP clients (`McpServer`, `McpHttpServer`), config/trust/doctor checks, sessions, automations and detached runs. |
| `hukix_diagram.py` | Deterministic Mermaid diagrams from a repo's real import graph for the `repo_diagram` tool: `build_import_graph()`, `apply_cap()`, `render_mermaid()`, `diagram()`. Imported optionally by `hukix.py` as a sibling module; if it is missing, `repo_diagram` fails with a clear error instead of inventing a diagram. Kept separate so the compiler stays independently testable. |
| `tests/selftest.py` | The selftest suite (`python3 -m unittest tests.selftest`): a scripted mock provider drives the real loop and tools end to end, with no network or API key. Sync tests here pin user-facing docs to the code (README tools table, CLI reference, provider guides, this page). |
| `tests/fake_mcp_server.py` | Fake stdio MCP server used by the selftest's MCP tests. |
| `tests/fake_mcp_http_server.py` | Fake HTTP MCP server used by the selftest's remote-transport tests. |
| `tests/fake_lsp_server.py` | Fake Python language server used by the selftest's `lsp` tool tests. |
| `tests/golden/` | Recorded provider conversations, streams and expected outputs for the golden provider tests; regenerate with `tests/golden/regen.py`. |
| `vscode-extension/` | VS Code extension that runs `hukix` in the integrated terminal: `extension.js` registers the commands, `helpers.js` holds the shared helpers, `package.json` declares commands and settings. Its own tests live under `vscode-extension/test/`. |
| `docs/` | User-facing documentation: this overview, `getting-started.md`, `cli-reference.md` (flags, REPL commands, config keys, env vars, exit codes), `providers.md`, `agents.md`, `hooks.md`, `troubleshooting.md`, `writing-skills.md` and the shipped-skills batch notes (`core-skills-batch.md`, `business-shops-skills-batch.md`, `security-skills-batch.md`, `web-apis-skills-batch.md`). |
| `examples/hooks/` | Three tested lifecycle-hook recipes referenced by `docs/hooks.md`: a dangerous-command validator, auto-format on edit, and scan on write. |
| `.hukix/` | This repo's shipped extensions: the `reviewer` sub-agent definition under `.hukix/agents/` and the shipped skill library under `.hukix/skills/` (including `release-notes` and `test-writing`; `docs/writing-skills.md` lists them all). At runtime a project's `.hukix/` also holds automations, the wiki cache and auto-memory. |
| `training/` | Datasets and fine-tuning notebooks for the house-model workstream (`train-part*.jsonl`, `validation.jsonl`, `train_colab.ipynb`, `train_kaggle.ipynb`); not used by the agent at runtime. |
| `pyproject.toml` | Packaging metadata: the two `py-modules` (`hukix`, `hukix_diagram`), the `hukix` console script (`hukix:main`), and the Python version floor. |
| `.github/workflows/selftest.yml` | CI: runs the full selftest on Linux (Python 3.10–3.14), macOS (3.12) and Windows (3.14) on every push to `main` and every pull request. |

## Boundaries worth knowing

- **`Context` is the shared state.** One `Context` per session (child
  contexts for sub-agents) carries the project root, approval mode,
  hooks, tool restrictions, checkpoints and budgets. Tools receive
  it as their first argument; they do not reach for globals.
- **The dispatcher is the policy boundary.** Prompt text alone never
  restricts a tool: `run_tool()` enforces plan mode, the per-run
  tool policy, permission rules, hook blocks and named sub-agent
  restrictions for built-in and MCP tools alike.
- **File tools are confined to the project root.** `_resolve()`
  follows symlinks and refuses any path that escapes `Context.root`.
  `run_shell` is the deliberate exception: it is approval-gated
  instead of confined.
- **Project-supplied config runs only when trusted.** Memory files,
  commands, skills, agents, hooks and MCP servers from a project are
  skipped until the folder is trusted (`hukix trust`); the trust
  store lives at `~/.hukix/trusted-folders.json`.
- **State at home vs. state in the project.** Saved sessions, MCP
  OAuth credentials and the trust store live under `~/.hukix/`
  (never in project config). Per-project state lives under
  `.hukix/`: automations, the wiki cache and auto-memory. Oversized
  tool results spill to a file under the session directory instead
  of growing the transcript.
- **The model never writes diagram syntax.** `repo_diagram` compiles
  Mermaid deterministically from the import graph in
  `hukix_diagram.py`, validating every node path against the tree
  before rendering; the model may only add a short explanation
  around the result.
- **External content is labelled.** Web pages, MCP results and other
  untrusted tool output are wrapped by `wrap_untrusted_content()`
  before they reach the model or the transcript.
