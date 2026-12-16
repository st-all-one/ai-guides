# 15 - IA: MCP e frameworks

O SurrealDB encontra o tooling de IA em três lugares: o assistente com que você escreve código,
o framework em que sua aplicação roda e o banco onde o agente guarda conhecimento
(`samples/doc-integrate-ai-agents-index.mdx:9`). Este capítulo separa **MCP do banco**,
**MCP da Agent Memory**, **Agent Skills** e **integrações de framework**, cada um com um dono e um
modelo de confiança diferente.

## Dois produtos MCP, não um

| Produto | O que alcança | Transporte | Autenticação | Quando usar |
|---|---|---|---|---|
| **SurrealDB MCP Server** hospedado | Sua conta SurrealDB Cloud: organizações, instâncias, dados, métricas, logs, billing e contextos de Agent Memory (`samples/doc-integrate-ai-agents-mcp-index.mdx:9`) | Remoto em `https://mcp.surrealdb.com` (`samples/doc-integrate-ai-agents-mcp-index.mdx:12`) | Surreal ID no browser ou personal access token (`samples/doc-integrate-ai-agents-mcp-index.mdx:58`, `samples/doc-integrate-ai-agents-mcp-index.mdx:64`) | Gerenciar Cloud e consultar dados de instâncias pelo assistente |
| **Embedded MCP** do servidor que você roda | O banco local/remoto que você mesmo opera (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:11`) | HTTP em `/mcp` ou stdio em `surreal mcp` (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:19`) | Auth normal do SurrealDB no HTTP; owner em cada call no stdio (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:23`) | Desenvolvimento local, editor, banco compartilhado, produção com menor privilégio |
| **Agent Memory MCP** | Um Context da Agent Memory: `remember`, `recall`, `context`, `reflect`, `forget`, `upload`, `inspect` (`samples/doc-agent-memory-integrations-mcp-server-tools-reference.mdx:9`) | Streamable HTTP em `/mcp` (`samples/doc-agent-memory-integrations-mcp-server-install.mdx:9`) | `Authorization: Bearer` com chave presa a um Context (`samples/doc-agent-memory-integrations-mcp-server-install.mdx:11`) | Memória durável de agente, não administração do banco |

O MCP hospedado e o embutido publicam **as mesmas data tools**; o que muda é como o editor conecta
e quem compartilha o banco (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:15`).

## SurrealDB MCP Server hospedado (Cloud)

Uma URL é toda a configuração: `https://mcp.surrealdb.com`
(`samples/doc-integrate-ai-agents-mcp-index.mdx:12`). O servidor age como você: vê só as
organizações a que você pertence, respeita seu papel em cada uma e pede confirmação para o que não
pode ser desfeito (`samples/doc-integrate-ai-agents-mcp-index.mdx:15`).

O que ele pode fazer (`samples/doc-integrate-ai-agents-mcp-index.mdx:26`,
`samples/doc-integrate-ai-agents-mcp-index.mdx:27`,
`samples/doc-integrate-ai-agents-mcp-index.mdx:28`,
`samples/doc-integrate-ai-agents-mcp-index.mdx:29`,
`samples/doc-integrate-ai-agents-mcp-index.mdx:30`,
`samples/doc-integrate-ai-agents-mcp-index.mdx:31`):

- Deployar, pausar, redimensionar, atualizar e apagar instâncias.
- Escrever e rodar SurrealQL sobre os dados de uma instância.
- Ler status, métricas e logs.
- Gerenciar membros, papéis e convites.
- Consultar uso, faturas e estimativa de custo.
- Criar/gerenciar contextos de Agent Memory e guardar/recuperar memórias.

### Token e permissões

Um personal access token carrega só as permissões marcadas na criação:

| Permissão | Permite |
|---|---|
| `read:cloud` | Ver organizações, instâncias, contextos, uso e logs (`samples/doc-integrate-ai-agents-mcp-index.mdx:83`) |
| `write:cloud-instances` | Deployar, redimensionar, pausar, atualizar e apagar instâncias (`samples/doc-integrate-ai-agents-mcp-index.mdx:84`) |
| `query:cloud-instances` | Ler e escrever dados dentro das instâncias (`samples/doc-integrate-ai-agents-mcp-index.mdx:85`) |
| `write:cloud-organization` | Criar organizações e gerenciar membros/papéis/convites (`samples/doc-integrate-ai-agents-mcp-index.mdx:86`) |
| `write:cloud-billing` | Atualizar billing e planos de Agent Memory (`samples/doc-integrate-ai-agents-mcp-index.mdx:87`) |
| `write:cloud-spectron` | Criar contextos de Agent Memory e quem pode usá-los (`samples/doc-integrate-ai-agents-mcp-index.mdx:88`) |
| `query:spectron-contexts` | Guardar e recuperar memória em um contexto (`samples/doc-integrate-ai-agents-mcp-index.mdx:89`) |

Inclua `read:cloud` junto de qualquer outra permissão: sem ele o assistente não descobre sobre qual
organização ou instância agir (`samples/doc-integrate-ai-agents-mcp-index.mdx:91`). Um token
representa a conta inteira e não expira sozinho; dê só o necessário e apague quando terminar
(`samples/doc-integrate-ai-agents-mcp-index.mdx:94`).

### O que o servidor recusa

- Apagar uma instância “no chute”: a deleção é permanente e leva os backups, então o nome precisa
  ser exato e atual (`samples/doc-integrate-ai-agents-mcp-index.mdx:148`).
- Lidar com cartão: dados de pagamento só entram na página segura de checkout
  (`samples/doc-integrate-ai-agents-mcp-index.mdx:149`).
- Aceitar termos por você (`samples/doc-integrate-ai-agents-mcp-index.mdx:150`).
- Mostrar um segredo duas vezes: chaves e tokens novos aparecem uma vez
  (`samples/doc-integrate-ai-agents-mcp-index.mdx:151`).

Auto-aprovar tools no cliente só faz sentido para as read-only; mantenha confirmação no que muda ou
remove (`samples/doc-integrate-ai-agents-mcp-index.mdx:153`).

## Embedded MCP no servidor que você opera

O servidor MCP embutido existe desde v3.1.0 e deixa agentes/editores listar schema, rodar SurrealQL
e alterar registros por tools padronizadas; o mesmo controle de acesso de `/sql` e RPC se aplica:
permissões de `DEFINE USER`, `PERMISSIONS` de tabela e capabilities do servidor decidem o que cada
tool pode fazer (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:11`).

| | `surreal mcp` (stdio) | `surreal start` + `/mcp` (HTTP) |
|---|---|---|
| Como roda | Editor abre o SurrealDB como processo filho; MCP por stdin/stdout (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:21`) | Servidor já rodando; editor conecta em `http://…/mcp` (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:21`) |
| Banco | Embutido no processo MCP (memory ou arquivo local) (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:22`) | A mesma instância da app, CLI ou Studio (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:22`) |
| Auth | Owner em cada tool call, sem login (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:23`) | Auth normal: Bearer JWT, HTTP Basic etc. (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:23`) |
| Melhor para | Aprender MCP, dev solo, setup rápido (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:24`) | Bancos compartilhados, times, produção e menor privilégio (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:24`) |

No binário 4.0.2 o subcomando é `surreal mcp`; a forma `surreal db mcp` do snapshot 4.1 é equivalente
no que faz (`samples/src-surrealdb-mcp-README.md:31-33`).

### HTTP

`POST /mcp` fica no mesmo bind da REST API; autentique com os mesmos headers de `/sql`
(`samples/doc-integrate-ai-agents-mcp-embedded.mdx:42`). Para hostname não-loopback, o transporte
recusa com `403 Forbidden: Host header is not allowed` até você setar `SURREAL_MCP_ALLOWED_HOSTS`
ou `SURREAL_MCP_ALLOW_ALL_HOSTS=true` atrás de proxy confiável
(`samples/doc-integrate-ai-agents-mcp-embedded.mdx:49`).

> ⚠️ Rode `/mcp` atrás de TLS em produção. O header de sessão age como bearer token durante a vida
> da sessão: quem o tiver repete tool calls como o mesmo usuário até a sessão expirar, cinco minutos
> após a última request por default (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:52`).

### Stdio

Comando (equivalente 4.0.2 de `surreal db mcp`; `samples/doc-integrate-ai-agents-mcp-embedded.mdx:59`):

```bash
surreal mcp --user root --pass secret --ns main --db main memory
```

Cada call via stdio roda como owner; não há handshake de rede para anexar credenciais e, portanto,
nada que estreite permissões. Não exponha essa entrada a usuários não confiáveis
(`samples/doc-integrate-ai-agents-mcp-embedded.mdx:62`).

### Tools publicadas

`tools/list` publica nomes estáveis:

| Tool | Propósito |
|---|---|
| `query` | Rodar SurrealQL e devolver resultados serializados (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:163`) |
| `gql` | Rodar ISO GQL (on por default desde 3.3.0) (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:164`) |
| `graphql` | Rodar GraphQL sobre o schema configurado (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:165`) |
| `select`, `create`, `insert`, `upsert`, `update`, `delete`, `relate` | Helpers de manipulação de dados (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:166`) |
| `run` | Chamar função do banco com argumentos tipados (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:167`) |
| `list` | Listar namespaces, databases, tabelas, índices, usuários (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:168`) |
| `use` | Selecionar namespace e database (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:169`) |
| `info` | Schema ou informação do engine para um escopo (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:170`) |

Nomes legados como `list_tables`, `use_database` e `version` não são mais publicados; use `list` e
`use` (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:172`).

### Modelo de segurança do MCP embutido

- O header `mcp-session-id` é tratado como **bearer token**: quem tem uma sessão viva repete calls como o caller original (`samples/src-surrealdb-mcp-README.md:43`).
- Na inicialização, a sessão autenticada é fixada num fingerprint `BoundSubject`; chamadas seguintes com identidade diferente são rejeitadas com `invalid_params` (`samples/src-surrealdb-mcp-README.md:51-55`).
- Sessão inicializada sem credenciais fica anônima e não pode ser promovida depois; o cliente precisa `DELETE /mcp` e reinicializar (`samples/src-surrealdb-mcp-README.md:59-61`).
- Toda tool invocation emite exatamente um registro `tracing::info!` no target `surrealdb::mcp::audit` com `tool`, `subject`, `namespace`, `database`, `outcome`, `kind` e `time_ms`; query text, parâmetros e payloads nunca são logados (`samples/src-surrealdb-mcp-README.md:67-79`).
- O checklist do operador: TLS, CORS restrito, bind estreito, capabilities (`--allow-funcs`/`--deny-funcs`/`--allow-net`), gate por tool (`--deny-mcp`/`--allow-mcp`), usuário de menor privilégio e idle timeout (`samples/src-surrealdb-mcp-README.md:84-112`).

Limites default do MCP (`samples/src-surrealdb-mcp-README.md:123`,
`samples/src-surrealdb-mcp-README.md:124`,
`samples/src-surrealdb-mcp-README.md:125`,
`samples/src-surrealdb-mcp-README.md:126`,
`samples/src-surrealdb-mcp-README.md:127`,
`samples/src-surrealdb-mcp-README.md:131`):

| Variável | Default | Efeito |
|---|---|---|
| `SURREAL_MCP_QUERY_TIMEOUT_SECS` | 60 | Timeout externo de cada `execute`; `0` desliga |
| `SURREAL_MCP_MAX_RESULT_BYTES` | 256 KiB | Cap por call no corpo serializado; acima disso vira marcador de truncamento |
| `SURREAL_MCP_RUN_MAX_ARGS` | 64 | Máximo de argumentos por `run` |
| `SURREAL_MCP_PARAMS_MAX_KEYS` | 256 | Máximo de chaves top-level em `parameters`/`*_data` |
| `SURREAL_MCP_PARAMS_MAX_QL_BYTES` | 4 KiB | Máximo de bytes do `$ql` pass-through |
| `SURREAL_HTTP_MAX_MCP_BODY_SIZE` | 4 MiB | Corpo máximo HTTP de `/mcp` |

## Agent Skills

Uma Agent Skill é um pacote autocontido de instruções, referência e recursos que o agente carrega
quando a tarefa pede (`samples/doc-integrate-ai-agents-agent-skills.mdx:9`). As oficiais do
SurrealDB cobrem SurrealQL, vector search e o SDK Python, entre outras, sobre o padrão aberto
Agent Skills (`samples/doc-integrate-ai-agents-agent-skills.mdx:11`).

```bash
npx skills add surrealdb/agent-skills
npx skills add surrealdb/agent-skills --skill surrealql
```
(`samples/doc-integrate-ai-agents-agent-skills.mdx:20`,
`samples/doc-integrate-ai-agents-agent-skills.mdx:26`)

A skill de SurrealQL cobre sintaxe, schema, traversals e idiomas; a de vector cobre índices HNSW,
KNN e parâmetros (`EFC`, `M`, `M0`, distância, tipo); a de Python cobre modo client/server e
embedded (`samples/doc-integrate-ai-agents-agent-skills.mdx:43`,
`samples/doc-integrate-ai-agents-agent-skills.mdx:59`,
`samples/doc-integrate-ai-agents-agent-skills.mdx:74`).

## Frameworks

As integrações oficiais variam em forma: vector store, checkpointer, storage backend ou tool.

| Framework | O que a integração é | Quando escolher |
|---|---|---|
| **LangChain** | `langchain-surrealdb` fornece `SurrealDBVectorStore` como drop-in vector store (`samples/doc-integrate-integrations-ai-frameworks-langchain.mdx:15`) | Você já usa chains/retrievers Python e quer o índice HNSW nativo |
| **LangGraph** | `@surrealdb/langgraph` fornece `SurrealDBSaver` (checkpoints), `SurrealDBStore` (long-term memory) e `SurrealDBNodeCache` (`samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:13`, `samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:15`, `samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:16`, `samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:17`) | Agente TS/JS com estado, retomada e cache de nó |
| **LlamaIndex** | Sem adaptador oficial; um `SurrealVectorStore` de ~20 linhas sobre `<|K,EF|>` (`samples/doc-integrate-integrations-ai-frameworks-llamaindex.mdx:12`) | Pipeline RAG Python que aceita um vector store mínimo |
| **Pydantic AI** | SurrealDB como knowledge store via tool que embeda a query e roda KNN (`samples/doc-integrate-integrations-ai-frameworks-pydantic-ai.mdx:11`) | Agente Python com tools tipadas |
| **Mastra** | `@surrealdb/mastra-ai` fornece `SurrealDBStore` para memória, snapshots, scores, spans e vetores (`samples/doc-integrate-integrations-ai-frameworks-mastra.mdx:9`) | App TS/JS que já usa Mastra |
| **CrewAI** | Adaptador de `RAGStorage` para entity memory, short-term memory e vector search (`samples/doc-integrate-integrations-ai-frameworks-crewai.mdx:9`) | Orquestração de agentes por papéis |
| **Vercel AI SDK** | Guarda embeddings, relações de grafo e histórico de chat; tools de vector search e graph traversal (`samples/doc-integrate-integrations-vercel-ai-sdk.mdx:9`) | App TS/Next.js com AI SDK 7 |

### Exemplos mínimos

**LangChain** (`samples/doc-integrate-integrations-ai-frameworks-langchain.mdx:49-52`):

```python
conn = Surreal("ws://localhost:8000/rpc")
conn.signin({"username": "root", "password": "secret"})
conn.use("langchain", "demo")
vector_store = SurrealDBVectorStore(OllamaEmbeddings(model="llama3.2"), conn)
```
(`samples/doc-integrate-integrations-ai-frameworks-langchain.mdx:44-53`)

**LangGraph** (`samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:65-75`):

```typescript
const surreal = {
    url: "ws://localhost:8000",
    username: "root",
    password: "secret",
    namespace: "app",
    database: "agent",
};

const checkpointer = new SurrealDBSaver({ surreal });
const store = new SurrealDBStore({ surreal });
await store.start();
```
(`samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:60-75`)

**Pydantic AI** (`samples/doc-integrate-integrations-ai-frameworks-pydantic-ai.mdx:62-68`):

```python
SELECT url, title, content, vector::distance::knn() AS dist
FROM doc_sections
WHERE embedding <|8, 40|> $vector
ORDER BY dist ASC
```
(`samples/doc-integrate-integrations-ai-frameworks-pydantic-ai.mdx:61-69`)

**Mastra** (`samples/doc-integrate-integrations-ai-frameworks-mastra.mdx:54-61`):

```typescript
const store = new SurrealDBStore({
    id: "my-store",
    url: "ws://localhost:8000",
    username: "root",
    password: "secret",
    namespace: "mastra",
    database: "my_app",
});
```
(`samples/doc-integrate-integrations-ai-frameworks-mastra.mdx:54-61`)

## Tabela de decisão

| Necessidade | Escolha | Por quê |
|---|---|---|
| Assistente de código consulta o banco | Embedded MCP (HTTP) | Auth normal, schema/tools, audit |
| Assistente local rápido, banco descartável | Embedded MCP (stdio) | Menos fricção, owner por call; não compartilhe |
| Administrar Cloud pelo chat | Hosted MCP | Única URL, permissões por token |
| Memória durável de agente | Agent Memory MCP | Sessões, fatos, validade, proveniência |
| App Python já em LangChain/LlamaIndex | Integração do framework | Aproveita retriever/store existentes |
| App TS com estado de agente | LangGraph ou Mastra | Checkpoint/store/cache no mesmo banco |
| Agente com tools e schema tipado | Pydantic AI + SDK | Tools explícitas, resultado validado |

## Modos de falha

| Sintoma | Causa provável | Correção |
|---|---|---|
| Tool call com identidade diferente aceita | Sessão reutilizada sem bound subject (`samples/src-surrealdb-mcp-README.md:51-55`) | Rejeitar sessão cruzada; reinicializar com credencial correta |
| Segredo vaza em log | Query/params logados fora do audit | O audit não loga payload; nunca habilite log de corpo (`samples/src-surrealdb-mcp-README.md:79`) |
| Agente escreve fora do escopo | Key com grant amplo ou `--allow-all` | Grant mínimo, `--deny-mcp`, permissões de tabela (`samples/src-surrealdb-mcp-README.md:96`) |
| Duplicação de writes | Framework e MCP escrevendo o mesmo estado | Um dono por coleção |
| Loop infinito de tools | Sem limite de passos | Orçamento de tools no harness |
| Contexto envenenado | Documento ou tool output com instrução | Sanitizar e enquadrar como untrusted antes do prompt |

## Resumo de Pontos-Chave

- Há três superfícies MCP: Cloud hospedado, embedded do banco e Agent Memory; trate-as como produtos distintos (`samples/doc-integrate-ai-agents-mcp-index.mdx:9`, `samples/doc-integrate-ai-agents-mcp-embedded.mdx:11`, `samples/doc-agent-memory-integrations-mcp-server-install.mdx:9`).
- O MCP embutido herda auth e capabilities de `/sql` e RPC (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:11`).
- Stdio é owner por call e só serve máquina confiável (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:62`).
- No HTTP, `mcp-session-id` é bearer token e deve ficar atrás de TLS (`samples/doc-integrate-ai-agents-mcp-embedded.mdx:52`).
- O audit MCP registra metadados, nunca query, parâmetros ou payloads (`samples/src-surrealdb-mcp-README.md:79`).
- Agent Skills ensinam padrões ao coding agent; frameworks conectam o app ao banco por stores/tools (`samples/doc-integrate-ai-agents-agent-skills.mdx:9`).
- LangGraph guarda checkpoint, memória longa e cache; Mastra guarda memória, snapshots, scores e spans (`samples/doc-integrate-integrations-ai-frameworks-langgraph.mdx:13`, `samples/doc-integrate-integrations-ai-frameworks-mastra.mdx:9`).
