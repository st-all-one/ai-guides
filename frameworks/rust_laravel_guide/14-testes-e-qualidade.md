# 14 - Testes e qualidade

`rust-laravel` (Laravel for Rust) v0.3.0 usa `#[laravel::test]` e `laravel::testing::prelude`: requests passam pela pilha real de middleware, roteamento e handlers sem abrir porta (`samples/doc-testing.md:41`). Testes sem argumentos são unit tests leves (`samples/doc-testing.md:64`); com `Application`, recebem app isolada (`samples/doc-testing.md:79`). Workspace beta: `0.3.0`, edition 2024, Rust 1.99 (`samples/doc-Cargo.toml:218`).

`samples/doc-testing.md:46`
```rust
#[laravel::test]
async fn the_application_returns_a_successful_response(app: Application) {
    app.get("/").await.assert_ok();
}
```

| Camada | Mecanismo | Evidência |
|---|
| Unit | `#[laravel::test]` sem parâmetros. | `samples/doc-testing.md:64` |
| Feature | `app.get/post/...` pela pilha completa. | `samples/doc-testing.md:41` |
| Isolamento | Serviços, relógio e valores memoizados por teste. | `samples/doc-testing.md:95` |
| Execução | `cargo test` com filtro; `cargo nextest run`. | `samples/doc-testing.md:100` |
| Ambiente | `APP_ENV=testing`, overrides em `src/testing.rs`. | `samples/doc-testing.md:113` |

## 1. Configuração

`app::testing::create` usa `for_testing`, carrega `.env` (shell tem precedência), fixa `APP_ENV=testing` e aplica os overrides (`samples/doc-testing.md:113`). O scaffold usa `APP_DEBUG=true`, `BCRYPT_ROUNDS=4`, `BROADCAST_CONNECTION=discard`, `CACHE_STORE=memory`, `FEATURE_STORE=memory`, `INERTIA_SSR=false`, `MAIL_MAILER=log`, `OTEL_SDK_DISABLED=true`, `QUEUE_CONNECTION=sync`, `SESSION_DRIVER=memory`, `SMS_SENDER=log`, `WORKFLOW_STORE=memory` e `refresh_database()` (`samples/doc-testing.md:123`). Variáveis não sobrescritas valem; sem `.env`, `APP_KEY` e fallbacks rápidos são gerados (`samples/doc-testing.md:145`). `.env.testing` substitui `.env` (`samples/doc-testing.md:151`).

| Ajuste | Como | Evidência |
|---|
| Global | Editar `with_envs` em `src/testing.rs`. | `samples/doc-testing.md:147` |
| Por teste | `#[laravel::test(app = ...)]` com builder customizado. | `samples/doc-testing.md:153` |
| Fila | Todo job usa conexão default em testes. | `samples/doc-testing.md:149` |

## 2. Requests e input

`get`, `post`, `put`, `patch`, `delete` retornam `TestResponse` encadeável (`samples/doc-testing.md:173`). Requests miram `APP_URL` em `127.0.0.1` e são same-origin, passando por CSRF (`samples/doc-testing.md:184`). `header`, `token`, `with_ip` cobrem headers, Bearer e proxies (`samples/doc-testing.md:189`). `form` simula browser; `json` envia `Accept: application/json`; `body` envia payload cru (`samples/doc-testing.md:214`).

| Helper | Uso | Evidência |
|---|
| `.form([...])` | Sign-up; validação com redirect back. | `samples/doc-testing.md:219` |
| `.json(json!({...}))` | API, `assert_created()`. | `samples/doc-testing.md:231` |
| `.attach(Attachment::fake_image(...))` | Multipart e uploads. | `samples/doc-testing.md:251` |
| `.with_cookies_from(&first)` | Propagar cookies/sessão. | `samples/doc-testing.md:284` |
| `.with_session(...)` | Semear sessão. | `samples/doc-testing.md:295` |
| `.acting_as(&user)` | Request autenticado. | `samples/doc-testing.md:334` |
| `.follow_redirects()` | Segue redirect com flash. | `samples/doc-testing.md:373` |
| `.from(...)` | Define `Referer` para erros de validação. | `samples/doc-testing.md:386` |

## 3. Assertions

Cada assertion borrowa e devolve a resposta (`samples/doc-testing.md:411`). `assert_see` casa texto e HTML-escapado (`samples/doc-testing.md:506`); `cargo test -- --nocapture` mostra `println!` (`samples/doc-testing.md:548`).

| Família | Métodos | Evidência |
|---|
| Status | `assert_ok`, `assert_created`, `assert_status(418)`. | `samples/doc-testing.md:418` |
| Redirect | `assert_redirect_to`, `assert_redirect_back_with_errors`. | `samples/doc-testing.md:439` |
| Header/download | `assert_header`, `assert_download`. | `samples/doc-testing.md:469` |
| Conteúdo | `assert_see`, `assert_see_in_order`, `assert_see_html`. | `samples/doc-testing.md:494` |
| Validação | `assert_invalid`, `assert_invalid_messages`, `assert_invalid_in`. | `samples/doc-testing.md:515` |
| Inspeção | `status()`, `text()`, `json()`. | `samples/doc-testing.md:535` |

## 4. JSON, views, Inertia, head, erros

`assert_json` é partial match pela raiz; ignora chaves extras em objetos (`samples/doc-testing.md:553`). `assert_json_structure` valida forma (`samples/doc-testing.md:617`); `assert_json_matches` falha se alguma chave ficar não assertida, salvo `etc()` (`samples/doc-testing.md:631`).

| Superfície | Assertion | Evidência |
|---|
| View | `assert_view_is`, `assert_view_has`. | `samples/doc-testing.md:690` |
| Head | `assert_head().title(...).meta(...)`. | `samples/doc-testing.md:712` |
| Erro | `assert_error::<E>()`, `assert_error_where(...)`. | `samples/doc-testing.md:728` |
| Inertia | `assert_inertia().component(...).equals(...)`. | `samples/doc-testing.md:673` |
| Props aninhadas | `scope`, `first`, `each`, `etc()`. | `samples/doc-inertia.md:1013` |
| Recarga parcial | `reload_only`, `load_deferred_props`. | `samples/doc-inertia.md:1033` |

`component(...)` também verifica se o arquivo da página existe em `resources/js/pages` (`samples/doc-inertia.md:995`).

## 5. Banco e factories

`refresh_database()` dá uma cópia numerada por teste; PostgreSQL/MySQL exigem permissão para criar bancos (`samples/doc-testing.md:743`). Cada teste roda em transação não commitada: IDs não reiniciam, `CREATE TABLE` no MySQL commita, e linhas não são visíveis a processos externos (`samples/doc-testing.md:769`). Cópias persistem entre execuções; `touch src/app.rs && cargo test` força rebuild (`samples/doc-testing.md:763`).

| Operação | Efeito | Evidência |
|---|
| `create!(User {...})` | Registro único. | `samples/doc-testing.md:777` |
| `User::factory().create()` | Factory. | `samples/doc-testing.md:785` |
| `.for_(...).count(3)` | Relação. | `samples/doc-testing.md:787` |
| `app.seed(seeders::posts)` | Seed no teste. | `samples/doc-testing.md:794` |
| `seed_once(...)` | Seed por cópia de banco. | `samples/doc-testing.md:810` |
| `assert_database_has/missing` | Linha esperada. | `samples/doc-testing.md:845` |
| `assert_database_count/empty` | Tabela esperada. | `samples/doc-testing.md:858` |

Datas usam formato textual do banco (`2026-10-23 12:00:00+00` em PostgreSQL; `2026-10-23 12:00:00` em MySQL) (`samples/doc-testing.md:867`). `seed`/`seed_once` exigem `refresh_database()` (`samples/doc-testing.md:838`). `doc-factories.md` não está em `samples/`: detalhes de definição de factory são `não verificado`.

## 6. Fakes, swap e relógio

`fake()` retorna guard ativo até drop: vincule a uma variável (`samples/doc-testing.md:883`). Há fakes para broadcasting, eventos, feature flags, storage, HTTP client, mail, notificações, processos, filas e SMS (`samples/doc-testing.md:885`).

| Técnica | Uso | Evidência |
|---|
| `mail::fake()` | `mail.queued::<VerificationEmail>()`. | `samples/doc-verification.md:314` |
| `queue::fake()` | `assert_pushed`, `assert_pushed_where`. | `samples/doc-queues.md:1663` |
| `app.swap(Stripe::fake())` | Serviço no container. | `samples/doc-testing.md:957` |
| `app.swap_as(...)` | Trait contract. | `samples/doc-testing.md:975` |
| `app.travel(25.hours())` | Relógio isolado. | `samples/doc-testing.md:1013` |
| `app.resolve::<T>()` | Sem HTTP. | `samples/doc-testing.md:1042` |
| `app.command(...)` | Console; status vai para stderr. | `samples/doc-testing.md:1058` |

Use `laravel::now()` no código para que `travel`/`freeze_time` funcionem (`samples/doc-testing.md:1037`).

## 7. Jobs e filas

Em testes, jobs vão para `sync` mesmo com conexão própria; sem fake, executam imediatamente (`samples/doc-queues.md:1654`). `queue::fake()` intercepta, respeita transações e faz round-trip de serialização (`samples/doc-queues.md:1661`).

| Cenário | Chamada | Evidência |
|---|
| Dispatch | `assert_pushed::<T>()`, `assert_pushed_times`. | — |
| Payload | `assert_pushed_where` com `queue()`/`delay()`. | — |
| Job isolado | `app.job(...).assert_released_after(...)`. | `samples/doc-queues.md:1698` |
| Chain | `assert_chained::<(A,B,C)>()`. | `samples/doc-queues.md:1721` |
| Batch | `assert_batched(...)`. | `samples/doc-queues.md:1751` |
| Callback | `app.callback(...).total_jobs(3).then()`. | `samples/doc-queues.md:1767` |

`app.job(...)` roda middleware como no worker, aceita `attempt(n)` e não faz retry nem chama `failed` (`samples/doc-queues.md:1716`).

## 8. Portas de qualidade

Guia de desenvolvimento: `cargo test`, `cargo fmt`, `cargo clippy --all-targets`, `npm run types:check`, `npm run check`; `npm run check:fix` aplica correções (`samples/doc-development.md:64`). `Cargo.toml` declara alvos nomeados (`core`, `database`, `http`, `queue`, `validation`, `opentelemetry`, `feature_names` etc.), vários com `required-features`, permitindo testar combinações mínimas (`samples/doc-Cargo.toml:22`); default é `inertia` + `minijinja` (`samples/doc-Cargo.toml:84`).

| Gate | Documentado no corpus | Status |
|---|
| Testes | `cargo test`, `cargo nextest run` (— — — —) | Sim |
| Formatação | `cargo fmt` (`samples/doc-development.md:66`) | Sim |
| Lint | `cargo clippy --all-targets` (`samples/doc-development.md:67`) | Sim |
| Frontend | `npm run types:check`, `npm run check` (`samples/doc-development.md:68`) | Sim |
| Features mínimas | `--no-default-features`/alvos com `required-features` (`samples/doc-Cargo.toml:46`) | Parcial |
| `cargo fmt --check`, `clippy -D warnings`, doctests | `.github/workflows/ci.yml` existe no checkout, mas não foi copiado para `samples/`. | `não verificado` |

Links: [configuração](03-configuracao-e-features.md), [erros e logs](05-erros-e-logs.md), [Inertia](12-inertia-e-frontend.md), [migração](16-migracao-e-antipadroes.md).

## Resumo de Pontos-Chave

- `#[laravel::test]` sem arg roda unit test; com `Application`, feature test pela pilha real (`samples/doc-testing.md:59`).
- `src/testing.rs` centraliza overrides (`memory`, `sync`, `APP_ENV=testing`, `refresh_database`); `.env.testing` e builders customizados cobrem exceções (`samples/doc-testing.md:113`).
- Requests oferecem `form`/`json`/`attach`/`acting_as`; assertions cobrem status, JSON, views, head, Inertia e erros (`samples/doc-testing.md:214`).
- Cada teste usa cópia de banco em transação não commitada; factories, seeders e `assert_database_*` completam os fixtures (`samples/doc-testing.md:743`).
- Fakes e `app.swap` isolam externos; `queue::fake()`, `app.job()` e `app.callback()` cobrem jobs/cadeias/batches (`samples/doc-queues.md:1661`).
- Gates documentados: `cargo test`, `cargo fmt`, `cargo clippy --all-targets`, `npm run types:check`, `npm run check` (`samples/doc-development.md:64`). CI foi lido mas não está em `samples/`: flags exatas são `não verificado`.
- v0.3.0 é beta: versões menores podem alterar APIs públicas (`samples/doc-UPGRADE.md:5`).
