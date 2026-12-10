# 06 - Telemetria e observabilidade em rust-laravel

> Escopo auditado: Laravel for Rust (rust-laravel) v0.3.0 beta (commit `62508d22`). Tracing é
> opt-in via feature `opentelemetry` e variáveis `OTEL_*`; sem ela, restam `tracing` local e a rota
> `/up` (`samples/doc-Cargo.toml:111`, `samples/doc-tracing.md:22`).

## 1. O que é built-in e o que é construído pela aplicação

| Capacidade | Estado no framework | Onde configurar | Fonte |
|---|---|---|---|
| Logs estruturados com `tracing` | built-in | `LOG_*` / `src/config/logging.rs` | `samples/doc-logging.md:23`, `samples/doc-logging.md:117` |
| Spans automáticos de request/query/job | built-in | `/up` e OTLP não são necessários para gerar spans locais | `samples/doc-tracing.md:17`, `samples/doc-tracing.md:84` |
| Exportação OTLP | opt-in (`opentelemetry`) | `OTEL_*` | `samples/doc-Cargo.toml:111`, `samples/doc-tracing.md:29` |
| Correlação `X-Request-Id` | built-in | automático; `RequestId` no handler | `samples/doc-logging.md:202`, `samples/doc-logging.md:205` |
| Trace propagado entre serviços | built-in com OTLP | W3C `traceparent` | `samples/doc-tracing.md:161` |
| Health `/up` | built-in | `.health("/up")` em `src/app.rs` | `samples/doc-routing.md:727`, `samples/doc-routing.md:734` |
| Dashboard estilo Telescope/Pulse/Horizon | `não verificado` no corpus | — | — |
| Métricas/SLIs agregadas | não fornecidas; construir a partir de eventos/logs | — | `samples/doc-queues.md:1386` |

**Contraste deliberado:** não se assume equivalente de Telescope, Pulse ou Horizon. O que existe é
instrumentação de baixo nível (spans, logs, eventos de fila) e integrações externas documentadas
(OTLP, Sentry) (`samples/doc-tracing.md:15`, `samples/doc-logging.md:282`).

## 2. Ativação e variáveis OTEL

A feature `opentelemetry` traz `opentelemetry`, `opentelemetry_sdk`, `opentelemetry-otlp`,
`tracing-opentelemetry` e os hooks em `laravel_core`, `laravel_client`, `laravel_http` e
`laravel_queue` (`samples/doc-Cargo.toml:111`). Não é default: o default é `inertia` +
`minijinja` (`samples/doc-Cargo.toml:85`). O exporter é OTLP-over-HTTP; outro exporter exige
provider próprio (`samples/doc-tracing.md:168`).

| Variável | Efeito | Fonte |
|---|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | base URL; framework anexa `/v1/traces` | `samples/doc-tracing.md:46` |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | URL completa, sem sufixo | `samples/doc-tracing.md:47` |
| `OTEL_EXPORTER_OTLP_HEADERS` / `_TRACES_HEADERS` | headers, ex.: `x-api-key=secret` | `samples/doc-tracing.md:48` |
| `OTEL_SERVICE_NAME` | nome do serviço; default `APP_NAME` | `samples/doc-tracing.md:49` |
| `OTEL_RESOURCE_ATTRIBUTES` | atributos, ex.: `deployment.environment.name=production` | `samples/doc-tracing.md:50` |
| `OTEL_SDK_DISABLED=true` | desliga export sem remover config | `samples/doc-tracing.md:51` |
| `OTEL_TRACES_SAMPLER` | `always_on`, `always_off`, `traceidratio`, `parentbased_*` | `samples/doc-tracing.md:79` |
| `OTEL_TRACES_SAMPLER_ARG=0.1` | 10% dos traces locais | `samples/doc-tracing.md:74`, `samples/doc-tracing.md:77` |

Configuração mínima documentada (`samples/doc-tracing.md:32 samples/doc-tracing.md:33 samples/doc-tracing.md:34`):
```ini
OTEL_SERVICE_NAME=storefront
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
```
Jaeger local: `docker run --rm -p 4318:4318 -p 16686:16686 jaegertracing/jaeger`
(`samples/doc-tracing.md:39`); UI em `http://localhost:16686` (`samples/doc-tracing.md:36`).
Sentry por OTLP usa endpoint de traces + header `x-sentry-auth` (`samples/doc-tracing.md:61 samples/doc-tracing.md:62`);
para enviar traces/erros/logs pelo SDK da Sentry sem a feature `opentelemetry`, veja o padrão de
layers em `05-erros-e-logs.md` e `samples/doc-tracing.md:65`.

Export é em background: requests não esperam pelo coletor; se ele falhar, a aplicação continua e
loga o erro; buffered spans são flushados antes de comando ou servidor saírem
(`samples/doc-tracing.md:53`). Com provider customizado, Laravel usa-o no lugar das `OTEL_*` e
faz shutdown limpo; providers que exigem runtime Tokio ativo na inicialização (ex.: OTLP gRPC)
fazem panic, porque o provider é instalado antes do runtime
(`samples/doc-tracing.md:191`).

## 3. Spans built-in e atributos

O framework nomeia spans segundo convenções semânticas e os marca como falhos em condições
precisas (`samples/doc-tracing.md:84`, `samples/doc-tracing.md:104`).

| Span | Nome | Fonte |
|---|---|---|
| request HTTP (exceto health) | método + rota, `GET /users/{user}` | `samples/doc-tracing.md:88` |
| comando (exceto long-running) | nome do comando | `samples/doc-tracing.md:89` |
| tentativa de job | nome do job | `samples/doc-tracing.md:90` |
| tarefa agendada / tick | descrição / nome | `samples/doc-tracing.md:91`, `samples/doc-tracing.md:92` |
| background task | `background` | `samples/doc-tracing.md:93` |
| workflow / etapa | `workflow <nome>` / `step <nome>` | `samples/doc-tracing.md:94`, `samples/doc-tracing.md:95` |
| HTTP client / DB query / transação | método, `SELECT orders`, `BEGIN`/`COMMIT`/`ROLLBACK` | `samples/doc-tracing.md:96 samples/doc-tracing.md:97 samples/doc-tracing.md:98` |
| cache / Redis / mail / SMS | `cache.get`, comando ou `PIPELINE`, `mail.render`/`mail.send`, `sms.send` | `samples/doc-tracing.md:99 samples/doc-tracing.md:100 samples/doc-tracing.md:101 samples/doc-tracing.md:102` |

Falha de span: `5xx`, comando com erro, job/tick/task/step falhos, query/HTTP/mail/SMS com erro
(`samples/doc-tracing.md:104`). Quando o erro vem do próprio código, a mensagem aparece no span;
quando vem do framework, aparece resumo curto (`database error 22P02`, `HTTP 404`) e `error.type`
para agrupar (`samples/doc-tracing.md:106`). Cada retry do HTTP client gera span próprio com
`http.request.resend_count` (`samples/doc-tracing.md:110`).

| Dado | Política de exportação | Fonte |
|---|---|---|
| parâmetros de query SQL | substituídos por `?` | `samples/doc-tracing.md:108` |
| argumentos Redis, telefones, e-mails, assuntos/corpos | omitidos | `samples/doc-tracing.md:108` |
| query string de URL HTTP | nomes preservados, valores `REDACTED` | `samples/doc-tracing.md:108` |
| `redact_url` (Slack webhooks) | só scheme + host | `samples/doc-tracing.md:108` |
| path da request, cache keys, mensagens próprias | exportados como escritos — não colocar segredos | `samples/doc-tracing.md:113` |
| spans `trace`/`debug` | `trace_span!` não entra em traces; export começa em `debug` | `samples/doc-tracing.md:154` |

## 4. Spans próprios, correlação e filas

O atributo `#[tracing::instrument]` envolve a função; `skip_all` impede que argumentos sensíveis
sejam atributos, e `fields(...)` escolhe o que fica (`samples/doc-tracing.md:129`,
`samples/doc-tracing.md:142`). Para um único future, `Instrument` + `info_span!`
(`samples/doc-tracing.md:144`, `samples/doc-tracing.md:150`). Span próprio vira filho do request e
queries/HTTP dentro dele viram filhos dele (`samples/doc-tracing.md:120`). Eventos logados dentro
de um span ficam anexados, com IDs/counts/durations; previews de mail/SMS e linhas cruas de drivers
permanecem só no log local (`samples/doc-tracing.md:154`).

| Mecanismo | Comportamento | Fonte |
|---|---|---|
| `traceparent` recebido | continua trace upstream | `samples/doc-tracing.md:161` |
| HTTP client | envia `traceparent` | `samples/doc-tracing.md:161` |
| job despachado | continua o trace do dispatcher, mesmo em outro servidor | `samples/doc-tracing.md:163` |
| scheduler → console | span do comando filho do scheduled task | `samples/doc-tracing.md:163` |
| `exec`/`shell` | `TRACEPARENT`/`TRACESTATE` no ambiente | `samples/doc-tracing.md:163` |
| `task::spawn` | herda span ativo | `samples/doc-tracing.md:156` |
| `tokio::spawn` | não herda; gera trace separado | `samples/doc-tracing.md:156` |

Para jobs: `#[job(tries, backoff, timeout)]` define tentativas/timeout
(`samples/doc-queues.md:595 samples/doc-queues.md:596 samples/doc-queues.md:597 samples/doc-queues.md:598 samples/doc-queues.md:599 samples/doc-queues.md:600`); cada tentativa gera span (`samples/doc-tracing.md:90`). Dentro
do job, `&Attempt` expõe `id()` e `number()` para campos estruturados
(`samples/doc-queues.md:643`, `samples/doc-queues.md:651`). Tentativa que será retriada gera warning;
falha permanente vai para `failed_jobs`, hook `failed` e error handler
(`samples/doc-queues.md:624`). `JobProcessed` com `duration > 30s` é exemplo de alerta de slow job
via listener (`samples/doc-queues.md:1372 samples/doc-queues.md:1373 samples/doc-queues.md:1374 samples/doc-queues.md:1375 samples/doc-queues.md:1376 samples/doc-queues.md:1377 samples/doc-queues.md:1378 samples/doc-queues.md:1379`); `JobFailed` é o ponto para métricas/alerta
próprios porque o erro já foi reportado (`samples/doc-queues.md:1386`). Worker usa cache compartilhado
para contar erros com `retry_for`/`max_errors` (`samples/doc-queues.md:638`).

## 5. Health check, boot e shutdown

`/up` responde `200` depois que a app iniciou e `503` se o boot falhar; roda antes de middleware,
de modo que probes por IP funcionam (`samples/doc-routing.md:738`). O path é configurável em
`src/app.rs` (`.health("/up")`) (`samples/doc-routing.md:727`, `samples/doc-routing.md:734`);
o mesmo endpoint é documentado no install/deploy (`samples/doc-installation.md:160`,
`samples/doc-deployment.md:110`).

| Limitação | Verificação necessária | Fonte |
|---|---|---|
| `/up` não checa banco | query em `booted` (`SELECT 1`), falha impede startup | `samples/doc-routing.md:740`, `samples/doc-routing.md:747` |
| `/up` não mede dependências | health check externo deve ser construído pela app | `samples/doc-routing.md:740` |
| debug de request em produção | `laravel::request` mudou para debug para não duplicar access logs | `samples/doc-logging.md:273`, `samples/doc-logging.md:276` |
| shutdown | flush de spans antes da saída; `SERVER_SHUTDOWN_TIMEOUT` drena requests | `samples/doc-tracing.md:53`, `samples/doc-deployment.md:89` |
| conexões ociosas | `SERVER_IDLE_TIMEOUT=75`, acima do proxy | `samples/doc-deployment.md:125`, `samples/doc-deployment.md:131` |
| body parado | `SERVER_BODY_TIMEOUT=60` → `408` | `samples/doc-deployment.md:133` |

Cloud oferece logs e métricas gerenciados sem configuração (`samples/doc-deployment.md:187`), e
reported server errors stream para a página de Logs (`samples/doc-deployment.md:202`). Isso é
serviço de plataforma, não recurso da crate.

## 6. SLIs/SLOs e desenho de telemetria

O corpus não define SLOs prontos: os sinais abaixo são derivados dos eventos documentados e devem
ser implementados na aplicação ou no backend de observabilidade.

| SLI candidato | Sinal documentado | Como instrumentar | Fonte |
|---|---|---|---|
| disponibilidade HTTP | summary `laravel::request` com `status`/`duration_ms` | contar `5xx`/total por rota | `samples/doc-logging.md:263` |
| latência p95 | `duration_ms` do summary | agregar por `route` | `samples/doc-logging.md:263` |
| erros de dependência | falhas de span e `error.type` | agrupar por tipo | `samples/doc-tracing.md:104`, `samples/doc-tracing.md:106` |
| saturação de fila | tentativas de job, tempo, `failed_jobs` | `JobProcessed`/`JobFailed` listeners | `samples/doc-queues.md:1372`, `samples/doc-queues.md:1386` |
| cache | `laravel::cache` com chaves lidas/escritas/removidas | derivar hit ratio | `samples/doc-logging.md:268` |
| poda de dados | `LOG_DAILY_DAYS` para arquivos | não confundir com retenção de traces | `samples/doc-logging.md:45` |
| custo de export | sampling `parentbased_traceidratio` | preserva traces upstream | `samples/doc-tracing.md:77`, `samples/doc-tracing.md:79` |

| Prática | Razão | Fonte |
|---|---|---|
| baixa cardinalidade em rótulos | request IDs/TRACE IDs pertencem a logs, não a métricas agregadas | `samples/doc-logging.md:191` |
| não duplicar access logs | request log é debug fora de `local` | `samples/doc-logging.md:273` |
| correlation ID no cliente | `X-Request-Id` devolvido em toda resposta | `samples/doc-logging.md:202` |
| Não usar IP de proxy como client real | confiar proxies explicitamente | `samples/doc-deployment.md:96`, `samples/doc-deployment.md:101` |
| não confundir `/up` com prontidão de DB | `booted` callback | `samples/doc-routing.md:740` |
| não colocar segredo em span próprio | mensagens/path/cache key exportados | `samples/doc-tracing.md:113` |
| não usar `tokio::spawn` para herdar trace | use `task::spawn` | `samples/doc-tracing.md:156` |

## 7. Estabilidade e lacunas

`opentelemetry` é feature opcional e o projeto é beta: minors pré-1.0 podem quebrar API pública
(`samples/doc-UPGRADE.md:5`); workspace `0.3.0`, edition 2024, `rust-version = "1.99"`
(`samples/doc-Cargo.toml:219 samples/doc-Cargo.toml:220 samples/doc-Cargo.toml:221`). O snippet de feature em `samples/doc-tracing.md:26` usa
`version = "0.1"`; no snapshot auditado a versão do workspace é `0.3.0`
(`samples/doc-Cargo.toml:219`) — tratar a diferença como documento desatualizado, não como
recomendação de versão.

| Item | Status no corpus | Classificação |
|---|---|---|
| exporter OTLP de traces | documentado | built-in opt-in (`samples/doc-tracing.md:46`) |
| métricas OTLP (`/v1/metrics`) | não documentado | `não verificado` |
| dashboard/console de telemetria | não documentado | `não verificado` |
| retenção de traces/SLO interno | não documentado | `não verificado` |
| provider customizado | documentado, com ressalva de runtime | `samples/doc-tracing.md:168`, `samples/doc-tracing.md:191` |
| alerting de jobs | usuário constrói via listeners | `samples/doc-queues.md:1386` |

## Resumo de Pontos-Chave

- Observabilidade built-in é `tracing` + spans automáticos + `/up`; OTLP exige feature `opentelemetry` (`samples/doc-logging.md:23`, `samples/doc-tracing.md:17`, `samples/doc-Cargo.toml:111`).
- `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`, headers, resource attributes e sampling controlam export; default é 100% (`samples/doc-tracing.md:46,47,48,49,50,51`, `samples/doc-tracing.md:70`, `samples/doc-tracing.md:79`).
- Spans cobrem request, jobs, queries, cache, HTTP, mail; valores sensíveis são redactados, mas paths/cache keys/mensagens próprias não (`samples/doc-tracing.md:88,89,90,91,92,93,94,95,96,97,98,99,100,101,102`, `samples/doc-tracing.md:113`).
- Correlação: `X-Request-Id`, spans de request/command/job, `trace_id`/`span_id` no JSON e W3C `traceparent` entre serviços (`samples/doc-logging.md:202`, `samples/doc-logging.md:89`, `samples/doc-tracing.md:161`).
- `/up` dá `200`/`503` e ignora o banco; prontidão real exige `booted` query (`samples/doc-routing.md:738`, `samples/doc-routing.md:740`).
- SLIs são construídos pela aplicação a partir de logs/eventos (`duration_ms`, `error.type`, `JobFailed`); não há Telescope/Pulse/Horizon na crate (`samples/doc-logging.md:263`, `samples/doc-tracing.md:106`, `samples/doc-queues.md:1386`).
