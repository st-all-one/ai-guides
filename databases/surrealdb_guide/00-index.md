# 00 - Índice

SurrealDB 4.0.2 é um banco multi-modelo em Rust: documentos, grafos, vetores, texto,
séries temporais, geoespacial e tabelas relacionais no mesmo engine e na mesma transação
(`samples/doc-index-what-is-surrealdb.mdx:7`, `samples/doc-index-what-is-surrealdb.mdx:9`).
Este guia é uma referência auditável para implementar, filtrar, indexar, proteger e operar
SurrealDB, com foco especial em integração com IA.

## Versão e escopo

O código fixado é o release `v4.0.2`, commit
`cd9b86d0c2f0e970b328833f0479a07895c1bfdd`. O snapshot de documentação é o commit
`5e77402914138bb13e83206c2cb1388382cfe770` de 2026-12-16. O snapshot anuncia a versão
4.1.0 (`samples/doc-llms.txt:17`); este guia fixa o release `v4.0.2` (ver `VERSION`) e marca
como `[não verificado]` contra o binário 4.0.2 qualquer exemplo que dependa de comportamento
exclusivo de 4.1.

> Nota de CLI: o snapshot 4.1 escreve `surreal db ...` (`samples/doc-llms.txt:17`); no binário
> 4.0.2 use `surreal start`, `surreal sql`, `surreal mcp`, `surreal import` e `surreal export`.
> A tabela de equivalência está no capítulo 01.

```mermaid
flowchart LR
	U[App / agente] --> Q[SurrealQL]
	Q --> E[Engine ACID]
	E --> D[Documentos]
	E --> G[Grafos]
	E --> V[Vetores]
	E --> T[Texto]
	E --> R[Relacional]
	E --> TS[Séries temporais]
```

## Mudanças que quebram código antigo

O guia de versão do snapshot resume três saltos (`samples/doc-llms.txt:19`):

| Salto | O que mudou | Ação | Fonte |
|---|---|---|---|
| 3.x → 4.0 | RocksDB, IndexedDB e SurrealML removidos; `DEFINE MODEL`/`ml::` saíram; sem `ORDER BY` a ordem não é garantida; `DEFINE BUCKET` exige `BACKEND` | Migrar storage e modelos; ordenar explicitamente; declarar `BACKEND` | `samples/doc-llms.txt:19` |
| 2.x → 3.x | `COMPUTED` substitui `<future>`; `::is::`/`::from::` viram `::is_`/`::from_`; `HNSW` substitui `MTREE`; parâmetros exigem `LET` | Renomear funções e índices; revisar parâmetros | `samples/doc-llms.txt:20` |
| 1.x → 2.x | `UPDATE` não cria mais registro; `UPSERT` cria; `DEFINE ACCESS ... TYPE RECORD` substitui `DEFINE SCOPE` | Trocar `UPDATE` por `UPSERT` onde criação é esperada | `samples/doc-llms.txt:21` |

Referência completa: `samples/doc-llms.txt:19`, `samples/doc-llms.txt:20`,
`samples/doc-llms.txt:21`, `samples/doc-llms.txt:22`.

## Sumário

| Arquivo | Foco |
|---|---|
| `01-instalacao-e-primeiros-passos.md` | Instalação, CLI, in-memory, file-backed, Docker, primeira query |
| `02-modelo-de-dados-e-record-ids.md` | Records, IDs tipados, documentos, arrays/objetos, `none` vs `null`, namespaces |
| `03-surrealql-sintaxe-otimizada.md` | Statements, `LET`, `IF`, `FOR`, `RETURN`, `THROW`, operadores e idiomas |
| `04-filtragem-projecao-e-agregacao.md` | `WHERE`, `FROM`, `ORDER`, `GROUP`, `LIMIT`, `START`, `SPLIT`, `OMIT`, `FETCH`, `EXPLAIN` |
| `05-grafos-e-traversals.md` | Record links vs edges, `RELATE`, `->`, recursão, fan-out e duplicatas |
| `06-indices-e-planejador.md` | Tipos de índice, `DEFINE INDEX`, escolha do planejador, `EXPLAIN` |
| `07-performance-e-consultas.md` | Leitura de plano, cardinalidade, projeção, streaming, live queries, limites |
| `08-transacoes-concorrencia-e-idempotencia.md` | Snapshot isolation, conflitos, retry, `BEGIN`/`COMMIT`/`CANCEL`, upsert idempotente |
| `09-schema-migracoes-e-evolucao.md` | Schemafull vs schemaless, assertions, campos computados, eventos, migrações |
| `10-seguranca-autenticacao-e-jwts.md` | Usuários, access methods, JWT, record access, tokens |
| `11-autorizacao-rls-e-capabilities.md` | Permissões de tabela/campo, RLS, capabilities, hardening |
| `12-ia-vector-search-e-embeddings.md` | Vetores, HNSW/DiskANN, distâncias, KNN com filtro, dimensão, re-embedding |
| `13-ia-rag-hybrid-search-e-grafos.md` | Hybrid search, RRF, Graph RAG, chunking, proveniência |
| `14-ia-agent-memory.md` | Agent Memory: modelo de duas camadas, ciclo de vida, recall, sessões, operações |
| `15-ia-mcp-e-frameworks.md` | MCP server, agent skills, LangChain/LlamaIndex/Mastra/Pydantic AI/Vercel AI SDK |
| `16-full-text-search-e-analyzers.md` | Analyzers, tokenizers, BM25, highlights, FTS vs vetor vs grafo |
| `17-observabilidade-logs-e-erros.md` | Erros, logs, métricas, tracing/OTLP, slow query, audit |
| `18-deploy-operacao-backup-ha.md` | Embedded, single node, cluster, config, backup, HA, upgrade |
| `19-sdks-testes-e-migracao.md` | SDKs, protocolos, testes, migração de PostgreSQL/MongoDB/Neo4j/CSV, extensões |
| `20-antipadroes-caminho-verificado-e-cobertura.md` | Antipadrões, caminho mínimo, checklists de cobertura |

## Contrato de citação

- Fatos são ancorados como `samples/<arquivo>:<linha>` ou `samples/<arquivo>:<início>-<fim>`.
- `samples/MANIFEST.json` registra o caminho de origem, o SHA-256 e o tamanho de cada sample.
- `python3 verify.py` verifica hashes, resolução das citações, linhas em branco em intervalos
  citados e blocos de código sem citação próxima.
- O que não foi lido no corpus é marcado `[não verificado]`.
- Comparações com PostgreSQL, MongoDB, Neo4j, Pinecone ou outros bancos são marcadas
  `contraste` e nunca viram fato sobre o SurrealDB.
- Código adaptado é marcado `<!-- adaptado -->`; código copiado das docs mantém a forma exata.

## Convenções

| Símbolo | Significado |
|---|---|
| `✅` | Caminho recomendado, com suporte no corpus |
| `⚠️` | Risco operacional ou de segurança |
| `🛑` | Antipadrão |
| `📝` | Exemplo |
| `🔍` | Detalhe de implementação |
| `[não verificado]` | Afirmação ausente do corpus fixado |
| `contraste` | Comparação com outro sistema, não comportamento do SurrealDB |

## Como usar

1. Comece por `01` e `02` para instalar e entender records.
2. Para escrever queries, leia `03` e `04`; para redes, `05`; para custo, `06` e `07`.
3. Para consistência, `08`; para schema, `09`.
4. Para segurança, `10` e `11` antes de expor qualquer endpoint.
5. Para IA, leia `12`, `13`, `14` e `15`, nessa ordem.
6. Para produção, `17` e `18`.
7. Antes de fechar uma mudança, consulte `20` e rode `python3 verify.py`.

## Limites

O guia cobre o OSS e o que a documentação pública diz sobre Enterprise/Cloud. Recursos
exclusivos de plano pago são identificados como tal; quando o corpus não os descreve, ficam
`[não verificado]`. Benchmarks não são inventados: números ausentes do corpus não aparecem.
