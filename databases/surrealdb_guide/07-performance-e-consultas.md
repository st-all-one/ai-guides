# 07 - Performance e consultas

Sistema fixado: SurrealDB 4.0.2. O instantâneo de documentação descreve a série 4.x; trechos marcados como 4.1 são sinalizados.

## Onde o desempenho vem

SurrealDB armazena documentos sobre key-value stores transacionais e é otimizado para cargas operacionais, de IA e em tempo real samples/doc-learn-querying-performance-performance-best-practices.mdx:15-17. A arquitetura **não é colunar**, então consultas analíticas ad hoc grandes não têm o mesmo desempenho de um data warehouse colunar samples/doc-learn-querying-performance-performance-best-practices.mdx:19. O motor é biblioteca única em Rust, embarcável ou servidor distribuído, com baixo uso de memória e CPU samples/src-README.md:436.

Raciocínio de custo útil ao revisar consultas:

| Operação | Custo relativo | Evidência |
| --- | --- | --- |
| Acesso direto por record ID | quase instantâneo | samples/doc-learn-querying-performance-performance-best-practices.mdx:274-275 |
| Checagem booleana pré-calculada | mais rápido que comparação | samples/doc-learn-querying-performance-performance-best-practices.mdx:272-273 |
| Comparação simples em campo | mais rápida que chamada de função | samples/doc-learn-querying-performance-performance-best-practices.mdx:270-271 |
| Chamada de função + comparação | mais lento | samples/doc-learn-querying-performance-performance-best-practices.mdx:268-269 |
| Table scan | proporcional ao número de registros | samples/doc-learn-querying-performance-performance-best-practices.mdx:416 |

## Selecionar registros

- `SELECT * FROM user WHERE id = 19374837491` só vira RecordIdScan se o valor for um record ID; `WHERE id = user:19374837491` também é reconhecido samples/doc-learn-querying-performance-performance-best-practices.mdx:53.
- Melhor ainda: `SELECT * FROM user:19374837491`, sem `WHERE` samples/doc-learn-querying-performance-performance-best-practices.mdx:77.
- Vários IDs: `FROM user:19374837491, user:12647931632`; faixa: `FROM user:12647931632..=19374837491` samples/doc-learn-querying-performance-performance-best-practices.mdx:169-193.
- `WHERE id = ... OR id = ...` e `WHERE id >= ... AND id <= ...` fazem table scan samples/doc-learn-querying-performance-performance-best-practices.mdx:150.
- `WHERE id IN [user:1, user:2]` (array literal ou parâmetro) também lê só os listados; `EXPLAIN` mostra `RecordIdScan`. IDs de outra tabela e inexistentes retornam nada; outras condições do `WHERE` são checadas nos registros lidos samples/doc-learn-querying-performance-performance-best-practices.mdx:196.

## `WHERE` mais barato

Um campo booleano pré-calculado reduz o trabalho depois do `WHERE`:

```surql
DEFINE FIELD data_length ON person VALUE random_data.len();
DEFINE FIELD is_short ON person VALUE random_data.len() < 10;

SELECT * FROM person WHERE random_data.len() < 10;  -- chamada + comparação: mais lento
SELECT * FROM person WHERE data_length < 10;        -- comparação
SELECT * FROM person WHERE is_short;                -- booleano: ainda mais rápido
SELECT * FROM person:one;                          -- acesso direto
```
samples/doc-learn-querying-performance-performance-best-practices.mdx:259-275

Campo `COMPUTED` não ajuda: é avaliado a cada leitura, repetindo o trabalho por registro no `WHERE`. `VALUE` é calculado uma vez na escrita samples/doc-learn-querying-performance-performance-best-practices.mdx:278.

## Índices e iteradores

- Defina índices que espelhem filtros e ordenações reais samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:95.
- `WITH` força ou restringe o índice escolhido para comportamento previsível samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:96.
- `UPDATE`, `UPSERT` e `DELETE` com `WHERE` usam índices como `SELECT` samples/doc-learn-querying-performance-performance-best-practices.mdx:332.
- `UPSERT` com índice único localiza o registro pelo índice em vez de table scan; `UPDATE ... WHERE email = ...` também, mas `UPDATE` não cria nada quando não há match, enquanto `UPSERT` cria samples/doc-learn-querying-performance-performance-best-practices.mdx:665-667, samples/doc-learn-querying-performance-performance-best-practices.mdx:700.
- Filtro de relação com `INLINE` no campo do edge testa o predicado durante o scan: o mesmo resultado com ou sem `INLINE`, menos leituras em travessia filtrada frequentemente samples/doc-learn-querying-performance-performance-best-practices.mdx:308-322.

O detalhamento de tipos de índice e regras do planejador está no capítulo 06.

## `EXPLAIN` antes de otimizar

```surql
EXPLAIN SELECT * FROM person WHERE email = 'user@example.com';
```
samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:22

Inspecionar o plano é o primeiro passo; `ANALYZE` acrescenta tempo e métricas de linhas samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:9, samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:13. Não construa ferramentas dependentes da forma exata da saída.

## Ranges de record ID

Quando os IDs são ordenáveis (numéricos ou por tempo), um range no ID (`person:1..1000`) evita varrer a tabela; um filtro `WHERE` sobre os mesmos registros geralmente implica scan mais amplo samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:27.

```surql
SELECT * FROM person:1..1000;
```
samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:42

## Projeções

`SELECT *` devolve todos os campos, incluindo strings grandes e arrays aninhados. Nomear só o necessário reduz o tráfego; `SELECT VALUE` devolve o valor em si em vez de um objeto por registro samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:49.

```surql
SELECT VALUE name FROM person ORDER BY name;
```
samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:68

## `LIMIT`, `ORDER BY` e paginação

- Sem `ORDER BY`, os resultados da versão 4 não têm ordem garantida (nota de migração 3.x→4.x) samples/doc-llms.txt:19.
- Índice que já entrega a ordem do `ORDER BY` evita o sort; com `LIMIT` a consulta pode parar cedo samples/doc-learn-querying-performance-how-the-planner-chooses-an-index.mdx:37.
- Paginação no caminho do grafo: `LIMIT` é o tamanho da página, `START` pula páginas, `ORDER BY` estabiliza a ordem entre páginas samples/doc-learn-data-models-graph-graph-traversal.mdx:616, samples/doc-learn-data-models-graph-graph-traversal.mdx:650-658.
- Paginação por cursor (`WHERE since > d"..."` em vez de `START`) continua correta quando edges são inseridos entre requisições, porque um novo edge não desloca os seguintes de página samples/doc-learn-data-models-graph-graph-traversal.mdx:662, samples/doc-learn-data-models-graph-graph-traversal.mdx:694-698.

## Writes em lote

- Um `CREATE` por registro custa um round trip e uma transação cada. Um único `INSERT` com array de objetos escreve tudo junto samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:85.
- `INSERT` é atômico: se um ID já existe, a instrução falha e nada anterior é mantido. `INSERT IGNORE` pula existentes; `ON DUPLICATE KEY UPDATE` aplica lógica no existente samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:45, samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:72, samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:96.
- `INSERT RELATION` cria vários edges de uma vez nomeando `in`/`out` samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:120.
- `RETURN NONE` evita montar o resultado de um load grande samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:153.

```surql
INSERT INTO reading [
	{ n: 1 },
	{ n: 2 },
	{ n: 3 },
] RETURN NONE;
```
samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:162-166

### Dividir um load grande

Uma instrução é uma transação: um `INSERT` de array enorme bufferiza todas as escritas antes do commit. Envie em lotes, cada um sua instrução, para que um lote falho seja reprocessado sem repetir os já aplicados; envolva em transação manual quando os lotes devem ser todos-ou-nada samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:228, samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:230. Administrador pode limitar com `SURREAL_TRANSACTION_MAX_WRITE_KEYS`, transformando uma instrução descontrolada em erro samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:230.

## Streaming de resultados

`query` (RPC) e `POST /sql` devolvem cada resultado de instrução numa resposta única: quem seleciona uma tabela grande recebe tudo de uma vez samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:248. Duas saídas parciais:

- `query_stream` envia os registros em frames de até 256 enquanto a instrução roda, via WebSocket; os SDKs Rust e JavaScript ainda não o usam, então é chamado direto pelo protocolo RPC samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:250.
- Páginas com `LIMIT`/`START` funcionam em qualquer SDK e protocolo samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:251.

Para mover um banco inteiro, `surreal export`/`import` é mais simples que ambos; a docs 4.1 escreve `surreal db export`/`import` samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:253.

## Contagem rápida

`count()` conta as chamadas feitas; com `GROUP BY`/`GROUP ALL` o total é o tamanho do grupo, sem grupo retorna `1` por registro samples/doc-reference-query-language-functions-database-functions-count.mdx:29. Com `GROUP ALL`, um índice `COUNT` faz `count()` ler um valor armazenado em vez de iterar a tabela samples/doc-reference-query-language-functions-database-functions-count.mdx:283.

Contar inversos com `REFERENCE` evita subquery:

```surql
DEFINE FIELD post ON comment TYPE record<post> REFERENCE;
SELECT id, count(<~comment) AS comments FROM post;
```
samples/doc-reference-query-language-functions-database-functions-count.mdx:227, samples/doc-reference-query-language-functions-database-functions-count.mdx:234

`SELECT post, count() FROM comment GROUP BY post` dá as mesmas contagens mas omite posts sem comentários samples/doc-reference-query-language-functions-database-functions-count.mdx:277.

## Live queries

`LIVE SELECT` abre assinatura que envia notificações quando registros que casam aparecem, mudam ou somem, sem polling samples/doc-learn-querying-real-time-live-queries.mdx:9. A tabela precisa existir antes samples/doc-learn-querying-real-time-live-queries.mdx:17.

```surql
LIVE SELECT * FROM person;
LIVE SELECT DIFF FROM person;
LIVE SELECT * FROM person WHERE age > 18;
LIVE SELECT * FROM task WHERE status = 'open' OR $before.status = 'open';
```
samples/doc-learn-querying-real-time-live-queries.mdx:26, samples/doc-learn-querying-real-time-live-queries.mdx:46, samples/doc-learn-querying-real-time-live-queries.mdx:64, samples/doc-learn-querying-real-time-live-queries.mdx:97

- O filtro não reexecuta a consulta: a cada escrita, SurrealDB checa aquele registro; o `WHERE` decide notificar e a projeção molda o payload samples/doc-learn-querying-real-time-live-queries.mdx:67.
- Parâmetros disponíveis: `$event`, `$before`, `$after`/`$value`, e sessão do assinante (`$auth`, `$session`,...) samples/doc-learn-querying-real-time-live-queries.mdx:69-74.
- Notificações refletem trabalho commitado; rollback não notifica samples/doc-learn-querying-real-time-live-queries.mdx:104.
- Ordem por cliente segue a ordem dos commits; sob alta concorrência não assuma ordem total entre escritores samples/doc-learn-querying-real-time-live-queries.mdx:106.
- Cada assinante recebe cópia reduzida aos campos que pode selecionar; `$value`, `$after` e `$before` são essa mesma cópia, então campo restrito lê como `NONE` na projeção e no `WHERE` samples/doc-learn-querying-real-time-live-queries.mdx:114, samples/doc-learn-querying-real-time-live-queries.mdx:116.

| Motor | Custo de escrita | Latência da notificação | Como escolher |
| --- | --- | --- | --- |
| `inline` (padrão) | cresce com o número de live queries na tabela | na hora do commit | samples/doc-learn-querying-real-time-live-queries.mdx:163 |
| `router` (experimental) | independente do número de assinantes | depois do retorno, em passada de 100 ms | `SURREAL_LIVE_QUERY_ENGINE=router` |

samples/doc-learn-querying-real-time-live-queries.mdx:165, samples/doc-learn-querying-real-time-live-queries.mdx:167

## Changefeeds

Changefeeds guardam histórico de escritas para replay em outro destino (índice de busca, data warehouse, cache após queda) samples/doc-learn-querying-real-time-changefeeds.mdx:9. A duração é por mudança, não pelo feed: com `3d`, o feed mantém sempre cerca dos últimos três dias samples/doc-learn-querying-real-time-changefeeds.mdx:11.

```surql
DEFINE TABLE reading CHANGEFEED 3d;
SHOW CHANGES FOR TABLE reading SINCE d"2025-09-07T01:23:52Z" LIMIT 10;
SHOW CHANGES FOR TABLE reading SINCE 1 LIMIT 10;
```
samples/doc-learn-querying-real-time-changefeeds.mdx:46, samples/doc-learn-querying-real-time-changefeeds.mdx:53-55

Cada entrada tem `changes` e `versionstamp`; com `INCLUDE ORIGINAL`, uma atualização carrega diff reverso samples/doc-learn-querying-real-time-changefeeds.mdx:58. Para sincronizar outra instância, guarde o `versionstamp` num registro do destino, dentro da mesma transação que aplica as mudanças: se um round falhar, nenhum dos dois avança samples/doc-learn-querying-real-time-changefeeds.mdx:114-118. Se o programa parar mais que a retenção, as mudanças perdidas somem e o destino precisa ser recopiado via export samples/doc-learn-querying-real-time-changefeeds.mdx:211.

Live queries servem UIs interativas e dashboards; changefeeds servem replay de histórico e pipelines em lote samples/doc-learn-querying-real-time-live-queries.mdx:11.

## Eventos assíncronos e flags denormalizadas

- Eventos rodam na mesma transação da escrita por padrão; `DEFINE EVENT ... ASYNC` roda o handler depois do commit, com menor latência de escrita mas sem as garantias ACID padrão samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:77-79.
- Perguntas sim/não repetidas (por exemplo "está registrado?") podem ser resolvidas com campo booleano mantido na escrita, evitando um `SELECT` extra em cada leitura; o custo migra para manter a flag atualizada samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:89, samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:91.

## Configuração de runtime

Cache e memória são os ajustes que mudam o perfil de carga:

| Recurso | Padrão | Ajuste | Fonte |
| --- | --- | --- | --- |
| Cache de vetores HNSW | 1/8 da memória do servidor (≥256 MiB) desde 4.1; antes 256 MiB | `SURREAL_HNSW_CACHE_SIZE` (bytes) | samples/doc-reference-query-language-statements-define-indexes.mdx:1765 |
| Cache DISKANN | idem | `SURREAL_DISKANN_CACHE_SIZE` | samples/doc-reference-query-language-statements-define-indexes.mdx:1813 |
| Orçamento de bitmap | 250.000 entradas | `SURREAL_BITMAP_BRANCH_BUDGET` (`0` = sem limite) | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:162 |
| Escritas por instrução | — | `SURREAL_TRANSACTION_MAX_WRITE_KEYS` | samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:230 |
| Motor de live query | `inline` | `SURREAL_LIVE_QUERY_ENGINE=router` | samples/doc-learn-querying-real-time-live-queries.mdx:167 |

O cache HNSW cobre apenas os vetores; o grafo HNSW fica em memória e não é limitado por esse valor samples/doc-reference-query-language-statements-define-indexes.mdx:1765, samples/doc-reference-query-language-statements-define-indexes.mdx:1767.

## Lista de verificação

| Sintoma | Verifique | Ação |
| --- | --- | --- |
| Consulta lenta em tabela grande | `EXPLAIN` mostra `TableScan`? | Criar índice compatível com o `WHERE` ou usar range de ID |
| `ORDER BY` + `LIMIT` lento | Índice entrega a ordem? | Índice no campo de ordenação |
| Escrita lenta | Quantos índices na tabela? | Remover índices não usados |
| Muitas live queries | Motor | `router` se aceitar atraso de 100 ms |
| Load de arquivo enorme | Tamanho do lote | Lotes + `RETURN NONE` |
| Resultado gigante ao cliente | Forma de leitura | Projeções, páginas ou `query_stream` |
| Contagem repetida | `WHERE` idêntico a `COUNT WHERE`? | Índice `COUNT WHERE` ou B-tree |

## Resumo de Pontos-Chave

- A arquitetura é de documentos sobre KV transacional, ótima para cargas operacionais/tempo real, não colunar samples/doc-learn-querying-performance-performance-best-practices.mdx:15-19.
- Acesso por record ID e booleano pré-calculado são mais baratos que comparação e do que chamada de função no `WHERE` samples/doc-learn-querying-performance-performance-best-practices.mdx:268-275.
- Sem índice o plano é `TableScan`; com índice, `IndexScan` coleta só o que casa e já entrega ordem samples/doc-learn-querying-performance-performance-best-practices.mdx:416, samples/doc-learn-querying-performance-performance-best-practices.mdx:472-475.
- `EXPLAIN`/`EXPLAIN ANALYZE` é o primeiro passo; a saída é informativa e pode mudar samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:9-13.
- Projete apenas os campos necessários; `SELECT VALUE` devolve valores sem envelope samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:49.
- `LIMIT`/`START` paginam e `ORDER BY` estabiliza; cursor por `WHERE` sobrevive a inserções concorrentes samples/doc-learn-data-models-graph-graph-traversal.mdx:616, samples/doc-learn-data-models-graph-graph-traversal.mdx:662.
- Bulk: uma instrução grande é uma transação; divida em lotes e use `RETURN NONE` samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:228, samples/doc-learn-querying-concepts-and-guides-bulk-operations-and-data-import.mdx:153.
- Live queries (push, motor `inline`/`router`) e changefeeds (replay por `versionstamp`) resolvem problemas diferentes samples/doc-learn-querying-real-time-live-queries.mdx:11, samples/doc-learn-querying-real-time-live-queries.mdx:167.
