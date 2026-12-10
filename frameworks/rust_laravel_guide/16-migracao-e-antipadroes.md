# 16 - Migração e Antipadrões

Laravel for Rust (`rust-laravel`) está em beta no snapshot v0.3.0: releases antes de 1.0 podem alterar APIs e configuração (`samples/doc-upgrading.md:11,12`). A regra de compatibilidade é a do Cargo: um minor `0.x` pode mudar a API pública e é tratado como incompatível, enquanto patches nunca exigem mudança na aplicação (`samples/doc-UPGRADE.md:3, samples/doc-UPGRADE.md:5, samples/doc-UPGRADE.md:7`). Este capítulo fixa o protocolo de upgrade auditável e os antipadrões — as comparações com PHP Laravel 13 são sempre marcadas como **contraste**, nunca atribuídas ao Rust.

## Contrato de versão

| Situação | Regra | Fonte |
|---|---|---|
| Repositório | Núcleo do framework em `laravel/rust-framework`; aplicativos em `laravel/rust` | `samples/doc-README.md:5` |
| Workspace | `version = "0.3.0"`, `edition = "2024"`, `rust-version = "1.99"` | `samples/doc-Cargo.toml:218,219,220,221` |
| Beta | Mudanças de API e configuração até 1.0 | `samples/doc-upgrading.md:11,12` |
| Minor `0.x` | Pode alterar API pública; Cargo trata como incompatível | `samples/doc-UPGRADE.md:5` |
| Patch `0.x.y` | Nunca exige mudança na aplicação | `samples/doc-UPGRADE.md:5` |
| Requisito no `Cargo.toml` | `laravel-rust = "0.1"` fica no newest 0.1 até o requisito mudar | `samples/doc-UPGRADE.md:5` |
| Procedimento | Trocar versão no `Cargo.toml` e aplicar a seção da nova versão; cada mudança diz a probabilidade de impacto | `samples/doc-UPGRADE.md:7` |
| Documentação versionada | Cada release publica guias no crate + `docs/upgrade.md` com mudanças, buscas e exemplos antes/depois | `samples/doc-upgrading.md:14`, `samples/doc-upgrading.md:21,22` |

## Como o upgrade é conduzido

| Peça | Papel | Fonte |
|---|---|---|
| `docs/upgrade.md` | Log cronológico por release: breaking APIs, o que procurar, antes/depois, mudanças de default/comportamento | `samples/doc-upgrading.md:21` |
| Skill `upgrading-laravel-rust` | Em `.agents/skills/upgrading-laravel-rust/SKILL.md`, lista no `AGENTS.md`; orienta bump, migração e verificação | `samples/doc-upgrading.md:22`, `samples/doc-upgrading.md:29` |
| Ordem | Aplicar seções estritamente novas que a versão de partida, da mais antiga para a mais nova; permite saltar releases | `samples/doc-upgrading.md:24` |
| Prompt | `Upgrade Laravel to the latest version.` ou versão específica como `0.2.0` | `samples/doc-upgrading.md:31,32,33, samples/doc-upgrading.md:35` |
| Passo 1 | Registrar a versão resolvida de `laravel-rust` | `samples/doc-upgrading.md:37` |
| Passo 2 | Checar crates.io, atualizar `Cargo.toml` preservando features ao cruzar minors `0.x`, rodar `cargo update -p laravel-rust` | `samples/doc-upgrading.md:38` |
| Passo 3 | Abrir `docs/` do crate instalado e ler `docs/upgrade.md` por inteiro | `samples/doc-upgrading.md:39` |
| Passo 4 | Buscar cada breaking change, aplicar migrações e atualizar exemplos em `.agents/skills/` | `samples/doc-upgrading.md:40` |
| Passo 5 | `cargo fmt`, `cargo clippy --all-targets`, `cargo test`, `cargo run -- route:list`; relatar mudanças e defaults `.env` | `samples/doc-upgrading.md:41` |
| Projetos antigos | Prompt para baixar a skill do repositório `0.x`, registrar em `AGENTS.md` e executar o upgrade | `samples/doc-upgrading.md:46, samples/doc-upgrading.md:48,49,50, samples/doc-upgrading.md:52` |

## v0.2.0 — mudanças quebráveis

| Item | Antes | Depois / ação | Fonte |
|---|---|---|---|
| Registro de migrações | `laravel::db::migrations!("database/migrations")` em posição de expressão | Declaração de módulo `laravel::db::migrations!(fn migrations = "database/migrations");` + `with_migrations(migrations())` | `samples/doc-upgrade.md:212, samples/doc-upgrade.md:214, samples/doc-upgrade.md:216, samples/doc-upgrade.md:218`, `samples/doc-upgrade.md:228,229,230, samples/doc-upgrade.md:232,233,234,235,236,237,238` |
| Motivo | Macro dentro de função impedia rust-analyzer de indexar arquivos de migração (`E0583`) | Módulos gerados fora de funções dão completion, hover, go-to-definition e diagnósticos | `samples/doc-upgrade.md:214` |
| Onde procurar | `migrations!(` em `src/`, `src/app.rs`, `ServiceProvider::register`, helpers de teste | Aplicar a mesma mudança em providers de pacote | `samples/doc-upgrade.md:216`, `samples/doc-upgrade.md:240, samples/doc-upgrade.md:242,243,244,245,246,247,248,249, samples/doc-upgrade.md:251,252,253, samples/doc-upgrade.md:255,256,257,258,259,260` |
| Visibilidade | — | `pub fn migrations = "..."`/`pub(crate) fn ...` se chamado de outro módulo | `samples/doc-upgrade.md:262` |
| Schema macro | `laravel::db::schema!("database/schema")` | Não mudou | `samples/doc-upgrade.md:262` |

| Mudança de comportamento v0.2.0 | Impacto | Ação | Fonte |
|---|---|---|---|
| Sticky connections default `true` | Após escrita, leituras da mesma unidade usam writer; `first_or_create`/`update_or_create` fixam lookup no writer | `DB_STICKY=false` ou `.sticky(false)` se o app dependia de leituras não sticky | `samples/doc-upgrade.md:268` |
| `Decimal` zero preserva escala | `DECIMAL(10,2)` com `0.00` serializa como `"0.00"`, não `"0"` | Ajustar snapshots de teste/JSON | `samples/doc-upgrade.md:269` |
| Orçamento de chaves JSON | Soma do tamanho das chaves (com prefixos) limitada a 10× `LimitBody`; 20 MB no default 2 MB; 413 acima disso | Revisar bodies grandes; validação também limitada a 256 KB/1.000 campos | `samples/doc-upgrade.md:270` |
| Fila de banco | `jobs` passa a índice composto `(queue, id)` | Opcional: migration adicional em PostgreSQL | `samples/doc-upgrade.md:271` |

## v0.3.0 — mudanças quebráveis

| Item | Antes | Depois / ação | Fonte |
|---|---|---|---|
| CSRF | `419 Page Expired` para token ausente/inválido | `403 Forbidden`, erro `TokenMismatch`, header `X-CSRF-Error: token-mismatch` | `samples/doc-upgrade.md:14, samples/doc-upgrade.md:16` |
| Tratamento no backend | Comparar `response.status() == 419` | Casar `TokenMismatch` em `errors.render` ou `error.is::<TokenMismatch>()` em `errors.respond` | `samples/doc-upgrade.md:20, samples/doc-upgrade.md:22,23,24, samples/doc-upgrade.md:26,27,28,29,30,31,32,33,34,35, samples/doc-upgrade.md:37,38,39,40, samples/doc-upgrade.md:42` |
| Frontend | Checar `status === 419` | Checar `headers["x-csrf-error"] === "token-mismatch"` | `samples/doc-upgrade.md:42` |
| Driver SQL | `sqlx` + APIs `Any*` e `Connection<DB>` genéricas | Camada interna sobre `tokio-postgres`, `mysql_async`, `rusqlite`; tipos concretos em `laravel::db` | `samples/doc-upgrade.md:44, samples/doc-upgrade.md:46` |
| Busca | `AnyConnection`, `AnyTransaction`, `AnyQuery`, `AnyRow`, `AnyQueryResult`, `AnyResultSet`, `connection_for`, `default_connection_for`, `db::sqlx`, `sqlx::`, `PgConnectOptions`, `MySqlConnectOptions`, `SqliteConnectOptions`, `Backend` | Substituir em `src/`, `database/`, `tests/` | `samples/doc-upgrade.md:48` |
| Config programática | `sqlx` connect options | `PostgresOptions`, `MySqlOptions`, `SqliteOptions`, `SslMode` em `laravel::config::database` | `samples/doc-upgrade.md:151,152,153, samples/doc-upgrade.md:155, samples/doc-upgrade.md:157,158,159,160, samples/doc-upgrade.md:162,163,164,165,166,167,168, samples/doc-upgrade.md:170,171,172, samples/doc-upgrade.md:174,175,176,177,178,179,180, samples/doc-upgrade.md:182` |
| URL | `DATABASE_URL`, `ConnectionConfig::url(...)` | Não mudaram; remover dependência `sqlx` que só nomeava tipos reexportados | `samples/doc-upgrade.md:182` |

| Antes (v0.2.x) | Depois (v0.3.0) | Fonte |
|---|---|---|
| `laravel::db::AnyConnection` | `laravel::db::Connection` | `samples/doc-upgrade.md:52` |
| `laravel::db::AnyTransaction<'_>` | `laravel::db::Transaction<'_>` | `samples/doc-upgrade.md:53` |
| `laravel::db::AnyQuery<'_>` | `laravel::db::Query<'_>` | `samples/doc-upgrade.md:54` |
| `laravel::db::AnyRow` | `laravel::db::Row` | `samples/doc-upgrade.md:55` |
| `laravel::db::AnyQueryResult` / `AnyResultSet` | `QueryResult` / `ResultSet` | `samples/doc-upgrade.md:56,57` |
| `connection_for::<DB>(name)` / `default_connection_for::<DB>()` | `connection(name)` / `default_connection()` | `samples/doc-upgrade.md:58,59` |
| `db::sqlx::AssertSqlSafe` / `db::sqlx::Error` | `db::AssertSqlSafe` / `db::DatabaseError` | `samples/doc-upgrade.md:60,61` |
| `PgConnectOptions` / `MySqlConnectOptions` / `SqliteConnectOptions` | `PostgresOptions` / `MySqlOptions` / `SqliteOptions` | `samples/doc-upgrade.md:62,63,64` |

| Mudança de comportamento v0.3.0 | Impacto | Ação | Fonte |
|---|---|---|---|
| Statement cache PostgreSQL type-aware, `plan_cache_mode = auto`, retry de plan inválido | Planos gerados antes de DDL podem ser invalidados; colunas enviesadas/índices parciais podem degradar | `.initialize("SET plan_cache_mode = 'force_custom_plan'")`; `statement_cache_capacity=0` com PgBouncer | `samples/doc-upgrade.md:188` |
| Fallback só `GET`/`HEAD` | POST para URI desconhecida retorna 404 sem middleware (não mais 403) | Registrar `route.any("/{*path}", ..)` se fallback precisa outros métodos | `samples/doc-upgrade.md:189` |
| API 404 JSON | `/api/missing` responde `{"message":"Not Found"}` sem session; fallback em `src/routes/api.rs` continua no lugar | Conferir handlers que esperavam HTML | `samples/doc-upgrade.md:190` |
| Idle timeout 75 s | Conexão ociosa é fechada; requests ativos, streams e WebSockets permanecem | Manter `SERVER_IDLE_TIMEOUT` acima do proxy ou `0` | `samples/doc-upgrade.md:191` |
| API 405 JSON | Method errado em rota API responde JSON, não HTML | Ajustar testes de erro | `samples/doc-upgrade.md:192` |
| Workarounds de fallback | `.without_middleware::<PreventRequestForgery>()` e `route.fallback(..)` redundantes | Remover em `src/routes/web.rs` e `src/routes/api.rs` | `samples/doc-upgrade.md:193, samples/doc-upgrade.md:195,196,197,198,199, samples/doc-upgrade.md:201,202,203` |

## Antipadrões contrastados com PHP Laravel 13

**Contraste explícito:** as linhas abaixo descrevem práticas do PHP Laravel 13 apenas para evitar transferência indevida para `rust-laravel`. Elas **não** são comportamento do framework Rust; a coluna "conduta no Rust Laravel" traz o que o corpus do Rust efetivamente documenta.

| Antipadrão (contraste PHP Laravel 13) | Por que é armadilha ao migrar | Conduta no Rust Laravel | Fonte Rust |
|---|---|---|---|
| **contraste:** assumir Semver clássico (`^13.0`) e esperar que minors sejam compatíveis | Em `0.x`, Cargo trata minor como incompatível: `0.2` não substitui `0.1` automaticamente | Fixar requisito e aplicar seções do upgrade guide | `samples/doc-UPGRADE.md:5`, `samples/doc-upgrade.md:5` |
| **contraste:** atualizar só `composer.lock` e rodar `php artisan migrate` | Aqui o bump passa por `Cargo.toml`, `cargo update -p laravel-rust`, `docs/upgrade.md` do crate e verificação Cargo | Seguir os 5 passos da skill | `samples/doc-upgrading.md:37,38,39,40,41` |
| **contraste:** confiar em `rollback` de migration (`down()`) | rust-laravel é *forward-only*: não há `down` nem rollback command; reverter é nova migração | Escrever nova migração; nunca editar/renomear a já executada | `samples/doc-migrations.md:93, samples/doc-migrations.md:95, samples/doc-migrations.md:97,98,99, samples/doc-migrations.md:101,102,103,104,105,106,107,108, samples/doc-migrations.md:110, samples/doc-migrations.md:112,113` |
| **contraste:** usar `419` para CSRF expirado | v0.3.0 troca para `403` + `TokenMismatch` + header | Casar `TokenMismatch` no backend e header no frontend | `samples/doc-upgrade.md:14, samples/doc-upgrade.md:16`, `samples/doc-upgrade.md:42` |
| **contraste:** editar migração já aplicada em produção | O arquivo é rastreado por nome sem `.rs`; editado não roda, renomeado roda de novo | Migração nova para cada mudança | `samples/doc-migrations.md:110, samples/doc-migrations.md:112,113` |
| **contraste:** rodar `migrate` em paralelo em múltiplos nós | `migrate` não tem lock distribuído | Executar de um único servidor/step de deploy | `samples/doc-migrations.md:235, samples/doc-migrations.md:237, samples/doc-migrations.md:239,240` |
| **contraste:** `migrate:fresh` em banco compartilhado | Dropa todas as tabelas e views | Usar apenas em desenvolvimento local | `samples/doc-migrations.md:203, samples/doc-migrations.md:205, samples/doc-migrations.md:207,208,209` |
| **contraste:** assumir direito de leitura com `sticky` desligado | Desde v0.2.0 sticky default `true` | `DB_STICKY=false` se necessário | `samples/doc-upgrade.md:268` |
| **contraste:** tratar `sqlx` como API pública | `laravel::db::sqlx` e `Backend` removidos em v0.3.0 | Usar `laravel::db::{Connection, Transaction, Row, DatabaseError, AssertSqlSafe}` | `samples/doc-upgrade.md:46, samples/doc-upgrade.md:48, samples/doc-upgrade.md:50,51,52,53,54,55,56,57,58,59,60,61,62,63,64` |
| **contraste:** confiar em escala de `Decimal` zero pós-upgrade | `0.00` passa a serializar com escala | Ajustar snapshots e contratos JSON | `samples/doc-upgrade.md:269` |
| **contraste:** httpException 419 no Inertia | Não existe mais no v0.3.0 | Ler `x-csrf-error` | `samples/doc-upgrade.md:42` |
| **contraste:** migrations em subdiretórios | Macro `migrations!` não faz scan recursivo | Arquivos diretamente em `database/migrations` | `samples/doc-migrations.md:249, samples/doc-migrations.md:251, samples/doc-migrations.md:253` |
| **contraste:** esquecer `build.rs` ao mover diretório | Cargo não detecta novos/removidos arquivos de migração sem `rerun-if-changed` | Declarar diretórios de migrations e schema no `build.rs` | `samples/doc-migrations.md:263, samples/doc-migrations.md:265, samples/doc-migrations.md:267,268,269,270,271,272, samples/doc-migrations.md:274` |
| **contraste:** seeder não idempotente em produção | Segunda execução viola índice único; DDL/TRUNCATE em MySQL/MariaDB faz commit implícito | `upsert`/`first_or_create` e transação por `db:seed` | `samples/doc-seeding.md:193,194, samples/doc-seeding.md:196, samples/doc-seeding.md:198, samples/doc-seeding.md:200,201,202,203,204,205,206, samples/doc-seeding.md:208, samples/doc-seeding.md:210`, `samples/doc-seeding.md:232, samples/doc-seeding.md:234` |

## Tabela de decisão

| Cenário | Decisão | Evidência |
|---|---|---|
| Patch `0.3.0` → `0.3.1` | Atualizar normalmente; nenhuma mudança de aplicação exigida pela política | `samples/doc-UPGRADE.md:5` |
| Minor `0.2.x` → `0.3.0` | Trocar requisito no `Cargo.toml`, ler seção v0.3.0, buscar `Any*`, `sqlx`, `419` | `samples/doc-UPGRADE.md:7`, `samples/doc-upgrade.md:48`, `samples/doc-upgrade.md:18` |
| Salto `0.1.x` → `0.3.0` | Aplicar v0.2.0 e v0.3.0 em ordem cronológica | `samples/doc-upgrading.md:24`, `samples/doc-upgrade.md:5` |
| `Cargo.toml` usa features DB | Preservar features ao cruzar minor `0.x` | `samples/doc-upgrading.md:38` |
| Fallback aceita POST | Registrar explicitamente `route.any("/{*path}", ..)` | `samples/doc-upgrade.md:189` |
| PgBouncer transaction-mode | `statement_cache_capacity=0` na URL ou em `PostgresOptions` | `samples/doc-upgrade.md:188` |
| Reverter coluna em produção | Nova migração `alter` com `drop_column`, nunca editar a anterior | `samples/doc-migrations.md:95, samples/doc-migrations.md:97,98,99, samples/doc-migrations.md:101,102,103,104,105,106,107,108` |
| Muitas migrações lentas em CI | `schema:dump --prune`, commitar `database/schema`, garantir cliente CLI instalado | `samples/doc-migrations.md:297, samples/doc-migrations.md:299, samples/doc-migrations.md:301,302, samples/doc-migrations.md:304,305,306, samples/doc-migrations.md:308, samples/doc-migrations.md:310, samples/doc-migrations.md:312, samples/doc-migrations.md:314,315,316, samples/doc-migrations.md:318, samples/doc-migrations.md:320,321,322, samples/doc-migrations.md:324,325,326,327,328,329, samples/doc-migrations.md:331,332,333,334,335,336, samples/doc-migrations.md:338, samples/doc-migrations.md:340, samples/doc-migrations.md:342,343,344,345, samples/doc-migrations.md:347, samples/doc-migrations.md:349,350` |
| Dados de referência obrigatórios | Colocar em migração, não seeder | `samples/doc-seeding.md:210` |
| Dados de teste em seeder | `seed_once` exige `refresh_database`; cada teste roda em transação própria | `samples/doc-testing.md:810, samples/doc-testing.md:812,813,814,815,816,817,818,819, samples/doc-testing.md:821, samples/doc-testing.md:823, samples/doc-testing.md:825, samples/doc-testing.md:827,828,829,830, samples/doc-testing.md:832,833,834,835,836, samples/doc-testing.md:838` |

## Checklist de produção

| # | Verificação | Critério auditado | Fonte |
|---|---|---|---|
| 1 | Versão registrada | Versão resolvida antes do bump está anotada | `samples/doc-upgrading.md:37` |
| 2 | Features preservadas | Features de `Cargo.toml` sobrevivem ao bump de minor | `samples/doc-upgrading.md:38` |
| 3 | Log lido | `docs/upgrade.md` da versão instalida lido por inteiro | `samples/doc-upgrading.md:39` |
| 4 | Busca exaustiva | Todos os símbolos listados no upgrade guide buscados em `src/`, `database/`, `tests/` | `samples/doc-upgrade.md:48`, `samples/doc-upgrade.md:216` |
| 5 | Migrações compatíveis | Assinaturas `&mut Transaction<'_>`/`&Connection` após v0.3.0; `migrations!` em nível de módulo | `samples/doc-upgrade.md:66`, `samples/doc-upgrade.md:214` |
| 6 | CSRF | Nenhum `419`/`Page Expired`; `TokenMismatch` no backend e header no frontend | `samples/doc-upgrade.md:18`, `samples/doc-upgrade.md:42` |
| 7 | Banco | Tipos `Any*`/`sqlx` removidos; `DatabaseError` e helpers de constraint no lugar | `samples/doc-upgrade.md:60,61,62,63,64`, `samples/doc-upgrade.md:135` |
| 8 | Réplicas | `DB_STICKY` revisado; leitura própria consistente | `samples/doc-upgrade.md:268` |
| 9 | Decimal | Snapshots com `0.00` revisados | `samples/doc-upgrade.md:269` |
| 10 | Timeouts | `SERVER_IDLE_TIMEOUT` coerente com proxy (ou `0`) | `samples/doc-upgrade.md:191` |
| 11 | Fallbacks | GET/HEAD padrão; `route.any` se necessário; workarounds removidos | `samples/doc-upgrade.md:189`, `samples/doc-upgrade.md:193, samples/doc-upgrade.md:195,196,197,198,199, samples/doc-upgrade.md:201,202,203` |
| 12 | Migração em produção | `./app migrate --force` de um único nó; sem edição de arquivos já aplicados | `samples/doc-migrations.md:229, samples/doc-migrations.md:231, samples/doc-migrations.md:233,234,235, samples/doc-migrations.md:237, samples/doc-migrations.md:239,240`, `samples/doc-migrations.md:110, samples/doc-migrations.md:112,113` |
| 13 | Seeders | Idempotentes se rodam em produção; `without_events` onde efeitos colaterais são indesejados | `samples/doc-seeding.md:193,194, samples/doc-seeding.md:196, samples/doc-seeding.md:198, samples/doc-seeding.md:200,201,202,203,204,205,206, samples/doc-seeding.md:208, samples/doc-seeding.md:210`, `samples/doc-seeding.md:173, samples/doc-seeding.md:175, samples/doc-seeding.md:177,178,179, samples/doc-seeding.md:181, samples/doc-seeding.md:183,184,185, samples/doc-seeding.md:187,188,189, samples/doc-seeding.md:191` |
| 14 | Testes | `cargo test`, `cargo clippy --all-targets`, `cargo fmt`, `cargo run -- route:list` | `samples/doc-upgrading.md:41` |
| 15 | Relatório | Mudanças e defaults `.env` comunicados antes do deploy | `samples/doc-upgrading.md:41` |
| 16 | Beta | Aviso de API instável mantido na documentação do time | `samples/doc-upgrading.md:11,12` |

Para a trilha verificada de ponta a ponta e o mapa de cobertura, ver [17-caminho-verificado-e-cobertura.md](17-caminho-verificado-e-cobertura.md). Variações de esquema e migração segura estão em [09-banco-e-modelos.md](09-banco-e-modelos.md); limites de servidor e rollback em [15-deploy-e-operacao.md](15-deploy-e-operacao.md).

## Resumo de Pontos-Chave

- Beta v0.3.0: minors `0.x` são incompatíveis no Cargo; patches não exigem mudanças (`samples/doc-UPGRADE.md:5`).
- Upgrade = bump no `Cargo.toml` + `cargo update` + `docs/upgrade.md` do crate + varredura de símbolos + fmt/clippy/test/route:list (`samples/doc-upgrading.md:37,38,39,40,41`).
- v0.2.0 troca `migrations!` para declaração de módulo e torna sticky `true` por padrão (`samples/doc-upgrade.md:214`, `samples/doc-upgrade.md:268`).
- v0.3.0 remove `sqlx`/`Backend`, unifica tipos em `laravel::db` e substitui `419` por `403` + `TokenMismatch` (`samples/doc-upgrade.md:46, samples/doc-upgrade.md:48, samples/doc-upgrade.md:50,51,52,53,54,55,56,57,58,59,60,61,62,63,64`, `samples/doc-upgrade.md:14, samples/doc-upgrade.md:16`).
- Migrações são *forward-only*, sem lock distribuído; nunca editar arquivo aplicado e executar `migrate` de um único nó (`samples/doc-migrations.md:93, samples/doc-migrations.md:95, samples/doc-migrations.md:97,98,99, samples/doc-migrations.md:101,102,103,104,105,106,107,108, samples/doc-migrations.md:110, samples/doc-migrations.md:112,113`, `samples/doc-migrations.md:235, samples/doc-migrations.md:237, samples/doc-migrations.md:239,240`).
- Contrastes com PHP Laravel 13 são apenas advertência: Semver, `rollback`, `419`, `composer.lock` não descrevem `rust-laravel`.
- Antes de deploy: revisar `DB_STICKY`, escala de `Decimal` zero, idle timeout, fallbacks e seeders idempotentes (`samples/doc-upgrade.md:188,189,190,191,192,193`, `samples/doc-seeding.md:193,194, samples/doc-seeding.md:196, samples/doc-seeding.md:198, samples/doc-seeding.md:200,201,202,203,204,205,206, samples/doc-seeding.md:208, samples/doc-seeding.md:210`).
