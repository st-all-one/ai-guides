---
name: openobserve
description: >-
  OpenObserve 1.2.0 audited reference: single-node vs HA topology, environment-variable surface,
  object storage and WAL, roles and retention, authentication and SSRF boundaries, ingestion formats,
  SQL and streaming search, alerts, REST API, capacity, self-observability and source conventions.
  Load when deploying, configuring, securing, tuning, integrating or debugging OpenObserve.
category: tooling
version: 1.2.0 / 511456cd
tags: [openobserve, observability, rust, kubernetes, helm, otlp, sql, alerts, rest-api, security]
license: MIT
---

# OpenObserve 1.2.0

Auditable dossier of a self-hosted observability backend. Scope, corpus hashes and citation contract
live in `00-index.md`. Every point fact carries a `docs/...:line` or `repo/...:line` token; unread
claims are `unverified` in `15-coverage-and-limits.md`.

## When to load

- Deciding single-node (SQLite) versus HA (PostgreSQL + NATS + object storage).
- Choosing node roles, storage backend, WAL placement, file format and retention.
- Setting environment variables, root credentials, proxy trust or SSRF gates.
- Hardening authentication, organizations, API keys, webhooks and outgoing requests.
- Ingesting logs, metrics, traces or profiles through HTTP/OTLP and building pipelines.
- Writing SQL/full-text searches, dashboards, alerts and notification rules.
- Integrating through the REST API, SDKs, Terraform, Grafana, Prometheus or MCP.
- Sizing capacity, diagnosing ingestion/query/alert failures or following source conventions.
- Running the verified end-to-end deployment path in `14-quick-reference.md`.

## Invariants

1. **Mode decides the meta store.** Local mode uses SQLite; cluster mode needs PostgreSQL.
2. **HA requires object storage.** Local disk storage is not supported in HA.
3. **Five roles compose a cluster.** Router, ingester, compactor, querier and scheduler; `all` collapses them.
4. **Configuration is environment.** `.env`, process env and Helm values are separate entry points.
5. **WAL is a durability window.** Ingesters batch in memory and local disk before flushing to object storage.
6. **Outbound requests are gated.** Loopback and private ranges require explicit SSRF opt-ins.

## File map

| File | Content |
|---|---|
| `00-index.md` | Measured surface, concept map, reading order, citation contract |
| `01-architecture-and-components.md` | Node roles, write/read path, WAL, meta store, coordination |
| `02-installation-and-deployment.md` | Binary, Compose, systemd, Helm/Kubernetes/operator, HA, upgrades |
| `03-configuration-environment.md` | Environment-variable catalog, precedence, ports, secrets |
| `04-storage-and-retention.md` | Object storage, local disk, WAL, Parquet/Vortex, compaction, retention |
| `05-security-and-authentication.md` | Root/admin, organizations, RBAC, SSO, tokens, proxy trust, SSRF |
| `06-hardening-and-supply-chain.md` | Containers, secrets, network boundaries, updates, audit, rate limits |
| `07-ingestion-pipelines.md` | JSON/OTLP/Fluent Bit/Vector/Syslog/HEC, pipelines, rejection rules |
| `08-query-and-sql.md` | SQL dialect, full-text search, streaming endpoints, traces, PromQL |
| `09-performance-and-capacity.md` | Cardinality, partitioning, caching, compaction, role groups, sizing |
| `10-alerts-and-notifications.md` | Rules, conditions, schedules, destinations, dedup, templates |
| `11-logs-errors-and-health.md` | Self-metrics, logs, health, failure signals and triage order |
| `12-api-and-integrations.md` | REST auth and calls, SDKs, Terraform, Grafana, Prometheus, MCP |
| `13-developer-guide-and-internals.md` | Build, workspace layout, lint/format gates, source rules, tests |
| `14-quick-reference.md` | Verified deployment path, decision tables, commands, failure signals |
| `15-coverage-and-limits.md` | Four 20-item checklists and known limits |
| `16-minimal-verified-cut.md` | Smallest verified model and artifact budget |
| `samples/` | Six byte-identical corpus slices |
| `verify.py` | Mechanical verifier for tree, citations, provenance and coverage |

## Citation contract

`docs/`, `repo/` and `samples/` resolve into the pinned corpus listed in `VERSION`; line numbers are
1-based and inclusive; `observed` = executed, `derived` = author synthesis, unread = `unverified`.
Run `python3 verify.py` here to re-check citations, sample identity and coverage.
