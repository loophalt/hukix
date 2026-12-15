---
name: arena-review
description: Use for a hard or shape-defining task: build independent candidates, judge on fixed criteria, graft the best parts
---

For a hard or shape-defining task, do not polish the first idea
that arrives. Build several independent candidates, judge them
against criteria fixed in advance, and graft the strongest parts
into one final answer. The arena costs more than a single draft;
spend it only where the shape of the answer is the decision.

## When to use it

- A design, architecture, naming, or structure choice that later
  work will be built on, where a wrong shape is expensive to undo.
- A task where the obvious approach has a known failure mode and
  at least one genuinely different approach exists.
- A judgement call the user will have to defend, where "we
  considered the alternatives against these criteria" is part of
  the deliverable.

## When NOT to use it

- Small, reversible work: a rename, a one-function fix, a draft
  that is cheap to redo. One candidate and a review beats three
  candidates and a judging round.
- Tasks with one correct answer that a test or a measurement can
  settle. Run the test instead of staging a contest about it.

## Workflow

1. Fix the judging criteria before generating any candidate.
   Write them down as a short table: each criterion, and what
   evidence would satisfy it (a measurement, a worked case, a
   constraint from the user). Criteria invented after seeing the
   candidates are just taste with headings; if a criterion must
   change mid-arena, say so and re-judge every candidate on it.
2. Generate candidates independently — no peeking. Each candidate
   is built from the task and the criteria alone, without reading
   the others, so they differ in shape and not just in wording.
   Three is the usual number: fewer is a coin flip, more dilutes
   the judging. If two candidates converge on the same shape
   independently, that convergence is itself evidence.
3. Score with evidence, not taste. For each criterion, cite the
   concrete thing in the candidate that passes or fails it — the
   line, the number, the case it mishandles. A score with no
   cited evidence is an opinion; either find the evidence or
   mark the criterion unscored for that candidate.
4. Graft, do not just crown. The final answer takes the strongest
   part of each candidate where the parts are compatible, and
   states plainly what was grafted from each candidate and what
   was rejected and why. A part rejected for a criterion failure
   is named with that failure, so the user can re-open the
   decision if the criterion later changes.
5. Check the graft as a whole. Parts that each passed alone can
   contradict each other once joined; re-run the criteria table
   against the final answer, not against the candidates it came
   from, and fix or report any criterion the graft now fails.

## Worked example

Task: choose how a small CLI stores its settings, where the shape
will be hard to change once users have files on disk. Criteria
fixed first, before any candidate:

| Criterion | Evidence that satisfies it |
| --- | --- |
| Hand-editable | A user can change one setting in a text editor without breaking the rest |
| No new dependency | Parses with the standard library of the host language |
| Comments survive | A user's note in the file is still there after the tool rewrites it |
| Typo is loud | A misspelt key errors with the key named, not silently ignored |

Three candidates, built independently:

- **A — JSON file.** Standard library parses it, a typo'd key can
  be checked against the known keys and named. But JSON has no
  comments, so a hand-written note dies on the first rewrite.
- **B — INI file via `configparser`.** Hand-editable, standard
  library, comments are natural to write — but `configparser`
  drops comments when it rewrites the file, and every value
  arrives as a string that each call site must convert.
- **C — `key = value` lines, parsed by hand.** Comments survive
  because the tool rewrites only the line it changed, unknown
  keys error by name, no dependency. The cost: the project now
  owns a small parser and its edge cases.

Scored on evidence, no candidate passes all four: A fails
"comments survive", B fails it too and adds stringly-typed
values, C passes all four but carries parser-maintenance risk
the criteria did not price.

Final answer, with its grafts named: take C's line format and
rewrite-only-the-changed-line rule (grafted from C, the only
candidate passing "comments survive"); take A's strict
known-keys check so a typo errors with the key named (grafted
from A); reject B entirely — its one advantage, a standard
parser, is outweighed by dropping comments and stringly-typed
values; and bound C's parser risk by accepting only flat
`key = value` lines, no nesting, with a test per edge case.
Re-checked against the table, the graft passes all four
criteria, and the rejected parts stay on the record with their
reasons.

## Proof check

- The criteria table existed before the candidates did, and any
  mid-arena change to it was stated and re-judged across all
  candidates.
- Candidates were built independently, with no peeking, and
  differ in shape rather than wording.
- Every score cites evidence — a line, a number, a mishandled
  case — not taste.
- The final answer names what was grafted from each candidate
  and what was rejected and why.
- The graft was re-checked as a whole against the criteria
  table, and passes it or reports where it does not.
