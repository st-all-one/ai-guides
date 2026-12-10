# 02 - Arquitetura e Ciclo de Vida

A arquitetura de rust-laravel assenta em Axum e Tokio: do ponto de vista do servidor, o kernel é a aplicação inteira, que recebe uma requisição e devolve uma resposta (`samples/doc-installation.md:22`, `samples/doc-lifecycle.md:57`). Sobre esse núcleo assíncrono, Laravel for Rust acrescenta providers, container, roteamento, middleware e contexto por operação; `src/app.rs` descreve a aplicação e `src/main.rs` a executa (`samples/doc-structure.md:80`).

## Fundação e concorrência

| Camada | Papel auditado | Fonte |
|---|---|---|
| Axum | Base HTTP; qualquer Tower layer pode ser middleware | `samples/doc-middleware.md:447` |
| Tokio | Runtime assíncrono; macros reexportadas em `laravel::task` | `samples/doc-tasks.md:60` |
| Kernel | Aplica trusted proxy, request ID e contexto por request | `samples/doc-lifecycle.md:59` |
| Servidor | Escuta `127.0.0.1:8000` por padrão após o boot | `samples/doc-lifecycle.md:51` |
| Testes | Constroem a mesma aplicação via `app::testing::create` | `samples/doc-lifecycle.md:35` |

| Primitiva `task::*` | Uso | Fonte |
|---|---|---|
| `try_join!` / `join!` | I/O paralelo no mesmo task; ordem preservada | `samples/doc-tasks.md:26,27,28,29,30` |
| `select!` | Corrida entre futures; cancela as demais | `samples/doc-tasks.md:50,51,52,53,54` |
| `map` | Limita concorrência sobre uma coleção | `samples/doc-tasks.md:76,77,78,79,80,81,82` |
| `background` | Trabalho após a resposta, aguardado no shutdown | `samples/doc-tasks.md:143,144,145,146,147` |
| `spawn` | Task independente; carrega contexto e span | `samples/doc-tasks.md:177,178,179,180,181` |
| `spawn_blocking` | CPU/bibliotecas síncronas em pool próprio | `samples/doc-tasks.md:205,206,207,208,209,210` |

## Startup

| Etapa | O que acontece | Fonte |
|---|---|---|
| Descrição | `configure` chama `Application::configure()`; nada executa ainda | `samples/doc-lifecycle.md:25` |
| Configuração | Lê env/`.env`; defaults dos providers, depois arquivos da aplicação | `samples/doc-lifecycle.md:39` |
| Registro | Providers registram serviços, rotas, middleware e comandos | `samples/doc-lifecycle.md:40` |
| Aplicação | `#[singleton]`, `#[bind]`, listeners e callbacks `with_*` rodam depois | `samples/doc-lifecycle.md:41` |
| Verificação | Env inválido, rotas conflitantes ou schedule inválido impedem o boot | `samples/doc-lifecycle.md:42` |
| Boot | `boot` dos providers e callbacks `booted`; erro impede servir requests | `samples/doc-lifecycle.md:47` |
| Serviços | Construídos no primeiro uso, não no boot | `samples/doc-lifecycle.md:49` |

`samples/doc-lifecycle.md:30,31,32,33`

```rust
use std::process::ExitCode;

fn main() -> ExitCode {
    app::configure().run()
}
```


## Pipeline HTTP

| Ordem | Estágio | Detalhe | Fonte |
|---|---|---|---|
| 1 | Kernel | Remove `X-Forwarded-*` não confiável, request ID, contexto | `samples/doc-lifecycle.md:59` |
| 2 | Middleware global | Trusted hosts, CORS, spoofing de método, trim | `samples/doc-lifecycle.md:62` |
| 3 | Router | Arquivo em `public/`, fallback, senão `404` | `samples/doc-lifecycle.md:66` |
| 4 | Grupo `web`/`api` | `web`: cookies, sessão, CSRF; `api`: sem middleware | `samples/doc-lifecycle.md:73` |
| 5 | Middleware da rota | Anexado à rota ou grupo que a contém | `samples/doc-lifecycle.md:74` |
| 6 | Handler | Trabalho da aplicação e resposta | `samples/doc-lifecycle.md:75` |
| 7 | Saída | Middleware em ordem inversa; erros renderizados antes | `samples/doc-lifecycle.md:80` |
| 8 | Log | Status e duração registrados pelo kernel | `samples/doc-lifecycle.md:82` |


## Roteamento e handlers

| Registro | Grupo e estado | Fonte |
|---|---|---|
| `routing.web(routes::web::routes)` | Sessão, cookies criptografados, CSRF | `samples/doc-routing.md:79` |
| `routing.api(routes::api::routes)` | Stateless, prefixo `/api` | `samples/doc-routing.md:81` |
| `routing.routes(routes::webhooks::routes)` | Sem grupo, prefixo ou CSRF | `samples/doc-routing.md:89,90,91,92,93,94,95,96,97` |
| `api_prefix("/api/v1")` | Troca o prefixo padrão | `samples/doc-routing.md:84` |

`samples/doc-routing.md:71,72,73,74,75,76,77`

```rust
Application::configure()
    .with_routing(|routing, _| {
        routing
            .web(routes::web::routes)
            .api(routes::api::routes);
    })
```

| Forma de rota | Uso | Fonte |
|---|---|---|
| Closure | `route.get("/greeting", async || "Hello World")`; extratores também funcionam | `samples/doc-routing.md:38,39,40,41` |
| Handler | Async fn em `src/http/handlers`; route file vira lista de URIs | `samples/doc-routing.md:58,59,60,61,62,63` |
| Verbos | `get`, `post`, `put`, `patch`, `delete`, `options`; `GET` também responde `HEAD` | `samples/doc-routing.md:132,133,134,135,136,137,138,139` |
| `on`, `any`, `redirect` | Vários verbos / todos / `302` ou `301` | `samples/doc-routing.md:146,147,148` |
| Grupos | `prefix`, `middleware`, `domain`; grupos aninhados somam atributos | `samples/doc-routing.md:367,368,369,370,371` |
| `without_middleware::<T>()` | Excluir CSRF em webhook, por rota ou grupo | `samples/doc-routing.md:400,401,402,403,404,405` |
| Health `/up` | `200` após boot, `503` se falhou; antes de middleware | `samples/doc-routing.md:738` |

| Extrator | Papel | Fonte |
|---|---|---|
| `Request` | Headers e input; último argumento porque lê o corpo | `samples/doc-requests.md:42,43,44` |
| `Params<T>`, `Valid<T>` | Parâmetro de rota tipado; input validado | `samples/doc-requests.md:51`, `samples/doc-requests.md:352` |
| `Inject<T>`, `Section<T>` | Serviço do container; configuração tipada | `samples/doc-container.md:333,334,335`, `samples/doc-configuration.md:214,215,216,217,218,219` |

## Container de serviços

| Registro | Semântica e uso | Fonte |
|---|---|---|
| `singleton` | Factory lazy compartilhada; cliente de pagamento | `samples/doc-container.md:83,84,85,86,87` |
| `instance` | Valor pronto; serviço sem dependências | `samples/doc-container.md:93,94,95` |
| `bind` | Factory por request; tenant ou usuário atual | `samples/doc-container.md:110,111,112` |
| `#[singleton]` / `#[bind]` | Registro ao lado do código, sem crescer `src/app.rs` | `samples/doc-container.md:283,284,285,286,287` |
| `singleton_as` / contrato de trait | Trocar implementação sem tocar handlers | `samples/doc-container.md:309,310,311,312,313` |

`samples/doc-container.md:83,84,85,86`

```rust
app.singleton(async |app| {
    let key = &app.config().section::<StripeConfig>().key;

    Ok(Stripe::new(key))
});
```

| Consumo | Forma | Fonte |
|---|---|---|
| Handler, middleware, job, listener, comando | `Inject<T>` | `samples/doc-container.md:333,334,335` |
| Fora de argumentos de handler | `laravel::resolve::<T>().await` | `samples/doc-container.md:350,351,352` |
| No boot, para falhar cedo | `booted` com `app.resolve::<T>().await?` | `samples/doc-container.md:361,362,363` |
| Armadilha | Registrar `Stripe`, não `Arc<Stripe>`; não guardar usuário da request em singleton | `samples/doc-container.md:102,103`, `samples/doc-container.md:379,380,381,382` |

## Middleware e limites

| Definição | Contrato | Fonte |
|---|---|---|
| `#[middleware]` | Async fn com `request` e `next`; retorna `Response` ou `laravel::Result<Response>` | `samples/doc-middleware.md:41,42,43,44,45` |
| Argumentos | Serviços, `Section<T>`, parâmetro, usuário — antes de `request` | `samples/doc-middleware.md:65,66,67,68,69,70,71,72,73` |
| `next.run` | Código antes/depois do handler, como `Server-Timing` | `samples/doc-middleware.md:91,92,93` |
| `MiddlewareGroup` / Tower layer | Grupo reutilizável; `layer(CompressionLayer::new())` | `samples/doc-middleware.md:164,165,166,167,168,169`, `samples/doc-middleware.md:453,454,455,456` |
| `append` / `prepend` / `web` / `api` | Registro global ou por grupo | `samples/doc-middleware.md:120,121,122,123,124,125,126` |
| `replace` / `remove` / `without_middleware` | Customização de defaults e exceções | `samples/doc-middleware.md:269,270,271,272,273,274,275,276,277,278,279,280` |

| Middleware padrão | Onde | O que faz | Fonte |
|---|---|---|---|
| Trusted proxies | Antes de todos | Remove `X-Forwarded-*` não confiável | `samples/doc-middleware.md:271` |
| `SecurityHeaders`, `TrustHosts`, `HandleCors`, `SpoofMethods` | Global | Cabeçalhos, host, CORS, spoofing | `samples/doc-middleware.md:272,273,274,275` |
| `TrimStrings`, `ConvertEmptyStringsToNull` | Global | Normalizam input; senhas não são trimmed | `samples/doc-middleware.md:276,277` |
| `EncryptCookies`, `StartSession`, `PreventRequestForgery` | `web` | Cookies, sessão, CSRF | `samples/doc-middleware.md:278,279,280` |
| `LimitBody`, `LimitUploads`, `Timeout`, `Throttle`, `CacheHeaders` | Por rota/grupo/global | 2 MB/16 MB, 30 s, `429`, cache de `GET`/`HEAD` | `samples/doc-middleware.md:392,393,394,395,396,397,398` |

## Shutdown e pacotes

| Evento | Comportamento | Fonte |
|---|---|---|
| `SIGTERM` / Ctrl+C | Para de aceitar conexões; aguarda requests em voo | `samples/doc-deployment.md:89` |
| `SERVER_SHUTDOWN_TIMEOUT` | Default 20 s; requests pendentes recebem `503` | `samples/doc-deployment.md:89` |
| Event streams e ticks | Streams fecham; `run_on_shutdown` executa uma última vez | `samples/doc-deployment.md:91` |

| Builder do provider | Equivalente em `src/app.rs` | Fonte |
|---|---|---|
| `routing()`, `middleware()`, `views()`, `events()` | `with_routing`, `with_middleware`, `with_views`, `with_events` | `samples/doc-packages.md:95,96,97,98` |
| `commands()`, `schedule()`, `ticks()`, `errors()` | `with_commands`, `with_schedule`, `with_ticks`, `with_errors` | `samples/doc-packages.md:99,100,101,102` |
| `logging()`, `head()`, `migrations()`; guards | `with_logging`, `with_head`, `with_migrations`, `with_auth` (só app) | `samples/doc-packages.md:103,104,105,106` |
| Instalação | `cargo add`, ativar features, registrar provider com `with_providers` | `samples/doc-packages.md:159,160,161,162,163` |

## Resumo de Pontos-Chave

- Boot: `configure` descreve, `run` executa; config → providers → aplicação → checagens → boot → serviços lazy (`samples/doc-lifecycle.md:30,31,32,33`).
- Pipeline: kernel → global middleware → router → `web`/`api` → middleware da rota → handler → saída inversa → log (`samples/doc-lifecycle.md:73,74,75`).
- `web` tem sessão/cookies/CSRF; `api` é stateless com prefixo `/api`; `routes` não tem grupo (`samples/doc-routing.md:89,90,91,92,93,94,95,96,97`).
- Container: `singleton` compartilha, `bind` é por request, `Inject<T>` consome, `resolve` funciona fora de handlers (`samples/doc-container.md:218,219,220,221,222,223,224`).
- Tokio/Axum com `task::*`; blocking work em `spawn_blocking`; futures cancelam só em `.await` (`samples/doc-tasks.md:76,77,78,79,80,81,82`).
- Shutdown: `SERVER_SHUTDOWN_TIMEOUT` padrão 20 s, streams fechados e `run_on_shutdown` uma vez (`samples/doc-deployment.md:89`).
