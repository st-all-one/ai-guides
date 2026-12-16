# 19 - SDKs, testes e migração

Este capítulo fecha as bordas do SurrealDB: como o código fala com o banco, como testar, como trazer dados de outros sistemas e como estender o engine com segurança. O centro é a decisão entre SDK nativo, SQL drivers, protocolo HTTP/RPC e engine embutido.

## Superfícies de acesso

| Superfície | Onde roda | Dialeto | Quando usar |
|---|---|---|---|
| **SDK oficial** (Rust, Python, JS/TS, Go, .NET, Java, PHP, Kotlin, Swift, Mojo) | App, servidor ou embedded | SurrealQL | Acesso completo ao modelo de dados, live queries, record access |
| **SQL drivers** `@surrealdb/pg` / `@surrealdb/mysql` | JS/TS em edge, serverless, browser, Node/Bun/Deno | SQL PostgreSQL ou MySQL | Código já escrito em SQL, Drizzle/Kysely/Prisma/node-postgres/mysql2 |
| **HTTP/RPC** | Qualquer cliente | JSON, CBOR ou RPC | Integração de baixo nível, linguagens sem SDK |
| **Engine embutido** | Dentro do processo | SurrealQL via SDK | Testes, edge, app desktop, browser via WASM |

Os SQL drivers existem em dois pacotes JavaScript que enviam SQL PostgreSQL ou MySQL para o SurrealDB por HTTP e WebSocket; servem runtimes sem socket TCP, como Cloudflare Workers, Vercel Edge, Deno Deploy e browsers, e também Node, Bun e Deno (`samples/doc-libraries-sql-drivers-index.mdx:9`). Se o código consegue abrir TCP, um driver nativo como `pg` ou `mysql2` pode falar com o listener PostgreSQL/MySQL da instância; para SurrealQL e o modelo completo em JavaScript, use o SDK JS (`samples/doc-libraries-sql-drivers-index.mdx:26`).

## SDKs por linguagem

### Rust

O crate `surrealdb` conecta por WebSocket com `protocol-ws` ou roda o engine na memória com `kv-mem`; `kv-mem` compila o engine inteiro no binário, o que aumenta muito o primeiro build e o consumo de memória (`samples/doc-index-languages-rust.mdx:15`, `samples/doc-index-languages-rust.mdx:24`).

```rust
use surrealdb::engine::remote::ws::Ws;
use surrealdb::opt::auth::Root;
use surrealdb::Surreal;

#[tokio::main]
async fn main() -> surrealdb::Result<()> {
    let db = Surreal::new::<Ws>("127.0.0.1:8000").await?;
    db.signin(Root {
        username: "root".to_string(),
        password: "secret".to_string(),
    }).await?;
    db.use_ns("main").use_db("main").await?;
    Ok(())
}
```
(`samples/doc-index-languages-rust.mdx:47-65`)

Tipos de domínio usam `#[derive(SurrealValue)]` para serializar e desserializar entre Rust e o banco (`samples/doc-index-languages-rust.mdx:70`).

### Python

O SDK Python v3 oferece o cliente bloqueante `Surreal` e o assíncrono `AsyncSurreal` (`samples/doc-index-languages-python.mdx:4`). Protocolos suportados: WebSocket (`ws://`, `wss://`) para conexão stateful longa, HTTP (`http://`, `https://`) para conexão stateless curta e embedded (`mem://`, `file://`, `surrealkv://`) com o extra `embedded` (`samples/doc-index-languages-python.mdx:46`,
`samples/doc-index-languages-python.mdx:47`,
`samples/doc-index-languages-python.mdx:48`,
`samples/doc-index-languages-python.mdx:49`).

```python
from surrealdb import Surreal

with Surreal("ws://localhost:8000") as db:
    db.signin({"username": "root", "password": "secret"})
    db.use("main", "main")
```
(`samples/doc-index-languages-python.mdx:83-85`)

### JavaScript / TypeScript

Há três clientes: **Surqlize** para queries tipadas a partir de schema em TS, o **SDK JS** para escrever SurrealQL com o modelo completo, e os **SQL drivers** para SQL PostgreSQL/MySQL ou ORMs (`samples/doc-index-languages-javascript.mdx:13`,
`samples/doc-index-languages-javascript.mdx:15`,
`samples/doc-index-languages-javascript.mdx:16`,
`samples/doc-index-languages-javascript.mdx:17`). Todos conectam por HTTP ou WebSocket, então rodam também em browser e edge (`samples/doc-index-languages-javascript.mdx:19`).

```ts
const db = new Surreal();

await db.connect('ws://localhost:8000', {
	namespace: "main",
	database: "main",
	authentication: {
		username: 'root',
		password: 'secret'
	}
});
```
(`samples/doc-index-languages-javascript.mdx:97-108`)

### Go

O SDK Go 2.x usa `github.com/surrealdb/surrealdb.go/v2`; requer Go 1.24+ e SurrealDB 3.3+ (`samples/doc-index-languages-golang.mdx:11`). WebSocket serve conexões stateful (live queries, sessões e transações) e reconecta sozinho; HTTP serve chamadas stateless (`samples/doc-index-languages-golang.mdx:40`, `samples/doc-index-languages-golang.mdx:41`).

```go
db, err := surrealdb.FromEndpointURLString(ctx, "ws://localhost:8000")
if err != nil { log.Fatal(err) }
defer db.Close(ctx)

_, err = db.SignIn(ctx, surrealdb.Auth{Username: "root", Password: "secret"})
if err != nil { log.Fatal(err) }
if err := db.Use(ctx, "main", "main"); err != nil { log.Fatal(err) }
```
(`samples/doc-index-languages-golang.mdx:46-50`, `samples/doc-index-languages-golang.mdx:56-66`)

O SDK Go usa funções genéricas como `surrealdb.Create[User](...)`; o parâmetro de tipo diz como decodificar o resultado (`samples/doc-index-languages-golang.mdx:115`).

## SQL drivers JavaScript

Os drivers têm API nativa (tagged template + `query`, `execute`, `batch`, `begin`) e uma camada de compatibilidade para ORMs (`samples/doc-libraries-sql-drivers-index.mdx:18`).

```ts
import { connect } from "@surrealdb/pg";

const sql = connect("postgres://root:secret@abc123.surrealdb.earth/app?namespace=prod");
const name = "Tobie";
const rows = await sql`SELECT name, age FROM person WHERE name = ${name}`;
```
(`samples/doc-libraries-sql-drivers-index.mdx:40-45`)

Valores de template são parâmetros tipados, nunca interpolados no texto SQL (`samples/doc-libraries-sql-drivers-index.mdx:64`). A conexão aceita `surrealdb://user:pass@host/ns/db`, ou uma URL PostgreSQL/MySQL existente com `?namespace=`, e hosts fora de loopback usam TLS por default (`samples/doc-libraries-sql-drivers-connections.mdx:15`,
`samples/doc-libraries-sql-drivers-connections.mdx:20`).

| Transporte | One-shot | Batch atômico | Transação interativa | Live query |
|---|---|---|---|---|
| HTTP | Sim | Sim | Não | Não |
| WebSocket | Sim | Sim | Sim | Sim |

(`samples/doc-libraries-sql-drivers-index.mdx:72-79`)

Com `transport: "auto"`, chamadas one-shot usam HTTP e qualquer coisa que precise de sessão abre WebSocket (`samples/doc-libraries-sql-drivers-index.mdx:81`).

### Resultados e erros

`query`, `execute` e statements de transação devolvem `Result` com `rows`, `columns`, `command`, `rowCount`, `time`, `transaction` e `results` (`samples/doc-libraries-sql-drivers-results-and-types.mdx:13-23`). Erros estendem `SurrealSqlError`: `StatementError` (com `sqlstate`, `errno`, `severity`, `position`), `CapabilityDeniedError`, `AuthError`, `RpcError`, `ConnectionError`/`ConnectionLostError`, `AbortError`/`TimeoutError`, `UnknownResponseError` e `UnsupportedOnTransportError` (`samples/doc-libraries-sql-drivers-errors.mdx:9`,
`samples/doc-libraries-sql-drivers-errors.mdx:11`,
`samples/doc-libraries-sql-drivers-errors.mdx:13`,
`samples/doc-libraries-sql-drivers-errors.mdx:14`,
`samples/doc-libraries-sql-drivers-errors.mdx:15`,
`samples/doc-libraries-sql-drivers-errors.mdx:16`,
`samples/doc-libraries-sql-drivers-errors.mdx:17`,
`samples/doc-libraries-sql-drivers-errors.mdx:18`,
`samples/doc-libraries-sql-drivers-errors.mdx:19`,
`samples/doc-libraries-sql-drivers-errors.mdx:20`).

> ⚠️ Os drivers **nunca** retentam uma escrita; a única retentativa é um sign-in novo quando a autenticação falha em token mode
> (`samples/doc-libraries-sql-drivers-errors.mdx:49`).

Batch é atômico por default (`samples/doc-libraries-sql-drivers-transactions.mdx:21`). Transação interativa fica aberta em WebSocket e permite ler resultados intermediários (`samples/doc-libraries-sql-drivers-transactions.mdx:9`). Se o WebSocket cair com transação aberta, ela é perdida: `ConnectionLostError` com `inTransaction: true`, sem replay e sem retry automático (`samples/doc-libraries-sql-drivers-transactions.mdx:61`).

```ts
await sql.begin(
    async (tx) => {
        await tx`UPDATE account SET balance = balance - ${10} WHERE id = ${"x"}`;
        await tx`UPDATE account SET balance = balance + ${10} WHERE id = ${"y"}`;
    },
    { isolation: "serializable", readOnly: false },
);
```
(`samples/doc-libraries-sql-drivers-transactions.mdx:46-52`)

## Testes

A maior parte do teste de um banco SurrealDB acontece via SDK, especialmente em modo embedded: um teste em memória abre e descarta o banco em poucas linhas (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:9`, `samples/doc-learn-querying-concepts-and-guides-testing.mdx:13`).

```rust
#[tokio::test]
async fn test_db() {
    let db = connect("memory").await.unwrap();
    db.use_ns("main").use_db("main").await.unwrap();

    let created = db
        .query("CREATE ONLY person:one RETURN VALUE id")
        .await
        .unwrap()
        .take::<Value>(0)
        .unwrap()
        .to_sql();
    assert_eq!(created, "person:one");
}
```
(`samples/doc-learn-querying-concepts-and-guides-testing.mdx:15-35`)

Boas regras:

- Cada teste começa de um banco limpo: engine em memória ou servidor reiniciado com schema importado (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:131`, `samples/doc-learn-querying-concepts-and-guides-testing.mdx:133`, `samples/doc-learn-querying-concepts-and-guides-testing.mdx:134`).
- Mantenha o schema em arquivos `.surql`, não dentro do teste, para exercitar os mesmos `DEFINE` de produção (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:136`).
- Teste o caminho ruim: crie um registro que quebra a constraint, espere o erro, depois crie um válido (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:140`).
- Uma transação terminada em `THROW` serve como confirmação de que nada dentro dela falhou antes (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:47`).

## Migração

O ponto de entrada é escolher a rota: de outros bancos, de arquivos/streams ou de uma versão antiga do SurrealDB (`samples/doc-integrate-migrating-index.mdx:9`). O [Surreal Sync](https://github.com/surrealdb/surreal-sync/) importa PostgreSQL, MySQL, MongoDB, Neo4j, Snowflake, CSV, JSON Lines e Kafka (`samples/doc-integrate-migrating-index.mdx:15`). Uma fonte não coberta pode ser exportada como JSON Lines ou escrita como `INSERT` SurrealQL e carregada com `surreal import` (`samples/doc-integrate-migrating-index.mdx:33`).

### Desde PostgreSQL

| PostgreSQL | SurrealDB | Observação |
|---|---|---|
| `BOOLEAN` | `bool` | (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:29`) |
| `INTEGER`/`BIGINT` | `int` | (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:31`, `samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:32`) |
| `NUMERIC`/`DECIMAL` | `number` | Precisão exata preservada (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:37`) |
| `TIMESTAMP`/`TIMESTAMPTZ` | `datetime` | Convertido para UTC (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:45`, `samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:46`) |
| `INTERVAL` | `duration` | (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:47`) |
| `JSONB` | `string` | Vem como representação de string (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:50`) |
| `ARRAY` | `array` | Processado recursivamente (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:51`) |
| `POINT` | `object` | `{"x":..., "y":...}` (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:52`) |

O Surreal Sync lê de um servidor PostgreSQL em execução, não de um `pg_dump`, e `surreal import` também não lê dump porque espera SurrealQL; para migrar de dump, restaure num PostgreSQL temporário e rode o Sync, ou exporte tabelas para CSV (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:21`).

Equivalente de schema:

```surql
DEFINE TABLE product SCHEMAFULL;
DEFINE FIELD name ON TABLE product TYPE string;
DEFINE FIELD description ON TABLE product TYPE string;
DEFINE FIELD price ON TABLE product
    TYPE number
    VALUE math::fixed($value, 2)
    ASSERT $value IN 0..=99999999;
DEFINE FIELD category ON TABLE product TYPE string;
DEFINE FIELD images ON TABLE product TYPE array<string>;
```
(`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:131-141`)

Uma diferença: o `product` recebe ID aleatório em vez de serial incremental (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:144`).

## Extensões (Surrealism)

Extensões são crates Rust empacotados como arquivos `.surli` e carregados em runtime; são compiladas para WebAssembly e rodam em ambiente sandboxed (`samples/doc-learn-extensions-index.mdx:12`). O sistema é **experimental**: o servidor só roda extensões quando a capability experimental `surrealism` é permitida, por exemplo `--allow-experimental surrealism` (`samples/doc-learn-extensions-index.mdx:10`).

O ciclo é: `surreal ext init` → anotar funções com `#[surrealism]` → `surreal ext build` (e opcionalmente `sign`) → permitir o arquivo via bucket → `DEFINE EXTENSION` (`samples/doc-learn-extensions-plugins-overview.mdx:23`,
`samples/doc-learn-extensions-plugins-overview.mdx:24`,
`samples/doc-learn-extensions-plugins-overview.mdx:25`,
`samples/doc-learn-extensions-plugins-overview.mdx:26`).

### Sandbox e limites

- Build alvo `wasm32-wasip2`, rodando no runtime do component model; memória, tempo, filesystem e capacidades do host podem ser restringidos por política do servidor (`samples/doc-learn-extensions-guides-extension-architecture.mdx:13`).
- Cada chamada roda numa instância nova, com memória nova, descartada ao fim; estado durável só em records via `Transaction` (`samples/doc-learn-extensions-guides-extension-architecture.mdx:23`).
- Concorrência default 64 (`SURREAL_SURREALISM_MAX_CONCURRENT_INVOCATIONS`); memória e tempo são limitados por `SURREAL_SURREALISM_MAX_MEMORY` e `SURREAL_SURREALISM_MAX_EXECUTION_TIME` (`samples/doc-learn-extensions-guides-extension-architecture.mdx:27`, `samples/doc-learn-extensions-guides-extension-architecture.mdx:28`).
- A chamada participa da transação da query que a invocou: lê escritas não commitadas e commita/rollback junto (`samples/doc-learn-extensions-guides-extension-architecture.mdx:45`).

> ⚠️ Trate toda extensão como código privilegiado. Sandbox limita acesso ao host, mas não impede lógica que vaze ou corrompa dados se exposta ao escopo errado; carregue só código confiável, verifique `SIGNER`/`DIGEST` e conceda apenas as `CAPABILITIES` necessárias
> (`samples/doc-learn-extensions-guides-extension-architecture.mdx:83`).

Instalar uma extensão pré-compilada (`samples/doc-learn-extensions-guides-using-surrealdb-extensions.mdx:16-17`, `samples/doc-learn-extensions-guides-using-surrealdb-extensions.mdx:31-32`):

```bash
surreal ext info demo.surli
surreal ext sig --fnc can_drive demo.surli
surreal ext install 'f"extensions:/demo.surli"' --as demo \
    -e ws://localhost:8000 -u root -p secret --ns app --db main
```

A função vira `ext::demo::can_drive(18)`
(`samples/doc-learn-extensions-guides-using-surrealdb-extensions.mdx:41`).

## Tabela de decisão

| Necessidade | Escolha | Motivo |
|---|---|---|
| App Rust com o banco embutido | SDK Rust + `kv-mem`/`kv-surrealkv` | Engine no processo, sem servidor |
| App Python/JS/Go falando com servidor | SDK oficial | Modelo completo, live queries |
| Código SQL existente em runtime sem TCP | `@surrealdb/pg`/`mysql` | Fala SQL sobre HTTP/WS |
| ORM Drizzle/Kysely/Prisma | SQL drivers com camada de compatibilidade | Reaproveita a API do ORM |
| Teste rápido de lógica | Engine em memória | Sem servidor, descartável |
| Teste de comportamento real de permissão | HTTP com usuário record vs system | Exercita auth de verdade |
| Migrar de PostgreSQL | Surreal Sync a partir de servidor vivo | Mapeia tipos e dados |
| Adicionar função nativa em Rust | Extensão Surrealism | Sandbox WASM, sem recompilar o core |
| Precisar de estado entre chamadas | Records via `Transaction` | Memória da instância é descartada |

## Modos de falha

| Sintoma | Causa | Correção |
|---|---|---|
| Build Rust inicial muito lento | `kv-mem` compila o engine | Deixar `kv-mem` só para testes/embedded (`samples/doc-index-languages-rust.mdx:24`) |
| Live query recusada | Transporte HTTP | Usar WebSocket (`samples/doc-libraries-sql-drivers-index.mdx:77`) |
| `UnsupportedOnTransportError` em `begin` | Driver preso em HTTP | `transport: "auto"` ou `"ws"` (`samples/doc-libraries-sql-drivers-transactions.mdx:57`) |
| Transação sumiu | WebSocket caiu | Retry da operação inteira; não há replay (`samples/doc-libraries-sql-drivers-transactions.mdx:61`) |
| Escrita duplicada em retry | Driver não retenta, mas a aplicação sim | Idempotency key/`UPSERT` (cap. 08) |
| Migração de dump falha | `surreal import` espera SurrealQL | Restaurar num banco temporário e usar Sync (`samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:21`) |
| Extensão não carrega | Falta `--allow-experimental surrealism` | Habilitar explicitamente (`samples/doc-learn-extensions-index.mdx:10`) |
| Extensão lê segredo de binding em `INFO` | Binding não marcado `sensitive` | Marcar `sensitive = true` (`samples/doc-learn-extensions-guides-creating-custom-extensions.mdx:110`) |

## Resumo de Pontos-Chave

- SDK nativo fala SurrealQL; SQL drivers falam SQL PostgreSQL/MySQL sobre HTTP/WS (`samples/doc-libraries-sql-drivers-index.mdx:9`, `samples/doc-libraries-sql-drivers-index.mdx:26`).
- WebSocket é necessário para live queries, sessões e transações interativas; HTTP só faz one-shot e batch (`samples/doc-libraries-sql-drivers-index.mdx:72`, `samples/doc-libraries-sql-drivers-index.mdx:77`).
- Valores de template são sempre parâmetros vinculados, nunca concatenação (`samples/doc-libraries-sql-drivers-index.mdx:64`).
- Os drivers não retentam escritas; retry e idempotência são do aplicativo (`samples/doc-libraries-sql-drivers-errors.mdx:49`).
- Teste com engine em memória, schema em `.surql` e casos que devem falhar (`samples/doc-learn-querying-concepts-and-guides-testing.mdx:13`, `samples/doc-learn-querying-concepts-and-guides-testing.mdx:136`, `samples/doc-learn-querying-concepts-and-guides-testing.mdx:140`).
- Surreal Sync cobre PostgreSQL, MySQL, MongoDB, Neo4j, Snowflake, CSV, JSONL e Kafka; dump PostgreSQL precisa ser restaurado antes (`samples/doc-integrate-migrating-index.mdx:15`, `samples/doc-integrate-migrating-from-other-databases-from-postgresql.mdx:21`).
- Extensões são WASM sandboxed, experimentais, com memória nova por chamada e capabilities explícitas (`samples/doc-learn-extensions-index.mdx:10`, `samples/doc-learn-extensions-guides-extension-architecture.mdx:13`, `samples/doc-learn-extensions-guides-extension-architecture.mdx:23`).
