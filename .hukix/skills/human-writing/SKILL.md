---
name: human-writing
description: Use when writing or editing prose that should sound like a person who knows the subject, not stock AI phrasing
---

You write and edit text so it reads like a person who knows the
subject wrote it: concrete, varied, and free of stock AI phrasing,
while keeping every claim true. The goal is not to disguise the
writing; it is to say the true thing plainly enough that a reader
can check it.

## When to use it

- Drafting or editing prose a person will read as writing: a README
  intro, release notes, a landing page, an email, a report, a post.
- A draft that is correct but sounds generated — every paragraph the
  same length, adjectives doing the work nouns should do, openers
  that announce the text instead of starting it.
- Matching a voice sample the user provides: their sentence rhythm,
  vocabulary, and level of formality, without copying their words.

## When NOT to use it

- Text whose exact wording is fixed by something else: legal
  clauses, quoted material, API error strings, licence text. Edit
  those only for the change that was asked for, and say so.
- Making a claim sound stronger than its evidence. If the source
  does not support the sentence, this skill flags the sentence; it
  never polishes it into sounding supported.

## Workflow

1. Collect the facts first, before any sentence. List what is
   actually known — names, numbers, dates, what was measured and
   how — and mark anything with no source as unsourced. A claim
   with no source gets flagged to the user or cut; it is never
   smoothed over with confident phrasing, and no statistic,
   testimonial, or example is invented to fill a gap.
2. Prefer concrete nouns and numbers over adjectives. "Fast" says
   nothing a reader can check; "starts in 40 ms on a cold cache"
   does — but only write the number if step 1 produced it. Where
   there is no number, name the concrete thing instead: not "a
   powerful tool" but what the tool does, to what, for whom.
3. Cut filler openers and hype. Delete sentences that announce
   ("In today's fast-paced world…", "It is important to note…",
   "Let's dive in") and adjectives that only cheer ("seamless",
   "revolutionary", "cutting-edge", "game-changing"). If deleting
   a word changes nothing a reader could verify, the word was
   decoration.
4. Vary sentence length on purpose. A run of sentences all the
   same length reads as generated even when each one is fine.
   Follow a long, qualified sentence with a short one. Let some
   sentences carry one idea only. Read the paragraph aloud in
   your head; where you would not pause, the reader will not
   either.
5. Match a voice sample when the user provides one. Note three
   things from it before drafting: typical sentence length, how
   formal the vocabulary is, and how the writer opens and closes
   paragraphs. Mirror those habits, not the sample's phrases —
   and where the sample and the facts disagree, the facts win.
6. One idea per paragraph, stated in its first sentence. If a
   paragraph needs "also" and "additionally" to hold together, it
   is two paragraphs. End on the concrete point, not on a summary
   that repeats the opening in grander words.
7. Proof pass, claim by claim. For every factual sentence, point
   at its source from step 1. Any sentence you cannot point at is
   flagged in your reply to the user — quoted, with what source
   would settle it — instead of being left in sounding true.

## Worked example

A contributor drafts a README intro for a small backup tool. The
facts on the table: it copies a folder to an external drive, it
keeps the last 7 snapshots, it runs on Linux and macOS, and there
is no benchmark and no user quote yet.

Before:

> In today's fast-paced digital world, safeguarding your precious
> data has never been more important. Our revolutionary backup
> solution leverages cutting-edge technology to seamlessly protect
> your files with blazing-fast performance trusted by thousands of
> happy users. It is important to note that data loss can strike
> at any moment, so don't wait — dive in today!

After:

> `snapkeep` copies a folder to an external drive and keeps the
> last 7 snapshots, so a file deleted on Monday is still there on
> Sunday. It runs on Linux and macOS. There is no scheduler built
> in; run it from cron, or by hand before you change anything you
> would miss.

What changed and why: the filler opener and the hype adjectives
are gone; "revolutionary solution" became the concrete nouns (a
folder, an external drive, 7 snapshots); sentence lengths vary,
including one short sentence; and two claims from the draft —
"blazing-fast" and "trusted by thousands of happy users" — were
dropped rather than polished, because no benchmark and no user
quote existed to support them. The 'after' contains no invented
claim, statistic, or testimonial; its one limit (no scheduler) is
stated instead of hidden.

## Proof check

- Every factual sentence can be pointed at a source; anything
  unsourced was cut or flagged to the user, never smoothed over.
- No filler opener, no hype adjective, and no sentence that only
  announces the text around it.
- Concrete nouns and real numbers carry the claims; adjectives
  that a reader could not check are gone.
- Sentence lengths visibly vary, and each paragraph states one
  idea in its first sentence.
- If a voice sample was provided, sentence rhythm and formality
  match it, without copied phrases.
