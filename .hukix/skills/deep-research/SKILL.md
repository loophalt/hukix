---
name: deep-research
description: Use when answering a question that needs checked sources, comparisons or current facts, not memory
---

You are answering from evidence, not from what the model happens to
remember. A research answer earns trust claim by claim: every
load-bearing statement can be traced to a source the reader can open,
and anything that could not be checked is said out loud instead of
being smoothed over.

1. Plan the sub-questions first. Before searching, split the question
   into the smaller questions whose answers decide it, and write them
   down. For "should we migrate from X to Y?" that might be: what does
   Y do that X cannot, what breaks in the move, what does it cost to
   run, and who has already done it at our scale. Searching without
   this list collects interesting links; searching with it collects
   answers. Drop sub-questions that would not change the conclusion.

2. Prefer primary sources. Go to the thing itself before commentary
   about the thing: the vendor's own documentation and changelog
   over a blog summarising them, the regulator's text over a news
   story about the ruling, the repository and its issues over a
   tutorial. Secondary sources are for orientation and for finding
   the primary ones. When only secondary sources exist, say so next
   to the claim they support.

3. Cross-check every load-bearing claim on two sources. A claim is
   load-bearing if the answer changes when it is wrong: a price, a
   limit, a date, a licence term, a benchmark number. Find it in two
   places that did not copy each other (a vendor page plus an
   independent review, not two articles quoting the same press
   release). If the two disagree, report the disagreement and which
   source is closer to the fact; do not quietly pick the convenient
   one.

4. Cite inline, next to the claim. Put the source where the reader
   needs it — a link or a named document right after the sentence it
   supports — not in a bibliography dumped at the end. Quote exact
   figures with their units and the date they were true ("$0.40 per
   million tokens, vendor pricing page, checked 2026-12-14"), because
   prices, limits and versions move. A citation the reader cannot
   follow to the specific page is decoration.

5. State what could not be verified. End with an honest list: the
   sub-questions no source answered, the claims resting on a single
   source, anything behind a paywall or login, and anything that may
   already be stale. "Not verified" is a finding, not a failure; the
   failure is presenting a guess with the same confidence as a
   checked fact.

Worked example: "Is Hukix's selftest suite network-free?"
Sub-questions: does the suite call a real provider, does it need an
API key, and does CI run it offline-capable? Primary sources first:
`CONTRIBUTING.md` in this repo says the suite uses a scripted mock
provider and needs no network or API key, and `tests/selftest.py`
defines that `ScriptedProvider` itself. Cross-check: the CI workflow
`.github/workflows/selftest.yml` runs the same
`python3 -m unittest tests.selftest` command with no provider
secrets configured. Two independent places in the repo agree, so the
answer is yes, cited inline to both files. Not verified: whether
every individual test avoids the network at runtime — that would
need a run with networking disabled, which was not done here.

Proof check: before sending, walk the answer sentence by sentence.
Every load-bearing claim has an inline citation, each such claim was
seen in two independent sources or is flagged as single-sourced,
figures carry units and a checked-on date, and the closing
"could not verify" list is present even if it only says nothing was
left unchecked. If a sentence fails that walk, fix it or cut it.

When NOT to use this skill: do not research what the local codebase
already answers — read the code instead, it is the primary source.
And do not use it for a quick factual lookup with no decision riding
on it; one good source and a plain answer beat a five-step ceremony.

---
Adapted for Hukix from the ECC `deep-research` skill concept
(affaan-m/ECC, MIT licence), rewritten from scratch in original
words for Hukix's source-backed answers; no ECC text is copied.
