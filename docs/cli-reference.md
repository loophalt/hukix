# CLI reference

## Usage

```bash
nexvora                                       # interactive session
nexvora "build a landing page for a bakery"   # one-shot: plan → scaffold → build → scan
nexvora --plan "redesign the checkout flow"   # plan mode: read-only, no writes
nexvora --resume my-session                   # pick a saved session back up
nexvora --json "add a login form"             # one-shot with JSON output (below)
nexvora --review [base]                       # review the current diff and exit
nexvora --automate "check PRs every 15m"      # design + save an automation
nexvora --run-automations                     # run every due automation once (for cron)
nexvora config validate                       # check .nexvora.json without starting a session
```

Run `nexvora --help` for the full flag list.

## Exit codes (one-shot mode)

Exit status is part of the CLI contract: shell scripts and CI must be able
to tell success from failure without parsing output.

| Code | Outcome | Meaning |
|------|---------|---------|
| 0 | `completed` | The agent completed its turn normally. |
| 1 | `provider_error` | The provider call failed (network error, API error, or the response stream was cut off). |
| 2 | — | Usage or config error (bad flag, invalid `.nexvora.json`, missing API key). |
| 3 | `step_cap` | The turn stopped after `--max-steps` without finishing. Raise `--max-steps` or split the task and retry. |
| 4 | `usage_limit` | A hard provider usage/quota limit outlasted the watchdog waits (below). The session is saved; `--resume` continues after the limit resets. |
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
(`completed`, `provider_error`, `step_cap`, `usage_limit`, `interrupted`); `exit_code`
is the matching numeric code and `text` is the agent's final message
(empty when the run failed before producing one). Human-readable output
(the banner, the agent's working notes, error messages) goes to stderr
in this mode.

## Usage-limit watchdog

A hard provider usage/quota limit (a 429 whose body says the quota is
exhausted, or whose `Retry-After` is longer than the short-retry cap)
does not kill the run. The CLI pauses, displays the wait and the
expected resume time, and retries the same call when the wait is over,
so the session continues from the exact message state where it
stopped. Ctrl+C during the wait aborts. When the provider supplies no
`Retry-After`, the fallback wait is
`NEXVORA_USAGE_LIMIT_WAIT_SECONDS` (default 60s). After 12 waits the
run gives up with the `usage_limit` outcome (exit code 4 in one-shot
mode) and the session saved for `--resume`. Short transient 429s keep
the existing capped backoff retry.
