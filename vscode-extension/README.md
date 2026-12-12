# Hukix for VS Code

A thin launcher that runs the [Hukix](../README.md) terminal coding agent
inside VS Code's integrated terminal — where its approvals, streaming and
REPL already work exactly as designed.

## Commands

- **Hukix: Open Agent in Terminal** — starts an interactive Hukix
  session rooted at the workspace folder.
- **Hukix: Review Current Diff** — runs `hukix --review`: a read-only,
  structured review of your uncommitted changes, with a Loophalt scan of
  the changed files.
- **Hukix: Build From a Prompt…** — asks for one prompt and starts a
  one-shot build session with it.
- **Hukix: Ask About Selection…** — asks a question about the selected
  code (or the current line when there is no selection) and starts a
  Hukix session with the file path, line range and code in the prompt.
  The editor context menu shows it only when there is a selection.

## Settings

- `hukix.command` — how to launch the agent (default `hukix`; point it
  at a full path if the CLI is not on your PATH).
- `hukix.provider` — one of `anthropic`, `openai`, `openai-compatible`,
  `compatible`, `ollama`, `lmstudio`, `llamacpp`, `vllm`, `gemini`, `moonshot`,
  `groq`, `openrouter`, `mistral`, `deepseek` or `xai` (empty = agent default /
  auto-detect from API keys).
- `hukix.model` — model override (empty = provider default).

## Install (from source)

Copy this folder into your VS Code extensions directory
(`~/.vscode/extensions/loophalt.hukix-0.1.0/`) and reload the window,
or package it with `vsce package` and install the `.vsix`.

## Tests

The extension's quoting and launch-argument helpers use Node's built-in test runner and need no
dependencies:

```console
$ npm test
```
