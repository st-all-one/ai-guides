# 05 - Erros e logs em rust-laravel

> Escopo auditado: Laravel for Rust (rust-laravel) v0.3.0 beta (commit `62508d22`). O modelo é
> `Result`/`thiserror`, não exceções PHP; `APP_DEBUG=false` é obrigatório em produção
> (`samples/doc-errors.md:48`, `samples/doc-deployment.md:66`).

## 1. Modelo de erro

Handlers e middleware retornam `laravel::Result`; `?` converte `std::error::Error` e `anyhow::Error`
em `laravel::Error`, com `500` se o tipo não define status (`samples/doc-errors.md:53`). Sem modelo,
`find_or_fail` dá `500`; com `ModelNotFound`, dá `404` (`samples/doc-errors.md:67`).
`laravel::Error::msg` cria erro pontual, logado como `5xx` com `"Server Error"` ao usuário
(`samples/doc-errors.md:69`, `samples/doc-errors.md:81`).

| Construto | Uso | Efeito | Fonte |
|---|---|---|---|
| `laravel::Result<T>` | assinatura de handlers | erro vira resposta renderizada | `samples/doc-errors.md:53` |
| `?` / `anyhow` | conversão automática | `500` por omissão | `samples/doc-errors.md:53` |
| `thiserror::Error` | enum/struct de domínio | `#[error]` define mensagem | `samples/doc-errors.md:86` |
| `#[from]` | erro interno | preserva causa | `samples/doc-errors.md:102` |
| `Status` + `#[status]` | status por tipo/variante | `402`/`409`/`422`; omissão `500` | `samples/doc-errors.md:115`, `samples/doc-errors.md:126` |
| `Error::new` | status no retorno | wrap com status | `samples/doc-errors.md:159`, `samples/doc-errors.md:162` |
| `abort!` / `or_abort` / `abort_if` | parada imediata ou condicional | status numérico/`StatusCode` | `samples/doc-errors.md:189`, `samples/doc-errors.md:215`, `samples/doc-errors.md:224` |
| `with_errors` | mapeamento de tipo externo | sobrepõe status de pacote | `samples/doc-errors.md:148`, `samples/doc-errors.md:155` |
| `context` / `with_context` | mensagem externa | mantém tipo, local e status | `samples/doc-errors.md:168`, `samples/doc-errors.md:182` |

`context` é para logs/debug page, nunca para a resposta normal: um `404` com contexto continua
`"Not Found"` (`samples/doc-errors.md:184`). Políticas reutilizáveis são preferíveis a repetir
`abort_if` (`samples/doc-errors.md:244`).

## 2. Debug, páginas e renderização

`APP_DEBUG=true` mostra erro, causas, request e linha; `false` troca por `"Server Error"`, exceto
`abort_with`, cuja mensagem é intencional (`samples/doc-errors.md:37`, `samples/doc-errors.md:39`).
A página de debug expõe stack trace e dados do request (`samples/doc-errors.md:48`).

| Caso | JSON | HTML | Fonte |
|---|---|---|---|
| `Accept: json` ou rota `api` | `{ "message": "Not Found" }` | — | `samples/doc-errors.md:330` |
| `4xx` | mensagem do erro | status + reason phrase | `samples/doc-errors.md:332`, `samples/doc-errors.md:340` |
| `403` | mensagem | mensagem da policy | `samples/doc-errors.md:340` |
| `5xx` sem debug | `"Server Error"` | página genérica | `samples/doc-errors.md:39`, `samples/doc-errors.md:338` |
| `5xx` com debug | tipo, arquivo, linha | debug page | `samples/doc-errors.md:37` |
| contexto anexado | omitido | omitido (visível no debug) | `samples/doc-errors.md:184` |

Views `resources/views/errors/404.html`, com fallbacks `4xx.html`/`5xx.html`, recebem `status` e
`message` (`samples/doc-errors.md:342`). Em Inertia, `error_page` retorna um componente que recebe
`error` com `status`/`message` (`samples/doc-errors.md:353`, `samples/doc-errors.md:360`).
`samples/doc-errors.md:480 samples/doc-errors.md:481 samples/doc-errors.md:482 samples/doc-errors.md:483 samples/doc-errors.md:484 samples/doc-errors.md:485 samples/doc-errors.md:486` lista inspeção em reporters/responders: `status()`, `is::<T>()`,
`downcast_ref::<T>()`, `chain()`, `location()`. Renderers devem incluir o status na resposta —
caso contrário sai `200 OK` — e `None` cai no default (`samples/doc-errors.md:418`,
`samples/doc-errors.md:420`).

## 3. Validação como resposta de erro

Regras rodam antes do handler (`samples/doc-validation.md:108`); `invalid!` gera `InvalidInput`
equivalente a falha de validação (`samples/doc-errors.md:258`).

| Request | Resposta | Detalhe | Fonte |
|---|---|---|---|
| web form | redirect | erros + input na sessão | `samples/doc-validation.md:263` |
| Inertia | redirect | `errors` prop | `samples/doc-validation.md:264` |
| JSON/`api` | `422` | `message` + `errors` por campo | `samples/doc-validation.md:265`, `samples/doc-validation.md:268` |
| browser sem sessão | página `422` | não há flash | `samples/doc-validation.md:266` |
| `ValidationError::Invalid` | campos com mensagens | `request.validate::<T>()` | `samples/doc-validation.md:683` |
| `ValidationError::Failed` | erro de sistema (ex.: DB em `unique`) | propagar com `?` para reporting | `samples/doc-validation.md:683` |

Payload típico: `message` com primeiro erro e contagem do restante; chaves aninhadas com pontos
(`samples/doc-validation.md:268`, `samples/doc-validation.md:274 samples/doc-validation.md:275`). Para responder de outro
modo, casar no `ValidationError` e devolver fragmento com `.with_errors(errors)`,
`.with_input(&request)` e status `422` (`samples/doc-validation.md:657`, `samples/doc-validation.md:671`).
`invalid!` aceita dot notation (`samples/doc-validation.md:728`) e escopa ao form nomeado
(`samples/doc-validation.md:424`).

## 4. Reporting e handler customizado

`5xx` é falha: log `error` + reporters, mensagem escondida; `4xx` é outcome esperado, sem log
`error` (`samples/doc-errors.md:284`, `samples/doc-errors.md:285`, `samples/doc-logging.md:250`).
`laravel::report` reporta sem interromper e ignora `4xx` (`samples/doc-errors.md:290`,
`samples/doc-errors.md:320`).

| Hook | Papel | Risco | Fonte |
|---|---|---|---|
| `with_errors` | configuração em `src/app.rs` | — | `samples/doc-errors.md:32`, `samples/doc-errors.md:370` |
| `errors.report::<T>` | tracker para um tipo | cobertura parcial | `samples/doc-errors.md:386` |
| `errors.report_all` | todos os failures | volume | `samples/doc-errors.md:395` |
| `dont_report::<T>` | silenciar retry conhecido | perda de sinal | `samples/doc-errors.md:405`, `samples/doc-errors.md:410` |
| `render` | resposta por tipo | esquecer status | `samples/doc-errors.md:418`, `samples/doc-errors.md:420` |
| `respond` | ajustar toda resposta | `cache-control: no-store` | `samples/doc-errors.md:453`, `samples/doc-errors.md:457` |
| `dont_flash` | excluir campos do old input | vazamento na sessão | `samples/doc-errors.md:464`, `samples/doc-errors.md:467` |
| `errors.status::<T>` | status de erro de pacote | — | `samples/doc-errors.md:155` |

Pacotes configuram via `app.errors()`; a app roda depois, sobrescrevendo status e com renderers
primeiros (`samples/doc-errors.md:473`). Tracker com layer `tracing` não precisa de reporter
(`samples/doc-errors.md:400`).

## 5. Logging: níveis, canais, formato

Logging estruturado usa macros do `tracing`; crates dependentes escrevem nos mesmos canais
(`samples/doc-logging.md:23`, `samples/doc-logging.md:25`). Default: `stderr` em `info`, sem
arquivos (`samples/doc-logging.md:30`, `samples/doc-logging.md:33 samples/doc-logging.md:34 samples/doc-logging.md:35`).

| Variável | Papel | Default | Fonte |
|---|---|---|---|
| `LOG_LEVEL` / `RUST_LOG` | nível/filtros por módulo | `info` | `samples/doc-logging.md:41`, `samples/doc-logging.md:55` |
| `LOG_FORMAT` | `text` ou `json` | `text` | `samples/doc-logging.md:42`, `samples/doc-logging.md:63` |
| `LOG_CHANNEL` | canais separados por vírgula | `stderr` | `samples/doc-logging.md:43`, `samples/doc-logging.md:102` |
| `LOG_DAILY_LEVEL` etc. | nível por canal | `LOG_LEVEL` | `samples/doc-logging.md:44`, `samples/doc-logging.md:107` |
| `LOG_DAILY_DAYS` | retenção; `0` = todos | `14` | `samples/doc-logging.md:45` |

Níveis: `trace`, `debug`, `info`, `warn`, `error`, `off` (`samples/doc-logging.md:50`). `RUST_LOG`
vence `LOG_LEVEL` (`samples/doc-logging.md:58`). Canais: `stderr`, `stdout`, `daily` em
`storage/logs` (`samples/doc-logging.md:96 samples/doc-logging.md:97 samples/doc-logging.md:98 samples/doc-logging.md:99 samples/doc-logging.md:100`). `src/config/logging.rs` substitui `LOG_CHANNEL`
e ignora `LOG_<CHANNEL>_LEVEL` (`samples/doc-logging.md:117`, `samples/doc-logging.md:136`);
exemplo `stderr` em `info` + `daily` em `warn`: `samples/doc-logging.md:112 samples/doc-logging.md:113 samples/doc-logging.md:114`. JSON traz
`time`, `level`, `message`, `target`, objeto do request, `fields` e `context`
(`samples/doc-logging.md:69`); erros `5xx` usam objeto `error` com `type`, `location`, `causes`
(`samples/doc-logging.md:237`, `samples/doc-logging.md:247`).

## 6. Correlação e redaction

Cada request corre num span com `id`, `method`, `path`, `route`, herdado por logs de app e pacotes
(`samples/doc-logging.md:191`). Toda resposta leva `X-Request-Id`; header recebido é preservado e
`RequestId` expõe o valor (`samples/doc-logging.md:202`, `samples/doc-logging.md:205`).
Streams só registram o summary após o último chunk; desconexão vira `499`
(`samples/doc-logging.md:197`).

| Escopo | Campos | Fonte |
|---|---|---|
| request span | `id`, `method`, `path`, `route` | `samples/doc-logging.md:191` |
| command span | nome do comando | `samples/doc-logging.md:215` |
| job span | id, nome, conexão, fila, attempt | `samples/doc-logging.md:221` |
| contexto | `context::add` em todo log e erro reportado | `samples/doc-logging.md:226` |
| `add_hidden` | valor no contexto, fora dos logs | `samples/doc-logging.md:232` |
| OTLP ativo | `trace_id`/`span_id` nas linhas JSON | `samples/doc-logging.md:89` |
| campos estruturados | `%` = `Display`, `?` = `Debug` | `samples/doc-logging.md:182`, `samples/doc-logging.md:185` |

| Não expor | Salvaguarda | Fonte |
|---|---|---|
| segredos em paths, cache keys, mensagens próprias | aviso explícito: paths/keys são exportados | `samples/doc-tracing.md:113` |
| valores de query string | `REDACTED`; `redact_url` mantém só scheme/host | `samples/doc-tracing.md:108` |
| corpo de erro de provider | resumo curto no span; log completo só localmente | `samples/doc-tracing.md:106` |
| senhas no old input | `password`, `password_confirmation`, `current_password` não flashados | `samples/doc-errors.md:464`, `samples/doc-validation.md:348` |
| CPF/cartão | `dont_flash(["ssn", "card.number", "card.cvc"])` | `samples/doc-errors.md:467` |
| `APP_KEY` em produção | chave própria por ambiente | `samples/doc-deployment.md:58`, `samples/doc-deployment.md:63` |
| contexto em layers externas | Sentry não herda; usar reporter + `context::all()` | `samples/doc-logging.md:331` |

Layers externas recebem todos os níveis e precisam de `with_filter` (`samples/doc-logging.md:282`);
Sentry registra `SpanLayer`/`LogLayer`/`ErrorLayer` com filtros e inicializa no boot hook para ler
`SENTRY_DSN` do `.env`, mantendo `ClientInitGuard` para flush na saída (`samples/doc-logging.md:309 samples/doc-logging.md:310 samples/doc-logging.md:311`,
`samples/doc-logging.md:329`).

## 7. Panic, shutdown e testes

Handler que faz panic gera log com arquivo/linha e `500`, sem derrubar o processo; use `Result`
para falhas previstas (`samples/doc-errors.md:325`, `samples/doc-logging.md:241`). No SIGTERM, o
servidor para de aceitar conexões e espera requests em voo por `SERVER_SHUTDOWN_TIMEOUT`
(default 20s); os que restam recebem `503` (`samples/doc-deployment.md:89`). Event streams fecham e
ticks `run_on_shutdown` executam uma última vez (`samples/doc-deployment.md:91`).

| Evento | Resultado observável | Fonte |
|---|---|---|
| `Err(5xx)` | log `error` + reporters | `samples/doc-logging.md:237` |
| panic | `500` + localização no log | `samples/doc-errors.md:325` |
| `report` | loga e continua; `4xx` é no-op | `samples/doc-errors.md:320` |
| shutdown | dreno até timeout; depois `503` | `samples/doc-deployment.md:89` |
| job que falha de vez | `failed_jobs` + hook + reporter | `samples/doc-queues.md:624` |
| link de verificação inválido | `403` (outcome esperado) | `samples/doc-verification.md:183`, `samples/doc-verification.md:196` |

Testes HTTP usam `assert_error`, `assert_reported`/`assert_not_reported` e
`assert_nothing_reported` em vez de casar HTML (`samples/doc-errors.md:491`,
`samples/doc-errors.md:505`, `samples/doc-errors.md:519`). Falha de minor pré-1.0 pode mudar a
API (`samples/doc-UPGRADE.md:5`); workspace `0.3.0`, edition 2024, Rust 1.99
(`samples/doc-Cargo.toml:219 samples/doc-Cargo.toml:220 samples/doc-Cargo.toml:221`). Handler global estilo PHP e dashboards de erro não aparecem no
corpus: `não verificado`.

## Resumo de Pontos-Chave

- `Result`/`thiserror`/`Status`: sem status, `500`; `abort!`/`or_abort` para HTTP direto (`samples/doc-errors.md:53`, `samples/doc-errors.md:115`, `samples/doc-errors.md:215`).
- `5xx` reportado e logado; `4xx` não gera log `error` (`samples/doc-errors.md:284,285`, `samples/doc-logging.md:250`).
- `APP_DEBUG=false` em produção; debug page vaza request e causas (`samples/doc-errors.md:48`, `samples/doc-deployment.md:66`).
- Validação: redirect/old input no `web`, `errors` no Inertia, `422` JSON em `api` (`samples/doc-validation.md:263,264,265,266`).
- `LOG_*`/`RUST_LOG`, canais `stderr`/`stdout`/`daily`, JSON com `request.id`, `trace_id` quando OTLP ativo (`samples/doc-logging.md:41,42,43,44,45`, `samples/doc-logging.md:89`).
- Nunca logar segredos/PII; panics viram `500` logado; `SERVER_SHUTDOWN_TIMEOUT` drena e depois devolve `503` (`samples/doc-tracing.md:113`, `samples/doc-errors.md:325`, `samples/doc-deployment.md:89`).
