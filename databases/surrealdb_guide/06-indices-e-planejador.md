# 06 - Índices e planejador

Sistema fixado: SurrealDB 4.0.2. O instantâneo de documentação descreve a série 4.x; recursos marcados como 4.1 são sinalizados.

## Por que indexar, e por que não indexar tudo

Um índice é como o índice remissivo de um livro: encontra o assunto sem virar todas as páginas, ao custo de espaço e de atualização a cada revisão samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:9. Cada `CREATE`, `UPDATE` ou `DELETE` atualiza todos os índices da tabela, então mais índices significam escrita mais lenta e mais armazenamento samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:11. Indexe os campos usados em `WHERE` de `SELECT` e deixe o resto; tabela de muita escrita e pouca leitura precisa de menos índices samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:11.

A documentação oficial de `DEFINE INDEX` repete o trade-off: índices podem acelerar leitura de forma significativa em tabelas grandes, especialmente em `WHERE`, mas também impactam `INSERT`, `UPDATE` e `DELETE`, então o ganho de leitura tem de ser balanceado contra a escrita samples/doc-reference-query-language-statements-define-indexes.mdx:2269-2271.

## Tipos de índice

| Tipo | Cláusula | Serve a | Fonte |
| --- | --- | --- | --- |
| Standard (B-tree) | `FIELDS`/`COLUMNS` | Igualdade, comparação, `IN` faixa, prefixo | samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:21-23 |
| Unique | `UNIQUE [NULLS NOT DISTINCT]` | Unicidade e busca por valor único | samples/doc-reference-query-language-statements-define-indexes.mdx:306 |
| Composite | vários campos | Unicidade composta e filtros por prefixo | samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:122 |
| Count | `COUNT [WHERE cond]` | `count() ... GROUP ALL` | samples/doc-reference-query-language-statements-define-indexes.mdx:840 |
| Full-text | `FULLTEXT ANALYZER ... [BM25] [HIGHLIGHTS]` | Busca textual com ranking | samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:202-204 |
| Spatial | `SPATIAL` | Geometria: `INSIDE`, `CONTAINS`, raio | samples/doc-reference-query-language-statements-define-indexes.mdx:1245 |
| Vetorial | `HNSW`/`DISKANN` | KNN/ANN por similaridade | samples/doc-reference-query-language-statements-define-indexes.mdx:1647 |

Uma instrução dá no máximo uma cláusula especial; desde 4.0, combinar duas (ou repetir a mesma) é erro de parsing, como `Cannot combine UNIQUE with COUNT` samples/doc-reference-query-language-statements-define-indexes.mdx:67.

### Standard

```surql
DEFINE INDEX userAgeIndex ON TABLE user FIELDS age;
```
samples/doc-reference-query-language-statements-define-indexes.mdx:94-95

Além de `=` e `>`/`<`, o índice standard atende faixa com `IN` e prefixo com `string::starts_with(...)`; só a forma de função é lida como prefixo, a forma de método `name.starts_with('Ann')` faz table scan samples/doc-reference-query-language-statements-define-indexes.mdx:98, samples/doc-reference-query-language-statements-define-indexes.mdx:115.

Em campo array, o índice standard tem uma entrada por elemento; ainda assim a condição compara o valor inteiro (`tags = 'a'` é falso com `tags = ['a','b']`). Para consultar por elemento use `<field>.*` no índice e `CONTAINS`/`CONTAINSANY` na consulta samples/doc-reference-query-language-statements-define-indexes.mdx:119, samples/doc-reference-query-language-statements-define-indexes.mdx:134-137.

Índice sobre valor computado: o caminho em `FIELDS` pode terminar em chamadas de método, guardando o resultado por registro:

```surql
DEFINE INDEX product_kind ON product FIELDS kind.trim().lowercase();
SELECT id FROM product WHERE kind.trim().lowercase() = 'banana';
```
samples/doc-reference-query-language-statements-define-indexes.mdx:170, samples/doc-reference-query-language-statements-define-indexes.mdx:175

### Unique

Recusa escrita que criaria duplicata no campo indexado samples/doc-reference-query-language-statements-define-indexes.mdx:306.

```surql
DEFINE INDEX userEmailIndex ON TABLE user FIELDS email UNIQUE;
```
samples/doc-reference-query-language-statements-define-indexes.mdx:319

- `UNIQUE NULLS NOT DISTINCT` (4.0) faz `NULL` contar como valor: só um registro pode ter `NULL`. `NONE` (campo ausente) continua não comparado samples/doc-reference-query-language-statements-define-indexes.mdx:480
- Array vazio é indexado como `NULL`; num índice assim dois registros com array vazio colidem, e array vazio colide com `NULL` samples/doc-reference-query-language-statements-define-indexes.mdx:513
- `UNIQUE WHERE` não existe: `WHERE` só é aceito em índice `COUNT`. Unicidade condicional se obtém com um campo `VALUE` que só assume o valor quando a condição vale samples/doc-reference-query-language-statements-define-indexes.mdx:517
- Um índice composto `UNIQUE` não verifica duplicata quando algum campo é `NONE` ou `NULL` samples/doc-reference-query-language-statements-define-indexes.mdx:696

### Composite

```surql
DEFINE INDEX test ON user FIELDS account, email UNIQUE;
```
samples/doc-reference-query-language-statements-define-indexes.mdx:693

Serve consultas que filtram pelos campos iniciais: `author = 'Yotam'`, `author = 'Yotam' AND title = 'Hummus'`, ou igualdade no primeiro e faixa no segundo. Filtro que pula o primeiro campo (`title = 'Hummus'` sozinho) não usa o índice samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:153.

Desde 3.1.0, índice composto pode começar com campo de elemento de array (`tags.*`), combinando containment com ordenação por campo final sem full scan samples/doc-reference-query-language-statements-define-indexes.mdx:765.

### Count

Mantém contagem corrente por tabela ou por condição; a consulta usa com `count()` e `GROUP ALL` samples/doc-reference-query-language-statements-define-indexes.mdx:840, samples/doc-reference-query-language-statements-define-indexes.mdx:844-845.

```surql
DEFINE INDEX recipe_count ON recipe COUNT;
DEFINE INDEX recipe_published_count ON recipe COUNT WHERE published = true;

SELECT count() FROM recipe GROUP ALL;
SELECT count() FROM recipe WHERE published = true GROUP ALL;
```
samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:185-196

| Situação | Prefira | Fonte |
| --- | --- | --- |
| `count() ... GROUP ALL` sem `WHERE` | Nada extra; `CountScan` conta chaves | samples/doc-reference-query-language-statements-define-indexes.mdx:956 |
| Count filtrado num campo já usado em filtro | B-tree `FIELDS field` | samples/doc-reference-query-language-statements-define-indexes.mdx:957 |
| Muitas contagens por valor no mesmo campo | Um B-tree no campo | samples/doc-reference-query-language-statements-define-indexes.mdx:958 |
| Predicado fixo contado repetidamente, sem B-tree | `COUNT WHERE` com a **mesma** expressão | samples/doc-reference-query-language-statements-define-indexes.mdx:959-961 |

Pré-requisitos do caminho rápido filtrado: `GROUP ALL` presente, `WHERE` idêntico à condição do índice, build completo (`INFO FOR INDEX` mostra `ready`) e permissões de campo que não bloqueiem contagem só-índice. Se o `WHERE` não for idêntico, cai para full scan, filtro e contagem samples/doc-reference-query-language-statements-define-indexes.mdx:929-936.

Desde 4.0, um B-tree cobre também `count()` sobre `IN`/`OR` de valores literais distintos sem ler registros; valores repetidos ou lista `IN` com mais de 32 valores desligam o índice samples/doc-reference-query-language-statements-define-indexes.mdx:944.

### Full-text

```surql
DEFINE ANALYZER recipe_text TOKENIZERS class FILTERS lowercase, ascii;
DEFINE INDEX recipe_title_search ON TABLE recipe FIELDS title
    FULLTEXT ANALYZER recipe_text BM25 HIGHLIGHTS;

SELECT id, search::highlight('<b>', '</b>', 1) AS title
    FROM recipe WHERE title @1@ 'Risotto';
```
samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:231-236

O analisador define a tokenização; `BM25` é o ranking; `HIGHLIGHTS` habilita `search::highlight`; `FIELDS` aceita **um** campo por índice, então multi-campo exige um índice por campo samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:243-247.

### Spatial e vetorial

- `SPATIAL` indexa campo de geometria e atende `INSIDE`, `CONTAINS`, `INTERSECTS`, `CONTAINSANY`, `CONTAINSALL`, `ANYINSIDE`, `ALLINSIDE` e raio com `geo::distance` samples/doc-reference-query-language-statements-define-indexes.mdx:1252-1256
- `HNSW` guarda o grafo em memória (baixa latência, working set precisa caber em RAM) samples/doc-reference-query-language-statements-define-indexes.mdx:1695-1699
- `DISKANN` persiste grafo e vetores no key-value store com cache limitado (dataset maior que a RAM) samples/doc-reference-query-language-statements-define-indexes.mdx:1773
- Ambos respondem ao mesmo operador `<|K, EF|>`, então a consulta não muda ao trocar o tipo samples/doc-reference-query-language-statements-define-indexes.mdx:1817
- Um KNN no `WHERE` sempre usa o índice vetorial e ignora `WITH INDEX` que nomeie outro índice samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:32-33

## Index scan versus table scan

| Plano | Operador | Quando aparece | Fonte |
| --- | --- | --- | --- |
| Table scan | `TableScan` | Sem índice utilizável; lê todos os registros | samples/doc-reference-query-language-clauses-explain.mdx:55-67 |
| Index scan | `IndexScan` | Condição casa com índice; `access` e `index` aparecem | samples/doc-reference-query-language-clauses-explain.mdx:136-153 |
| Record ID scan | `RecordIdScan` | `WHERE id IN [...]` ou acesso direto por id | samples/doc-learn-querying-performance-performance-best-practices.mdx:196 |
| Bitmap | `BitmapScan` + `BitmapAnd`/`BitmapOr` | Várias condições, cada uma com índice | samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:43 |

Sem índice, a consulta usa o iterador de tabela: lê todo registro, carrega valores em memória e aplica `WHERE`, `ORDER BY` ou `GROUP BY` samples/doc-learn-querying-performance-performance-best-practices.mdx:416. O plano `EXPLAIN` mostra `TableScan` com o predicado como atributo, não como acesso samples/doc-reference-query-language-clauses-explain.mdx:51-67.

Com índice, dois ganhos: só registros que casam são coletados e, como o índice já está ordenado, não há fase extra de ordenação samples/doc-learn-querying-performance-performance-best-practices.mdx:472-475.

Acesso por ID é o caso mais barato: `SELECT * FROM user:19374837491` (ou `FROM user:1, user:2`, ou `user:1..=5`) dispensa índice, porque lê diretamente as chaves. Um `WHERE id = 19374837491 OR id = ...` faz table scan samples/doc-learn-querying-performance-performance-best-practices.mdx:150, samples/doc-learn-querying-performance-performance-best-practices.mdx:196.

### Ranges e IDs de array

Dados sempre lidos como "este item neste período" (leituras de sensor, preços) ganham com ID de array que põe o item primeiro e o tempo depois, porque os registros são armazenados em ordem de ID e ficam adjacentes. `WHERE id[0] = 'London'` varre a tabela, mas nomear as partes no tipo do campo `id` transforma a condição em faixa de chaves:

```surql
DEFINE FIELD id ON reading TYPE [city: string, time: datetime];
SELECT * FROM reading
WHERE city = 'London' AND time >= d'2026-01-01T10:00:00Z'
EXPLAIN;
```
samples/doc-learn-querying-performance-performance-best-practices.mdx:200, samples/doc-learn-querying-performance-performance-best-practices.mdx:217-222

O plano mostra `KeyRangeScan` com `key: "city = 'London'"` e `range` sobre `time`, onde a forma posicional mostrava `TableScan`; `ORDER BY time DESC LIMIT 10` lê de trás para frente e para cedo samples/doc-learn-querying-performance-performance-best-practices.mdx:225.

## Como o planejador escolhe

O planejador é **baseado em regras, não em estatísticas**: não lê cardinalidade nem tem modelo de custo; olha a forma da condição e os índices disponíveis samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:13. Por isso igualdade em campo booleano rankeia igual a igualdade em campo de milhões de valores, exceto o caso booleano descrito abaixo samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:15.

Ordem de preferência para leitura de um índice, do melhor ao pior (samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:21-28):

1. Igualdade em todos os campos de índice `UNIQUE` (no máximo um registro).
2. Match full-text com `@@` ou busca vetorial KNN.
3. Índice composto com todos os campos iniciais por igualdade e três ou mais campos; mais campos casados rankeia mais alto, e faixa no campo seguinte ajuda um pouco.
4. Igualdade em índice não-único (empata com composto de dois campos).
5. Composto casando um campo inicial.
6. Faixa limitada (`price > 5 AND price < 50`).
7. Meia-faixa (`price > 5`).
8. Varredura do índice inteiro só para entregar `ORDER BY`.

Empate: usa o índice que `INFO FOR TABLE` lista primeiro, o que torna o plano determinístico samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:30.

### `ORDER BY` e `LIMIT`

Índice que também entrega a ordem do `ORDER BY` rankeia mais alto, pois dispensa o sort; com `LIMIT` o bônus cresce, pois a consulta para depois do último registro necessário. Ele sobe acima de faixa em outro índice, mas não acima de igualdade seletiva samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:37. Igualdade em booleano (ou `bool`/`option<bool>`) é tratada como pouco seletiva quando há `LIMIT` samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:39.

### Combinação de índices (bitmap)

Para `AND` em que cada condição tem índice, o planejador lê cada índice num bitmap e interseca; para `OR`, une. O plano mostra `BitmapScan` sobre `BitmapAnd`/`BitmapOr`, com um `BitmapIndexScan` por índice samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:43.

```surql
DEFINE INDEX category ON product FIELDS category;
DEFINE INDEX price ON product FIELDS price;

SELECT * FROM product WHERE category = 'tools' AND price > 5 EXPLAIN;
```
samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:96-99

Leituras de índice são limitadas por `SURREAL_BITMAP_BRANCH_BUDGET` (250.000 entradas por padrão; `0` remove o limite). Num `AND`, o primeiro índice é sempre lido inteiro; um ramo posterior que exceda o limite (ou 64× os registros restantes) é descartado e sua condição é checada registro a registro samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:162.

Single index é mantido quando: o índice entrega o `ORDER BY`; há `LIMIT` sem `ORDER BY` (exceto `WHERE` só com full-text); há `WITH`; a consulta lê uma `VERSION` samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:142-147.

### Hints

`WITH` vem depois de `FROM` e antes de `WHERE` samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:151.

- `WITH INDEX @name` força o índice nomeado se alguma condição puder usá-lo; as outras condições filtram os registros e os índices não são combinados. Se nenhuma condição usar o índice, o plano registra warning e decide pelas regras samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:153
- `WITH NOINDEX` faz table scan samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:154
- `WITH NOINDEX` também é a forma de comparar performance indexado versus não indexado samples/doc-reference-query-language-statements-define-indexes.mdx:973

## Ler o plano

| Comando | O que mostra | Fonte |
| --- | --- | --- |
| `... EXPLAIN` | Árvore de operadores, sem métricas | samples/doc-reference-query-language-clauses-explain.mdx:11 |
| `... EXPLAIN FULL` | Operadores e `metrics` (inclui `output_rows`) | samples/doc-reference-query-language-statements-define-indexes.mdx:1913 |
| `EXPLAIN <stmt>` | Instrução autônoma, texto ou `FORMAT JSON` | samples/doc-reference-query-language-statements-explain.mdx:22 |
| `EXPLAIN ANALYZE` | Executa e adiciona métricas e total de linhas | samples/doc-reference-query-language-statements-explain.mdx:67 |

O formato do plano é informativo e pode mudar entre versões; não construa ferramentas dependentes da forma exata samples/doc-reference-query-language-statements-explain.mdx:12, samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:13.

Operadores relevantes: `TableScan`, `IndexScan`, `RecordIdScan`, `KeyRangeScan`, `KnnScan`, `FullTextScan`, `GraphEdgeScan`, `ReferenceScan`, `CountScan`, `IndexCountScan`, `Bitmap*`, `Sort`, `Limit` samples/doc-reference-query-language-statements-explain.mdx:127-176.

Um `EXPLAIN ANALYZE` em escrita mostra `WriteOperator` no topo e, dentro, o `IndexScan` usado pelo `WHERE` de `UPDATE`/`UPSERT`/`DELETE` samples/doc-learn-querying-performance-performance-best-practices.mdx:332, samples/doc-learn-querying-performance-performance-best-practices.mdx:374-375.

## Ciclo de vida de um índice

| Operação | Instrução | Observação | Fonte |
| --- | --- | --- | --- |
| Criar em background | `DEFINE INDEX ... CONCURRENTLY` | Retorna imediatamente; acompanhe com `INFO FOR INDEX` | samples/doc-reference-query-language-statements-define-indexes.mdx:2051 |
| Criar só se ausente | `IF NOT EXISTS` | Não aplica definição nova se já existe | samples/doc-reference-query-language-statements-define-indexes.mdx:2012 |
| Atualizar definição | `OVERWRITE` | Desde 4.0 só reconstrói se a definição mudou | samples/doc-reference-query-language-statements-define-indexes.mdx:2030-2032 |
| Reconstruir | `REBUILD INDEX nome ON tabela` | Também reativa índice descomissionado | samples/doc-reference-query-language-statements-define-indexes.mdx:1995 |
| Descomissionar | `ALTER INDEX ... PREPARE REMOVE` | Índice deixa de ser usado; monitore com `EXPLAIN` | samples/doc-reference-query-language-statements-alter-indexes.mdx:35 |
| Remover | `REMOVE INDEX nome ON tabela` | Remoção definitiva | samples/doc-reference-query-language-statements-alter-indexes.mdx:62 |

`ALTER INDEX` também aceita `COMMENT` e `DROP COMMENT` samples/doc-reference-query-language-statements-alter-indexes.mdx:18-22. Um índice de vetor recém-alimentado fica lento até o merge em background; `INFO FOR INDEX` mostra `building.compacting` samples/doc-reference-query-language-statements-define-indexes.mdx:1650.

## Estruturas que funcionam como índice

`DEFINE INDEX` não é a única forma de mapear valor → registros samples/doc-learn-schema-management-indexes-index-like-structures.mdx:9.

| | Records e references | `DEFINE INDEX` |
| --- | --- | --- |
| Uso na consulta | Escrito pela consulta (`word:like<~line`) | Planejador usa em `WHERE` compatível |
| Ranking | Nenhum, salvo contagem armazenada | BM25 e highlight com `FULLTEXT` |
| Entradas | Registros com campos, relações e permissões | Internas, sem registros |
| Manutenção | Campo `REFERENCE` na escrita | Índice |

samples/doc-learn-schema-management-indexes-index-like-structures.mdx:134-140

Backlinks sobre `REFERENCE` são um índice invertido consultável: `word:like<~line` não varre a tabela `line` samples/doc-learn-schema-management-indexes-index-like-structures.mdx:62. Use references quando as entradas são dados de pleno direito; use índice para buscar e ranquear texto rapidamente samples/doc-learn-schema-management-indexes-index-like-structures.mdx:142. Os dois combinam no mesmo registro.

## Resumo de Pontos-Chave

- Índice acelera leitura e onera escrita e armazenamento; indexe o que aparece em `WHERE`, não tudo samples/doc-learn-schema-management-indexes-index-types-and-strategies.mdx:11, samples/doc-reference-query-language-statements-define-indexes.mdx:2271.
- Tipos especiais: `UNIQUE`, `COUNT`, `FULLTEXT`, `SPATIAL`, `HNSW`, `DISKANN`; no máximo um por índice samples/doc-reference-query-language-statements-define-indexes.mdx:52-67.
- Table scan (sem índice) lê todos os registros; IndexScan mostra `index` e `access` no plano samples/doc-learn-querying-performance-performance-best-practices.mdx:416, samples/doc-reference-query-language-clauses-explain.mdx:136-153.
- O planejador é por regras, sem estatísticas; empate desempata pela ordem em `INFO FOR TABLE` samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:13, samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:30.
- `ORDER BY`/`LIMIT` valorizam índice que já entrega ordem; `WITH INDEX`/`WITH NOINDEX` sobrepõem regras samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:37, samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:153-154.
- Várias condições indexáveis viram bitmap `AND`/`OR`, limitado por `SURREAL_BITMAP_BRANCH_BUDGET` samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:43, samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:162.
- Confirme sempre com `EXPLAIN`/`EXPLAIN ANALYZE`; o formato pode mudar entre versões samples/doc-reference-query-language-statements-explain.mdx:12, samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:229.
