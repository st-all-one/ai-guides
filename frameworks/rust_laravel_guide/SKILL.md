---
name: rust-laravel
description: >-
  Rust Laravel (Laravel for Rust) v0.3.0 audited reference: Axum/Tokio lifecycle, Cargo feature gates,
  typed request validation, MiniJinja templates and forms, Inertia/React UI, rate limiting, CSRF,
  encryption and authorization, async performance and server limits, caches, queues and workflows,
  Eloquent-style models and SQL, tracing/OTLP, testing and deployment. Load when writing or reviewing
  a rust-laravel application, choosing features, hardening forms or auth, or debugging performance.
category: frameworks
version: 0.3.0 / 62508d22
tags: [laravel-rust, rust-laravel, axum, tokio, minijinja, inertia, validation, forms, security, performance, queues]
license: MIT
---
# Rust Laravel 0.3.0 (beta)

Audited snapshot of `laravel/rust-framework` at commit `62508d22f57fbba9ad9b69531415332611615659`
(branch `0.x`, tag `v0.3.0`). 956 files, 780 Rust sources, 70 documentation pages. Workspace pins
version `0.3.0`, edition `2024`, `rust-version = "1.99"` (`samples/doc-Cargo.toml:218,219,220,221`).

**This is the Rust framework, not PHP Laravel 13.** The PHP guide lives in `../laravel13_guide`.
The framework is in beta: before 1.0 a minor release may break the public API and Cargo treats it as
incompatible; patch releases never require application changes (`samples/doc-README.md:5`,
`samples/doc-UPGRADE.md:5`).

## FILE MAP (load only what the task needs)

| Focus | File |
|---|---|
| Install, CLI, Rust/Node floors, generated stack, beta status | `01-instalacao-e-fundamentos.md` |
| Lifecycle, Axum/Tokio, routing, middleware, container, context | `02-arquitetura-e-ciclo-de-vida.md` |
| Config and Cargo features (default `inertia`+`minijinja`, DB, redis, s3, sqs, ses, reverb, search, OTLP) | `03-configuracao-e-features.md` |
| CSRF, sessions, cookies, encryption, hashing, authz, rate limits, CSP | `04-seguranca.md` |
| `Result`/error rendering, logs, redaction, shutdown failures | `05-erros-e-logs.md` |
| `tracing`, OTLP, OTEL_* env, health/up, SLIs, correlation | `06-telemetria-e-observabilidade.md` |
| Async perf, blocking work, server limits, shutdown, budgets | `07-performance-e-estabilidade.md` |
| Cache, queues, jobs, concurrency, workflows, scheduling | `08-cache-filas-e-workflows.md` |
| Drivers, query builder, models, relationships, migrations, transactions | `09-banco-e-modelos.md` |
| End-to-end verified form (routes, typed input, handler, React `<Form>`), rules, old input/errors, Inertia forms, a11y | `10-validacao-e-formularios.md` |
| MiniJinja, escaping, layouts, helpers, CSP nonce, SRI | `11-templates-e-ui.md` |
| Inertia/React/TS, Vite Plus, assets, head, UI contracts | `12-inertia-e-frontend.md` |
| Authentication, passwords, social login, request guards | `13-api-e-autenticacao.md` |
| Cargo tests, request/DB helpers, fakes, fmt/clippy/doctests | `14-testes-e-qualidade.md` |
| Production build, health, supervision, SERVER_* limits, rollback | `15-deploy-e-operacao.md` |
| 0.x upgrades, anti-patterns, decision tables, checklist | `16-migracao-e-antipadroes.md` |
| Verified 10-step path and four 20-item coverage checklists | `17-caminho-verificado-e-cobertura.md` |
| Corpus map and citation contract | `00-indice.md` |

## DEFAULT COMMANDS (verified in `samples/doc-installation.md` / `doc-deployment.md`)

| Task | Command |
|---|---|
| Install CLI (macOS/Linux) | `curl -fsSL https://laravel.com/install.sh | sh` |
| Create app | `laravel new example-app` then choose Rust, or pass `--rust` |
| Start dev server | `laravel dev` (server + queue worker + Vite Plus hot reload) |
| Production build | `cargo build --release` + `npm run build` (see `15-deploy-e-operacao.md`) |
| Queue worker | `laravel queue:work --concurrency=8` |
| Format / lint | `cargo fmt --all -- --check`; `cargo clippy --workspace --all-targets --all-features -- -D warnings` |
| Full tests | `cargo test --workspace --all-features` (CI also checks `--no-default-features`) |
| Health check | `/up` route configured by the generated app |
| Scheduler / ops | `laravel schedule:work`, `schedule:list`, `queue:failed`, `queue:retry`, `queue:clear` |

## UI/UX floor (modern-web-guidance)

Forms use typed validation and MiniJinja/Inertia helpers, but the framework does not provide
`:user-invalid`, `aria-invalid`/`aria-describedby` syncing, focus management or `autocomplete`
attributes by itself. Use native `<label for>`/input `id`, visible error text, validate on submit or
blur, clear errors on input once resolved, and move focus to the first invalid field or an error
summary. See `10-validacao-e-formularios.md` and `11-templates-e-ui.md`.

## SAFETY RULES

- Always enable the smallest Cargo feature set: `default = ["inertia", "minijinja"]`; add
  `database-sqlite`/`database-postgres`/`database-mysql`, `redis`, `s3`, `sqs`, `ses`, `reverb`,
  `search`, `opentelemetry` only when the feature is used (`samples/doc-Cargo.toml:85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111`).
- Keep CSRF protection on `POST`/`PUT`/`PATCH`/`DELETE` routes; `GET`, `HEAD` and `OPTIONS` are never
  checked and must not mutate state (`samples/doc-csrf.md:33,38`).
- Send CSRF token from every form (`csrf_field()`), and read the `<meta>` token for `fetch` (it rotates
  on login) (`samples/doc-csrf.md:71,78`).
- Validate typed input structs before handlers; never trust a deserialized body that skipped rules.
- Escape by default with `{{ }}`; use raw blocks only for already-sanitized HTML (`samples/doc-templates.md:65`).
- Keep `APP_KEY` secret; never log tokens, cookies, raw webhook bodies or PII.
- Forms must have real `<label for>`/input `id` pairs, `autocomplete`, visible error text synced to
  `aria-invalid`/`aria-describedby`, and focus on the first invalid field; the framework supplies
  `old()` and `error()`, not the client-side ARIA bridge.
- Rust futures cancel only at `.await`; move CPU-bound work to `task::spawn_blocking` so it does not
  stall other requests or jobs (`samples/doc-queues.md:622`).

## OBSERVABILITY AND PERFORMANCE DEFAULTS

- Server accepts 8,192 concurrent connections, closes idle connections after 75s, fails bodies that
  stall for 60s, and waits 20s on SIGTERM (`samples/doc-deployment.md:89,115,125,133`).
- `SERVER_SHUTDOWN_TIMEOUT` must be shorter than the supervisor's kill grace period; for workers,
  set the supervisor stop timeout above twice the longest job timeout.
- `opentelemetry` is opt-in and configured by the standard `OTEL_*` variables; without it, use
  `tracing` and the `/up` health route for observability.
- Budgets: p95 latency, query count, cache hit ratio, queue depth, failed-job rate, connection usage.

## CITATION CONTRACT

Every factual claim is anchored as `samples/<file>:line` or `samples/<file>:start-end`, copied
byte-for-byte from the pinned checkout. `python3 verify.py` checks tree, citations, nonblank ranges,
links, hashes, verbatim inline blocks, table density and coverage rows. Anything not in the corpus is
marked `não verificado`; PHP Laravel 13 comparisons are marked `contraste`.
