# 07 - Performance e estabilidade

`rust-laravel` (Laravel for Rust) v0.3.0 é beta (`samples/doc-installation.md:18`); minors pré-1.0 podem alterar APIs (`samples/doc-UPGRADE.md:5`). Não há benchmarks próprios no corpus: números abaixo são limites/padrões documentados, e afirmações de capacidade do fornecedor são marcadas como tal.

## Base assíncrona e build

| Tema | Fato verificado | Consequência |
|---|---|---|
| Stack | Axum + Tokio (`samples/doc-installation.md:22`); dependências diretas (`samples/doc-Cargo.toml:140`, `samples/doc-Cargo.toml:178`) | I/O em espera não bloqueia outras requisições. |
| Afirmação do fornecedor | “a handful of threads can serve thousands of concurrent requests” (`samples/doc-installation.md:22`) | Não reproduzido como benchmark neste dossiê. |
| Extensão | Qualquer Tower layer é middleware; exemplo `CompressionLayer` (`samples/doc-middleware.md:447`) | Comprimir e limitar tráfego pela pilha existente. |
| Contexto | Helpers `laravel::task` propagam contexto/span; `tokio::spawn` não (`samples/doc-tasks.md:19`) | Prefira helpers para tracing, DI e HTTP client. |
| Produção | `cargo build --release` (`samples/doc-deployment.md:27`), `npm run build` (`samples/doc-deployment.md:28`); release é mais rápido (`samples/doc-deployment.md:31`) | Usar release em produção. |
| SSR | `npm run build:ssr` + `INERTIA_SSR=true` (`samples/doc-deployment.md:33`); bundle conferido no boot (`samples/doc-inertia.md:961`) | Construir antes de iniciar. |
| Runtime | `public/`, `resources/views/`, `storage/`, `bootstrap/ssr/` junto ao binário (`samples/doc-deployment.md:40,41,42,43`); `APP_BASE_PATH` se iniciar fora da raiz (`samples/doc-deployment.md:45`) | Preparar diretórios no deploy. |
| Gate local | `cargo fmt`, `cargo clippy --all-targets`, `cargo test` (`samples/doc-development.md:65,66,67`) | Verificar antes de medir. |

## Limites do servidor (valores verbatim)

| Limite | Valor padrão | Ajuste documentado |
|---|---|---|
| Conexões TCP | 8.192 concorrentes, incluindo idle keep-alive e event streams (`samples/doc-deployment.md:115`) | `SERVER_MAX_CONNECTIONS`; novas conexões esperam (`samples/doc-deployment.md:117`). |
| Exemplo | `SERVER_MAX_CONNECTIONS=2048` (`samples/doc-deployment.md:120`) | Reduzir em memória restrita; `0` desativa (`samples/doc-deployment.md:123`). |
| Idle | 75s sem requisição (`samples/doc-deployment.md:125`); `SERVER_IDLE_TIMEOUT=75` (`samples/doc-deployment.md:128`) | Não afeta requests ativos, streams ou upgrades (`samples/doc-deployment.md:125`). |
| Proxy | Manter idle do servidor acima do idle do proxy (`samples/doc-deployment.md:131`) | Evita reuso de conexão em fechamento. |
| Body | 60s parado → `408` (`samples/doc-deployment.md:133`); `SERVER_BODY_TIMEOUT=120` (`samples/doc-deployment.md:136`) | `0` desativa; uso para uploads com pausas. |
| Shutdown | `SERVER_SHUTDOWN_TIMEOUT` default 20s (`samples/doc-deployment.md:89`) | Request em voo ao expirar recebe `503` (`samples/doc-deployment.md:89`). |
| Health | `/up` → `200` após boot (`samples/doc-deployment.md:110`) | Rota alterável; único alvo do balanceador. |
| Listen | `127.0.0.1:8000` default (`samples/doc-deployment.md:77`); `SERVER_HOST=0.0.0.0` em container (`samples/doc-deployment.md:80`) | Process manager reinicia o binário (`samples/doc-deployment.md:84`). |

## Desligamento, deploy e capacidade

| Fase | Comportamento | Fonte |
|---|---|---|
| `SIGTERM`/Ctrl+C | Para de aceitar conexões e aguarda requests em voo | `samples/doc-deployment.md:89` |
| Event streams / ticks | Streams fecham; ticks param e `run_on_shutdown` executa uma vez | `samples/doc-deployment.md:91` |
| Background work | Servidor aguarda até `SERVER_SHUTDOWN_TIMEOUT` | `samples/doc-tasks.md:167` |
| Supervisor | Manter shutdown abaixo do grace period do manager | `samples/doc-deployment.md:89` |
| Migrations | `migrate --force` uma vez por deploy multi-servidor | `samples/doc-deployment.md:142`, `samples/doc-deployment.md:148` |
| Workers / scheduler | Reiniciar workers no deploy; cron por minuto e `schedule:interrupt` para sub-minute tasks | `samples/doc-deployment.md:159`, `samples/doc-deployment.md:167` |
| Cloud | Autoscaling, scale-to-zero e filas gerenciadas são afirmações do fornecedor | `samples/doc-deployment.md:180,181,182,183,184` |

## Pools e timeouts

| Subsistema | Padrão | Configuração / risco |
|---|---|---|
| Banco | Pool de até 10 conexões (`samples/doc-database.md:112`); `DB_MAX_CONNECTIONS=20` (`samples/doc-database.md:115`) | Somar todas as instâncias abaixo do limite do servidor (`samples/doc-database.md:112`). |
| Aquisição | 30s para obter conexão (`samples/doc-database.md:118`) | `acquire_timeout`, `idle_timeout`, `max_lifetime` (`samples/doc-database.md:118`). |
| Boot | Pools lazy na primeira query (`samples/doc-database.md:120`) | DB inalcançável não impede boot salvo hooks que consultam. |
| Named connection | `max_connections(20)` em `reporting` (`samples/doc-database.md:105`) | Manter número de conexões nomeadas limitado (`samples/doc-database.md:944`). |
| Sessão SQL | `initialize("SET search_path TO app, public")` (`samples/doc-database.md:163`); PgBouncer exige `statement_cache_capacity=0` (`samples/doc-database.md:173`) | Estado por conexão física. |
| HTTP client | Shared `Client`: timeout 30s, connect timeout 10s (`samples/doc-http-client.md:605,606`) | Registrar em `app.instance` (`samples/doc-http-client.md:609`). |
| Cliente dedicado | Cada `Client` tem pool próprio (`samples/doc-http-client.md:673`); `configure_transport` por request isola pool (`samples/doc-http-client.md:666`) | Não criar cliente em cada handler. |
| Cursor | Mantém conexão até terminar (`samples/doc-database.md:651`); `JsonStream` para listas grandes (`samples/doc-responses.md:540`) | Manter closure curto. |

## Concorrência, blocking e N+1

| Padrão | Evidência | Uso |
|---|---|---|
| `task::try_join!` | Retorna na ordem dos futures e corta no primeiro erro (`samples/doc-tasks.md:24`, `samples/doc-tasks.md:42`) | Queries/HTTP independentes (`samples/doc-tasks.md:60`). |
| `task::map` | `task::map(orgs, 5, ...)` limita fan-out (`samples/doc-tasks.md:76`) | Erro cancela os demais; ordem preservada (`samples/doc-tasks.md:88`). |
| `task::select!` | Cancela branches restantes (`samples/doc-tasks.md:44`) | Evitar em torno de steps (`samples/doc-workflows.md:517`). |
| `task::timeout` | Cancela e renderiza `504` (`samples/doc-tasks.md:111`); `??` desembrulha timeout e operação (`samples/doc-tasks.md:105`) | Fallback em cache (`samples/doc-tasks.md:124`). |
| `spawn_blocking` | Pool dedicado preserva contexto/span (`samples/doc-tasks.md:200`); closure não cancela no meio (`samples/doc-tasks.md:216`) | CPU e libs síncronas. |
| Job timeout | Worker cancela no próximo `.await` com `JobTimedOut` (`samples/doc-queues.md:622`) | Mover CPU-bound para blocking. |
| `--concurrency` | I/O-bound escala; CPU-bound trava outros jobs (`samples/doc-queues.md:1241`) | Múltiplos processos ou blocking. |
| N+1 | Sem lazy loading implícito (`samples/doc-model-relationships.md:86`); checar flag por item gera N+1 (`samples/doc-feature-flags.md:413`) | `with(...)` e `feature::load` (`samples/doc-feature-flags.md:418`). |

## Orçamento de queries e assets

| Mecanismo | Fato | Aplicação |
|---|---|---|
| `db::listen` | `QueryInfo` expõe `elapsed`, `sql`, `location`, `bindings` (`samples/doc-database.md:1084`); exemplo >500ms (`samples/doc-database.md:1064`) | Bindings mostram `type_name`, valor `None` (`samples/doc-database.md:1084`). |
| Reuso de query | Query é valor; `count` e `get` reaproveitam constraints (`samples/doc-queries.md:64`, `samples/doc-queries.md:70`) | Extrair helper `Builder` (`samples/doc-queries.md:622`, `samples/doc-queries.md:632`). |
| Vite | `vite(...)` usa build de produção fora de dev (`samples/doc-templates.md:483`); entry points em `input` (`samples/doc-templates.md:491`) | Bundle em `public/build/` (`samples/doc-structure.md:38`). |
| Manifest | Root view e manifest cacheados no startup fora de debug (`samples/doc-inertia.md:149`) | Reiniciar app após rebuild. |
| Cache headers | `CacheHeaders`: `public`, `private`, `no_cache`, `no_store`, `must_revalidate`, `immutable`, `max_age`, `s_maxage`, `etag` (`samples/doc-middleware.md:429`) | Exemplo `public().max_age(5.minutes()).etag()` (`samples/doc-middleware.md:436`). |
| Escopo | Só `GET`/`HEAD` bem-sucedidos (`samples/doc-middleware.md:439`); `web` define cookies, `public` só fora dele (`samples/doc-middleware.md:442`) | Erros não entram em cache. |
| Erros | Responder aplica `cache-control: no-store` (`samples/doc-errors.md:453`, `samples/doc-errors.md:457`) | Evita cache por proxy. |

## Backpressure, medição e modos de falha

| Sinal / falha | Evidência | Ação |
|---|---|---|
| Throttle | Token bucket: 60/min → token cerca de 1s (`samples/doc-rate-limiting.md:45`); contadores no cache (`samples/doc-rate-limiting.md:26`) | Produção com `database`/`redis`; protege quotas (`samples/doc-rate-limiting.md:21`). |
| Fila | Work longo é adiado e respondido de imediato (`samples/doc-queues.md:60`); `sizes()` expõe `pending`, `delayed`, `reserved` (`samples/doc-queues.md:1323`) | Backlog crescente indica capacidade insuficiente; SQS aproximado. |
| Spans | Request, query, cache, HTTP, jobs, steps, ticks (`samples/doc-tracing.md:88,89,90,91,92,93,94,95,96,97,98,99,100`) | Habilitar `opentelemetry` + OTLP (`samples/doc-tracing.md:22`). |
| Custo / sampling | Export em background; 100% pode ser caro (`samples/doc-tracing.md:53`, `samples/doc-tracing.md:70`) | `parentbased_traceidratio` com `0.1` (`samples/doc-tracing.md:73,74`). |
| Privacidade | SQL vira `?`, URL vira `REDACTED` (`samples/doc-tracing.md:108`); paths/cache keys exportados (`samples/doc-tracing.md:113`) | Não por segredos em chaves. |
| Correlação | Logs JSON com `trace_id`/`span_id` (`samples/doc-tracing.md:115`); `#[tracing::instrument]` (`samples/doc-tracing.md:120`) | Ligar latência ao código próprio. |
| Saturação | Conexões esperam (`samples/doc-deployment.md:115`); pool falha após 30s (`samples/doc-database.md:118`); proxy reusa conexão em fechamento (`samples/doc-deployment.md:131`) | Ajustar limites ou escalar instâncias. |
| Cache local | `memory` é por processo (`samples/doc-cache.md:343`) | Usar store compartilhado em produção. |

## Checklist de capacidade

| Gate | Meta | Evidência |
|---|---|---|
| Latência | p95 por rota, medido antes/depois de mudanças | `samples/doc-deployment.md:89`, `samples/doc-deployment.md:115` |
| Conexões | Monitorar `SERVER_MAX_CONNECTIONS`; 8.192 por default | `samples/doc-deployment.md:115`, `samples/doc-deployment.md:120` |
| Jobs | `--concurrency` limitado por I/O; CPU em `spawn_blocking` | `samples/doc-queues.md:1238`, `samples/doc-queues.md:622` |

## Resumo de Pontos-Chave

- Axum/Tokio é assíncrono; a afirmação de “milhares de requisições” é do fornecedor, não medida aqui (`samples/doc-installation.md:22`).
- Números citados literalmente: 8.192 conexões, 75s idle, 60s body timeout, 20s shutdown (`samples/doc-deployment.md:115`, `samples/doc-deployment.md:125`, `samples/doc-deployment.md:133`, `samples/doc-deployment.md:89`).
- Pool de banco padrão 10 com espera de 30s; HTTP client compartilhado usa 30s/10s (`samples/doc-database.md:112`, `samples/doc-database.md:118`, `samples/doc-http-client.md:605,606`).
- Paralelize I/O com `laravel::task`; CPU/libs síncronas em `spawn_blocking`, que não cancela no meio (`samples/doc-tasks.md:19`, `samples/doc-tasks.md:200`, `samples/doc-tasks.md:216`).
- N+1 se evita com `with` e `feature::load`; orçamento de query se mede com `db::listen` (`samples/doc-model-relationships.md:86`, `samples/doc-feature-flags.md:413`, `samples/doc-database.md:1084`).
- Cache HTTP apenas em `GET`/`HEAD` fora do grupo `web`; erros com `no-store` (`samples/doc-middleware.md:439`, `samples/doc-middleware.md:442`, `samples/doc-errors.md:457`).
- Meça com OTLP samplado, logs correlacionados e profundidade de fila (`samples/doc-tracing.md:73`, `samples/doc-tracing.md:115`, `samples/doc-queues.md:1323`).
