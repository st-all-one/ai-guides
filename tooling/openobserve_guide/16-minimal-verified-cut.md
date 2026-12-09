# 16 - Minimal verified cut

The smallest model that answers the four requested decision axes has **five facts and three knobs**.
Anything beyond it is either derivable from the pinned corpus or an integration detail that belongs
in a dedicated chapter. This cut is the sufficiency test for the dossier: if a question forces a new
field, the model — not the question — is wrong.

## Five facts

| # | Fact | Consequence | Evidence |
|---:|---|---|---|
| 1 | Local mode = single node + SQLite; cluster mode = PostgreSQL + NATS + object storage | Meta store choice is decided before install | `docs/administration/configuration/environment-variables.md:24`, `docs/architecture.md:38-45` |
| 2 | Five roles compose a cluster; `ZO_NODE_ROLE` accepts a comma-separated list | Scale roles independently or collapse to `all` | `docs/architecture.md:10`, `docs/administration/configuration/environment-variables.md:26` |
| 3 | Data lands in WAL/local disk, then parquet/vortex in object storage; metadata holds the file list | Durability window and backup boundary are distinct | `docs/architecture.md:58-70`, `docs/administration/configuration/environment-variables.md:62` |
| 4 | API uses HTTP basic auth; ingestion carries org/stream in path or gRPC headers | Auth and routing are visible at the request boundary | `docs/reference/api/index.md:11-27`, `docs/administration/configuration/environment-variables.md:42-43` |
| 5 | Outbound requests are SSRF-gated; loopback/private ranges need explicit opt-in | Webhooks and enrichment URLs are a trust decision | `docs/administration/configuration/environment-variables.md:51-52` |

## Three knobs

| Knob | Controls | Default | Evidence |
|---|---|---|---|
| `ZO_LOCAL_MODE` | SQLite single node vs PostgreSQL cluster | `true` | `docs/administration/configuration/environment-variables.md:24` |
| `ZO_NODE_ROLE` | Which pipeline stages this node runs | `all` | `docs/administration/configuration/environment-variables.md:26` |
| `ZO_DATA_DIR` / `ZO_DATA_WAL_DIR` | Persistent state and the in-flight durability window | `./data/openobserve/` and `./data/openobserve/wal/` | `docs/administration/configuration/environment-variables.md:58-60` |

## Sufficiency questions

| # | Question | Answered by | New field needed? |
|---:|---|---|---|
| 1 | Can I start on one machine with local disk? | fact 1, knob 1 | no |
| 2 | What breaks if I add a second node without PostgreSQL? | fact 1 | no |
| 3 | Can queriers scale separately from ingesters? | fact 2, knob 2 | no |
| 4 | Why do alerts and dashboards survive ingester restarts? | fact 1, fact 3 | no |
| 5 | Which directory must survive a container recreate? | knob 3 | no |
| 6 | Does switching to vortex rewrite old parquet? | fact 3 | no |
| 7 | How do I authenticate a REST call? | fact 4 | no |
| 8 | How does OTLP carry org and stream? | fact 4 | no |
| 9 | Can a webhook target localhost? | fact 5 | no |
| 10 | Can a webhook target `10.0.0.0/8` by default? | fact 5 | no |
| 11 | Where is the file list for parquet stored? | fact 1, fact 3 | no |
| 12 | Is there a universal RAM/CPU number for production? | no — capacity depends on workload and uses the AWS-based sheet | no |

Twelve questions, zero new fields. The model is sufficient for the four requested axes.

## Rejected models

| Rejected | Why |
|---|---|
| One entity per node role in a custom inventory | Roles are environment flags, not persistent domain objects |
| Duplicating the full environment-variable table here | It lives in `03-configuration-environment.md`; duplication rots |
| Storing the parquet file list or schema in the guide | It is already metadata in SQLite/PostgreSQL (`docs/architecture.md:58`) |
| Inventing a fixed hardware sizing table | Docs provide a spreadsheet and workload-dependent inputs only (`docs/enterprise-setup/capacity-planning.md:21-27`) |
| Treating SIEM as the base hardening guide | SIEM is enterprise/cloud and Alpha on Cloud (`docs/user-guide/security/index.md:9-16`) |

## Artifact budget

| Artifact | Budget | Enforced by |
|---|---|---|
| Chapters | 17, each 5-8 KB, never >10 KB | `verify.py` tree + manual spot check |
| Documentation total | ≤140 KB including `SKILL.md`, excluding corpus (measured 139.3 KB) | manual size check |
| Samples | 6 byte-identical slices + manifest | `verify.py` sample-identity |
| Coverage | 4 × 20 items, ≥17 documented each | `verify.py` coverage |
| Sources | ≥6 official URLs per chapter | `verify.py` sources |
| Tables | consistent pipe count per row | `verify.py` table |

## Sources

- https://openobserve.ai/docs/architecture/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/reference/api/
- https://openobserve.ai/docs/enterprise-setup/capacity-planning/
- https://openobserve.ai/docs/user-guide/security/
- https://openobserve.ai/docs/getting-started/
- https://github.com/openobserve/openobserve
