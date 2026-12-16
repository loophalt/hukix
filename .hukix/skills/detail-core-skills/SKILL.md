---
name: detail-core-skills
description: Use when doing everyday engineering: debugging, git, APIs, data, reliability, docs or basic web UX
---

# Detail: core skills (50, batch 03)

Batch 03 of skills-1000: fundamental everyday engineering skills,
distinct from team/process rituals and the security batch. Pick the one
skill whose trigger matches, apply its steps, finish with its verify
line before reporting done. Combine at most two (e.g. reproducing a bug
+ bisecting); if none matches, say so. Ground work in evidence: find
code with `search_code`, run project tests (`python3 -m unittest
tests.selftest` here), scan changes with `loophalt_scan`, record
user-visible changes as a `changes/` fragment.

### 1. Reading unfamiliar code
Use before editing a new area. Start from entry points/tests, trace one real call path, note invariants; `search_code` for callers, not guesses. Verify: you can explain the flow and name what must not break. Pitfall: reading file-by-file with no question.

### 2. Reproducing a bug
Use on any bug report. Reduce to the smallest input/steps that fail reliably, record exact command and output, then fix. Verify: the repro fails before and passes after the fix. Pitfall: fixing from the description without seeing it fail.

### 3. Bisecting a regression
Use when it worked before. Pick known good/bad commits, `git bisect` with an automated check script, test the midpoint each time. Verify: the first bad commit is identified and its diff explains the break. Pitfall: bisecting with a flaky check.

### 4. Writing a failing test first
Use for bugs and new behaviour. Write one test from the acceptance criteria, watch it fail for the right reason, implement minimally, refactor on green. Verify: test fails without the change, passes with it. Pitfall: a test that passes before the fix proves nothing.

### 5. Code search
Use to find definitions, callers and prior art. Search exact symbols first (`search_code`), then strings/config keys; check tests and docs too. Verify: every caller of a changed API is accounted for. Pitfall: editing the first match while duplicates live elsewhere.

### 6. Naming things
Use for variables, functions, files. Name by purpose in the domain's words, boolean names as questions (`is_ready`), no abbreviations a newcomer must decode. Verify: a reader guesses behaviour from the name alone. Pitfall: `data`, `tmp2`, `handle_stuff`.

### 7. Small functions
Use when a function mixes levels. One job, one level of abstraction, early returns over nesting, extract only when the piece has a clear name. Verify: each function fits a screen and its name covers all it does. Pitfall: splitting into confetti nobody can follow.

### 8. Error handling
Use at every boundary. Fail loudly with context, catch only what you can handle, never swallow silently, give users a next step without leaking internals. Verify: each failure path is tested or explicitly reasoned. Pitfall: bare `except:` hiding the real bug.

### 9. Logging usefully
Use for anything you'd debug at 3am. Log events with ids/key values, levels by audience, never secrets or personal data. Verify: one log line reconstructs what happened. Pitfall: "error occurred" with no context, or logging every loop iteration.

### 10. Input validation
Use on all external input. Validate type/range/length/format server-side, allowlist over blocklist, reject early clearly. Verify: malformed, oversized and boundary inputs are tested. Pitfall: trusting client-side checks or hidden fields.

### 11. Output encoding
Use when emitting HTML, SQL, shell or URLs. Encode for the destination context, use parameterised queries and argument lists, never string-build commands. Verify: payloads with quotes, `<`, `;` render harmlessly. Pitfall: one generic "sanitise" for every context.

### 12. Configuration and environment
Use for settings that vary by deploy. Read from env/config with sane defaults, validate at startup, document every variable, keep code identical across environments. Verify: missing/invalid config fails fast with a named variable. Pitfall: magic values buried in code.

### 13. Secrets hygiene basics
Use whenever keys or tokens appear. Keep secrets in env/secret stores, never in code, logs, skills or commits; rotate anything exposed; least scope per key. Verify: `loophalt_scan` and a diff read show no secret. Pitfall: committing a `.env` "just for now".

### 14. Authentication vs authorisation
Use on any protected feature. Authentication proves who you are; authorisation decides what you may do — check it server-side per resource, every request. Verify: another user's id in the URL returns 403/404. Pitfall: hiding a button and calling it security.

### 15. API design basics
Use when adding endpoints. Resource nouns, correct status codes, consistent error shape, deliberate versioning, documented examples. Verify: a client can be written from the docs alone. Pitfall: 200 with an error body, or breaking fields silently.

### 16. Data modelling
Use before writing storage code. Model entities/relationships, constraints (unique, not-null, foreign keys) in schema, types that reject nonsense. Verify: invalid states are unrepresentable or rejected. Pitfall: JSON blobs for everything, integrity only in app code.

### 17. Database migrations basics
Use for schema change. Small reversible steps, expand-then-contract for renames, backfill separately, test on a copy with realistic volume. Verify: migrate up and down cleanly; old code still runs mid-deploy. Pitfall: one giant migration that locks the table.

### 18. Pagination
Use on any list endpoint/page. Stable ordering (unique tiebreaker), cursor for large/changing sets, cap page size, return total or next link honestly. Verify: no duplicates or gaps across pages while data changes. Pitfall: offset paging over an unordered query.

### 19. Idempotency
Use for payments, webhooks and retried writes. Accept an idempotency key, store the first result, replay it on repeats instead of re-executing. Verify: sending the same request twice changes state once. Pitfall: assuming clients never retry or double-click.

### 20. Caching basics
Use when reads dominate and staleness is tolerable. Cache-aside with a TTL, key includes every varying input, invalidate on write, measure hit rate. Verify: stale data has a bounded, stated lifetime. Pitfall: caching per-user data under a shared key.

### 21. Retries and backoff
Use for transient failures only. Retry idempotent calls with exponential backoff plus jitter, cap attempts, stop on non-transient errors (4xx). Verify: a down dependency is not hammered and eventually errors clearly. Pitfall: instant retry loops amplifying an outage.

### 22. Timeouts
Use on every network/file call. Set connect and read timeouts from the caller's budget, propagate deadlines, surface timeout as its own error. Verify: a hung dependency fails in bounded time. Pitfall: default infinite waits freezing workers.

### 23. Git branching
Use starting any change. Short-lived branch from current main, one concern, name for issue/feature, delete after merge. Verify: diff against main shows only the intended change. Pitfall: month-old branches that conflict with everything.

### 24. Writing commits
Use at each logical step. Imperative subject under ~72 chars, body explains why, one coherent change per commit, never commit secrets or generated junk. Verify: `git log` alone tells the story of the change. Pitfall: "fix stuff" commits mixing refactor and behaviour.

### 25. Rebasing your own branch
Use to update a branch before review. Rebase onto current main, resolve conflicts commit by commit, re-run tests, force-push only your own branch with `--force-with-lease`. Verify: history is linear and tests pass after. Pitfall: rebasing shared branches others built on.

### 26. Resolving merge conflicts
Use when git stops. Read both sides, understand intent, combine rather than picking blindly, search for leftover markers, run the affected tests. Verify: no `<<<<<<<` remains and behaviour from both sides survives. Pitfall: accepting "ours" to make the error go away.

### 27. Dependency updates
Use regularly, in small batches. Read changelogs for breaking changes, update one risky dep at a time, run the full suite, watch for new transitive packages. Verify: tests pass and the lockfile diff is explained. Pitfall: updating everything at once before a release.

### 28. Pinning versions
Use for reproducible builds. Commit the lockfile, pin exact versions in production, allow ranges only where you test against them, record runtime version too. Verify: a fresh clone builds the same artefact. Pitfall: "latest" drifting under a working deploy.

### 29. Refactoring safely
Use to improve structure without changing behaviour. Tests green first, small mechanical steps, one refactor per commit, re-run tests after each step. Verify: behaviour tests unchanged and passing throughout. Pitfall: refactoring and fixing bugs in the same diff.

### 30. Deleting dead code
Use when code is unreachable or superseded. Prove it: search callers, check dynamic dispatch/config, delete, let tests and type checks confirm. Verify: suite passes with the code gone; git history keeps it recoverable. Pitfall: keeping "just in case" code that rots and misleads.

### 31. Linting and formatting
Use on every change. Run the project's formatter/linter, fix warnings at the source, configure once in the repo so everyone matches. Verify: lint is clean in CI, diffs contain no style noise. Pitfall: hand-formatting against the tool, or disabling rules silently.

### 32. Type checking
Use where the language supports it. Annotate boundaries, prefer precise types over `any`/untyped dicts, treat checker errors as bugs until proven otherwise. Verify: checker passes in CI on changed code. Pitfall: sprinkling casts to silence real mismatches.

### 33. CI basics
Use to guard main. Build, lint, type-check and test on every PR, keep it fast, cache dependencies, fail on warnings that matter, never merge red. Verify: a deliberately broken change is caught by CI. Pitfall: flaky jobs everyone learns to ignore.

### 34. Performance profiling
Use before optimising. Measure with a profiler or timing under realistic load, fix the hottest spot, re-measure the same way. Verify: before/after numbers under identical conditions. Pitfall: optimising by intuition, or micro-tuning cold code.

### 35. Memory leaks
Use when usage grows unboundedly. Find what retains objects (caches, listeners, globals), bound every cache, release handles with context managers. Verify: repeated runs reach a steady memory plateau. Pitfall: "restart it nightly" as the fix.

### 36. Concurrency basics
Use when work overlaps. Prefer immutability and message passing, keep shared mutable state tiny and guarded, know your runtime's model (threads vs async). Verify: behaviour holds under parallel load, not just sequentially. Pitfall: blocking calls inside async code stalling everything.

### 37. Race conditions
Use on check-then-act flows. Make operations atomic (transactions, unique constraints, compare-and-swap), test with concurrent attempts. Verify: two simultaneous requests cannot both win. Pitfall: "it worked in testing" with one user.

### 38. Feature flags
Use to decouple deploy from release. Flag new behaviour, default off, roll out gradually, remove flag and old path once proven. Verify: flag off restores old behaviour instantly. Pitfall: permanent flags nobody dares delete.

### 39. Rollback planning
Use before risky deploys. Name the trigger, the exact revert steps (code, config, data), and who decides; rehearse where possible. Verify: rollback takes minutes, not improvisation. Pitfall: a migration with no way back discovered mid-incident.

### 40. Monitoring and alerts basics
Use for anything in production. Track the user-facing signals (errors, latency, saturation), alert on symptoms with a runbook link, dashboard the rest. Verify: a forced failure pages with context, not noise. Pitfall: alerting on every blip until alerts are muted.

### 41. Backups basics
Use wherever data matters. Automate, copy off the same machine, encrypt, monitor failures, and test-restore into scratch space on a schedule. Verify: a restore actually completes with data intact. Pitfall: backups that have never been restored.

### 42. Documentation
Use alongside code change. Document why and how to use, keep examples runnable, update in the same PR, delete stale pages. Verify: a newcomer completes the task from docs alone. Pitfall: docs describing last year's behaviour.

### 43. README writing
Use for every project. What it is, copy-paste quickstart, configuration, how to test, where to get help. Verify: fresh clone follows it to a running result. Pitfall: badges and vision, no install command.

### 44. Changelog entries
Use for user-visible change. One fragment per PR in `changes/` here: what changed, why it matters, linked issue; no running totals. Verify: a user can tell if the release affects them. Pitfall: commit-message dumps nobody can scan.

### 45. Versioning
Use when releasing. Semantic versioning honestly: breaking = major, feature = minor, fix = patch; tag the release, note migrations. Verify: consumers can predict upgrade risk from the number. Pitfall: breaking changes hiding in a patch.

### 46. Accessibility basics
Use building any UI. Semantic HTML first, labelled controls, visible focus, sufficient contrast, errors announced not just coloured. Verify: keyboard-only pass completes the flow. Pitfall: divs with click handlers and placeholder-as-label.

### 47. Keyboard testing
Use before calling UI done. Tab through in visual order, activate everything with Enter/Space, escape closes dialogs, focus returns sensibly. Verify: no keyboard trap and focus is always visible. Pitfall: testing only with a mouse.

### 48. Responsive layout basics
Use for web pages. Design small-screen first, fluid units, breakpoints where content breaks (not device names), no horizontal scroll. Verify: 360px and desktop widths both read cleanly. Pitfall: fixed pixel widths that overflow phones.

### 49. Empty, loading and error states
Use for every data-driven view. Design all three states plus success: skeleton or spinner, empty message with a next action, error with retry. Verify: each state is reachable and reviewed, not just the happy path. Pitfall: blank screen that looks broken.

### 50. File uploads basics
Use accepting user files. Limit size/types server-side, store outside web root with generated names, validate content not just extension, show progress/errors. Verify: oversized, wrong-type and double uploads behave safely. Pitfall: trusting the client filename or MIME type.

## Verification

Before reporting done: name the skill(s) used, show evidence (repro
before/after, exact test command and result, measured numbers), state
what remains open. Run project tests and `loophalt_scan` on changed
code; add a `changes/` fragment for user-visible work. Reading a skill
is not applying it — the artefact or measurement is the proof.
