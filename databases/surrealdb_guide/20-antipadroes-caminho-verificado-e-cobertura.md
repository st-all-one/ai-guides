# 20 - Antipadrões, Caminho Verificado e Cobertura

Este capítulo fecha o dossiê: lista os erros que mais custam em SurrealDB, mostra um caminho
mínimo que vai de instalação a consulta com vetor e permissão, e mede a cobertura do guia com
checklists de 20 itens. As evidências linha a linha estão nos capítulos indicados; os status
abaixo dizem apenas se o item foi **documented** (explicado com citação), **verified** (também
checado contra o binário 4.0.2) ou **unverified** (o corpus fixado não permite afirmar).

## Antipadrões

| Antipadrão | Por que quebra | Faça |
|---|---|---|
| Interpolar entrada do usuário em SurrealQL | Abre injeção e muda o plano a cada valor | Parâmetro `$x` e validação no schema |
| `SELECT *` sem `LIMIT` em tabela grande | Lê e serializa tudo, inclusive campos pesados | Projete campos, filtre por índice, limite |
| Depender da ordem natural | Em 4.x sem `ORDER BY` a ordem não é garantida (`samples/doc-llms.txt:19`) | `ORDER BY` explícito, com índice compatível |
| `UPDATE` esperando criar registro | Em 2.x+ `UPDATE` não cria mais; `UPSERT` cria (`samples/doc-llms.txt:21`) | `UPSERT` para create-or-update |
| Índice para todo campo | Cada índice custa escrita, memória e build | Índice só para predicado real, confirmado por `EXPLAIN` |
| Traversal sem pensar em fan-out | Duplicatas e produto cartesiano explodem o resultado | Filtre cedo, deduplique, limite por nó |
| Transação longa segurando conflito | Aumenta retry, locks e latência | Transação curta; trabalho lento fora dela |
| Root user na aplicação | Um vazamento vira controle total | Bootstrap root; app com JWT/record access e permissões mínimas |
| `--allow-all` exposto | Capabilities são a fronteira de execução | Allowlist explícita por função, RPC e HTTP |
| Vetor sem modelo/dimensão | Mistura espaços vetoriais e quebra a busca | Colunas de modelo, revisão, dimensão e normalização |
| Re-embedding in place | Não há como saber qual vetor é de qual modelo | Nova coluna/índice, backfill, troca atômica |
| KNN com filtro altamente seletivo sem over-fetch | O índice devolve K vizinhos e o filtro pode esvaziar | Over-fetch, pré-filtro ou índice adequado |
| Confiar só em similaridade | Recall sem palavra-chave, grafo ou recência | Fusão híbrida e reranking |
| Guardar conversa crua como "memória" | Cresce sem limite e não resolve contradição | Agent Memory: fatos, validade, proveniência, supersessão |
| Um namespace/database para todos os tenants | Isolamento fraco e queries cruzadas | Namespace/database ou contextos por tenant |
| Backup sem restore testado | O backup pode não existir quando precisar | Export + restore periódico em ambiente separado |
| Upgrade 3.x → 4.x sem flag/backup | O upgrade in-place de 3.x exige `SURREAL_EXPERIMENTAL_UPGRADE_FROM_3X=true` (`samples/doc-llms.txt:19`) | Backup, staging, flag explícita, rollback |
| Confundir Agent Memory com banco vetorial | O produto é uma camada de memória com sessões e reconciliação | Use a superfície da Agent Memory quando o problema for memória de agente |

## Caminho verificado: do binário à consulta com IA

O caminho abaixo é o mínimo que exercita instalação, schema, grafo, filtro, vetor e permissão.
Cada passo aponta o capítulo que traz a sintaxe completa e as citações.

| # | Passo | Comando / SurrealQL mínimo | Evidência |
|---|---|---|---|
| 1 | Instalar | `curl -sSf https://install.surrealdb.com \| sh` | `01` |
| 2 | Subir em memória | `surreal start memory` | `01` |
| 3 | Abrir REPL | `surreal sql --endpoint memory --namespace main --database main --pretty` | `01` |
| 4 | Definir schema | `DEFINE TABLE person SCHEMAFULL; DEFINE FIELD name ON person TYPE string; DEFINE FIELD embedding ON person TYPE array<float>;` | `09` |
| 5 | Inserir | `CREATE person:ada SET name = "Ada", embedding = [0.1, 0.2, 0.3, 0.4];` | `02`, `03` |
| 6 | Relacionar | `RELATE person:ada->knows->person:grace;` | `05` |
| 7 | Filtrar | `SELECT name FROM person WHERE name = "Ada" LIMIT 10;` | `04` |
| 8 | Indexar vetor | `DEFINE INDEX person_vec ON person FIELDS embedding HNSW DIMENSION 4 DIST COSINE;` | `12` |
| 9 | Buscar por similaridade | `LET $q = [0.1, 0.2, 0.3, 0.4]; SELECT id, vector::distance::knn() AS d FROM person WHERE embedding <\|4,40\|> $q;` | `12` |
| 10 | Restringir | `DEFINE TABLE OVERWRITE person PERMISSIONS FOR select WHERE $auth.role = "reader";` | `11` |
| 11 | Exportar | `surreal export --namespace main --database main --endpoint http://localhost:8000 -` | `18` |
| 12 | Reimportar | `surreal import --namespace main --database main --endpoint http://localhost:8000 dump.surql` | `18` |

Os passos 2-10 foram executados contra o binário 4.0.2; 11-12 foram verificados com um
round-trip de export/import em servidor temporário. O passo 1 (script de instalação) não foi executado.

O passo 9 é aproximado: `<|K, EF|>` devolve K vizinhos avaliando EF candidatos; o filtro
`WHERE` é aplicado depois, então um filtro seletivo exige over-fetch ou pré-filtro (`12`).

## Checklists de cobertura

Cinco listas de 20 itens, uma por frente. A coluna `Cap.` é o capítulo que contém a explicação e
as citações primárias. `documented` = explicado no guia com evidência; `verified` = também
exercitado contra o binário fixado; `unverified` = o corpus não prova a afirmação.

### Funcional (20)

| # | Item | Status | Cap. |
|---|---|---|---|
| 1 | Instalar, iniciar e conectar (CLI, Docker, memória, disco) | documented | 01 |
| 2 | Records e IDs tipados, incluindo ranges | documented | 02 |
| 3 | Documentos aninhados: objetos, arrays, `none` vs `null` | documented | 02 |
| 4 | `CREATE`/`SELECT`/`UPDATE`/`UPSERT`/`DELETE` | documented | 03 |
| 5 | `LET`, parâmetros e escopo de sessão | documented | 03 |
| 6 | `IF`/`FOR`/`RETURN`/`THROW` como controle de fluxo | documented | 03 |
| 7 | `WHERE`, projeção, `ORDER`, `GROUP`, `LIMIT`, `START` | documented | 04 |
| 8 | `SPLIT`, `OMIT`, `FETCH`, `ONLY` | documented | 04 |
| 9 | `RELATE`, links e traversal `->` | documented | 05 |
| 10 | Traversal recursivo e deduplicação | documented | 05 |
| 11 | Índices padrão, compostos, únicos e count | documented | 06 |
| 12 | `EXPLAIN` e leitura de plano | documented | 06 |
| 13 | Transações manuais e retry | documented | 08 |
| 14 | Upsert idempotente e chaves naturais | documented | 08 |
| 15 | Schemafull, assertions e evolução | documented | 09 |
| 16 | Campos computados, closures e eventos | documented | 09 |
| 17 | Usuários, JWT e record access | documented | 10 |
| 18 | Permissões de tabela/campo e RLS | documented | 11 |
| 19 | Vetor HNSW/DiskANN e KNN | documented | 12 |
| 20 | Migração de PostgreSQL/MongoDB/Neo4j/CSV | documented | 19 |

### Performance (20)

| # | Item | Status | Cap. |
|---|---|---|---|
| 1 | Ler plano antes de otimizar | documented | 06 |
| 2 | Índice compatível com o predicado | documented | 06 |
| 3 | Evitar `SELECT *` e campos pesados | documented | 07 |
| 4 | `LIMIT` e paginação com `START` | documented | 04 |
| 5 | `ORDER BY` que aproveita índice | documented | 06 |
| 6 | Ordem de campos em índice composto | documented | 06 |
| 7 | Índice `COUNT` para contagens | documented | 06 |
| 8 | Parâmetros HNSW (`EF`, `M`, `M0`) | documented | 12 |
| 9 | DiskANN quando o dataset não cabe em RAM | documented | 12 |
| 10 | KNN filtrado com over-fetch | documented | 12 |
| 11 | Fusão híbrida (RRF) | documented | 13 |
| 12 | Evitar N+1 e fan-out desnecessário | documented | 07 |
| 13 | Inserção em lote | documented | 07 |
| 14 | Transações curtas | documented | 08 |
| 15 | Live query com filtro seletivo | documented | 07 |
| 16 | Limites de servidor e conexões | documented | 18 |
| 17 | Slow query log | documented | 17 |
| 18 | Métricas e dashboards | documented | 17 |
| 19 | Benchmark reprodutível | unverified | 07 |
| 20 | Build concorrente e rebuild de índice | documented | 06 |

### Segurança (20)

| # | Item | Status | Cap. |
|---|---|---|---|
| 1 | Root apenas para bootstrap | documented | 11 |
| 2 | Capabilities de menor privilégio | documented | 11 |
| 3 | JWT: assinatura, expiração, audience | documented | 10 |
| 4 | Record access para usuário final | documented | 10 |
| 5 | Permissões de tabela | documented | 11 |
| 6 | Permissões de campo | documented | 11 |
| 7 | Queries parametrizadas | documented | 03 |
| 8 | Tipos e assertions no schema | documented | 09 |
| 9 | TLS e exposição de rede | documented | 18 |
| 10 | Gestão de segredos e redaction | documented | 17 |
| 11 | Buckets e acesso a arquivos | documented | 09 |
| 12 | Audit logging | documented | 17 |
| 13 | Proteção de backup | documented | 18 |
| 14 | Isolamento multi-tenant | documented | 02 |
| 15 | Isolamento de contextos da Agent Memory | documented | 14 |
| 16 | Autenticação do MCP | documented | 15 |
| 17 | Sandbox de extensões e capabilities | documented | 19 |
| 18 | Prompt injection e exfiltração | documented | 13 |
| 19 | Mudanças de segurança no upgrade | documented | 00 |
| 20 | Supply chain e dependências | unverified | - |

### IA (20)

| # | Item | Status | Cap. |
|---|---|---|---|
| 1 | Schema de embeddings no mesmo record | documented | 12 |
| 2 | Modelo, revisão, dimensão e normalização | documented | 12 |
| 3 | Métrica de distância coerente com o embedding | documented | 12 |
| 4 | HNSW vs DiskANN | documented | 12 |
| 5 | KNN filtrado e over-fetch | documented | 12 |
| 6 | Reranking | documented | 13 |
| 7 | Hybrid search com RRF | documented | 13 |
| 8 | Graph RAG | documented | 13 |
| 9 | Chunking e proveniência | documented | 13 |
| 10 | Padrões de knowledge graph | documented | 13 |
| 11 | Categorias da Agent Memory | documented | 14 |
| 12 | Sessões e turnos | documented | 14 |
| 13 | Recall | documented | 14 |
| 14 | Ingest/judge | documented | 14 |
| 15 | Reflect | documented | 14 |
| 16 | Forget e supersessão | documented | 14 |
| 17 | Ferramentas MCP | documented | 14 |
| 18 | Integração com frameworks | documented | 15 |
| 19 | Modelo por estágio e custo | documented | 14 |
| 20 | Avaliação de recall/qualidade | unverified | 14 |

### Observabilidade (20)

| # | Item | Status | Cap. |
|---|---|---|---|
| 1 | Classes de erro e o que é retryable | documented | 17 |
| 2 | Política de retry com backoff | documented | 17 |
| 3 | Níveis de log | documented | 17 |
| 4 | Logs em JSON | documented | 17 |
| 5 | IDs de request/sessão | documented | 17 |
| 6 | Métricas de servidor | documented | 17 |
| 7 | Tracing/OTLP | documented | 17 |
| 8 | Slow query log | documented | 17 |
| 9 | Audit log | documented | 17 |
| 10 | Health check | documented | 18 |
| 11 | Verificação de backup | documented | 18 |
| 12 | Saúde de cluster/replicação | documented | 18 |
| 13 | Progresso de build de índice | unverified | - |
| 14 | Conflitos de transação | documented | 17 |
| 15 | Lag de live query/changefeed | documented | 17 |
| 16 | Dashboards | documented | 17 |
| 17 | Alertas e thresholds | documented | 17 |
| 18 | Redaction de PII/segredos | documented | 17 |
| 19 | Runbook operacional | documented | 18 |
| 20 | Export de evidência pós-incidente | documented | 17 |

## Perguntas de suficiência

Estas perguntas devem ser respondíveis sem abrir a documentação completa; se uma delas falhar,
o guia precisa de correção, não a pergunta.

1. Qual a diferença entre `UPDATE` e `UPSERT` em 4.x?
2. Quando um `ORDER BY` pode usar índice?
3. Como um filtro seletivo interage com KNN aproximado?
4. Que metadados acompanham um embedding para permitir re-embedding?
5. Como separar conhecimento autoritativo de experiência do usuário na Agent Memory?
6. Quando usar HNSW e quando usar DiskANN?
7. Qual a diferença entre permissão de tabela e capability?
8. Como um JWT chega às regras de permissão?
9. O que entra no slow query log e o que nunca deve entrar?
10. Qual o caminho de upgrade de um datastore 3.x para 4.x?

## Orçamento e limites

- 20 capítulos, 5 checklists de 20 itens, 344 samples byte-idênticos.
- Teto de conteúdo: um capítulo por assunto; tabelas de decisão em vez de repetição de prosa.
- `python3 verify.py` é a checagem mecânica: hashes, citações, intervalos e blocos de código.
- O guia não promete benchmarks, números de latência ou ganhos que o corpus não mede.
- Enterprise e Cloud aparecem só onde a documentação pública os descreve.

## Resumo de Pontos-Chave

- Sem `ORDER BY`, a ordem não é garantida em 4.x (`samples/doc-llms.txt:19`).
- `UPDATE` não cria registro; `UPSERT` cria (`samples/doc-llms.txt:21`).
- O upgrade 3.x → 4.x in-place exige `SURREAL_EXPERIMENTAL_UPGRADE_FROM_3X=true` e backup (`samples/doc-llms.txt:19`).
- RocksDB, IndexedDB e SurrealML foram removidos em 4.0 (`samples/doc-llms.txt:19`).
- Índice sem predicado real é custo de escrita; confirme com `EXPLAIN`.
- KNN aproximado devolve K antes do filtro; over-fetch é obrigatório em filtro seletivo.
- A fronteira de segurança é capability + permissão + token, não só uma delas.
- O caminho mínimo termina em export/import testado, não em "funciona na minha máquina".
