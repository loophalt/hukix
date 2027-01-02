# Writing skills

A skill is a reusable piece of know-how the agent pulls in when a task
matches it: a checklist, a procedure, a house style. Skills live in the
project, in `.hukix/skills/`, or in `~/.hukix/skills/` for use across
projects. The model loads one on demand with
the `use_skill` tool. This guide covers the format, the worked
examples that ship in this repo, how to test a skill locally, and the
mistakes that keep a skill from ever firing.

Complete examples ship in this repo, under `.hukix/skills/`:
the `use_skill` tool. This guide covers the format, the five worked
Five complete examples ship in this repo, under `.hukix/skills/`:

- `release-notes` — draft release notes from git history and the
  CHANGELOG when a release is cut.
- `test-writing` — write selftests for a Hukix change with the
  scripted mock provider and a temp project root.
- `backend-patterns` — build or review backend APIs, data access,
  caching, auth and background jobs. This one is adapted for Hukix
  from the ECC `backend-patterns` skill (affaan-m/ECC): the ECC
  patterns (resource URLs, handler/service/repository layering,
  N+1 avoidance, cache-aside, centralised errors, per-resource
  authorisation, shared-store rate limiting, queues with backoff,
  structured logs) rewritten for the Flask, FastAPI, Express and
  Next.js scaffolds Hukix ships, with a Hukix verification step
  (project tests, endpoint error paths, `loophalt_scan`) instead
  of the ECC Node/Next-only examples.
- `accessibility` — build or review web UI for keyboard,
  screen-reader, contrast and form accessibility. Adapted for Hukix
  from the ECC `accessibility` skill (affaan-m/ECC): semantic HTML
  before ARIA, visible focus, labelled controls, announced errors and
  contrast checks, verified with a keyboard-only pass and
  `loophalt_scan`.
- `agent-security-hardening` — build or review an agent that runs
  tools, shell commands or untrusted input. Adapted for Hukix from the
  ECC `agent-security-hardening` skill (affaan-m/ECC): untrusted tool
  results, least-privilege tool lists, approval gates for irreversible
  actions and secret redaction, verified with scripted-provider
  selftests and `loophalt_scan`.
- `browser-qa` — QA-test a built site or web UI in a real browser
  before calling it done. Adapted for Hukix from the ECC `browser-qa`
  skill (affaan-m/ECC): serve the site, load every touched page, read
  console/network failures first, walk the primary flows and every
  state (loading, empty, error), screenshot desktop and phone widths,
  and report evidence — verified with `serve_site`, `site_check`,
  `view_image` and `loophalt_scan` instead of an assumed
  headless-browser harness.
- `change-impact` — perform evidence-based impact analysis for a
  Hukix change before and after it: blast radius, rollback and
  post-change alignment.
- `error-pages` — add or review a site's 404/500 pages: the 404
  explains and offers search/home/popular pages, the 500 apologises
  without leaking internals, both keep the site frame and return
  honest status codes (no soft-404s), with the 500 logged with
  context server-side.
- `security-review` — review a diff before it ships: a
  three-line threat model, authz on every new route, secrets
  never in code or logs, SQL/shell/HTML injection surfaces and
  justified dependency additions, reported by severity with
  file/line references. Adapted for Hukix from the ECC
  `security-review` skill (affaan-m/ECC), rewritten from scratch.
- `deployment-patterns` — deploy a built site safely: preview
  deploy before production, environment parity checked by
  variable name, the rollback plan stated before deploying,
  migrations ordered expand-then-contract around the switch,
  and a post-deploy smoke test against the live URL with
  expected output. Adapted for Hukix from the ECC
  `deployment-patterns` skill (affaan-m/ECC), rewritten from
  scratch.
- `verification-loop` — before reporting work done: state a
  claim a check could falsify, run that check, read the actual
  output, fix and re-run, and attach the evidence (exact
  command and result) — never "done" from intention. Adapted
  for Hukix from the ECC `verification-loop` skill
  (affaan-m/ECC), rewritten from scratch.
- `react-patterns` — build or review React/Next.js components
  in Hukix scaffolds: composition over prop drilling, state
  lifted only as far as needed, effect discipline (derive,
  don't sync), keys that survive reordering, and accessible
  native interactive elements, with an anti-pattern/fix pair
  rendering the same UI. Adapted for Hukix from the ECC
  `react-patterns` skill (affaan-m/ECC), rewritten from
- `github-ops` — run the GitHub queue: a small label
  taxonomy, duplicate search before filing, PRs linked with
  `Fixes #n`, review requested from the area owner, and stale
  issues handled without closing real bugs. Adapted for Hukix
  from the ECC `github-ops` skill (affaan-m/ECC), rewritten
  from scratch.
- `seo-basics` — check titles, descriptions, canonical URLs, crawler
  access and Open Graph previews for public pages, with a worked
  example that connects the delivered HTML to the sitemap.
- `sitemap-care` — create, fix or review a site's XML sitemap:
  only canonical indexable URLs, `lastmod` only on real change,
  split past 50k URLs, submit in Search Console and watch coverage
  after big changes, validated URL-by-URL against the live site.
- `schema-markup` — add or review structured data (JSON-LD) on a
  site's pages: the type that matches the page, only what a visitor
  can see, prices/availability kept in sync, no invented reviews,
  validated with a rich-results test against the rendered page.
- `admin-panel` — build or review an admin panel: separate
  admin auth with stronger requirements, least-privilege roles,
  confirmed destructive actions, an append-only audit log, and
  admin routes kept out of public sitemaps and navigation.
- `payment-flow` — build or review a checkout or payment flow:
  the full total shown before payment, idempotent charging,
  decline/timeout/duplicate-submit handling, signature-verified
  webhooks, and reconciliation from the provider.
- `human-writing` — write or edit text that sounds like a
  person who knows the subject: concrete nouns and numbers over
  adjectives, varied sentence length, filler and hype cut, a
  supplied voice sample matched, unsourced claims flagged.
- `redirect-map` — plan or review URL redirects for a move, rename
  or restructure: one hop from old to final, 301 for permanent
  moves, the table kept in version control, loops and chains checked
  mechanically, internal links updated to final URLs.
- `speed-audit` — find why a page is slow and prove the fix:
  measure first (LCP/CLS/INP or a timing run), biggest image and
  script first, images resized to display size, lazy-load below
  the fold, then re-measure before/after under the same conditions.
- `form-safety` — build or review a form that validates on both
  sides: client validation for speed, server validation for truth,
  same rules from one source, inline errors tied to fields, never
  trust hidden fields or prices from the client.
- `graphic-design` — make a poster, social graphic or
  thumbnail with one message per piece: hierarchy by size,
  weight and contrast before decoration, readability checked
  at thumbnail size, two type families max, safe margins stated.
- `upload-safety` — add or review file uploads that cannot hurt
  the server or other users: allowlist types by content, size
  limits server-side, storage outside the web root or under random
  names, safe content-type on serve, per-user quotas.
- `link-check` — hunt broken links in a generated or existing
  site: crawl internal links including anchors, check external
  links with a timeout, report the linking page for every broken
  target, tell 404s from redirect chains, and re-run the whole
  crawl after fixes until it comes back clean.
- `python-testing` — write Python tests that catch regressions,
  Hukix selftests first: match the project's runner (unittest here,
  pytest where the project already uses it), drive real entry
  points, mock only the boundary (provider, HTTP), parametrise
  provider/tool cases, name tests after behaviour, and prove each
  new test can fail. Adapted for Hukix from the ECC
  `python-testing` skill (affaan-m/ECC), rewritten from scratch.
- `research-writing` — turn sources into a structured research
  article or report: outline before prose, a checkable citation on
  every factual claim, source kept separate from inference, and an
  honest evidence-gaps note at the end.
- `arena-review` — for a hard or shape-defining task, fix the
  judging criteria before generating candidates, build several
  independent candidates with no peeking, score them with
  evidence rather than taste, and graft the strongest parts into
  one final answer that names what was taken and what was
  rejected and why.
- `python-patterns` — write or review Python, Hukix first:
  dataclasses for config instead of loose dicts, context managers
  for resources, `pathlib` over string paths, explicit error
  types, no mutable default arguments, never a bare `except:` —
  each with a before/after snippet that runs as-is. Adapted for
  Hukix from the ECC `python-patterns` skill (affaan-m/ECC),
  rewritten from scratch.
- `mermaid-diagrams` — turn a system, flow or data model into
  a Mermaid diagram that stays true to the code: read the real
  modules first, name nodes after them, one diagram per
  question, quote labels with brackets or punctuation.
- `voice-clone` — create and use a synthetic copy of the user's
  own voice (narration, dubbing their own video): consent and
  ownership as a hard gate first, impersonation of anyone else
  refused, reference-audio quality checked before cloning, every
  output watermarked and disclosed as AI-generated, and biometric
  voice data deleted on request, never retained silently.
- `email-delivery` — set up SPF, DKIM and DMARC so site email
  arrives: SPF listing only real senders, DKIM signing on every
  stream, DMARC from `p=none` with reports read before enforcing,
  aligned From domain, proved on a real mailbox check.
- `route-guard` — protect a web app's private routes: the server
  checks auth on every private route (never UI-only hiding),
  unauthenticated visitors redirect to login with a validated return
  URL (API routes answer 401 instead), 403 vs 404 is chosen
  deliberately, and direct-URL access while logged out is tested.
- `typescript-patterns` — write or review TypeScript for the VS
  Code extension and generated Next.js scaffolds: strict mode,
  discriminated unions for tool results, `unknown` over `any` at
  boundaries, type guards for API payloads, exhaustive `never`
  switch checks. Adapted for Hukix from the ECC
  `typescript-patterns` skill (affaan-m/ECC), rewritten from
  scratch.
- `backup-site` — scheduled site backups with a tested restore:
  files and database together, copies off the same server,
  failures monitored, monthly test-restore into a scratch
  location with timing and checksum/row-count comparison.
- `tdd-workflow` — build a feature or fix a bug test-first:
  red-green-refactor in small steps, the failing test written from
  the acceptance criteria, one behaviour per test, refactor only on
  green, with honest limits (spikes, throwaway scripts). Adapted
  for Hukix from the ECC `tdd-workflow` skill (affaan-m/ECC),
  rewritten from scratch.
- `document-to-markdown` — convert PDFs, Word docs, slides,
  spreadsheets, HTML and scans into clean Markdown without
  inventing content: preserve headings/tables/lists/links,
  mark OCR text as OCR, report anything dropped.
- `postgres-patterns` — design or fix PostgreSQL schema, queries,
  indexes and transactions: EXPLAIN before indexing, constraints
  in the schema not just the app, short transactions around
  multi-write flows, connection pooling, and killing N+1 with
  joins / LATERAL. Adapted for Hukix from the ECC
  `postgres-patterns` skill (affaan-m/ECC), rewritten from scratch.
- `git-workflow` — commit, branch, rebase and open PRs the
  reviewable way: small commits with imperative subjects,
  branch naming, rebase your own branch vs merge shared
  ones, never force-push shared history, PR description =
  what/why/how-tested, with a worked example. Adapted for
  Hukix from the ECC `git-workflow` skill (affaan-m/ECC),
  rewritten from scratch.
- `cache-plan` — decide what a site caches and when it clears:
  hashed static assets cached aggressively and immutably,
  pages cached by freshness need, private/authenticated
  responses never shared, and a named invalidation trigger
  for every cached thing, proved with response headers.
- `auth-flow` — login, logout and session expiry done
  completely: HttpOnly/Secure/SameSite cookie flags, session
  rotation on login, real server-side logout, expiry that
  warns before destroying work, and rate-limited login
  attempts with uniform errors.
- `seo` — build or audit a site's SEO: a unique title and meta
  description per page, one canonical URL per page, a sitemap and
  `robots.txt` that agree with the pages and each other, internal
  linking with descriptive anchors, structured data (JSON-LD) that
  matches the visible content, and no keyword stuffing, reported as
  a pass/fail checklist quoting the offending tag. Adapted for
  Hukix from the ECC `seo` skill (affaan-m/ECC), rewritten from
  scratch around `site_info`, `site_check`, `serve_site` +
  `browser_qa` and `loophalt_scan`.
- `ssl-check` — check TLS certificate expiry for every hostname
  (including `www`, `mail` and `staging`), verify the full chain,
  confirm renewal automation actually runs and reloads, and alert
  at 30/14/3 days with a per-hostname report.
- `api-connector-builder` — add an API connector or provider by
  matching the host repo's existing integration pattern (adapted
  from ECC for Hukix's provider, MCP, tool and plugin surfaces).
- `agent-self-evaluation` — adapt the ECC agent-self-evaluation
  skill: self-rate a non-trivial task's output on 5 axes with
  evidence.
- `codebase-onboarding` — first contact with an unfamiliar repo:
  read the README and CONTRIBUTING, find the entry points and the
  test command, run the suite for a baseline before editing, map the
  layout and conventions, and fill in the onboarding report (the
  worked example is this repo). Adapted for Hukix from the ECC
  `codebase-onboarding` skill (affaan-m/ECC), in original wording.
- `image-optimize` — right-size, right-format, lazy-loaded images:
  WebP/AVIF with fallback, `srcset`/`sizes` for the slot actually
  displayed, `width`/`height` against layout shift, lazy below the
  fold (never the hero), alt text that describes or is honestly
  empty, and a before/after weight report.
- `mobile-first` — build or review a page's small-screen layout:
  design at 360px first with `min-width` queries widening from
  there, tap targets at least 44px, no horizontal scroll
  (`scrollWidth` equals the viewport width), body type readable
  without zooming, and the nav plus primary CTA walked end to end
  on the small viewport before widening step by step.
- `docker-patterns` — containerise an app Hukix built: multi-stage
  builds, pinned base images, a non-root user proved with
  `docker exec id`, `.dockerignore`, healthchecks that check the
  app, secrets via environment never image layers, and honest
  when-NOT-to-use limits. Inspired by the ECC `docker-patterns`
  skill (affaan-m/ECC), written from scratch for Hukix.
- `motion-graphics` — build original, code-based motion graphics,
  product demos and short explainers (HTML/CSS/SVG/Canvas):
  storyboard the beats before coding, original assets only,
  design inside the 16:9 and 9:16 safe areas, and render and
  inspect a proof frame at both aspect ratios before delivery.
- `e2e-testing` — prove a built site's main and money paths
  (signup/checkout) end to end against a local preview: role/testid
  selectors, condition waits instead of fixed sleeps, trace and
  screenshot evidence on failure, and a worked example whose check
  fails loudly when the heading is removed. Inspired by the ECC
  `e2e-testing` skill (affaan-m/ECC), written from scratch.
- `context-budget` — keep a long Hukix session from dying by
  context overflow: measure before assuming, spend context on
  the files that matter, summarise tool output to conclusions,
  drop stale exploration, and checkpoint state before
  compaction. Adapted for Hukix from the ECC `context-budget`
  skill (affaan-m/ECC), rewritten from scratch.
- `video-director` — turn one prompt into a finished short video:
  story bible for shot consistency, beat sheet and shot list,
  keyframes before clips, cheap motion tests before expensive
  renders, burned-in captions checked word for word, and a QC
  proof receipt.
- `prompt-optimizer` — sharpen a vague request before building:
  extract the goal, constraints and output format, keep the user's
  words for names and numbers, ask at most three clarifying
  questions, and restate the sharpened prompt for approval.
  Adapted for Hukix from the ECC `prompt-optimizer` skill
  (affaan-m/ECC), in original wording.
- `pixel-art` — make game-ready sprites, icons and tiles at an
  exact pixel size (16x16, 32x32, 64x64): silhouette first,
  detail second, a limited palette with its colour count stated,
  hard edges with no anti-aliasing, and export scaled only by
  integer multiples with nearest-neighbour, never blurred — with
  a worked 16x16 potion icon drawn pixel by pixel in the skill.

- `database-migrations` — change a live schema without downtime:
  expand-migrate-contract in separate deploys, a reversible `down`
  written before the `up`, backfills in bounded idempotent batches,
  never editing a shipped migration, and the rollback tested
  up/down/up on a scratch database. Adapted for Hukix from the ECC
  `database-migrations` skill (affaan-m/ECC), rewritten from
  scratch.
- `interface-motion` — design web UI motion that feels physical
  and calm: every animation answers "what changed?", transitions
  are interruptible mid-flight, only `transform`/`opacity`
  animate, duration/easing come from shared tokens, gestures
  follow the pointer, and `prefers-reduced-motion` removes
  travel — proved by reversing a drawer mid-flight.
- `deep-research` — answer a question from sources, not memory:
  plan the sub-questions first, prefer primary sources, read
  passages rather than snippets, cross-check every load-bearing
  claim on two independent sources, cite inline per claim, and
  end with an explicit list of what could not be verified.
  Adapted for Hukix from the ECC `deep-research` skill
  (affaan-m/ECC), rewritten from scratch.
- `reverse-engineering`: analyze your own or authorized binaries,
  file formats, or APIs: permission check first, static analysis
  before dynamic analysis in an isolated environment, protocol and
  file-format decoding proven with a small parser, and an
  evidence-based report with no credentials.
- `future-self-review` — review a change as the maintainer returning
  in two years, with no memory of why it was written: reconstruct
  the change cold from the repo, trace one path with `file:line`,
  and report blockers (intent, invariants, rollback, tribal
  knowledge) before any fix.
- `api-design` — design or review a REST API when adding endpoints,
  resources, pagination, status codes or error shapes. Adapted from
  the ECC `api-design` skill and rewritten for Hukix projects: it
  inventories the routes and manifest already in the project, keeps
  the scaffold health route and response shape it finds, and closes
  with the project's own tests, a live request per route and a
  `loophalt_scan` before the work is called done.

- `detail-data` — extract and detail project data for
  AI-assisted analysis and reporting, traced to source
  evidence rather than memory.
- `detail-team-process` — plan, run or review team rituals,
  delivery, reviews, incidents and stakeholder work.
- `dreaming` — run a nightly dreaming pass: build the repo
  improvement list and turn the top items into tasks.
- `self-teacher` — log mistakes and lessons to the error
  diary and run the weekly review promoting recurring lessons.
- `time-saver` — plan what to do and what to skip when the list
  is longer than the time available: fix the budget first,
  estimate in time with assumptions stated, score impact by who
  notices, and present a do / defer / skip split with the maths
  shown and buffer left over.

Load any one in a session with `use_skill` and read it as the
finished article before writing your own.

## The SKILL.md format

A skill is one Markdown file, in either of two layouts:

```
.hukix/skills/<name>/SKILL.md      # folder layout — the skill may
                                      # carry supporting files beside it
.hukix/skills/<name>.md            # flat layout — one file, no extras
```

Both layouts also work under `~/.hukix/skills/`. Both layouts also work inside a plugin bundle's `skills/` folder, registering namespaced `<plugin>:<name>` (see Plugin bundles in [cli-reference.md](cli-reference.md)). User-level skills
load first; a project skill with the same effective name (frontmatter
`name`, or the folder/file name when absent) replaces the user-level
skill completely. Other user-level skills remain available. A missing
user directory is fine and is not created by loading skills.
`/skills` shows each loaded skill's source as `project`, `user-level`, or
`plugin <name> (project|user-level)` for a plugin bundle's skills.

The file starts with a frontmatter block — simple `key: value` lines
between `---` lines. Only two keys are read (there is no YAML
dependency, and unknown keys are ignored):

```markdown
---
name: release-notes
description: Draft release notes from git history and the CHANGELOG when a release is cut
---

Step 1: ...
```

- `name` — the name the model passes to `use_skill`. If it is missing,
  the folder or file name is used instead, so be explicit anyway: a
  rename of the file should not silently rename the skill.
- `description` — one short line saying **when the skill applies**.
  This is the only part of the skill the model sees before loading it
  (see below), so write it as a trigger: "Use when …", "Draft … when …".
  A file with no frontmatter still loads; its description is empty and
  the model has almost nothing to match on.

Everything after the frontmatter is the body: the instructions the
model follows once it loads the skill. Write it as numbered steps with
concrete commands and file paths, not prose about the topic. A body
longer than 16,000 characters is truncated when loaded, so keep it
tight — move reference material into supporting files instead of
bloating the body.

### Supporting files and scripts

In the folder layout, the skill may carry extra files next to
`SKILL.md` — a checklist, a template, a helper script — and the body
refers to them by path relative to the skill folder. The model reads
them with the normal file tools (or runs a script with `run_shell`)
when the skill says to. Only `SKILL.md` itself is loaded by
`use_skill`; supporting files stay out of context until the skill
asks for them, which is the point — the body is the index, the files
are the detail.

## Skill vs slash command

Skills and custom slash commands both live under `.hukix/` and both
carry reusable instructions, but they are invoked differently:

| | Skill | Slash command |
|---|---|---|
| Lives in | `.hukix/skills/` or `~/.hukix/skills/` | `.hukix/commands/*.md` or `~/.hukix/commands/*.md` |
| Invoked by | the model, with `use_skill`, when a task matches the skill's description | the user, by typing `/name` in the REPL |
| Trigger | the one-line description in the system-prompt catalogue | the user typing the name |
| Arguments | none — the body is fixed instructions | `$ARGUMENTS` and `$1`..`$9` are substituted from the invocation |
| Frontmatter | `name` + `description` | none — the whole file is the prompt template |

Commands follow the same user-first, project-wins rule, using the
filename stem as the command name. `/help` shows each command's source.
`/clear` reloads both locations for skills and commands, so edits and
new project overrides take effect without restarting the session.

Rule of thumb: if the knowledge should be pulled in on its own
whenever the work calls for it — a procedure, a checklist, a house
style — write a skill. If it is an action the user explicitly asks
for by name — "summarise this file", "draft the weekly report" —
write a slash command. A skill the model never loads is a dead file;
a command nobody types is the same. Pick the one whose trigger
actually fires.

## Installing a pack from a git URL

A repository of skills (and custom commands) can be installed as a
pack instead of copying files by hand:

```bash
hukix skills install https://github.com/me/my-skills          # into ~/.hukix/skills/my-skills
hukix skills install https://github.com/me/my-skills --project  # into this project's .hukix/skills/
hukix skills list            # installed packs and their source URLs
hukix skills update my-skills  # git pull --ff-only, then re-validate
hukix skills remove my-skills
```

The pack name is the URL's last component (`--name NAME` overrides
it), an existing pack is only replaced with `--force`, and a
repository containing no `SKILL.md` and no `commands/*.md` files is
rejected without installing anything. Inside the pack, `<skill>/SKILL.md`,
`skills/<skill>/SKILL.md`, `.hukix/skills/<skill>/SKILL.md`, a
root `SKILL.md`, and `commands/<name>.md` layouts are all
discovered by the loaders, with the usual project-over-user
precedence.

## Testing a skill locally

A skill is ready when it loads, it fires, and it changes what the
model does. Check all three in under a minute:

1. **It loads.** Drop the file into `.hukix/skills/` and run
   `/skills` in a session — the name and description should be listed.
   If it is missing, check the layout (folder needs a `SKILL.md`
   inside it) and the frontmatter (a `---` block at the very top).
2. **It fires.** Start a session and give the model a task that
   matches the description — or tell it outright to load the skill
   with `use_skill`. `HUKIX_DEBUG=1` prints the effective system
   prompt at startup, so you can see the one-line catalogue entry the
   model actually matched on.
3. **It changes the work.** Give the model the same task with the
   skill file moved away and compare: if the output is identical, the
   body is restating what the model already does — make it more
   specific (exact commands, exact files, exact output format).
4. **It survives edits.** Skills are re-read on `/clear`, so edit the
   file and `/clear` instead of restarting the session.

The repo's own selftests exercise the shipped examples: they load
`.hukix/skills/` from the repo root and check each example parses,
has a one-line description, and returns its body through `use_skill`.
Run them with `python3 tests/selftest.py`. A new skill that ships in
a repo deserves the same treatment — a test that loads it and asserts
on its name, description and key steps, so a bad edit fails loudly.

## Planned batches

Batches of future skills are detailed before they are implemented,
so names and triggers do not collide: the Security batch (the next
50) is specified row by row in
[security-skills-batch.md](security-skills-batch.md), with the
trigger and checks for each skill. Implementing a row means shipping
it as a normal `.hukix/skills/<name>/SKILL.md` with selftest coverage,
as described above.

## Common mistakes

- **Oversized description.** Every skill's description rides in the
  system prompt of every session, one line per skill. A three-line
  description bloats every prompt and still does not teach the model
  anything — the body is where the detail lives. One short line,
  stating when the skill applies.
- **Missing trigger.** A description that says what the skill *is*
  ("Notes about releases") instead of when to use it ("Draft release
  notes … when a release is cut") never matches a task. The model
  cannot see the body until it loads the skill, so the description
  is the whole trigger. Write it as a condition, not a label.
- **Missing name.** Without `name:` in the frontmatter the skill
  takes the folder or file name. That works until someone renames
  the file — then every reference to the old name breaks. Set the
  name explicitly.
- **Body too long.** Bodies over 16,000 characters are truncated on
  load, silently cutting the steps the model needs most. Split the
  detail into supporting files and keep the body to the steps.
- **Frontmatter typos.** Only `name` and `description` are read, and
  only as `key: value` lines inside the opening `---` block. A
  misspelt key or a missing closing `---` is ignored, not reported —
  the skill loads with an empty description and never fires.
- **Secrets in a skill.** Skills are plain text in the repo, loaded
  into the model context. Never put keys, tokens or credentials in
  one — reference the environment variable or config file instead.

## Skill batch catalogues

- [Business and shops skills batch](business-shops-skills-batch.md) —
  the next 50 business/shops skills to detail, each with its trigger
  and verification step (#405).
- [Web and APIs skills batch](web-apis-skills-batch.md) — the next 50
  web/API skills from the 200 plan to detail, each with its trigger
  and verification step (#398).
- [Core skills batch 03](core-skills-batch.md) — the next 50 core
  skills in the skills-1000 plan to detail (planning, debugging,
  refactoring, review, release), each with its trigger and
  verification step (#417).
