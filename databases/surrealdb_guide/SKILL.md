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
tags: [surrealdb, surrealql, multi-model, document, graph, vector, ai, agent-memory, mcp, rag, security, performance, hnsw]
license: MIT
---

# SurrealDB 4.0.2

Multi-model database in Rust: documents, graphs, vectors, full-text, time series,
geospatial and relational data in one ACID engine and one query language
(`samples/doc-index-what-is-surrealdb.mdx:7`). This skill is a router: load only the
chapter the task needs.

## USE WHEN

- Designing records, typed IDs, schemafull tables, links or graph edges.
- Writing or optimizing SurrealQL: `SELECT`, `CREATE`, `UPSERT`, `RELATE`, `LET`, `IF`, `FOR`.
- Filtering, sorting, grouping, paginating or debugging a query plan.
- Defining indexes, HNSW/DiskANN vector indexes, analyzers or full-text indexes.
- Building AI retrieval: embeddings, vector KNN with filters, hybrid search, Graph RAG.
- Adding agent memory or connecting agents through MCP / LangChain / LlamaIndex / Mastra.
- Hardening auth: users, JWT, record access, table/field permissions, capabilities, TLS.
- Operating: embedded vs single node vs cluster, config, logs, metrics, backup, HA, upgrade.
- Migrating from PostgreSQL, MongoDB, Neo4j, CSV or JSONL; testing against a real instance.

## CORE RULES

1. **Parameterize.** Bind `$value`; never interpolate user input into SurrealQL. Parameters are the injection boundary.
2. **Order explicitly.** In 4.x, results without `ORDER BY` have no guaranteed order (`samples/doc-llms.txt:19`).
3. **Address by record ID.** `person:one` is a key lookup; ranges over IDs suit time series. Do not scan a table for an ID you already have.
4. **Schemafull for durable data.** Define table, fields, types and assertions; keep schemaless only for staging or truly open documents.
5. **Index predicates you actually use.** Verify with `EXPLAIN`; an index that does not match the predicate is pure write cost.
6. **Bound every read.** Project fields, `LIMIT`, and reason about fan-out before traversing `->edge->`. Deduplicate traversal results when needed.
7. **Transactions are explicit when they must span statements.** Use `BEGIN`/`COMMIT`/`CANCEL`, keep them short, and retry write conflicts. `UPSERT` plus a natural key is the idempotent write.
8. **Least privilege.** Root only to bootstrap. Prefer JWT/record access, field- and table-level permissions, and deny-by-default capabilities; never expose `--allow-all` to untrusted clients.
9. **AI data is versioned.** Store the embedding model, revision, dimension and normalization with each vector. Re-embedding is a migration, not an update in place.
10. **Hybrid beats single-signal.** Fuse vector, BM25 and graph candidates; over-fetch before filtering; evaluate recall, not just latency.
11. **Agent Memory is a product layer.** It is not a synonym for a vector table; use its sessions, facts, provenance, lifecycle and MCP surface when the task is agent memory.
12. **Back up before upgrade.** A 3.x datastore upgrades in place only with `SURREAL_EXPERIMENTAL_UPGRADE_FROM_3X=true`; RocksDB and SurrealML were removed in 4.0 (`samples/doc-llms.txt:19`).

## DEFAULT COMMANDS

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

## PREREQS

Basic SQL, JSON and async programming; a local `surreal` binary or Docker image.
Every example is validated against the pinned 4.0.2 binary where the corpus permits.
