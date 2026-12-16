# 13 - IA: RAG, hybrid search e grafos

Sistema fixado: SurrealDB 4.0.2. O snapshot descreve a série 4.x e anuncia 4.1.0
(`samples/doc-llms.txt:17`); comportamento marcado como 4.1 é sinalizado `[não verificado]` contra
o binário 4.0.2.

## O que muda com RAG

Um chamado simples ao LLM responde só da memória paramétrica. RAG adiciona um plano de
conhecimento: documentos são divididos em chunks, cada chunk recebe uma embedding de um modelo
escolhido, e na hora da pergunta os chunks mais relevantes são recuperados antes (ou enquanto) o
LLM escreve a resposta (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:13`).

SurrealDB serve de armazenamento e recuperação: texto do chunk, metadados, regras de acesso e
embeddings ficam no mesmo banco e são consultados com SurrealQL
(`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:9`).

```mermaid
flowchart LR
	I[Ingest] --> C[Chunk]
	C --> E[Embed]
	E --> X["Index: vetorial + full-text"]
	Q[Pergunta] --> QE[Embed da pergunta]
	QE --> R[Retrieve KNN + @1@]
	X --> R
	R --> F[Fusão RRF/linear]
	F --> RR[Reranker opcional]
	RR --> G[LLM gera com citações]
```

## Estágios do pipeline

1. **Ingest**: carregar fontes (arquivos, páginas, tickets, exportações)
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:17`).
2. **Chunk**: dividir com limites estáveis (títulos, parágrafos, limite de tokens) e overlap opcional
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:18`).
3. **Embed**: chamar API ou modelo local e gravar o vetor junto ao chunk
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:19`).
4. **Index**: índice vetorial (ex.: HNSW) e opcionalmente full-text no texto do chunk
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:20`).
5. **Retrieve**: embedar a pergunta (de preferência com o mesmo modelo/família do corpus), rodar
   similaridade, opcionalmente fundir com resultado lexical
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:21`).
6. **Generate**: passar os top chunks como contexto, instruindo a citar ou a ficar dentro do contexto
   (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:22`).

## Chunking: decisão e trade-off

Não existe tamanho ótimo único: chunks menores aumentam a precisão mas perdem contexto ao redor;
chunks maiores dão contexto mas diluem a embedding. Muitos times guardam título, caminho de
títulos ou resumo para melhorar a recuperação sem inflar o corpo embedado
(`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:33`).

Estratégias catalogadas (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:526-530`):

| Estratégia | Como corta | Quando usar |
|---|---|---|
| Token limit | Tamanho fixo que cabe na janela do modelo (comumente 512 a 8k tokens) | Garantia de que o chunk cabe no modelo (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:526`) |
| Recursiva | Hierarquia de separadores `["\n\n", "\n", " ", ""]` | Melhor ponto de corte sem regra de domínio (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:527`) |
| Semântica | Corta quando o tópico muda | Conversas longas; mais caro (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:528`) |
| Estrutural | Usa formatação (Markdown, HTML, código) | Documentos já estruturados (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:529`) |
| Custom | Regra do domínio (ex.: silêncio entre mensagens) | Quando há sinal barato e específico (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:530`) |

Comece pela estratégia simples e barata, avalie, e só então parta para a mais cara; overlap entre chunks é prática comum nas estratégias simples
(`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:533-535`).
Um exemplo de configuração real de extração usa `ChunkingConfig(max_chars=1000, max_overlap=100)`
(`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:487`).

**Chunks duplicados.** Hash do texto do chunk como ID evita re-embedar o que já existe
(`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:501`):

```python
hash = hashlib.md5(chunk_text.encode("utf-8")).hexdigest()
chunk_id = RecordID(Tables.chunk.value, hash)

# skip if it already exists
if db.exists(chunk_id):
    continue
```
`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:504-509`

Com ID determinístico, overlap entre chunks ainda gera textos distintos (portanto IDs distintos); o
hash remove duplicatas exatas, não quase-duplicatas `[INFERENCE]`. O padrão de "pular se já existe"
também aparece no tutorial de agente, que consulta o registro antes de gerar embeddings
(`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:240-244`).

## Proveniência e citações

Para citações, persista metadados suficientes para mapear o chunk de volta à fonte legível
(página, âncora, ticket id). O LLM só deve "ver" o que foi recuperado; proveniência clara reduz
referências alucinadas (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:35`).

Padrão concreto: o ID do registro pode ser derivado da URL da seção, e a URL é gravada ao lado do
conteúdo (`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:224-225`,
`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:270-277`). O retorno do tool de
retrieval reexpõe `# título`, `Documentation URL` e conteúdo para o modelo citar
(`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:195-197`).

```surql
-- adaptado: schema de proveniência inspirado em samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:35
DEFINE TABLE chunk SCHEMAFULL;
DEFINE FIELD text         ON chunk TYPE string;
DEFINE FIELD source_url   ON chunk TYPE string;
DEFINE FIELD heading_path ON chunk TYPE array<string>;
DEFINE FIELD page         ON chunk TYPE option<int>;
DEFINE FIELD content_hash ON chunk TYPE string;
DEFINE FIELD embedding    ON chunk TYPE array<float>;
```

## Busca lexica vs vetorial

Full-text (FTS) indexa documentos com um índice que usa analisador, tokenizers e filtros
(`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:13`). Ela acerta termos exatos mas
erra o sentido: a busca por "lead" traz também o texto em que "lead" significa liderar
(`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:41-43`). A busca vetorial compara
significado e distingue o metal do verbo (`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:45`).

O BM25 pondera cada termo pelo IDF, calculado como `ln(1 + (N - n + 0.5) / (n + 0.5))`, com `N`
documentos indexados e `n` contendo o termo; o peso é sempre positivo, e termos raros pesam mais
(`samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:209`).

Escolha por tipo de pergunta (modele o mesmo raciocínio para SurrealQL puro), conforme a tabela do Agent Memory:

| Padrão de pergunta | Modo recomendado |
|---|---|
| Pergunta natural geral | `hybrid` |
| Código de produto, número de modelo, frase exata | `bm25` |
| Paráfrase, sinônimos | `vector` |
| Raciocínio multi-hop com contexto de grafo | `hybrid_graph` |
| Alta recall (acadêmico, jurídico) | `hybrid` + reranker |

`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:249-255`

## Fusão híbrida: RRF e linear

### Montando as duas listas

```surql
DEFINE ANALYZER liquid_analyzer TOKENIZERS blank, class, camel, punct FILTERS snowball(english);
DEFINE INDEX liquid_content ON liquids FIELDS content FULLTEXT ANALYZER liquid_analyzer BM25;
DEFINE INDEX liquid_embedding ON liquids FIELDS embedding HNSW DIMENSION 3 DIST COSINE;

LET $qvec = [0.85, 0.05, 0.35];
LET $vs = SELECT id FROM liquids WHERE embedding <|3,100|> $qvec;
LET $ft = SELECT id, search::score(1) AS score FROM liquids
	WHERE content @1@ 'lead' ORDER BY score DESC LIMIT 2;
```
`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:165-177`

Cada lista deve vir **pré-ordenada**, da mais relevante para a menos
(`samples/doc-reference-query-language-functions-database-functions-search.mdx:272`).

### RRF

```surql
SELECT id, rrf_score FROM search::rrf([$vs, $ft], 3, 60);
```
`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:180`

`search::rrf($lists, $limit, $k?)` soma `1/(k + rank)` por lista em que o registro aparece, ordena
por `rrf_score` desc e trunca em `limit`; `k` é 60 por padrão
(`samples/doc-reference-query-language-functions-database-functions-search.mdx:471-492`).

A razão de `k = 60`: a constante ameniza o impacto de posições altas de sistemas outliers, mantendo a
importância das posições altas sem fazer a das baixas sumir como numa exponencial
(`samples/doc-reference-query-language-functions-database-functions-search.mdx:481-483`).

Na ilustração do guide: água do mar fica em 1º (`1/61` vetorial + `1/61` texto), tap water em 2º
(`1/63` vetorial + `1/62` texto) e sewage em 3º (`1/62` só vetorial) —
`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:191`. RRF usa **só a posição** e
recompensa consenso entre listas.

### Linear ponderado

Quando uma lista é mais confiável, `search::linear()` combina os scores com um peso por lista
(`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:195`):

```surql
-- Weight the vector list twice as much as the full-text list
SELECT id, linear_score FROM search::linear([$vs, $ft], [2, 1], 3, 'minmax');
```
`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:245`

Detalhes que importam (`samples/doc-reference-query-language-functions-database-functions-search.mdx:278-288`):

- Extrai score por prioridade: campo `distance` (convertido por `1/(1+distance)`), depois
  `ft_score`, depois `score`, e por fim fallback por rank `1/(1+rank)`.
- Normaliza por `minmax` `(s-min)/(max-min)` ou `zscore` `(s-mean)/std`.
- Sem campo de score na lista vetorial, ela é pontuada por rank
  (`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:256`).
- Saída têm `linear_score` somado aos campos originais; ordem é por `linear_score` desc
  (`samples/doc-reference-query-language-functions-database-functions-search.mdx:288-291`).

Resultado do exemplo: `sewage` (`0.5`) passa `tap` (`0`) porque o peso 2 na lista vetorial domina a
única correspondência lexical de tap (`samples/doc-learn-data-models-vector-search-hybrid-search.mdx:195`).

Decisão entre as duas:

| Critério | RRF | Linear |
|---|---|---|
| Escalas incompatíveis entre listas | Melhor: ignora score | Ruim sem normalização |
| Uma fonte claramente mais confiável | Não expressa peso | Peso explícito por lista |
| Poucos dados / listas curtas | Mais estável | Peso pode ampliar ruído `[INFERENCE]` |
| Fonte | `samples/doc-reference-query-language-functions-database-functions-search.mdx:487` | `samples/doc-reference-query-language-functions-database-functions-search.mdx:284-285` |

## RAG sobre grafo (Graph RAG)

Um grafo de conhecimento modela o domínio como entidades ligadas por relações tipadas
(`samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:10-14`). Em SurrealDB, nós são
registros e arestas são relações criadas com `RELATE`; arestas são registros de primeira classe,
portanto aceitam metadados (`samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:24-27`).

```surql
DEFINE TABLE works_at SCHEMAFULL
  TYPE RELATION
  FROM person
  TO organisation;
DEFINE FIELD role ON works_at TYPE string;

RELATE person:alice->works_at->organisation:acme
  SET role = "Engineer", started_at = time::now();
```
`samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:55-58`,
`samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:74-76`

### Busca multi-hop determinística

A força do grafo é recuperar de forma determinística o que o LLM só aproximaria. "Resuma as
avaliações do produto mais vendido do mês" vira um caminho:

```surql
LET $best = (
    SELECT id, count(<-product_in_order) AS count
    FROM ONLY product
    ORDER BY count DESC
    LIMIT 1
).id;

SELECT *, $best AS product
FROM review
WHERE $best IN ->review_for_product->product;
```
`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:152-162`

### Combinação vetor + grafo

A recomendação do tutorial não é escolher: mantenha o vector store e adicione relações de grafo
quando o store é grande demais ou tem vizinhanças densas (muitos chunks sobre o mesmo assunto,
causando distração/clash de contexto), ou para recortar o espaço vetorial relacionando chunks a
domínios (categoria, linha de produto, versão de firmware)
(`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:385-389`).

```surql
-- adaptado: ideia de "vizinhos de $vector E conectados a um escopo de grafo", ver samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:389
SELECT id, text, vector::distance::knn() AS dist
FROM chunk
WHERE embedding <|10,100|> $qvec
  AND ->part_of->document->about->topic CONTAINS topic:dragons
ORDER BY dist;
```

Quando o grafo **não** compensa: um caso de suporte com FAQs e chats de troubleshooting provavelmente é atendido por um vector store simples; só considere grafo se o store for grande ou as vizinhanças muito densas
(`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:379-387`).

### ETL: extração, transformação e carga

1. **Extração**: parsing → chunking → embedding → extração de entidades e relações
   (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:399-415`).
2. **Transformação**: deduplicar e alinhar ontologia (ex.: `Arnold` = `Schwarzenegger`) e enriquecer
   com inferência; cuidado, inferência pode gastar tokens à toa e introduzir inexatidão
   (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:421-422`).
3. **Carga**: inserir nós (embedados quando a tabela tem índice vetorial) e `RELATE` das arestas
   (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:656-669`).

```surql
-- adaptado: triplet "chunk -> PART_OF -> document" e "keyword -> MENTIONED_IN -> chunk"
RELATE chunk:abc->part_of->document:xyz;
RELATE keyword:rust->mentioned_in->chunk:abc;
```

### Recuperação multi-hop sem profundidade fixa

Para navegar o grafo a qualquer profundidade, use caminhos recursivos com `collect`
(`samples/doc-learn-data-models-graph-recursive-traversals.mdx:336`):

```surql
-- Every ancestor of a node, nearest first
node:a1x.{..+collect}(->child_of->node);
//- [node:a1, node:a, node:root]
```
`samples/doc-learn-data-models-graph-recursive-traversals.mdx:335-337`

E para devolver a subárvore aninhada, `.@` repete a estrutura em cada nível
(`samples/doc-learn-data-models-graph-recursive-traversals.mdx:345`):

```surql
node:a.{..}.{ id, children: <-child_of<-node.@ };
```
`samples/doc-learn-data-models-graph-recursive-traversals.mdx:372`

Atenção: um caminho por registro compartilhado retorna o mesmo registro uma vez por rota; agrupar e
contar mede quantas conexões são compartilhadas
(`samples/doc-learn-data-models-graph-graph-traversal.mdx:1083`). Um ciclo sem limite é
perigoso; prefira ranges limitados quando o grafo tem ciclos
(`samples/doc-learn-data-models-graph-recursive-traversals.mdx:509`).

## Reranking e refinamento na aplicação

Reranking (um segundo modelo que pontua os top-k candidatos) é normalmente feito na camada da
aplicação; o SurrealDB fornece eficientemente o conjunto de candidatos
(`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:29`). O reranker
cross-encoder é mais preciso porém bem mais lento que a similaridade bi-encoder, e só funciona se a
implantação tiver um reranker habilitado
(`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:218-222`).

Padrão operacional: recuperar `k` grande (ex.: 20), reranquear, cortar para os 5-10 enviados ao LLM
`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:225-231`.

## Operação e qualidade

- **Modelo muda → re-embedar ou versionar**; planeje migração antes de trocar dimensão ou métrica (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:39`).
- **Staleness**: atualizou a fonte, substitua/invalide os chunks para não citar texto obsoleto (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:40`).
- **Avaliação**: acompanhe hit rate de recuperação, thumbs up/down, ou benchmarks offline com perguntas rotuladas (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:41`).
- **Filtros de metadados** antes do scoring não alteram o ranking do que passa (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:245`).
- **HyDE** e **decomposição** melhoram recall mas custam chamadas LLM por consulta (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:198`, `samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:216`).

Exemplo end-to-end de agente com RAG: o tool `retrieve` embeda a consulta, roda KNN `<|8, 40|>` com `vector::distance::knn()` e devolve título e URL ao modelo
(`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:183-197`), sobre um índice HNSW `DIMENSION 1536 DIST COSINE TYPE F32`
(`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:339-343`).

## Resumo de Pontos-Chave

- RAG = chunks + embeddings + recuperação antes da geração; o banco guarda texto, metadados, regras de acesso e vetores juntos (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:9-13`).
- Não há tamanho de chunk ótimo: menor ganha precisão, maior ganha contexto e dilui a embedding (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:33`).
- Proveniência (URL, âncora, ticket) reduz citações alucinadas porque o modelo só vê o que foi recuperado (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:35`).
- Hash do chunk como ID evita re-embedar duplicatas (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:501-509`).
- RRF usa só posições, `score = Σ 1/(k + rank)`, `k` padrão 60 (`samples/doc-reference-query-language-functions-database-functions-search.mdx:487`, `samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:44`).
- `search::linear` pesa listas e exige normalização (`minmax`/`zscore`) porque as escalas diferem (`samples/doc-reference-query-language-functions-database-functions-search.mdx:284-285`).
- Graph RAG acrescenta relações tipadas para recortar o espaço vetorial e permitir recuperação determinística multi-hop (`samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:389`, `samples/doc-learn-tutorials-walkthroughs-how-to-build-a-knowledge-graph-for-ai.mdx:162`).
- Trocar modelo de embedding exige re-embedding ou uma dimensão de versão (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:39`).
