# 13 - Guia de desenvolvimento e internals

Precedência: `AGENTS.md` decide mecânica (ordem, lint, schema, PRs); `.agents/engineering-guidelines.md` governa escopo e TDD (`repo/.agents/engineering-guidelines.md:7-10`).

## 1. Tier e contrato

| Regra | Exigência | Evidência |
|---|---|---|
| Patch | Uma causa, um lugar, sem nova API/tabela/flag/dependência; ~< 50 linhas; teste vermelho → verde | `repo/.agents/engineering-guidelines.md:17-22` |
| Change / Feature | Change: regras numeradas, perguntas abertas, um teste por regra. Feature: design doc e teste de falha por `[strong]`/`[weak]` | `repo/.agents/engineering-guidelines.md:23-26` |
| Fatos e hacks | Claim exige `path:line`; lacuna do spec vira pergunta. Hack = `.ok()`, `let _ =`, sleep/retry, `#[allow]`, `#[ignore]`, subir limite para ficar verde | `repo/.agents/engineering-guidelines.md:29-40`; `repo/.agents/engineering-guidelines.md:47-72` |
| Complexidade | Sem trait de uma impl, flag não pedida, camada que só repassa, bool que troca comportamento, > ~5 parâmetros ou nesting > 3 | `repo/.agents/engineering-guidelines.md:74-121` |
| TDD e review | Testar primeiro e ver falhar; valores em vez de mocks; revisor frio vê só spec e diff; confirmar finding; gates antes de cada round | `repo/.agents/engineering-guidelines.md:154-196` |
| Parada | Spec indeciso, único caminho verde é hack, escopo externo ou gate roto por dívida prévia ⇒ perguntar | `repo/.agents/engineering-guidelines.md:202-209` |

## 2. Toolchain e gates

| Gate | Comando / valor | Evidência |
|---|---|---|
| Base | Nightly `nightly-2026-10-24`, edição 2024 | `repo/rust-toolchain.toml:1-3`; `repo/Cargo.toml:3` |
| Build | `cargo build` (debug), nunca `--release` salvo pedido; pular `npm run build` no backend; `.env` da raiz sobrescreve processo | `repo/AGENTS.md:12-14` |
| fmt | `cargo fmt --all`; `comment_width = 120`, `imports_granularity = "Crate"`, `group_imports = "StdExternalCrate"`; ignora generated | `repo/AGENTS.md:15`; `repo/rustfmt.toml:4-18` |
| Clippy | `cargo clippy --workspace --all-targets -- -W clippy::too_many_lines -W clippy::cognitive_complexity -W clippy::excessive_nesting -D warnings`; limites 1024/100/10 são ratchet | `repo/AGENTS.md:15-17`; `repo/clippy.toml:1-9` |
| Cobertura | `./coverage.sh` → `cargo llvm-cov nextest --workspace`, 70/71/72; CONTRIBUTING documenta 81% no CI | `repo/coverage.sh:6-8`; `repo/CONTRIBUTING.md:144-151` |
| Web | `npm run format:check` em `web/`; corrigir só o arquivo com `npx prettier --write <file>`; ESLint e `vue-tsc` no build | `repo/AGENTS.md:21-24`; `repo/web/package.json:38-39` |
| Ambiente | Node 20+/npm 10+, `protoc >= 3.15`, devcontainer; Swagger `/swagger/index.html`, API 5080 | `repo/CONTRIBUTING.md:11-15`; `repo/CONTRIBUTING.md:44-68`; `repo/CONTRIBUTING.md:94-120` |

## 3. Workspace

| Área | Forma | Evidência |
|---|---|---|
| Raiz | `openobserve` 0.93.0, AGPL-3.0, `publish = false` | `repo/Cargo.toml:17-21`; `repo/Cargo.toml:24-91` |
| Membros | `src/api/*`, `core`, `node`, `ingester`, `wal`, `compaction`, `search*`, `config`, `infra`, `jobs`, `mcp`, `web`; `resolver = "2"` | `repo/Cargo.toml:256-300` |
| Leitura | Constantes em `config/src/meta/`, migrations em `infra/src/table/migration/`, streams internos em `core/src/alerts/`, composável em `web/` | `repo/src/config/src/meta/db_monitoring.rs:55`; `repo/src/infra/src/table/migration/m20241209_120000_create_alerts_table.rs:105` |

## 4. Ordem e comentários

| Regra | Aplicação | Evidência |
|---|---|---|
| Itens | `mod` → `use` → macros → `const`/`static` → tipo com seus `impl` → funções; helper privado depois do tipo que usa; pub e privado separados | `repo/AGENTS.md:38-53` |
| Lint | `arbitrary_source_item_ordering` com `source-item-ordering = ["module"]` é opt-in; manter a ordem mesmo assim | `repo/AGENTS.md:56-59`; `repo/clippy.toml:3` |
| Testes | `#[cfg(test)] mod tests` sempre último; `--all-targets -- -D warnings` pega `items_after_test_module` | `repo/AGENTS.md:54-55`; `repo/src/config/src/meta/db_monitoring.rs:1172` |
| Comentários | Uma linha, só WHY; `///` = uma frase se não óbvio. Banidos: bloco multilinha (salvo licença), narrativa visual, nota de mudança, restatement | `repo/AGENTS.md:61-78` |
| Garantias | Core puro sem I/O; `[strong]` = tudo ou nada; `[weak: ...]` nomeia resíduo e por que retry é seguro; cada tag exige teste de falha | `repo/.agents/engineering-guidelines.md:123-152` |

## 5. Schema e streams internos

| Restrição | Decisão | Evidência |
|---|---|---|
| Meta store | SQLite local, PostgreSQL em cluster; MySQL fora desde #10522: sem branch/migration/flag/matriz | `repo/AGENTS.md:82-88`; `docs/administration/deployment/ha-deployment.md:209-215` |
| JSON | Sem `json`/`jsonb`: `.text()` + `serde_json`, sem operadores JSON em SQL | `repo/AGENTS.md:90-92`; `repo/src/infra/src/table/migration/m20241209_120000_create_alerts_table.rs:102` |
| Tempo | Sem `timestamp`/`datetime`/`date`: micros Unix em `.big_integer()`, como `_timestamp`; legado não se estende | `repo/AGENTS.md:93-98`; `repo/src/infra/src/table/migration/m20241209_120000_create_alerts_table.rs:105-106` |
| `_o2_` | `_o2_dbm_server`, `_o2_ai_chat_events`, `_o2_alert_calibration_digests`, inclusive resultados de etapa | `repo/AGENTS.md:100-109`; `repo/src/config/src/meta/self_reporting/ai_chat.rs:38`; `repo/src/core/src/alerts/alert_calibration/sink.rs:24-25` |
| Escrita / rename | Token de ingestão por org (`org_ingestion_tokens`), nunca passcode/root/RUM; rename exige histórico, queries, alertas e leitura legada até drenar | `repo/AGENTS.md:111-129` |
| Escopo | `_o2_` classifica dado interno, não acesso ou billing; não vale para nomes externamente padronizados | `repo/AGENTS.md:126-129` |

## 6. Frontend streaming

| Superfície | Contrato | Evidência |
|---|---|---|
| Logs / várias streams | `POST /api/{org}/_search_stream` ou `_search_multi_stream` via `useHttpStreaming` (chunking, `AbortController`, `trace_id`); sem novo `_search` | `repo/AGENTS.md:25-34`; `repo/web/src/composables/useStreamingSearch.ts:185-202` |
| Traces | `GET /api/{org}/{stream}/traces/latest_stream` com filtro, janela, `from`/`size`, timeout e ordem | `repo/AGENTS.md:28-29`; `repo/web/src/composables/useStreamingSearch.ts:241-257` |
| Exceção | One-shot só na API pública e em chamadores sem equivalente; migrate código antigo onde streaming existe | `repo/AGENTS.md:31-34` |

## 7. Flags, enterprise e PRs

| Tema | Regra | Evidência |
|---|---|---|
| Flags | `default = []`; `enterprise` propaga a 9 crates; há `vectorscan`, `cloud`, `mimalloc`, `jemalloc`, `profiling`, `tokio-console` | `repo/Cargo.toml:24-66` |
| Enterprise | `--features enterprise` falha com stubs locais; com repo privado trocar `Cargo.toml.openobserve`, `cargo check --all-targets`, restaurar; PR pareado usa mesmo branch | `repo/AGENTS.md:143-154` |
| Supply chain | cargo-deny: `yanked = "deny"`, advisories justificados, exceções de licença e fontes GitHub `openobserve`/`apache` | `repo/deny.toml:4-16`; `repo/deny.toml:104-108` |
| PR | Fork/branch/PR, máx. 2 abertos; `feat:` exige `Design at: #xxx` na 1ª linha; CI só com `ready-for-ci`, por detecção de path | `repo/CONTRIBUTING.md:156-179`; `repo/AGENTS.md:131-141` |

## Sources

- https://github.com/openobserve/openobserve/blob/v1.2.0/AGENTS.md
- https://github.com/openobserve/openobserve/blob/v1.2.0/.agents/engineering-guidelines.md
- https://github.com/openobserve/openobserve/blob/v1.2.0/CONTRIBUTING.md
- https://github.com/openobserve/openobserve/blob/v1.2.0/Cargo.toml
- https://github.com/openobserve/openobserve/blob/v1.2.0/clippy.toml
- https://github.com/openobserve/openobserve/blob/v1.2.0/deny.toml
- https://github.com/openobserve/openobserve/blob/v1.2.0/web/src/composables/useStreamingSearch.ts
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/infra/src/table/migration/m20241209_120000_create_alerts_table.rs
