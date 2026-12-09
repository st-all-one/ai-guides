# 00 - Index

OpenObserve 1.2.0 is a Rust observability backend for logs, metrics, traces and profiles. This is an
on-demand decision reference, not a tutorial: it records contracts, failure signals and verification
hooks for agents deploying, securing, tuning or integrating it. Every point fact resolves to
hooks for agents deploying, securing, tuning or integrating it. Every point fact resolves to a path
below `docs/` or `repo/` plus a 1-based line number in the pinned checkout (`VERSION`).
`v1.3.0-rc1` exists but is outside the snapshot; no RC behaviour is claimed.

The first decision is topological: local mode means SQLite and a single node, while HA means
PostgreSQL for metadata, NATS for coordination, object storage for parquet, and at least one of each
of five node roles (`docs/administration/configuration/environment-variables.md:24`,
`docs/architecture.md:34-60`). Everything else — retention, auth boundary, ingestion contract and
query path — follows from that choice.

## Measured surface

| Layer | Measurement | Evidence |
|---|---|---|
| Documentation | 539 markdown files, 84,085 lines at `b0c112b0` | `docs/getting-started.md:1-9` |
| Source | 10,683 files, 2,107 Rust files at `511456cd` | `repo/Cargo.toml` |
| Node roles | Router, ingester, compactor, querier, scheduler; `all` collapses them | `docs/architecture.md:10`, `docs/administration/configuration/environment-variables.md:26` |
| Single node | SQLite + local disk is the default; vendor test reports ~31 MB/s on Apple M2 | `docs/architecture.md:20-22` |
| HA prerequisites | Kubernetes/Helm, object storage, PostgreSQL, NATS, one node per role | `docs/architecture.md:38-45` |
| Meta vs data | PostgreSQL/or SQLite holds orgs, users, functions, alerts, schemas and file list; object storage holds parquet | `docs/architecture.md:58-60` |
| Configuration | Environment variables; `.env` example has seven root/storage/log entries | `docs/administration/configuration/environment-variables.md:14-17`, `repo/.env.example:1-7` |
| Storage format | `parquet` default, `vortex` opt-in; a format change affects new files only | `docs/administration/configuration/environment-variables.md:62` |
| Data dirs | `ZO_DATA_DIR`, `ZO_DATA_DB_DIR`, `ZO_DATA_WAL_DIR`, `ZO_DATA_STREAM_DIR` | `docs/administration/configuration/environment-variables.md:58-61` |
| Ingestion | `POST /api/{org}/{stream}/_json` with basic auth; single-record curl is documented | `docs/ingestion/logs/curl.md:9-13` |
| API auth | HTTP basic auth over base64 email:password; HTTPS required | `docs/reference/api/index.md:11-27` |
| Outbound safety | Loopback and private ranges are blocked unless SSRF vars are opted in | `docs/administration/configuration/environment-variables.md:51-52` |
| Capacity | Five resource classes; AWS-based spreadsheet, no universal hardware number | `docs/enterprise-setup/capacity-planning.md:13-27` |
| Root bootstrap | Password 8-128 chars with lower, upper, digit and special char | `docs/getting-started.md:54-58` |
| dev gates | Debug builds, fmt, clippy with `-D warnings`; no UI build for backend work | `repo/AGENTS.md` |

## Concept map

| Plane | Chapters | Decision it answers |
|---|---|---|
| Topology and deployment | `01`, `02` | Which roles, storage backend and installation method? |
| Configuration and storage | `03`, `04` | Which variables, directories, formats and retention? |
| Trust boundary | `05`, `06` | Who can ingest/query, and what can the server call? |
| Data path | `07`, `08`, `10`, `12` | How does data enter, get searched, alert and integrate? |
| Operations and measurement | `09`, `11`, `13`, `14` | How is it sized, observed, developed and run end to end? |

## Reading order by task

| Task | Start | Then |
|---|---|---|
| Deploy | `02-installation-and-deployment.md` | `01`, `03`, `04`, `14` |
| Secure | `05-security-and-authentication.md` | `06`, `03`, `12` |
| Tune | `09-performance-and-capacity.md` | `01`, `04`, `11` |
| Integrate | `07-ingestion-pipelines.md` | `08`, `10`, `12` |
| Develop | `13-developer-guide-and-internals.md` | `01`, `14` |
| Operate | `14-quick-reference.md` | `02`, `05`, `11` |

## Citation legend

| Token | Meaning | Example |
|---|---|---|
| `docs/` + `:line` | Line in the pinned docs checkout | `docs/architecture.md:10` |
| `repo/` + `:line` | Line in the pinned source checkout | `repo/.env.example:1-7` |
| `samples/` | Byte-identical slice of the corpus | `samples/ha-requirements.md` |
| `NN-file.md:line` | Line in this guide | `14-quick-reference.md:110` |
| `observed` / `derived` / `unverified` | Executed / author synthesis / not read | `15-coverage-and-limits.md` |

Coverage is measured in `15-coverage-and-limits.md`: four 20-item checklists (configuration,
security, performance, integrability) with an 85% documented floor. `16-minimal-verified-cut.md`
states the smallest verified model and the artifact budget. Run `python3 verify.py` here to recheck
citations, sample identity, sources and table integrity.

## Sources

- https://openobserve.ai/docs/
- https://openobserve.ai/docs/architecture/
- https://openobserve.ai/docs/getting-started/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/enterprise-setup/capacity-planning/
- https://openobserve.ai/docs/reference/api/
- https://openobserve.ai/docs/ingestion/logs/curl/
- https://github.com/openobserve/openobserve
- https://github.com/openobserve/openobserve-docs
