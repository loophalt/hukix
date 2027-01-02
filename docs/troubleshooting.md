# Troubleshooting an install

The errors below are the ones a fresh install hits. Each entry names the
message you see and the fix. Hukix has no runtime dependencies (Python
3.10+ standard library only), so almost every install failure is one
of: the wrong Python, pip writing to a system directory it does not
own, the install happening in the wrong folder, or the `hukix` entry
point landing somewhere your shell does not look.

## Verify the install first

```bash
python3 --version          # must be 3.10 or newer, below 3.15
python3 -m pip --version
hukix --version            # prints e.g. "hukix 0.10.7"
hukix doctor               # setup checkup: config, credential, scanner
```

`hukix doctor` exits 1 until a model provider is configured (see
[It installed, but the first session will not start](#it-installed-but-the-first-session-will-not-start)
below); a scanner warning there does not fail the checkup. If
`hukix --version` says "command not found" but
`python3 -m hukix --version` works, the package itself is fine and the
problem is the entry point or `PATH` — see
[`hukix: command not found` after a successful install](#hukix-command-not-found-after-a-successful-install).

## `git clone` fails

- `git: command not found` — install Git first, or download the
  repository archive from GitHub and unzip it instead.
- `fatal: destination path 'hukix' already exists and is not an empty
  directory` — an earlier clone is already there. `cd hukix` and work
  in it, or clone into a different folder name.
- A network or `Could not resolve host` error — the clone never
  reached GitHub. Fix the network (or proxy) and retry; nothing was
  installed.

Hukix also calls `git` at runtime for diffs, checkpoints and
worktrees, so check that `git --version` works in the same shell that
starts `hukix`.

## `python3: command not found` or `pip: command not found`

Install Python 3.10 or newer (with pip) from python.org, your package
manager, or Homebrew, then check `python3 --version` and
`python3 -m pip --version` again. Two habits prevent most follow-up
confusion:

- Prefer `python3 -m pip ...` over a bare `pip ...`, so pip is always
  the pip belonging to the interpreter you ran. On Windows the
  equivalent is `py -3 -m pip ...`.
- On macOS the `python3` on `PATH` can be an old system Python. Check
  its version; if it is below 3.10, install a current one and use
  that interpreter explicitly (e.g. `python3.12 -m pip install .`).

## `pip install .` refuses the Python version

`pyproject.toml` asks for Python 3.10–3.14
(`requires-python = ">=3.10,<3.15"`). On an older interpreter — or on
3.15+, which CI does not test yet — pip stops with `requires-python`
in the message.

```bash
python3 --version          # 3.10 or newer, below 3.15
pip install .
```

When several Pythons are installed, `python3 -m pip install .` uses
the same interpreter as `python3 --version`; list what you have with
`python3.11 --version`, `python3.12 --version` (as applicable) and
install with a supported interpreter:

```bash
python3.12 -m pip install .
```

## `externally-managed-environment` or permission denied

Debian/Ubuntu and Homebrew Pythons refuse installs into the system
interpreter:

```text
error: externally-managed-environment
```

and a plain `pip install .` can also fail with `Permission denied`
(`Errno 13`) when pip targets system directories. Do not work around
either with `sudo pip install`. Install into a virtual environment
instead:

```bash
cd hukix
python3 -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
python3 -m pip install --upgrade pip
python3 -m pip install .
```

The `hukix` command is on `PATH` only while the environment is
active, so re-activate it in each new terminal
(`source .venv/bin/activate`) before running `hukix`. A `--user`
install (`python3 -m pip install --user .`) is the other supported
option, and it leads to the next entry.

## pip cannot find the project

```text
ERROR: ... does not appear to be a Python project: neither
'setup.py' nor 'pyproject.toml' found
```

You ran `pip install .` outside the cloned repository. `cd` into the
clone first and confirm `pyproject.toml` is there, then retry:

```bash
cd hukix
ls pyproject.toml
python3 -m pip install .
```

## The build fails fetching setuptools

`pyproject.toml` declares a build requirement on `setuptools>=61`, and
pip's default build isolation downloads it into a temporary build
environment. On an offline machine or behind a strict proxy that
fetch fails while pip is preparing the metadata or building the
wheel, even though Hukix itself needs nothing at runtime. Retry on a
network that can reach PyPI, or — if a recent setuptools is already
installed — skip build isolation:

```bash
python3 -c "import setuptools; print(setuptools.__version__)"
python3 -m pip install --no-build-isolation .
```

## `hukix: command not found` after a successful install

The install reported success but the shell cannot find the entry
point. The console script is `hukix` (`[project.scripts]` in
`pyproject.toml`), so pip must put it on your `PATH`. In order of
likelihood:

1. **The virtual environment is not active.** pip installed into the
   environment it belonged to; a new terminal or a deactivated shell
   has no `hukix` on `PATH`. Re-activate (`source .venv/bin/activate`)
   or run the venv's binary directly (`.venv/bin/hukix` on Unix,
   `.venv\Scripts\hukix.exe` on Windows).
2. **A `--user` install put the script outside `PATH`.** User installs
   land in `~/.local/bin` on Linux and macOS. Add it to `PATH`
   (`export PATH="$HOME/.local/bin:$PATH"`) and restart the shell.
3. **pip and python3 are different interpreters.** A bare `pip` may
   belong to a Python you are not running. Reinstall with the
   interpreter that will run Hukix: `python3 -m pip install .`.
4. Restart the terminal so a changed `PATH` takes effect.

To see where an install went, `python3 -m pip show hukix` prints its
`Location`. And `python3 -m hukix --version` bypasses the entry point
entirely: if that works, only the command lookup is broken, not the
package. A virtual environment or `pipx install .` avoids the
question, because the script lands inside the environment's `bin`.

## `no provider available`

No model key was found and no local provider was named. Pick one:

```bash
export ANTHROPIC_API_KEY=...
export OPENAI_API_KEY=...
export DEEPSEEK_API_KEY=...
hukix                                          # a local model needs no key
```

A local model needs its runtime running and the preset named, for
example `hukix --provider ollama` with `ollama serve` up.
`--provider fireworks`, `--provider cerebras` and the other hosted
presets are never auto-detected; name them with `--provider` or set
`HUKIX_PROVIDER`.

`unknown provider 'x'` lists every accepted name. The full list is in
[cli-reference.md](cli-reference.md).

## `Loophalt scanner not found`

This is not a failed install. Hukix runs without the scanner; scans
just report it missing, and `hukix doctor` shows a `Scanner` warning
("Loophalt scanner not found") rather than a failure. The built-in
scan calls the Loophalt scanner, which is a separate install:

```bash
pip install loophalt
# or point at a checkout of the single-file scanner:
export LOOPHALT_SCANNER=/path/to/loophalt.py
# or: hukix --scanner /path/to/loophalt.py "..."
```

The message says `The code was NOT scanned`; the rest of the run is
unaffected.

## A local model answers nothing

Check the runtime first, then the base URL. Ollama on the default
port answers `curl http://localhost:11434/api/tags`; LM Studio,
llama.cpp and vLLM use their own ports. A preset reads its own
base-URL variable (for example `OLLAMA_API_BASE`), and
`OPENAI_BASE_URL` overrides the default for every local preset. Model
names differ per runtime, so pass `--model` when the preset's default
is not the model you pulled.

## The run stops before a key error

`hukix --help` prints every flag. `hukix` with no arguments starts
the REPL; a missing TTY (for example inside `cron` or a bare CI step)
means the REPL has nothing to read, so use the one-shot form with
your prompt.

## It installed, but the first session will not start

An install can succeed while the first run still fails with
"no provider available" or a message like
`ANTHROPIC_API_KEY is not set`. That is configuration, not install
damage: Hukix is bring-your-own-key, and a session needs a provider
key (or a local preset such as `--provider ollama`, which never
auto-detects). Run `hukix doctor` — its `fix:` lines name the exact
variable to set — and follow the per-provider setup in
[providers.md](providers.md). The [CLI reference](cli-reference.md)
documents the `doctor` checks and exit codes.

## Still stuck

Before opening an issue, gather:

- your OS and `python3 --version` output,
- the exact command you ran and the full error text,
- the `hukix doctor` output (it prints variable names, never key
  values), and
- if startup itself fails, a `--debug-file <path>` or `--verbose` log
  (secrets are redacted, so it is safe to paste).

Search [existing issues](https://github.com/loophalt/hukix/issues)
first, then open a new one with the details above.
