---
name: postgres-patterns
description: Use when designing or reviewing a Postgres schema, query, index or transaction in a Hukix app
---

Postgres is the database Hukix should reach for when an app outgrows
a file: real constraints, real transactions, and indexes that match
the queries the app actually runs. Most Postgres pain in small apps
is not exotic — it is a missing index, a rule enforced only in code,
or a loop of queries where one join would do.

1. Match indexes to real queries, EXPLAIN first. Do not index a
   column because it feels important. Take the slow query as the app
   really sends it, run `EXPLAIN (ANALYZE, BUFFERS)` on data of
   realistic size, and read the plan: a `Seq Scan` on a big table
   with a selective `WHERE` is the index asking to exist. Build the
   index for the whole predicate and sort, in that order — for
   `WHERE user_id = $1 ORDER BY created_at DESC`, the useful index
   is `(user_id, created_at DESC)`, not two single-column indexes.
   Re-run EXPLAIN after and keep both plans; an index nobody
   measured is a write tax with no proven benefit.

2. Put constraints in the schema, not just the app. The database is
   the last line every writer shares, including scripts, imports and
   the next service. Declare what must always be true: `NOT NULL`
   where a value is required, `UNIQUE` where duplicates are bugs,
   `CHECK` for ranges and allowed states, foreign keys for
   references, and `ON DELETE` behaviour chosen on purpose instead
   of inherited by accident. App-level validation still matters —
   it gives the friendly error — but it is the courtesy, the
   constraint is the guarantee.

3. Wrap multi-write flows in one transaction. If a flow writes two
   rows that must agree — an order and its line items, a balance
   debit and its ledger entry — either both land or neither does:
   `BEGIN; ... COMMIT;`, with the whole unit retried on a
   serialisation failure rather than half-applied. Keep transactions
   short: never hold one open across a network call, a user think
   time, or a file upload, because the locks it holds block everyone
   else. Read-then-write checks ("only insert if absent") belong
   inside the transaction or, better, in a unique constraint with
   `INSERT ... ON CONFLICT`.

4. Pool connections; do not open one per request. Each Postgres
   connection is a server process with real memory cost, so an app
   that connects per request falls over exactly when traffic
   arrives. Use the framework's pool (or PgBouncer in transaction
   mode in front of several app instances), size it deliberately —
   tens, not hundreds, for a small app — and set a statement timeout
   so one runaway query cannot pin a pooled connection forever.

5. Kill N+1 with joins or LATERAL, not with hope. Fetching a list
   and then querying once per row turns 50 orders into 51 round
   trips. Join the related rows in the same query, aggregate with
   `GROUP BY`, or use `LATERAL` when each row needs its own
   top-N slice (the latest event per user is the classic case).
   When the ORM hides the queries, log them in development and
   count; the fix is verified by the count dropping, not by the
   code looking tidier.

Worked example: an orders page lists one user's recent orders and
feels slow. The query is
`SELECT * FROM orders WHERE user_id = $1 ORDER BY created_at DESC LIMIT 20`.
`EXPLAIN (ANALYZE, BUFFERS)` before any index shows
`Seq Scan on orders ... Rows Removed by Filter: 481203` and
`Execution Time: 212.4 ms`. Adding
`CREATE INDEX orders_user_created_idx ON orders (user_id, created_at DESC)`
and re-running shows `Index Scan using orders_user_created_idx`,
no sort step, and `Execution Time: 0.31 ms`. The before/after plans
go in the PR description, so the reviewer sees the proof, not a
promise. (Figures are illustrative of the shape to report; always
paste the real plans from the actual database.)

Proof check: every new index ships with its before/after EXPLAIN
output on realistic data, every invariant the app relies on exists
as a schema constraint (try violating it with a raw `INSERT` and
watch Postgres refuse), multi-write flows run inside one
transaction, the app connects through a bounded pool with a
statement timeout, and the query log for a list page shows a
constant query count as the page size grows. Then run the project
tests and `loophalt_scan` before calling it done.

When NOT to use this skill: a throwaway prototype or a single-user
tool with a few hundred rows does not need pooling, tuning or
index archaeology — plain tables and honest constraints are enough.
And do not reach for Postgres-specific machinery when the app must
stay portable across databases; keep those queries in the portable
subset on purpose.

---
Adapted for Hukix from the ECC `postgres-patterns` skill concept
(affaan-m/ECC, MIT licence), rewritten from scratch in original
words for the apps Hukix scaffolds; no ECC text is copied.
