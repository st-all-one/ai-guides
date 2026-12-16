# 12 - IA: vector search e embeddings

Sistema fixado: SurrealDB 4.0.2. O snapshot de documentação descreve a série 4.x e anuncia 4.1.0
(`samples/doc-llms.txt:17`); tudo que o snapshot marca como 4.1 é sinalizado `[não verificado]`
contra o binário 4.0.2.

## Onde vetores vivem na arquitetura

SurrealDB não é um banco vetorial dedicado: embeddings, documentos e relações de grafo ficam na
mesma engine, com uma única fonte de verdade, em vez de um banco vetorial, um de documentos e um
de grafos separados (`samples/doc-learn-data-models-vector-search-overview.mdx:17`). Busca vetorial
substitui ou acompanha a busca full-text (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:15`).

O papel do banco é **armazenar e indexar** vetores, não gerá-los: as embeddings são produzidas
**fora** do SurrealDB pelo modelo escolhido, via API ou local
(`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:9`). E isso vale também para
a API antiga de modelos embutidos: SurrealML (`DEFINE MODEL`, `ml::`) foi **removido** no salto
3.x → 4.0 (`samples/doc-llms.txt:19`). Em 4.x o caminho é `vector::` + índices HNSW/DISKANN.

```mermaid
flowchart LR
	Doc[Documento] --> Chunk[Chunk]
	Chunk --> Model[Modelo de embedding externo]
	Model --> Field["campo array<float>"]
	Field --> Idx[HNSW / DISKANN]
	Q[Query do usuário] --> Model
	Model --> KNN["<|K, EF|>"]
	Idx --> KNN
	KNN --> LLM[LLM / resposta]
```

## Armazenamento de embeddings

O embedding é apenas um campo do registro, tipicamente `array<float>`, ao lado do texto de
origem (`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:11`):

```surql
CREATE Document:1 CONTENT {
   items: [
    {
      content: "apple",
      embedding: [0.00995, -0.02680, -0.01881, -0.08697]
    }
  ]
};
```
`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:20-27`

Regras concretas:

- Não há limite rígido de comprimento; embeddings maiores custam mais processamento e podem
  afetar tempo de consulta conforme o hardware
  (`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:30`).
- Um vetor do modelo pode ser truncado para qualquer comprimento, se a precisão continuar
  aceitável para o caso de uso (`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:32`).
- O schema típico declara o campo como `array<float>`
  (`samples/doc-learn-tutorials-walkthroughs-build-an-ai-agent.mdx:337`).
- O `TYPE` do índice define o armazenamento; o padrão é `F32`
  (`samples/doc-reference-query-language-statements-define-indexes.mdx:1673`).

> **Nunca use `TYPE` inteiro para embeddings.** Um `TYPE` inteiro trunca cada componente em vez de
> quantizar: uma embedding normalizada (componentes entre -1 e 1) vira tudo zero e o resultado KNN
> fica arbitrário. Use `F32` ou `F16`
> (`samples/doc-reference-query-language-statements-define-indexes.mdx:1676`).

## Índices vetoriais: HNSW, DISKANN ou força bruta

Sem índice, o KNN é força bruta: compara o vetor de consulta com **todos** os vetores
(`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:11`). Ela garante o vizinho exato
pela métrica escolhida e serve como referência para medir HNSW/DiskANN
(`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:16-17`), mas é computacionalmente
cara em bases grandes (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:19`).

Com índice, a busca é aproximada e pode perder alguns vetores
(`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:21-23`).

| Situação | Escolha | Motivo | Fonte |
|---|---|---|---|
| Base pequena, poucos vetores de consulta | Força bruta | O custo de construir/manter índice supera o ganho | `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:15` |
| Resultado exato obrigatório | Força bruta | Compara todos os vetores | `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:16` |
| Benchmark de um índice | Força bruta | Serve de referência para HNSW/DiskANN | `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:17` |
| Grafo cabe em RAM com folga para o cache de vetores | HNSW | Menor latência quando o grafo está carregado | `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:31` |
| Corpus muito maior que a RAM | DISKANN | Grafo e vetores no key-value store, cache limitado | `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:32` |
| Plataforma 32-bit (x86 ou Arm) | HNSW | DISKANN não existe nesses builds | `samples/doc-reference-query-language-statements-define-indexes.mdx:1776` |

Ambos são índices de grafo de proximidade e usam as **mesmas formas** do operador KNN `<|K, …|>`;
o otimizador escolhe o índice quando distância e tipos batem
(`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:34`). Trocar HNSW por DISKANN
não muda a consulta (`samples/doc-reference-query-language-statements-define-indexes.mdx:1817`).

### HNSW

```surql
DEFINE INDEX hnsw_idx ON pts FIELDS point HNSW DIMENSION 4;
```
`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:73`

| Parâmetro | Padrão | Opções | Efeito |
|---|---|---|---|
| `DIMENSION` | obrigatório | — | Tamanho do vetor (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:46`) |
| `DIST` | `EUCLIDEAN` | `EUCLIDEAN`, `COSINE`, `MANHATTAN` | Função de distância (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:47`) |
| `TYPE` | `F32` | `F64, F32, I64, I32, I16` na cheat sheet | Tipo de armazenamento (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:48`) |
| `EFC` | `150` | — | EF de construção (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:49`) |
| `M` | `12` | — | Máx. de conexões por elemento nas camadas superiores (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:50`) |
| `M0` | `24` | — | Máx. de conexões na camada mais baixa (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:51`) |
| `LM` | `0.40242960438184466f` | — | Multiplicador de geração de nível, calculado automaticamente (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:52`) |
| `EXTEND_CANDIDATES` | off | flag | Considera vizinhos de cada candidato (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:53`) |
| `KEEP_PRUNED_CONNECTIONS` | off | flag | Repreenche links com candidatos descartados (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:54`) |

O grafo é em camadas: todo vetor está na camada 0, e cada camada superior tem uma amostra menor
com links mais longos. A busca entra no topo, desce camada a camada e, na camada 0, guarda os `EF`
nós mais próximos e devolve os `K` melhores (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:56`).

Ajuste prático:

- `M` maior → mais precisão, mais memória e tempo de construção
  (`samples/doc-reference-query-language-statements-define-indexes.mdx:1709-1710`).
- `EFC` maior → construção mais minuciosa, melhor qualidade, mais tempo
  (`samples/doc-reference-query-language-statements-define-indexes.mdx:1712-1713`).
- `M0` costuma ser 2×`M` para melhorar a camada base ao custo de memória
  (`samples/doc-reference-query-language-statements-define-indexes.mdx:1715-1716`).
- Só `TYPE`, `M` e `EFC` são fornecidos pelo usuário; `M0` e `LM` são calculados
  (`samples/doc-reference-query-language-statements-define-indexes.mdx:1757`). A documentação
  recomenda **não** definir `LM` manualmente
  (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:82-84`).

**Custo de memória.** O grafo HNSW fica em memória e **não** é limitado pelo cache; o cache
(`SURREAL_HNSW_CACHE_SIZE`) cobre só os vetores e é um orçamento único compartilhado por todos os
índices HNSW do processo (`samples/doc-reference-query-language-statements-define-indexes.mdx:1765-1767`).
Se o grafo inteiro não cabe na RAM, o índice indicado é DISKANN
(`samples/doc-reference-query-language-statements-define-indexes.mdx:1767`).

### DISKANN

```surql
DEFINE INDEX diskann_idx
  ON pts FIELDS point DISKANN DIMENSION 4 DIST COSINE TYPE F32;
```
`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:106-107`

| Cláusula | Padrão | Notas |
|---|---|---|
| `DIST` | `EUCLIDEAN` | Só `EUCLIDEAN`, `COSINE`, `INNER_PRODUCT`, `COSINE_NORMALIZED` (`samples/doc-reference-query-language-statements-define-indexes.mdx:1797`) |
| `TYPE` | `F32` | `F32`, `F16`, `I8`, `U8`; `COSINE_NORMALIZED` exige `F32`/`F16` (`samples/doc-reference-query-language-statements-define-indexes.mdx:1798`) |
| `DEGREE` | `64` | Grau máximo alvo (> 0) (`samples/doc-reference-query-language-statements-define-indexes.mdx:1799`) |
| `L_BUILD` | `100` | Tamanho da lista de construção (> 0) (`samples/doc-reference-query-language-statements-define-indexes.mdx:1800`) |
| `ALPHA` | `1.2` | Parâmetro de poda do DiskANN (`samples/doc-reference-query-language-statements-define-indexes.mdx:1801`) |
| `HASHED_VECTOR` | off | Chaves de vetor-documento estabilizadas por hash (`samples/doc-reference-query-language-statements-define-indexes.mdx:1802`) |

O grafo, as listas de adjacência e os vetores em precisão completa ficam no key-value store; só um
cache limitado fica em memória, então a RAM residente é limitada pelo cache, não pelo dataset
(`samples/doc-reference-query-language-statements-define-indexes.mdx:1809`). O cache é único e
compartilhado entre todos os índices DISKANN, ajustável por `SURREAL_DISKANN_CACHE_SIZE`
(`samples/doc-reference-query-language-statements-define-indexes.mdx:1813`).

Em 4.0, um índice DISKANN `F32`/`F16` mantém também um código de 8 bits por vetor (um byte por
dimensão) para comparar candidatos antes de ranquear pelos vetores completos; `SURREAL_DISKANN_QUANTIZED_SEARCH=false`
desliga isso (`samples/doc-reference-query-language-statements-define-indexes.mdx:1811`).

## Sintaxe KNN

```surql
LET $vector = [2,3,4,5];
SELECT
    id,
    vector::distance::knn() as dist  -- distance from $vector
FROM pts
WHERE point
    <|2,40|>  -- return the 2 nearest, searching 40 candidates
    $vector;
```
`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:131-142`

Regras:

- `<|K, N|>` é a forma aproximada: `K` resultados, `N` é o esforço (amplitude de busca no grafo).
- `<|K|>` sozinho é **recusado**; dê um esforço ou uma distância. A forma com esforço exige índice
  HNSW ou DISKANN no campo, senão falha com erro
  (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:211`).
  O quickstart Python mostra `<|{k}|>` sem esforço
  (`samples/doc-integrate-integrations-embeddings-providers-python-quickstart.mdx:208`) — trate como
  exemplo desatualizado e sempre passe `K` + esforço/distância.
- `vector::distance::knn()` reutiliza a distância já calculada pela consulta, sem recomputar
  (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:667`).
- Com distância explícita `<|2,EUCLIDEAN|>`, o índice só é usado se a métrica bater com o `DIST` do
  índice; caso contrário é força bruta
  (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:40`,
  `samples/doc-reference-query-language-statements-define-indexes.mdx:1805`). A tabela guia lista as
  formas de distância como força bruta
  (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:174-206`): use
  `EXPLAIN FULL` como árbitro (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:225`).
- `ORDER BY vector::distance::<métrica>(campo, $vec) LIMIT K` também é respondido pelo índice quando
  a função casa com o `DIST` definido
  (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:215`).

## Filtragem combinada com busca vetorial

Quando o campo vetorial está indexado, a condição do `WHERE` **não** é aplicada depois de juntar os vizinhos: ela é avaliada **durante** a busca aproximada, e candidatos que falham são descartados sem ocupar as `K` vagas (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:177-180`). Isso mantém até `K` resultados que satisfazem a condição (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:179`).

O filtro é aplicado de duas formas (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:186-189`):

| Forma | Quando | Efeito |
|---|---|---|
| Checado por candidato | Campo filtrado sem índice próprio | Lê cada candidato visitado e testa a condição (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:188`) |
| Pré-filtrado por índice | Outro índice identifica exatamente os registros da condição | Lê o índice em allow-list e admite só esses registros (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:189`) |

Com allow-list, o `EXPLAIN ANALYZE` mostra `prefilter_tier`, escolhido pela seletividade:

| `prefilter_tier` | Registros na allow-list | O que a busca faz |
|---|---|---|
| `exact` | até 2.000 | Calcula a distância de cada permitido sem o índice vetorial — resultado exato |
| `graph` | até 100.000 | Busca no índice admitindo só permitidos, com `ef` multiplicado por 4 (máx. 1.024) |
| `graph_unboosted` | mais de 100.000 | Igual, mas com o `ef` da consulta |
| `fallback` | não construído | Orçamento do índice estourado; volta a checar cada candidato |

`samples/doc-learn-data-models-vector-search-similarity-search.mdx:259-264`

Consequência prática: **filtro muito seletivo aproxima a busca de exata; filtro pouco seletivo não acelera nada** e o `ef` efetivo decide a qualidade. Os limites vêm de `SURREAL_KNN_PREFILTER_EXACT_THRESHOLD`, `SURREAL_KNN_PREFILTER_EF_BOOST*` e podem ser desligados com `SURREAL_KNN_PREFILTER_ENABLED=false` (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:266`).

Só qualificam para a allow-list igualdade/faixa (ou `OR` delas) em campo com índice que nunca guardou array, e `@@` full-text com índice full-text; `NOT` e outras condições continuam sendo checadas por candidato (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:219-222`).

**Filtrar depois** é outra intenção: busca os `K` mais próximos primeiro e só então filtra, podendo devolver menos de `K` (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:380`):

```surql
SELECT id, flag FROM (
  SELECT id, flag FROM actor WHERE embedding <|2,40|> $person_embedding
) WHERE flag = true;
```
`samples/doc-learn-data-models-vector-search-similarity-search.mdx:395-397`

Com condição espacial na mesma cláusula, o índice `SPATIAL` primeiro acha os registros dentro da área e o vetor ranqueia só esses: são os `k` mais próximos **dentro** da área, não os `k` globais filtrados (`samples/doc-reference-query-language-statements-define-indexes.mdx:1584`).

## Métricas, normalização e funções

`vector::` cobre álgebra, distâncias e similaridades
(`samples/doc-reference-query-language-functions-database-functions-vector.mdx:9`).

| Necessidade | Função | Observação |
|---|---|---|
| Normalizar para vetor unitário | `vector::normalize(v)` | Vetor zero (`[]`) retorna erro (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:324`) |
| Comparar direção | `vector::similarity::cosine` | Independe de magnitude |
| Distância de cosseno | `vector::distance::cosine` | `1 - similaridade` (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:584`) |
| Distância L2 / L1 | `vector::distance::euclidean` / `::manhattan` | Métricas aceitas por índice |
| Família parametrizada | `vector::distance::minkowski(a, b, p)` | `p=1` Manhattan, `2` Euclidiana, `∞` Chebyshev |
| Correlação entre escalas | `vector::similarity::pearson` / `::spearman` | Pearson exige dimensão ≥ 2 e variância não nula (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:882`) |
| Overlap ponderado | `vector::similarity::jaccard` | Desde 4.0 exige mesma dimensão (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:847`) |

`vector::distance::cosine` é exatamente a distância de um índice `DIST COSINE`, então
`ORDER BY vector::distance::cosine(field, $v) LIMIT k` pode ser respondido pelo índice
(`samples/doc-reference-query-language-functions-database-functions-vector.mdx:607`).

**Normalização.** Para `COSINE`, normalizar antes é opcional (o cosseno descarta magnitude), mas
`COSINE_NORMALIZED` no DISKANN pressupõe vetores já normalizados e exige `F32`/`F16`
(`samples/doc-reference-query-language-statements-define-indexes.mdx:1798`). Códigos binários
(`QUANTIZER BINARY`, 4.1) só fazem sentido em embeddings centrados em zero, como os normalizados
(`samples/doc-reference-query-language-statements-define-indexes.mdx:1856`).

## Dimensão: onde o descasamento aparece

`DIMENSION` é dimensão do vetor armazenado (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:46`).
O índice **deve** usar a mesma dimensão que o modelo produz
(`samples/doc-integrate-integrations-embeddings-providers-openai.mdx:101`,
`samples/doc-integrate-integrations-embeddings-providers-openai.mdx:223`), e o comentário do
exemplo FastEmbed repete o aviso (`samples/doc-integrate-integrations-embeddings-providers-fastembed.mdx:146-149`).

| Ponto | Comportamento |
|---|---|
| Índice vs. valor | Dimensão do índice deve casar com o comprimento do vetor gravado (`samples/doc-integrate-integrations-embeddings-providers-openai.mdx:223`) |
| Truncar embedding | Permitido se a precisão continuar aceitável; ajuste `DIMENSION` junto (`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:32`) |
| `vector::angle` | Exige mesma dimensão e magnitude não nula (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:156`) |
| `vector::sum` escalar | Dimensões diferentes retornam erro; na forma agregada retornam `NULL` (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:415`) |
| `vector::distance::mahalanobis` | Matriz de covariância quadrada, simétrica positivo-definida; mismatch retorna erro (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:779`) |
| `vector::similarity::jaccard` / `pearson` | Exigem mesma dimensão (`samples/doc-reference-query-language-functions-database-functions-vector.mdx:847`, `samples/doc-reference-query-language-functions-database-functions-vector.mdx:882`) |
| `ORDER BY` por distância | Se algum registro tem o campo `NONE`/`NULL`, o índice deixa de responder (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:374`) |

## Re-embedding, modelo e versão

Mudar o modelo de embedding normalmente exige re-embedar o corpus **ou** manter uma dimensão de
versão; planeje a migração antes de trocar dimensões ou métrica de distância
(`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:39`). Indexar por
versão evita misturar vetores incompatíveis numa mesma busca.

```surql
-- adaptado: semântica de samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:39-40
DEFINE TABLE chunk SCHEMAFULL;
DEFINE FIELD text        ON chunk TYPE string;
DEFINE FIELD source      ON chunk TYPE record<document>;
DEFINE FIELD model       ON chunk TYPE string;   -- ex.: 'text-embedding-3-small'
DEFINE FIELD dim         ON chunk TYPE int;      -- 1536, 1024, 384...
DEFINE FIELD embedding   ON chunk TYPE array<float>;

-- Um índice por modelo/dimensão ativa, com nome que carrega a versão.
DEFINE INDEX chunk_emb_v1 ON chunk FIELDS embedding
    HNSW DIMENSION 1536 DIST COSINE TYPE F32;

-- Consulta sempre restrita à versão corrente.
LET $q = [/* vetor do mesmo modelo */];
SELECT id, text, vector::distance::knn() AS dist
FROM chunk
WHERE model = 'text-embedding-3-small' AND embedding <|10,100|> $q
ORDER BY dist;
```

Pontos de operação:

- **Staleness:** quando a fonte muda, substitua ou invalide os chunks afetados para não citar texto obsoleto (`samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:40`).
- **Custo de migração:** re-embedar é caro; manter duas colunas (ou dois índices) permite busca durante a transição e comparação de qualidade `[INFERENCE]`.
- **Métrica mudou:** reconstrua o índice (`REBUILD INDEX`), como nos casos de `JACCARD`/`PEARSON` e de índices antigos (`samples/doc-reference-query-language-statements-define-indexes.mdx:1759`).

## Operação e armadilhas

| Sintoma / situação | Causa | Ação |
|---|---|---|
| Busca lenta logo após grande insert | Registros novos ficam separados até o merge em background; `INFO FOR INDEX` mostra `building.compacting` | Aguardar; resultados permanecem corretos (`samples/doc-reference-query-language-statements-define-indexes.mdx:1650`) |
| Faltam resultados com vetores repetidos | Bug de 3.0.0–3.3.1 com mais de 9 vetores idênticos | `REBUILD INDEX` após upgrade (`samples/doc-reference-query-language-statements-define-indexes.mdx:1653`) |
| Menos de `k` resultados com permissão `SELECT` restritiva | Comportamento anterior a 3.3.1 | Usar 3.3.1+; permissão é aplicada durante a busca (`samples/doc-reference-query-language-statements-define-indexes.mdx:1656`) |
| Indexação atrasa ingestão paralela | Atualização de índice é síncrona | Balancear leitura × escrita (`samples/doc-reference-query-language-statements-define-indexes.mdx:2244`) |
| Índice não usado | Distância/tipo não batem ou campo nulo | Conferir com `EXPLAIN FULL` (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:225`) |
| Query dentro de transação que definiu o índice | Em 4.0 a query não usa o índice recém-definido | Definir `CONCURRENTLY` ou commitar antes (`samples/doc-reference-query-language-statements-define-indexes.mdx:2166`) |

**Over-fetching.** Como a busca aproximada pode perder vizinhos, aumentar `K` e depois cortar no cliente é o padrão para compensar o erro do grafo `[INFERENCE]`; já o esforço `EF` controla o custo por consulta, não o número devolvido (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:211`). Não há números de benchmark publicados aqui: a documentação só afirma que HNSW tem menor latência com o grafo em RAM (`samples/doc-reference-query-language-statements-define-indexes.mdx:1817`), então qualquer comparação de recall×latência deve ser medida no seu corpus.

## Resumo de Pontos-Chave

- Embeddings são geradas fora do banco; SurrealDB armazena arrays e os indexa (`samples/doc-learn-data-models-vector-search-embedding-pipelines.mdx:9`).
- `DEFINE MODEL`/`ml::` (SurrealML) foi removido em 4.0; o caminho atual é `vector::` + HNSW/DISKANN (`samples/doc-llms.txt:19`).
- Força bruta é exata e boa para bases pequenas; HNSW é para o grafo caber em RAM; DISKANN é para corpus maior que a memória (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:15-17`, `samples/doc-learn-data-models-vector-search-vector-indexes.mdx:31-32`).
- `<|K|>` sozinho é recusado; `<|K, EF|>` exige índice vetorial, e `vector::distance::knn()` evita recomputar a distância (`samples/doc-learn-data-models-vector-search-vector-indexes.mdx:211`, `samples/doc-reference-query-language-functions-database-functions-vector.mdx:667`).
- O filtro do `WHERE` roda durante a busca; allow-lists são classificadas em `exact`, `graph`, `graph_unboosted` ou `fallback` conforme a seletividade (`samples/doc-learn-data-models-vector-search-similarity-search.mdx:177-180`, `samples/doc-learn-data-models-vector-search-similarity-search.mdx:259-264`).
- `TYPE` inteiro trunca embeddings normalizadas para zero; use `F32`/`F16` (`samples/doc-reference-query-language-statements-define-indexes.mdx:1676`).
- A dimensão do índice deve casar com a do modelo; trocar modelo exige re-embedding ou uma dimensão de versão (`samples/doc-integrate-integrations-embeddings-providers-openai.mdx:223`, `samples/doc-learn-data-models-vector-search-rag-architecture-patterns.mdx:39`).
