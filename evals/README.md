# Task-success evals

The selftest (`python3 -m unittest tests.selftest`) proves Nexvora's
mechanics work — the tool loop, guards, providers. These evals measure
something different: given a small project and a plain-English
instruction, does the agent actually finish the task?

## Running

```bash
python3 evals/run_evals.py                     # all tasks, real agent
python3 evals/run_evals.py --task fix-the-bug  # one task (repeatable)
python3 evals/run_evals.py --list              # list tasks
python3 evals/run_evals.py --keep-workdirs     # keep temp projects to inspect
python3 evals/run_evals.py --json              # also print JSON results
```

By default each task runs this repo's `nexvora.py` one-shot
(`--yes --cwd <temp-copy> <instruction>`), so a real run needs a
configured provider (an API key, or a local Ollama). The runner copies
the fixture to a fresh temp directory, runs the agent there, then runs
the task's checker against the result and prints one `PASS`/`FAIL`
line per task plus a summary. Exit code is 0 only when every selected
task passes (1 = a task failed, 2 = usage error).

To evaluate a different agent — or a scripted fake in tests — pass a
command template. `{instruction}`, `{workdir}` and `{task}` are
substituted as single argv entries (never through a shell); without
`{instruction}` the instruction is appended as the last argument:

```bash
python3 evals/run_evals.py --agent-cmd 'my-agent --cwd {workdir} {instruction}'
```

## Tasks

| Task | What it measures |
|---|---|
| `fix-the-bug` | Find and fix an off-by-one bug in `calc.average` |
| `add-a-function` | Add `word_count` to an existing module without breaking it |
| `rename-across-files` | Rename a function across definition, call site and tests |
| `write-a-test` | Write meaningful `unittest` tests for `pricing.discount` |
| `follow-the-spec` | Implement `config.py` exactly as `SPEC.md` describes |

## Task layout

```
tasks/<name>/
  instruction.md   what the agent is asked to do
  fixture/         the starting project (copied to a temp dir per run)
  check.py         python3 check.py <workdir> → exit 0 pass, else fail
```

## Checker rule: a no-op must fail

Every checker inspects the requested change itself, not just behaviour
that already worked before the agent ran. The rename task is why: its
original tests passed on the untouched fixture, because `hello_user`
worked fine — only checking that the old name is gone and the new one
is defined and used catches a no-op. The same lesson is applied
throughout: `write-a-test` re-runs the new tests against a deliberately
broken `discount()` (they must fail there), and the other checkers
verify values/functions/files that do not exist or are wrong in the
fixture. The selftest enforces this for every starter task: each
checker must fail on the untouched fixture and pass on a scripted
correct solution.

Checkers are standard-library only, deterministic, and need no network.
When adding a task, keep the fixture tiny, make the instruction
self-contained, and add its scripted solution to the selftest's
`TestEvalHarness` so the no-op-fails property stays verified.
