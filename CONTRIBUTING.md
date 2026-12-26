# Contributing to Hukix

Thanks for picking up an issue. The repo is set up so one contributor can
finish one issue in one sitting, with no accounts, keys, or network
needed to develop and test.

## Setup

Python 3.10–3.14 (the supported range in `pyproject.toml`), nothing else — the agent is standard library only,
no third-party packages.

```bash
git clone https://github.com/loophalt/hukix.git
cd hukix
pip install .          # installs the `hukix` command
hukix --help
```

You can also run it straight from the checkout without installing:

```bash
python3 hukix.py --help
```

## Tests

```bash
python3 -m unittest tests.selftest
```

The suite is self-contained: a scripted mock provider drives the real
loop and tools end to end, so it needs no network and no API key. It
runs on every supported Python (3.10–3.14) on Linux, plus
macOS and Windows jobs; the same command runs in CI
(`.github/workflows/selftest.yml`) on every push to `main` and on
every pull request.

## Where the code lives

- `hukix.py` — the whole agent in one module: CLI, providers, tools,
  REPL commands, sessions, hooks. New behaviour goes here.
- `tests/selftest.py` — the full test suite. New behaviour needs a test
  here, next to the tests for the area it touches.
- `docs/` — user guides (`getting-started.md` the walkthrough,
  `cli-reference.md` the CLI contract, `providers.md` the provider
  guide, `agents.md`, `hooks.md`, `troubleshooting.md`,
  `architecture.md` and `writing-skills.md`).
- `examples/hooks/` — the runnable lifecycle-hook recipes
  `docs/hooks.md` references; shipped skill examples live under
  `.hukix/skills/`.
- `vscode-extension/` — the VS Code extension.
- `README.md` — the user-facing overview, including the Tools table.
- `changes/` — one changelog fragment per PR (see `changes/README.md`);
  fragments are collected into `CHANGELOG.md` at release time.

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
  the README Tools table (`TestReadmeToolsTable`) and
  `docs/cli-reference.md` (`TestCliReferenceSync`). Do not pin a
  selftest count in the README — a guard test asserts the opposite,
  because the shared count line made every merge conflict.
- Add a changelog fragment: one new file `changes/<name>.md`
  starting with a single `- ` bullet (see `changes/README.md`):
  what changed, the issue it fixes, and how many selftests the
  change adds — no running total. Do not edit `CHANGELOG.md`;
  fragments are collected into it at release time with
  `scripts/collect_changelog.py`.
- Keep the stdlib-only rule: no new third-party dependency.
- The PR template asks for a summary, the linked issue, and the tests
  you ran — fill it in, including the selftest result.

## Releasing

Releases are automated by `.github/workflows/release.yml` (issue
#666); the maintainer checklist is:

1. Bump the version in both places — `version` in `pyproject.toml`
   and `VERSION` in `hukix.py` — and merge that change to `main`.
   `python3 scripts/check_version_sync.py` verifies the two agree.
2. Tag the release commit and push the tag: `git tag vX.Y.Z &&
   git push origin vX.Y.Z` (or dispatch the release workflow
   manually with the tag).
3. The workflow verifies the tag matches the version strings,
   collects the `changes/` fragments into `CHANGELOG.md`, runs the
   selftest, builds the sdist and wheel with checksums, attests
   build provenance, and publishes a GitHub release whose notes are
   the collected Unreleased section.
4. PyPI publishing is opt-in: configure trusted publishing for the
   project on PyPI, then set the repository variable
   `PUBLISH_TO_PYPI=true`; the workflow's final step publishes
   `dist/` with no stored token.

By contributing you agree that your contribution is licensed under
the project's MIT license.
