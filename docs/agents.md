# Sub-agent definitions

Sub-agents are reusable, named agent roles a team can share in the repo.
Instead of describing the same role in every ad-hoc `spawn_agent` task,
write it once as a Markdown file and delegate to it by name.

## Built-in roles

Three roles ship with the agent and appear in the catalogue alongside
your own definitions — no setup needed:

| Role | Tools | For |
|------|-------|-----|
| `explore` | Read-only | Search the codebase and report back with file:line findings |
| `plan` | Read-only | Explore, then produce a numbered step plan |
| `general` | All tools | A self-contained sub-task carried through to completion |

Explore and plan physically cannot write: their allowed list is
exactly the read-only tool set (`read_file`, `grep`, `search_code`,
`list_files`, … — no `run_shell`, no file writes) and their deny list
names every write tool, so the dispatcher refuses a write attempt
instead of running it. A definition file named `explore.md`,
`plan.md` or `general.md` (user-level or project) overrides the
built-in of the same name, which is how you tune a built-in's prompt
or tool surface. `/agents` labels built-ins with source `built-in`.

## Where definitions live

| Location | Scope |
|----------|-------|
| Built-in (`explore`, `plan`, `general`) | Every project, unless overridden |
| `.hukix/agents/*.md` | This project |
| `~/.hukix/agents/*.md` | Every project, for this user |
| `.nexvora/agents/*.md`, `~/.nexvora/agents/*.md` | Legacy spelling, still loaded |
| `<plugin>/agents/*.md` in `.hukix/plugins/` or `~/.hukix/plugins/` | Plugin bundle; registers namespaced `<plugin>:<name>` (see Plugin bundles in [cli-reference.md](cli-reference.md)) |

A project definition overrides a user-level definition of the same
name, and a `.hukix` definition overrides a `.nexvora` one. A shipped
example, `reviewer`, lives in the repo's own `.hukix/agents/`.

## Format

One flat `*.md` file per agent. Frontmatter is the simple `key: value`
block between `---` lines at the top (the same format as skills):

```markdown
---
name: reviewer
description: Review code read-only and report findings; never edits files
tools: read_file, read_many_files, list_files, grep, search_code
---

You review code. You never change it.

1. Read the files you are asked about before judging them.
2. Report findings grouped by severity, each with file:line, what is
   wrong, why it matters, and the concrete fix.
```

Frontmatter keys:

- `name` — the name the main agent and the REPL use. Defaults to the
  filename stem, so `reviewer.md` without a `name` key is `reviewer`.
- `description` — one line. This is the trigger the main agent matches
  a task against, so write what the agent is for, not how it works.
  Keep it to one line, at most 120 characters.
- `tools` (or `allowed_tools`) — comma-separated tool names the agent
  may use. When absent, the agent may use any tool.
- `disallowed_tools` — comma-separated tool names the agent may never
  use. Disallowed wins over the allowed list.
- `model` — recorded for now; it does not switch the child's model.

The body is the agent's instructions, appended to the child's system
prompt when it runs as that agent.

## Using a sub-agent

The main agent sees the catalogue in its system prompt and delegates
with the `spawn_agent` tool, passing the name in the `agent` argument.
In the REPL, force one turn to run as a named agent with an `@name`
mention:

```
hukix> @reviewer review the auth module
```

`/agents` lists the loaded definitions and their source
(`built-in`, `project`, `user-level`, or `plugin <name> (project|user-level)`
for a plugin bundle's agents). `/clear` re-loads definitions edited
mid-session, like skills.

## How tool restrictions are enforced

Restrictions are enforced in the dispatcher (`run_tool`), not just
requested in prose: when a context runs as a named agent, any tool
call outside its definition is refused with an error naming the
definition and the allowed tools, and the file is never touched.
One honest limit: the tool schema the model sees is still the full
set (it is built once per process), so a restricted child may *try* a
disallowed tool — it just cannot *run* it.

## Common mistakes

- A typo in `tools` is not dropped silently: it is recorded in the
  definition's `invalid_tools` and the name is still enforced as
  written, so check the spelling against the Tools table in the
  README (MCP tools use their full `mcp__...` name).
- An allowed list that omits `spawn_agent` also means the child cannot
  delegate further. Include `spawn_agent` (and/or `spawn_agents`) in
  `tools` when a definition is meant to nest.
- A definition with no `description` still loads, but the main agent
  has nothing to match a task against, so it will rarely be picked.

## Nesting and the depth cap

Sub-agents may spawn their own sub-agents, up to a configurable depth
cap. Depth counts sub-agent levels below the main agent (depth 0):
with the default `max_sub_agent_depth` of 2, a sub-agent at depth 1
may spawn a grandchild at depth 2 — a three-level delegation counting
the main agent — and no deeper. Set the cap in `.hukix.json`
(`"max_sub_agent_depth": 3`) or with `--max-sub-agent-depth`; `1`
restores single-level delegation and `0` disables spawning. Because
every spawn strictly increases depth, the cap is also the cycle
prevention: an agent that keeps delegating to itself hits the cap and
`spawn_agent` returns a clear depth-cap error to its parent, which
can then do the work itself.

Depth is visible in the logs — every line a child prints is tagged
`[sub-agent depth=1/2]`, `[sub-agent depth=2/2]`, and so on, with a
starting/finished line per child. Accounting is hierarchical: a
child's steps, token usage and estimated spend — including its own
descendants', folded back level by level — count against the parent's
totals, its `--max-steps` budget, and the session token/spending caps,
so nesting cannot spend past a budget the parent could not.

Nesting never widens tool restrictions: a named agent's allowed and
disallowed tools are merged into every descendant's (intersected with
the child's own definition when it has one), so a read-only agent
cannot write through an unrestricted grandchild.

## Worktree isolation

Parallel sub-agents editing one working tree will corrupt each
other's work. Pass `isolation: "worktree"` to `spawn_agent` or
`spawn_agents` and each child runs in its own temporary git worktree
on a scratch branch (`hukix/sub-agent-*`, under the system temp
directory) instead of the shared project root. The child starts from
the committed HEAD, not the parent's uncommitted changes.

On completion the child's changes are summarised (diff stat) and
returned as a patch in its result, ready for the parent to apply
with `git apply` in the project root; pass `on_complete: "discard"`
to report only the stat and throw the changes away instead. The
worktree and its scratch branch are removed on success, failure and
interruption, so a child's changes are never silently left behind —
a failing child still reports its disposition in its result slot.
Worktree isolation needs a git repository; outside one it is a clean
error, and the default (no `isolation`) keeps the old shared-tree
behaviour.

The detached-run counterpart is `hukix run --detach --worktree`
(issue #391): a background run gets the same kind of temporary
worktree (branch `hukix/run-<id>`), and its changes come back as
`.hukix/runs/<id>/changes.patch` when it finishes instead of being
left in the main checkout. See "Detached background runs" in
[cli-reference.md](cli-reference.md).
