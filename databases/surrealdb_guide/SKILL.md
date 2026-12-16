---
name: surrealdb
description: >-
  SurrealDB 4.0.2 audited reference: multi-model records and typed IDs, optimized
  SurrealQL, filtering and aggregation, graph traversals, indexes and the planner,
  transactions and idempotency, schema evolution, authentication/JWT, permissions,
  row-level security and capabilities, vector search and embeddings, hybrid/Graph RAG,
  Agent Memory, MCP and AI frameworks, full-text search, observability, deployment,
  backup/HA, SDKs, testing and migration. Load when designing, querying, securing,
  tuning or operating SurrealDB, or when building AI retrieval and agent memory on it.
category: databases
version: 4.0.2 / cd9b86d
tags: [surrealdb, surrealql, multi-model, document, graph, vector, ai, agent-memory, mcp, rag, security, performance, hnsw, observability]
license: MIT
---

# SurrealDB 4.0.2

SurrealDB is a multi-model database in Rust: documents, graphs, vectors, full-text,
time series, geospatial values and relational tables share one ACID engine and one
query language (`samples/doc-index-what-is-surrealdb.mdx:7`). This skill is a router
plus the invariants that prevent the expensive mistakes; load only the chapter the
task needs.

## WHEN TO LOAD

- Designing records, typed IDs, schemafull tables, record links or graph edges.
- Writing or optimizing SurrealQL: `SELECT`, `CREATE`, `UPSERT`, `RELATE`, `LET`, `IF`, `FOR`.
- Filtering, sorting, grouping, paginating or reading a query plan.
- Defining B-tree, composite, unique, count, full-text, spatial, HNSW or DiskANN indexes.
- Building AI retrieval: embeddings, filtered KNN, hybrid search, reranking, Graph RAG.
- Adding agent memory or wiring agents through MCP, LangChain, LlamaIndex, Mastra, CrewAI.
- Hardening auth: system/record users, JWT/JWKS, record access, permissions, capabilities, TLS.
- Operating: embedded vs single node vs cluster, config, logs, metrics, backup, HA, upgrade.
- Migrating from PostgreSQL, MongoDB, Neo4j, CSV or JSONL; testing against a real instance.

## MEASURED SURFACE

| Fact | Value |
|---|---|
| Pinned engine | 4.0.2, commit `cd9b86d` |
| Documentation snapshot | 2026-12-16, commit `5e77402`; it announces 4.1.0 (`samples/doc-llms.txt:17`) |
| Guide | 20 numbered chapters, `00-index.md`, 344 byte-identical samples |
| Mechanical evidence | 2,078 citations, 131 SurrealQL blocks validated against 4.0.2 |
| Coverage | 96/100 checklist items documented; 4 unverified |
| Rule | Anything marked 4.1 in the docs is unverified against the pinned 4.0.2 binary |

## MENTAL MODEL

- A **record** is a document with a mandatory `id`. `person:one` is a key lookup, not a table scan.
- A **table** is a collection of records; it is created on first write unless the schema defines it.
- A **record link** is a field holding another record ID. A **graph edge** is its own record with `in` and `out`, created by `RELATE`.
- The same record can be read as a document, joined relationally, traversed as a graph, ranked as text and searched as a vector.
- Transactions cover records, indexes and synchronous events. Sequences, bucket files, `http::` calls and `ASYNC` events are outside the transaction boundary.

## CORE RULES

1. **Parameterize.** Bind `$value`; never interpolate user input into SurrealQL. Parameters are the injection boundary.
2. **Order explicitly.** In 4.x, results without `ORDER BY` have no guaranteed order (`samples/doc-llms.txt:19`).
3. **Address by record ID.** Use `FROM person:one` or a typed range instead of `WHERE id = ...` when the ID is already known.
4. **Schemafull for durable data.** Define table, fields, types and assertions. Keep schemaless only for staging or genuinely open documents.
5. **Index predicates you actually use.** Confirm with `EXPLAIN`; an index that does not match the predicate is pure write cost.
6. **Bound every read.** Project fields, `LIMIT`, and reason about fan-out before traversing `->edge->`.
7. **Keep transactions short.** Use `BEGIN`/`COMMIT`/`CANCEL` only when several statements must commit together; retry write conflicts.
8. **Make retries idempotent.** `UPSERT` on a natural key, or a `UNIQUE` index, not “check then insert”.
9. **Least privilege.** Root only to bootstrap. Prefer record access/JWT, table and field permissions, and deny-by-default capabilities.
10. **Version AI data.** Store embedding model, revision, dimension and normalization with every vector. Re-embedding is a migration.
11. **Fuse retrieval signals.** Vector, BM25 and graph candidates; over-fetch before a selective filter; measure recall, not only latency.
12. **Separate memory from storage.** Agent Memory is a product layer with sessions, facts, provenance, validity and lifecycle, not a synonym for a vector table.
13. **Back up before upgrade.** A 3.x datastore upgrades in place only with `SURREAL_EXPERIMENTAL_UPGRADE_FROM_3X=true`; RocksDB and SurrealML were removed in 4.0 (`samples/doc-llms.txt:19`).
14. **Treat MCP stdio as owner access.** Do not expose it to untrusted users; use HTTP with normal auth for shared databases.

## OPTIMIZED SURREALQL

The block below combines patterns documented across `samples/doc-reference-query-language-statements-define-indexes.mdx`, `samples/doc-reference-query-language-statements-select.mdx`, `samples/doc-reference-query-language-statements-relate.mdx` and `samples/doc-reference-query-language-statements-define-table.mdx`; it is validated against 4.0.2.

```surql
DEFINE TABLE doc SCHEMAFULL;
DEFINE FIELD title ON doc TYPE string;
DEFINE FIELD tenant ON doc TYPE string;
DEFINE FIELD embedding ON doc TYPE array<float>;
DEFINE INDEX doc_vec ON doc FIELDS embedding HNSW DIMENSION 4 DIST COSINE;

CREATE doc:one SET title = 'A', tenant = 't1', embedding = [0.1, 0.2, 0.3, 0.4];
CREATE doc:two SET title = 'B', tenant = 't2', embedding = [0.4, 0.3, 0.2, 0.1];

LET $q = [0.1, 0.2, 0.3, 0.4];
SELECT id, title, vector::distance::knn() AS dist
FROM doc
WHERE tenant = 't1' AND embedding <|1,20|> $q
ORDER BY dist;

RELATE person:ada->knows->person:grace;
SELECT ->knows->person.name FROM person:ada;

DEFINE TABLE todo SCHEMAFULL
  PERMISSIONS FOR select, create, update, delete WHERE owner = $auth.id;
DEFINE FIELD owner ON todo TYPE record<user> DEFAULT $auth.id READONLY;
```

| Goal | Prefer | Avoid | Why |
|---|---|---|---|
| One record | `SELECT * FROM ONLY person:one` | `SELECT * FROM person WHERE id = person:one` | Direct key access |
| Scalar output | `SELECT VALUE name FROM person` | Wrapping every row in an object | Less payload |
| One field from a link | `SELECT author.name FROM book` | Client-side join | One round trip |
| Pagination | `ORDER BY key LIMIT n START m` or cursor `WHERE key > $last` | Unordered `LIMIT` | Stable pages |
| Batch write | `INSERT INTO t [ {...}, {...} ]` | One `CREATE` per item | One transaction |
| Idempotent write | `UPSERT t:key SET ...` | `CREATE` on retry | Same final state |
| Conditional create | `UNIQUE` index + retry | `IF !(SELECT ...) CREATE` | Snapshot race |
| Multi-step invariant | `BEGIN; ...; COMMIT` | Independent statements | Atomicity |
| Vector + filter | `<|K, EF|>` with over-fetch | Filter only after `K` | Filter can empty the result |
| Full-text rank | `@@` with a `FULLTEXT` index | `string::contains` on large text | Index-backed |

## GRAPH RULES

- A record link is cheaper and simpler; an edge record is for metadata on the relationship, multi-hop patterns and bidirectional traversal.
- `->edge->table` follows outgoing edges; `<-edge<-table` follows incoming; `<->` follows both.
- Traversal can fan out and duplicate rows. Filter early, deduplicate when identity matters, and bound recursion.
- Put a `UNIQUE` index on `in, out` when exactly one edge per pair is required.
- Deleting either endpoint removes the edge; record links need an explicit `REFERENCE ON DELETE` policy.

## AI RETRIEVAL DEFAULTS

| Concern | Default rule |
|---|---|
| Embedding field | `array<float>` beside the source text and tenant metadata |
| Provenance | Store model, revision, dimension, normalization and `embedded_at` |
| Distance | Use the metric the embedding model was trained for; cosine usually needs normalization |
| Index | HNSW when the graph fits in RAM; DiskANN when the corpus does not |
| Filtered KNN | Over-fetch `EF`, or pre-filter; approximate KNN returns `K` before the `WHERE` |
| Hybrid | Fuse vector and BM25 with RRF; add graph density only for multi-hop questions |
| Rerank | Retrieve broadly, rerank narrowly; keep the original score for debugging |
| Chunking | Stable chunk IDs, section path, char offsets and a content hash for deduplication |
| Graph RAG | Entity and relation extraction is ETL; traversal supplies structure; vector supplies semantics |
| Agent Memory | Use Contexts for hard isolation, scopes for partitioning, and the product's reconciler for contradictions |
| Evaluation | Track recall@k, nDCG, latency, cost and stale-vector rate; one metric is not enough |

## SECURITY DEFAULTS

| Layer | Default | Consequence |
|---|---|---|
| Table permissions | `NONE` when omitted | Record users cannot read or write until granted (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:145`) |
| Field permissions | `FULL` when omitted | A field follows the table unless narrowed (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:147`) |
| System users | RBAC `OWNER`/`EDITOR`/`VIEWER` | Root is unrestricted by table permissions |
| Record users | Only `PERMISSIONS` allow access | Signup/signin logic is SurrealQL you write |
| JWT | `HS256` if no algorithm is given | A shared secret can both sign and verify; prefer RS/ES + JWKS (`samples/doc-learn-security-authentication-overview.mdx:25`) |
| Capabilities | Most disabled by default; deny beats allow at equal specificity | `--allow-all` is never a production default |
| Guest access | Off unless `--allow-guests` | Public data needs both the flag and table permissions |
| Sessions | No expiry by default | Set `DURATION FOR SESSION` and `FOR TOKEN` |
| Tokens | One hour by default | Shorten them; protect against XSS |
| MCP stdio | Owner on every call | Local trusted machine only |
| TLS | Not implied by the binary listening | Terminate at proxy or use `--web-crt`/`--web-key` |

## DEFAULT COMMANDS (4.0.2 forms)

The 4.1 documentation groups these under `surreal db ...` (`samples/doc-llms.txt:17`); the pinned 4.0.2 binary uses the forms below.

| Task | Command |
|---|---|
| Install CLI + database | `curl -sSf https://install.surrealdb.com \| sh` |
| Start in memory | `surreal start memory` |
| Start on disk | `surreal start surrealkv:/data/app.db` |
| Container | `docker run --rm -p 8000:8000 surrealdb/surrealdb:latest start` |
| REPL / one query | `surreal sql --endpoint memory --namespace main --database main --pretty` |
| Import | `surreal import --namespace main --database main --endpoint http://localhost:8000 dump.surql` |
| Export | `surreal export --namespace main --database main --endpoint http://localhost:8000 -` |
| MCP server | `surreal mcp memory` (stdio) |
| Version | `surreal version` |
| Upgrade help | `surreal upgrade` |

## FAILURE SIGNATURES

| Symptom | Likely cause | Fix |
|---|---|---|
| Query returns rows in different order | No `ORDER BY` (`samples/doc-llms.txt:19`) | Add a deterministic order |
| `TableScan` in `EXPLAIN` | No matching index | Index the predicate or use a record range |
| Write conflict at `COMMIT` | Overlapping transactions | Retry the whole block with jitter |
| Duplicate created under concurrency | Check-then-insert without `UNIQUE` | Unique index + retry |
| KNN returns too few rows with a filter | Approximate `K` before `WHERE` | Raise `EF`/over-fetch or pre-filter |
| Vector results look random | Dimension/model/normalization mismatch | Re-embed and rebuild the index |
| 401 after token works | Session expired or token invalid | Re-authenticate; check `exp`/`nbf` |
| 403 instead of empty result | Guest or capability denied | Check `--allow-guests` and capabilities |
| Empty result instead of 403 | Table/field `PERMISSIONS` rejected the row | Treat empty as denial |
| `http::` denied | Network capability | Allow the exact target |
| `surreal db ...` unknown subcommand | 4.1 CLI form on 4.0.2 | Use `surreal start/sql/mcp/...` |
| Upgrade fails after 3.x | In-place upgrade flag absent | Back up and set `SURREAL_EXPERIMENTAL_UPGRADE_FROM_3X=true` (`samples/doc-llms.txt:19`) |

## FILE MAP (load only what the task needs)

| Focus | File |
|---|---|
| Install, CLI, in-memory, file-backed, Docker, first query | `01-instalacao-e-primeiros-passos.md` |
| Records, typed IDs, document shapes, `none` vs `null`, namespaces | `02-modelo-de-dados-e-record-ids.md` |
| Statements, `LET`, `IF`, `FOR`, `RETURN`, `THROW`, operators, idioms | `03-surrealql-sintaxe-otimizada.md` |
| `WHERE`, `FROM`, `ORDER`, `GROUP`, `LIMIT`, `START`, `SPLIT`, `OMIT`, `FETCH`, `EXPLAIN` | `04-filtragem-projecao-e-agregacao.md` |
| Record links vs edges, `RELATE`, `->`, recursion, duplicates | `05-grafos-e-traversals.md` |
| Index kinds, `DEFINE INDEX`, planner choice, `EXPLAIN` | `06-indices-e-planejador.md` |
| Plan reading, cardinality, projection, streaming, live queries, budgets | `07-performance-e-consultas.md` |
| Snapshot isolation, conflicts, retry, `BEGIN`/`COMMIT`/`CANCEL`, idempotency | `08-transacoes-concorrencia-e-idempotencia.md` |
| Schemafull vs schemaless, assertions, computed fields, events, migrations | `09-schema-migracoes-e-evolucao.md` |
| Users, access methods, JWT, record access, token handling | `10-seguranca-autenticacao-e-jwts.md` |
| Table/field permissions, RLS, capabilities, hardening | `11-autorizacao-rls-e-capabilities.md` |
| Vectors, HNSW/DiskANN, distance, filtered KNN, dimension, re-embedding | `12-ia-vector-search-e-embeddings.md` |
| Hybrid search, RRF, Graph RAG, chunking, provenance | `13-ia-rag-hybrid-search-e-grafos.md` |
| Agent Memory architecture, lifecycle, recall, sessions, operations, MCP | `14-ia-agent-memory.md` |
| Database MCP, agent skills, AI frameworks and SDK integration | `15-ia-mcp-e-frameworks.md` |
| Analyzers, tokenizers, BM25, highlights, FTS vs vector vs graph | `16-full-text-search-e-analyzers.md` |
| Errors, logs, metrics, tracing/OTLP, slow query, audit | `17-observabilidade-logs-e-erros.md` |
| Embedded/single/cluster, config, backup, HA, scaling, upgrade | `18-deploy-operacao-backup-ha.md` |
| SDKs, protocols, tests, migration, extensions | `19-sdks-testes-e-migracao.md` |
| Anti-patterns, verified path, coverage checklists | `20-antipadroes-caminho-verificado-e-cobertura.md` |
| Scope, version map, citation contract | `00-index.md` |

## READ ORDER

- New project: `01` → `02` → `03` → `04` → `09`.
- Query slow or wrong: `06` → `07` → `04`.
- Graph or AI retrieval: `05` → `12` → `13` → `16`.
- Agent product: `14` → `15` → `11`.
- Exposing an API: `10` → `11` → `17`.
- Production: `18` → `17` → `20`; before any upgrade read the 3.x→4.x notes in `00`.

## VERIFICATION

- `python3 verify.py` checks every sample hash, every `samples/<file>:<line>` citation and uncited code fences.
- Every `surql` block in the chapters is parsed by the pinned 4.0.2 binary; a block that the pinned parser rejects is marked as a later-version example or converted to text.
- Claims that the corpus cannot support are unverified; comparisons with other databases are marked as contrasts, never as SurrealDB behaviour.

## NON-GOALS

- Not a from-scratch SQL tutorial.
- Not a benchmark report: no latency or throughput numbers are invented.
- Not a substitute for the product's own pricing, licensing or Enterprise support terms.
- Not a guarantee that a 4.1-only example runs on 4.0.2.

## PREREQS

Basic SQL, JSON and async programming; a local `surreal` binary or Docker image.
