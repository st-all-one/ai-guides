# 01 - Instalação e Fundamentos

Laravel for Rust é um framework full-stack assíncrono sobre Axum e Tokio: poucas threads atendem milhares de requisições concorrentes, e uma requisição que espera banco ou serviço externo não bloqueia as demais (`samples/doc-installation.md:22`). O repositório `laravel/rust-framework` é o núcleo; aplicações são criadas no repositório `laravel/rust` (`samples/doc-README.md:5`). Este capítulo fixa pré-requisitos, CLI, projeto gerado e loop de desenvolvimento para `rust-laravel` v0.3.0. Beta: releases antes de 1.0 podem mudar APIs e configuração (`samples/doc-installation.md:17,18`).

## Pré-requisitos

| Item | Exigência | Fonte |
|---|---|---|
| Rust | 1.99 ou posterior | `samples/doc-installation.md:29` |
| Workspace | `version = "0.3.0"`, `edition = "2024"`, `rust-version = "1.99"` | `samples/doc-Cargo.toml:218,219,220,221` |
| Node.js | Release LTS, para o frontend | `samples/doc-installation.md:37` |
| Git | Presente na máquina | `samples/doc-installation.md:37` |
| rustup | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`; no Windows, instalador de rustup.rs | `samples/doc-installation.md:32,33` |
| Rust existente | `rustup update` garante o piso | `samples/doc-installation.md:35` |

`samples/doc-Cargo.toml:218,219,220,221`

```toml
version = "0.3.0"
edition = "2024"
rust-version = "1.99"
```

| Convenção de nome | Regra | Fonte |
|---|---|---|
| Biblioteca da aplicação | Sempre `app`, importações começam com `app::` | `samples/doc-installation.md:85` |
| Nome do projeto | Campo `name` em `[package]` do `Cargo.toml` | `samples/doc-installation.md:85` |
| Biblioteca do framework | `[lib] name = "laravel"` | `samples/doc-Cargo.toml:19,20` |

## CLI e criação da aplicação

| Sistema | Comando | Fonte |
|---|---|---|
| macOS / Linux | `curl -fsSL https://laravel.com/install.sh \| sh` | `samples/doc-installation.md:44,45,46` |
| Windows | `powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 \| iex"` | `samples/doc-installation.md:50,51,52` |
| Pós-instalação | Novo terminal; binário em `~/.laravel/bin`, adicionado ao `PATH` | `samples/doc-installation.md:54` |

`samples/doc-installation.md:45`

```shell
curl -fsSL https://laravel.com/install.sh | sh
```

| Diagnóstico | Ação | Fonte |
|---|---|---|
| `laravel --version` deve começar com `Laravel CLI` | Outro instalador à frente no `PATH` | `samples/doc-installation.md:64` |
| macOS/Linux | `which -a laravel`; mover linha do `PATH` abaixo de Herd/Composer | `samples/doc-installation.md:66` |
| Windows | `Get-Command laravel -All`; subir `%USERPROFILE%\.laravel\bin` | `samples/doc-installation.md:66` |
| Instalador antigo | `composer global remove laravel/installer` | `samples/doc-installation.md:66` |

| Passo | Ação e efeito | Fonte |
|---|---|---|
| 1 | `laravel new example-app`; escolher Rust ou passar `--rust` em scripts | `samples/doc-installation.md:71` |
| 2 | `cd example-app` | `samples/doc-installation.md:73,74,75,76` |
| 3 | CLI cria `.env`, instala e compila dependências frontend | `samples/doc-installation.md:78` |
| 4 | CLI gera `APP_KEY` e grava no `.env` | `samples/doc-installation.md:80` |

`samples/doc-installation.md:73,74,75,76`

```shell
laravel new example-app
cd example-app
```

| Stack gerada | Papel | Fonte |
|---|---|---|
| Inertia + React + TypeScript | Integração full-stack e página components em `resources/js/pages/` | `samples/doc-installation.md:78`, `samples/doc-structure.md:53` |
| Tailwind | Estilos em `resources/css/app.css` | `samples/doc-installation.md:78`, `samples/doc-structure.md:55` |
| Vite Plus | Bundler e hot reload | `samples/doc-installation.md:78`, `samples/doc-installation.md:128` |

## Banco e segredos

| Configuração | Valor / regra | Fonte |
|---|---|---|
| `DB_CONNECTION` / `DATABASE_URL` | `postgres` / `postgres://postgres@127.0.0.1/laravel` | `samples/doc-installation.md:92,93,94,95` |
| Migrations iniciais | Tabelas `users`, `sessions` e de filas | `samples/doc-installation.md:100` |
| `laravel migrate` | Oferece criar o banco se não existir | `samples/doc-installation.md:106` |
| `APP_KEY` | Criptografa cookies e sessões; manter secreto | `samples/doc-installation.md:80` |
| `.env` | Não versionar; variáveis de servidor têm precedência | `samples/doc-installation.md:82`, `samples/doc-configuration.md:28` |

`samples/doc-installation.md:93,94,95`

```ini
DB_CONNECTION=postgres
DATABASE_URL=postgres://postgres@127.0.0.1/laravel
```

| Alternativa | `Cargo.toml` | `.env` | Fonte |
|---|---|---|---|
| SQLite | `database-sqlite` no lugar de `database-postgres` | `sqlite://storage/app/database.sqlite?mode=rwc` | `samples/doc-installation.md:110,111,112,113` |
| MySQL | `database-mysql` no lugar de `database-postgres` | URL `mysql://…`; driver vem do scheme | `samples/doc-installation.md:108`, `samples/doc-database.md:51` |
| `?mode=rwc` | — | Cria o arquivo SQLite na primeira conexão | `samples/doc-installation.md:115` |

## Loop de desenvolvimento

| Comando | Função | Fonte |
|---|---|---|
| `laravel dev` | Sobe aplicação, queue worker e Vite Plus juntos | `samples/doc-installation.md:122,123,124` |
| `http://127.0.0.1:8000` | Página de boas-vindas | `samples/doc-installation.md:126` |
| `laravel route:list` / `laravel list` | Lista rotas / todos os comandos | `samples/doc-installation.md:132,133,134` |
| `npm run check` / `check:fix` | Formatação, lint e tipos do frontend | `samples/doc-installation.md:138` |
| `cargo run -- route:list` | Alternativa sem CLI instalado | `samples/doc-development.md:44,45,46` |

| Gatilho | Comportamento | Fonte |
|---|---|---|
| Mudança em `src/`, `Cargo.toml`, `Cargo.lock`, `.env` | Rebuild e restart de servidor/worker; refresh do navegador | `samples/doc-development.md:32` |
| Edição em `resources/` | Hot reload via Vite | `samples/doc-installation.md:128` |
| Processos isolados | `npm run dev:server`, `dev:queue`, `dev:vite` | `samples/doc-development.md:36,37,38,39,40` |

`samples/doc-development.md:64,65,66,67,68,69,70`

```shell
cargo test
cargo fmt
cargo clippy --all-targets
npm run types:check
npm run check
```

| Otimização do projeto gerado | Valor | Fonte |
|---|---|---|
| Cache Cargo compartilhado | `build-dir = "{cargo-cache-home}/build/laravel-rust"` | `samples/doc-development.md:86,87,88,89` |
| Debug enxuto | `debug = "line-tables-only"`; terceiros com `debug = false` | `samples/doc-development.md:102,103,104` |
| Limpeza | `cargo clean --workspace` preserva cache compartilhado | `samples/doc-development.md:141,142` |
| Features mínimas | Remover `database-mysql`, `redis`, `s3`, `sqs` não usados | `samples/doc-development.md:151` |

## Estrutura, health check e produção

| Caminho | Conteúdo | Fonte |
|---|---|---|
| `src/app.rs` / `src/main.rs` | Configuração / execução da aplicação | `samples/doc-structure.md:80` |
| `src/testing.rs` / `src/lib.rs` | Config de testes com `refresh_database` / declaração de módulos | `samples/doc-structure.md:84` |
| `src/config/` | `database.rs`, `cors.rs`, `services.rs` | `samples/doc-structure.md:103` |
| Ignorados pelo Git | `target/`, `node_modules/`, `public/build/`, `bootstrap/ssr/`, `.env` | `samples/doc-structure.md:22` |

| Health check | Comportamento | Fonte |
|---|---|---|
| `/up` | `200` após boot; path configurável em `src/app.rs` | `samples/doc-installation.md:163,164,165,166,167,168` |
| Antes de middleware | Sondas por IP funcionam; ver [02](02-arquitetura-e-ciclo-de-vida.md) | `samples/doc-routing.md:738` |
| Sem checagem de DB | Use `booted` se o app não deve servir sem banco | `samples/doc-routing.md:742,743` |

`samples/doc-installation.md:163,164,165,166,167,168`

```rust
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .health("/up");
})
```

| Produção | Regra | Fonte |
|---|---|---|
| Build local | `npm run build` e `cargo run --release` | `samples/doc-installation.md:145,146,147,148` |
| SSR | `INERTIA_SSR=true`, `npm run build:ssr`, `node bootstrap/ssr/app.js` | `samples/doc-installation.md:150` |
| Antes de publicar | `APP_ENV=production`, `APP_DEBUG=false` | `samples/doc-installation.md:155` |
| Beta | Minor 0.x pode quebrar API; patch não exige mudança | `samples/doc-UPGRADE.md:5` |

## Resumo de Pontos-Chave

- Exigir Rust 1.99/edition 2024, Node LTS e Git; workspace fixa v0.3.0 (`samples/doc-Cargo.toml:218,219,220,221`).
- `laravel new example-app` com Rust (ou `--rust`) gera `.env`, `APP_KEY`, Inertia, React, TypeScript, Tailwind e Vite Plus (`samples/doc-installation.md:78`).
- PostgreSQL é o padrão; SQLite/MySQL exigem trocar a feature e a URL (`samples/doc-installation.md:110,111,112,113`).
- `laravel dev` coordena servidor, worker e Vite; `npm run check` e Cargo fecham a verificação (`samples/doc-development.md:64,65,66,67,68,69,70`).
- `/up` responde `200` após o boot e não verifica banco; debug em produção expõe detalhes sensíveis (`samples/doc-installation.md:160`, `samples/doc-installation.md:155`).
- Beta: minors 0.x podem quebrar a API pública, patches não (`samples/doc-UPGRADE.md:5`).
