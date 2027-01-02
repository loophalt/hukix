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
  `groq`, `openrouter`, `mistral`, `deepseek`, `cerebras`, `fireworks`, `iteracompute`, `aiapi-network`, `martllm`, `leaplark`, `azure`, `bedrock` or `xai` (empty = agent default /
  auto-detect from API keys).
- `hukix.model` — model override (empty = provider default).
- `hukix.offline` / `hukix.plan` — pass `--offline` / `--plan` on every
  launch (default off).
- `hukix.extraArgs` — extra CLI arguments passed on every launch, one
  array entry per argument (e.g. `["--yes"]`); each entry is quoted like
  any other argument.
- `hukix.reuseTerminal` — reuse the named Hukix terminal while it is
  still open instead of creating a new one per launch (default on).

## Install

The extension is not on the VS Code Marketplace yet, and there is no
prebuilt `.vsix` release asset, so install it from source:
[github.com/loophalt/hukix](https://github.com/loophalt/hukix).

```console
$ git clone https://github.com/loophalt/hukix.git
$ cd hukix/vscode-extension
$ npx @vscode/vsce package
$ code --install-extension hukix-0.1.0.vsix
```

Alternatively, copy this folder into your VS Code extensions directory
(`~/.vscode/extensions/loophalt.hukix-0.1.0/`) and reload the window.
The packaged `.vsix` ships only the runtime files (`extension.js`,
`helpers.js`, `package.json`, this README, `icon.png` and
`CHANGELOG.md`); tests and other dev files are excluded by
`.vscodeignore`.

Source: <https://github.com/loophalt/hukix> ·
Homepage: <https://hukix.dev> ·
Issues: <https://github.com/loophalt/hukix/issues>

## Tests

The extension's quoting and launch-argument helpers use Node's built-in test runner and need no
dependencies:

```console
$ npm test
```
