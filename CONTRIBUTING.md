# Contributing to Hukix

Thanks for picking up an issue. The repo is set up so one contributor can
finish one issue in one sitting, with no accounts, keys, or network
needed to develop and test.

## Setup

Python 3.10 or newer, nothing else — the agent is standard library only,
no third-party packages.

```bash
git clone https://github.com/loophalt/hukix.git
cd hukix
pip install .          # installs the `nexvora` command
nexvora --help
```

You can also run it straight from the checkout without installing:

```bash
python3 nexvora.py --help
```

## Tests

```bash
python3 -m unittest tests.selftest
```

The suite is self-contained: a scripted mock provider drives the real
loop and tools end to end, so it needs no network and no API key. It
runs on Python 3.10 (oldest supported) and 3.14 on Linux; the same
command runs in CI (`.github/workflows/selftest.yml`) on every push to
`main` and on every pull request.

## Where the code lives

- `nexvora.py` — the whole agent in one module: CLI, providers, tools,
  REPL commands, sessions, hooks. New behaviour goes here.
- `tests/selftest.py` — the full test suite. New behaviour needs a test
  here, next to the tests for the area it touches.
- `docs/` — user guides (`cli-reference.md` is the CLI contract,
  `providers.md` the provider guide, `hooks.md` the hooks guide).
- `examples/` — runnable hook recipes and skill examples.
- `vscode-extension/` — the VS Code extension.
- `README.md` — the user-facing overview, including the Tools table.
- `CHANGELOG.md` — one entry per change, under `## Unreleased`.

## Picking up an issue

Issues are sized for one contributor in one sitting. To claim one,
comment on it first so nobody else starts the same work, then open a
pull request against `main`.

## Pull requests

- One issue per PR, titled after the issue (e.g. `read_file renders
  Jupyter notebooks (fixes #275)`).
- Add a selftest for new behaviour. If you add or rename a tool, a CLI
  flag, a REPL command, a config key, or an environment variable, the
  sync selftests will fail until the user-facing docs match:
  the README Tools table (`TestReadmeToolsTable`), the selftest count
  in the README Development section (`TestReadmeSelftestCount`), and
  `docs/cli-reference.md` (`TestCliReferenceSync`).
- Add a `CHANGELOG.md` entry under `## Unreleased`, in the house
  style: what changed, the issue it fixes, and how many selftests the
  change adds (with the new total).
- Keep the stdlib-only rule: no new third-party dependency.
- The PR template asks for a summary, the linked issue, and the tests
  you ran — fill it in, including the selftest result.
