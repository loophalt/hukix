- New `postgres-patterns` skill (fixes #518): shipped skill at
  `.hukix/skills/postgres-patterns/SKILL.md`, adapted from the
  ECC skill concept and rewritten in original words — indexes
  matched to real queries with EXPLAIN first, constraints in
  the schema not just the app, transactions around multi-write
  flows, bounded connection pooling, and N+1 avoided with
  joins/LATERAL, with a before/after EXPLAIN worked example
  and a proof check. Registered in `docs/writing-skills.md`
  and asserted by the shipped-examples selftest; no new
  selftests added, existing assertions extended.
