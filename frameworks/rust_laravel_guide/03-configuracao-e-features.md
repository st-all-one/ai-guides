# 03 - Configuração e Features

A configuração de rust-laravel combina duas superfícies distintas: variáveis de ambiente (`.env`, `.env.example`, ambiente do processo) para valores que mudam por máquina/servidor, e **Cargo features** para código compilado ou não no binário. Todo setting é um campo tipado: um nome errado é erro de compilação, não falha silenciosa (`samples/doc-configuration.md:17`). Cuidado: `APP_BASE_PATH` em `.env` não funciona, porque o `.env` é lido a partir do diretório de partida (`samples/doc-configuration.md:253,254,255`).

## Superfície de configuração

| Mecanismo | Onde vive | Para que serve | Fonte |
|---|---|---|---|
| `.env` | Raiz do projeto, copiado de `.env.example` | Segredos, URLs de banco, chaves de API | `samples/doc-configuration.md:26`, `samples/doc-installation.md:82` |
| Ambiente do processo | Process manager / servidor | Tem precedência sobre `.env` em produção | `samples/doc-configuration.md:28` |
| `src/config/*.rs` | Arquivos `#[config::section]` | Valores que um texto não expressa: 2ª conexão, cache store | `samples/doc-configuration.md:72` |
| `Section<T>` | Struct com `#[env(..)]` | Seções próprias (ex.: Stripe, Sentry) | `samples/doc-configuration.md:176,177,178,179,180` |
| `laravel::config()` | Qualquer handler/middleware/comando | Leitura tipada das seções do framework | `samples/doc-configuration.md:139,140,141` |

| Regra de `.env` | Exemplo | Fonte |
|---|---|---|
| Espaços entre aspas duplas | `APP_NAME="My Application"` | `samples/doc-configuration.md:35,36,37,38,39` |
| Interpolação `${NAME}` | `MAIL_FROM_NAME="${APP_NAME} Support"` | `samples/doc-configuration.md:37` |
| `$` literal em aspas simples | `DATABASE_URL='postgres://app:s3cr$t@127.0.0.1/app'` | `samples/doc-configuration.md:38` |
| Nunca versionar | `.env` contém `APP_KEY` e senhas | `samples/doc-configuration.md:30,31` |
| Manter `.env.example` atualizado | Placeholders mostram ao time quais variáveis existem | `samples/doc-configuration.md:26` |

`samples/doc-configuration.md:35,36,37,38,39`

```ini
APP_NAME="My Application"
MAIL_FROM_NAME="${APP_NAME} Support"
DATABASE_URL='postgres://app:s3cr$t@127.0.0.1/app'
```

## Ambiente e debug

| Variável | Valor / efeito | Fonte |
|---|---|---|
| `APP_ENV` | `local` na máquina, `production` no servidor; ausente ⇒ `production` | `samples/doc-configuration.md:44` |
| Produção | Confirmação em comandos destrutivos; só responde hosts de `APP_URL` | `samples/doc-configuration.md:48,49` |
| `APP_DEBUG` | Ligado mostra erro, causas, rota e request; desligar em produção | `samples/doc-configuration.md:236,237` |
| `APP_BASE_PATH` | Definir no process manager (`systemd WorkingDirectory=`, container `WORKDIR`) | `samples/doc-configuration.md:253,254,255` |
| Testes | Sempre rodam em `testing`; leem `.env.testing` ou `.env` | `samples/doc-configuration.md:51`, `samples/doc-configuration.md:262` |


## Arquivos de configuração e seções próprias

| Operação | Forma | Fonte |
|---|---|---|
| Arquivo novo | Função `#[config::section]` em `src/config/`, retornando uma seção do framework | `samples/doc-configuration.md:74` |
| Registrar módulo | `mod cache;` em `src/config/mod.rs` | `samples/doc-configuration.md:98,99,100,101` |
| Ler variável tipada | `env.get("SESSION_LIFETIME").unwrap_or(120)` | `samples/doc-configuration.md:108,109,110,111` |
| Variável obrigatória | `env.require("STRIPE_KEY")` | `samples/doc-configuration.md:116,117,118` |
| Falha de startup | Valor inválido ou `require` ausente lista todos os problemas e impede boot | `samples/doc-configuration.md:122,123,124,125,126` |
| Defaults de provider | `config` do provider roda antes da aplicação | `samples/doc-packages.md:82` |


`samples/doc-configuration.md:176,177,178,179,180`

```rust
#[derive(Clone, Section)]
pub struct Stripe {
    /// Stripe's secret key.
    #[env("STRIPE_KEY", required)]
    pub key: String,

    /// The account to send payouts to, if any.
    #[env("STRIPE_ACCOUNT")]
    pub account: Option<String>,

    /// How long to wait for Stripe before giving up.
    #[env("STRIPE_TIMEOUT", seconds, default = 10)]
    pub timeout: ExactDuration,
}
```


## Cargo features: superfície completa

| Feature | Habilita | Fonte |
|---|---|---|
| `default = ["inertia", "minijinja"]` | Inertia de primeira parte e engine MiniJinja para `.html` | `samples/doc-Cargo.toml:85`, `samples/doc-Cargo.toml:88,89,90,91` |
| `database` | Conexões nomeadas lazy, `laravel::db`; ativada por um driver | `samples/doc-Cargo.toml:92,93` |
| `database-sqlite` / `database-postgres` / `database-mysql` | SQLite / PostgreSQL / MySQL e MariaDB | `samples/doc-Cargo.toml:94,95,96,97,98,99` |
| `redis` | Conexões `laravel::redis`, store de cache, driver de sessão e fila | `samples/doc-Cargo.toml:100,101` |
| `s3` | Storage S3-compatible com AWS credential chain | `samples/doc-Cargo.toml:86,87` |
| `sqs` | Filas SQS e `cloud` (filas gerenciadas Laravel Cloud) | `samples/doc-Cargo.toml:104,105` |
| `ses` | Transporte de mail via Amazon SES | `samples/doc-Cargo.toml:106,107` |
| `reverb` | Servidor WebSocket local; comando `reverb:start` | `samples/doc-Cargo.toml:102,103` |
| `search` | `laravel::search` com engine `database`; exige um driver | `samples/doc-Cargo.toml:108,109` |
| `opentelemetry` | Exportação de traces via OTLP, configurada por `OTEL_*` | `samples/doc-Cargo.toml:110,111` |

| Feature | Quando é obrigatória | Como habilitar | Fonte |
|---|---|---|---|
| `database-*` | Qualquer uso de `laravel::db`, sessão/cache/fila em banco | Substituir/adicionar em `[dependencies]` | `samples/doc-database.md:63,64,65,66,67` |
| `redis` | `QUEUE_CONNECTION=redis`, store/sessão Redis | Incluir `redis` na lista de features | `samples/doc-queues.md:197,198,199` |
| `s3` | Discos S3-compatible; Cloud Object Storage não precisa | `features = ["s3"]` | `samples/doc-filesystem.md:118,119,120,121` |
| `sqs` | `QUEUE_CONNECTION=sqs` ou `cloud` | `features = ["database-postgres", "sqs"]` | `samples/doc-queues.md:221,222,223` |
| `ses` | Envio de email pelo transporte SES | `features` em `laravel-rust` | `samples/doc-Cargo.toml:107` |
| `reverb` | Rodar `laravel reverb:start` localmente | `features = [.., "reverb"]` | `samples/doc-websockets.md:48,49,50,51` |
| `search` | Busca full-text sobre modelos | `features = ["database-postgres", "search"]` | `samples/doc-search.md:76,77,78` |
| `opentelemetry` | Exportar spans OTLP | `features = ["database-postgres", "opentelemetry"]` | `samples/doc-tracing.md:24,25,26` |


| Ambiente por subsistema | Variáveis-chave | Fonte |
|---|---|---|
| Banco | `DB_CONNECTION`, `DATABASE_URL`, `DB_MAX_CONNECTIONS` | `samples/doc-configuration.md:94`, `samples/doc-database.md:46,47,48,49` |
| Fila | `QUEUE_CONNECTION`; `sync` em dev, `discard` desativa | `samples/doc-queues.md:105` |
| Busca | `SEARCH_ENGINE` (`database`, `meilisearch`, `typesense`, `turbopuffer`, `discard`) | `samples/doc-search.md:85` |
| Reverb | `REVERB_*` (servidor vs. conexão, TLS) | `samples/doc-websockets.md:75,76` |
| OTLP | `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SDK_DISABLED` | `samples/doc-tracing.md:46,47,48,49,50,51` |

`samples/doc-Cargo.toml:85,86,87,88,89,90,91`

```toml
default = ["inertia", "minijinja"]
## S3-compatible object storage, with the AWS default credential chain.
s3 = ["dep:aws-sdk-s3", "dep:aws-smithy-http-client", "laravel_http/s3", "laravel_queue/s3", "laravel_notifications/s3"]
## First-party Inertia support: `laravel::inertia`.
inertia = ["dep:inertia-laravel-rust", "laravel_core/inertia", "laravel_database/inertia", "laravel_http/inertia", "laravel_queue/inertia", "laravel_events/inertia", "laravel_notifications/inertia", "laravel_workflow/inertia", "laravel_schedule/inertia", "laravel_feature/inertia"]
## The built-in view engine: MiniJinja, for `.html` views in Jinja's syntax.
minijinja = ["dep:minijinja", "laravel_http/minijinja", "laravel_feature/minijinja"]
```

## Pacotes e testes

| Regra de feature em pacote | Por quê | Fonte |
|---|---|---|
| `cargo add laravel-rust --no-default-features` | Manter defaults fora de bibliotecas reutilizáveis | `samples/doc-packages.md:39,40,41` |
| Ativar só `inertia`, `minijinja` ou `database` se usados | Cargo unifica features; defaults forçariam dependências em toda aplicação | `samples/doc-packages.md:45,46,47,48` |
| Features opcionais do pacote | `cargo add example-package --features pdf` ou `[dependencies]` | `samples/doc-packages.md:144,145,146,147` |
| Features de teste em `[dev-dependencies]` | Evita importar engine em aplicações que instalam o pacote | `samples/doc-packages.md:578,579,580,581` |
| Cargo mescla features do grafo | Não é preciso habilitar manualmente features exigidas por pacote | `samples/doc-packages.md:149` |

| Risco | Mitigação auditada | Fonte |
|---|---|---|
| `APP_BASE_PATH` em `.env` | Definir no ambiente do processo, não no arquivo | `samples/doc-configuration.md:257` |
| `APP_DEBUG=true` em produção | Expor erro, causas, rota e request | `samples/doc-configuration.md:237` |
| `env()` em runtime | Corpus não documenta helper `env()` em runtime; usar `Env`/`Section` tipados | `não verificado` |
| Cargo features demais | Remover as não usadas reduz build e cache | `samples/doc-development.md:151` |



## Resumo de Pontos-Chave

- Configuração tipada: `.env`/ambiente para valores variáveis, `src/config/` e `#[env(..)]` para estrutura (`samples/doc-configuration.md:17`, `samples/doc-configuration.md:198,199,200,201,202,203`).
- `APP_ENV` ausente significa `production`; `APP_DEBUG` deve ser `false` em produção (`samples/doc-configuration.md:44`, `samples/doc-configuration.md:237`).
- `APP_BASE_PATH` só funciona no ambiente do processo, nunca no `.env` (`samples/doc-configuration.md:257`).
- Features padrão são `inertia` + `minijinja`; drivers de banco, `redis`, `s3`, `sqs`, `ses`, `reverb`, `search` e `opentelemetry` são opt-in (`samples/doc-Cargo.toml:85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111`).
- Sem driver de banco, `laravel::db` não existe; sem `reverb`, não há `reverb:start` (`samples/doc-database.md:69`, `samples/doc-websockets.md:53`).
- Pacotes devem usar `--no-default-features` e ativar só o que usam; Cargo unifica features do grafo (`samples/doc-packages.md:45,46,47,48`).
