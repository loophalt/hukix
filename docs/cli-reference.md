# CLI reference

## Usage

```bash
nexvora                                       # interactive session
nexvora "build a landing page for a bakery"   # one-shot: plan → scaffold → build → scan
nexvora --plan "redesign the checkout flow"   # plan mode: read-only, no writes
nexvora --resume my-session                   # pick a saved session back up
nexvora --rewind [id]                         # list conversation checkpoints, or rewind messages + files to one and fork
nexvora --json "add a login form"             # one-shot with JSON output (below)
nexvora --review [base]                       # review the current diff and exit
nexvora --automate "check PRs every 15m"      # design + save an automation
nexvora --run-automations                     # run every due automation once (for cron)
nexvora config validate                       # check .nexvora.json without starting a session
```

Run `nexvora --help` for the full flag list.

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
| 2 | — | Usage or config error (bad flag, invalid `.nexvora.json`, missing API key). |
| 3 | `step_cap` | The turn stopped after `--max-steps` without finishing. Raise `--max-steps` or split the task and retry. |
| 3 | `loop_detected` | The turn stopped because the model repeated the identical tool call (same tool, same arguments) 5 times in one run; the 3rd repeat already carried a corrective observation. Change approach or split the task and retry. |
| 130 | `interrupted` | The user pressed Ctrl-C during the run (the usual shell convention for SIGINT). |

Interactive sessions always exit 0 on a clean `/exit` or EOF; these codes
apply to one-shot runs (a prompt given on the command line).

## JSON output mode

`--json` (one-shot only) prints exactly one JSON object to stdout and
nothing else, so it is safe to parse in scripts:

```json
{"outcome": "completed", "exit_code": 0, "text": "Done — added the login form."}
```

The `outcome` field carries the same value as the exit-code table above
(`completed`, `provider_error`, `step_cap`, `loop_detected`,
`interrupted`); `exit_code`
is the matching numeric code and `text` is the agent's final message
(empty when the run failed before producing one). Human-readable output
(the banner, the agent's working notes, error messages) goes to stderr
in this mode.
