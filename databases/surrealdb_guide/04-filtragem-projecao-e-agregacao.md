# 04 - Filtragem, projeção e agregação

Este capítulo cobre o lado de leitura do SurrealQL no SurrealDB 4.0.2: as cláusulas de `SELECT` (`FROM`, `WHERE`, `OMIT`, `ORDER`, `GROUP`, `SPLIT`, `LIMIT`/`START`, `FETCH`, `EXPLAIN`), as funções de agregação e transformação mais usadas (`count`, `math`, `array`, `object`, `string`) e as decisões de otimização de query.

## Forma geral de `SELECT`

```
SELECT
    VALUE @field | @fields [ AS @alias ] [ OMIT @fields ... ]
    FROM [ ONLY ] @targets
    [ WITH [ NOINDEX | INDEX @indexes ... ]]
    [ WHERE @conditions ]
    [ SPLIT [ ON ] @field, ... ]
    [ GROUP [ ALL | [ BY ] @field, ... ] |
      ORDER [ BY ] RAND() | @field [ COLLATE ] [ NUMERIC ] [ ASC | DESC ], ... ]
    [ LIMIT [ BY ] @limit ]
    [ START [ AT ] @start 0 ]
    [ FETCH @fields ... ]
    [ TIMEOUT @duration ]
    [ FOR UPDATE ]
    [ TEMPFILES ]
    [ EXPLAIN [ FULL ] ]
;
```

samples/doc-reference-query-language-statements-select.mdx:20,21,22,23,24,25,26,27,28,30,31,32,33,34,35,36,37

Por padrão o retorno é um array de objetos (registros), não linhas e colunas tabulares. samples/doc-reference-query-language-statements-select.mdx:51

```surql
SELECT * FROM person;
SELECT name, address, email FROM person;
SELECT * FROM person:tobie;
SELECT * FROM ONLY person:tobie;
```

samples/doc-reference-query-language-statements-select.mdx:82,85,88,91,97

`VALUE` retorna os valores como array em vez de objetos, mas só funciona ao selecionar um único campo não aninhado. samples/doc-reference-query-language-statements-select.mdx:179

## `FROM`: o que pode ser alvo

`FROM` aceita tabelas, registros, arestas, subqueries, parâmetros, arrays, objetos e outros valores. samples/doc-reference-query-language-clauses-from.mdx:9

```surql
SELECT * FROM user, admin;
LET $table = "user";
SELECT * FROM type::table($table) WHERE admin = true;
SELECT * FROM user:tobie, user:jaime, company:surrealdb;
SELECT * FROM [3648937, "test", person:lrym5gur8hzws72ux5fa, person:4luro9170uwcv1xrfvby];
SELECT * FROM { person: person:lrym5gur8hzws72ux5fa, embedded: true };
SELECT * FROM (SELECT age >= 18 AS adult FROM user) WHERE adult = true;
```

samples/doc-reference-query-language-clauses-from.mdx:83,88,89,95,96,97,101,105,109,114

- Um record ID dentro de um array é lido como registro (existente → objeto, inexistente → nenhum resultado); os demais valores voltam como são, inclusive string que parece um record ID. samples/doc-reference-query-language-statements-select.mdx:1192,1216,1220,1221,1223,1224
- `ONLY` retorna um único valor em vez de array; com um record ID é dispensável `LIMIT 1`, mas com uma condição geral o `LIMIT 1` é necessário, senão vem `Expected a single result output when using the ONLY keyword`. samples/doc-reference-query-language-clauses-from.mdx:119,123,125,161,164,167,170,173,177
- Listar várias tabelas em `FROM` equivale a `UNION ALL` (mantém duplicatas); para deduplicar, `array::union()`. samples/doc-reference-query-language-statements-select.mdx:1259,1284,1287
- Não existe `UNION` em SurrealQL. samples/doc-reference-query-language-statements-select.mdx:1259
- `SELECT` sempre nomeia as tabelas que lê; para todas as tabelas, pegue os nomes de `INFO FOR DB` e selecione de cada uma. samples/doc-reference-query-language-statements-select.mdx:1291,1313,1314,1315

### Record ranges no `FROM`

Ranges leem por ordem natural de ID, sem table scan, e são mais rápidos que o `WHERE` equivalente. samples/doc-reference-query-language-statements-select.mdx:1327,1378

```surql
SELECT * FROM person:1..1000;
SELECT * FROM temperature:['London', NONE]..=['London', time::now()];
SELECT * FROM temperature:..['London', '2022-08-29T08:09:31'];
SELECT * FROM temperature:['London', '2022-08-29T08:03:39']..;
SELECT * FROM temperature:['London', '2022-08-29T08:03:39']..['London', '2022-08-29T08:09:31'];
```

samples/doc-reference-query-language-statements-select.mdx:1367,1369,1371,1373,1375

Ranges também funcionam nas arestas de uma graph query: `person:one->likes:2..=4->person;` seleciona as arestas `likes:2` a `likes:4`. samples/doc-reference-query-language-statements-relate.mdx:2649,2672,2673

## `WHERE`: filtro por truthiness

A expressão do `WHERE` filtra registros segundo [truthiness]: se a expressão é truthy, o registro é retornado. Funciona em `SELECT` e para escolher registros em `UPDATE`, `MERGE` e `DELETE`. samples/doc-reference-query-language-clauses-where.mdx:9,29 samples/doc-reference-query-language-statements-select.mdx:540

```surql
SELECT * FROM article WHERE published = true;
SELECT * FROM profile WHERE count(->experience->organisation) > 3;
SELECT * FROM person WHERE ->(reaction WHERE type='celebrate')->post;
SELECT * FROM user WHERE (admin AND active) OR owner = true;
SELECT address[WHERE active = true] FROM person;
SELECT name FROM person WHERE name;
```

samples/doc-reference-query-language-statements-select.mdx:606,609,612,615,618,622

Filtros opcionais: pareie cada condição com uma checagem de que o parâmetro é `NONE`, de modo que um parâmetro não setado torne a condição verdadeira e não filtre nada:

```surql
LET $category = 'kitchen';
SELECT VALUE name FROM product
WHERE ($category IS NONE OR category = $category)
  AND ($max_price IS NONE OR price <= $max_price)
ORDER BY name;
```

samples/doc-reference-query-language-clauses-where.mdx:58,60,61,62,63

O `WHERE` também aparece em `DEFINE FUNCTION`, `DEFINE TABLE` (permissões) e `DEFINE FIELD` (assertions). samples/doc-reference-query-language-clauses-where.mdx:11,91,116,118,120,122,123,125,126,128,130

Antes do 3.0, `WHERE` em `id` sempre fazia table scan; desde o 4.0, `WHERE id IN [user:1, user:2]` com array literal ou parâmetro lê só os registros listados e o `EXPLAIN` mostra `RecordIdScan`. samples/doc-reference-query-language-statements-select.mdx:536,538

### Faixa numérica: `IN` range vs comparações

`WHERE age in 18..=65` é mais curto, mas as comparações são mais rápidas: com índice, o par de comparações vira index scan enquanto `IN` com range lê a tabela inteira; sem índice, as comparações podem rejeitar o registro antes de decodificá-lo, e o range não. `EXPLAIN` mostra `IndexScan` para uma e `TableScan` para a outra. samples/doc-reference-query-language-statements-select.mdx:627,645,646,649,664,665,666

## Projeção: campos, aliases, `OMIT`

```surql
SELECT
	name.first,
	"Morgan Hitchcock" AS name.last,
	string::uppercase(address) + "!!!" AS angry_address
FROM person;
SELECT address.{city, country} FROM person;
SELECT { weekly: false, monthly: true } AS `marketing settings` FROM user;
```

samples/doc-reference-query-language-statements-select.mdx:136,137,138,139,353,333,334

`OMIT` retira campos do resultado e aceita destructuring:

```surql
SELECT * OMIT password, opts.security FROM person;
SELECT * OMIT password, opts.{ security, enabled } FROM person;
```

samples/doc-reference-query-language-statements-select.mdx:757,760 samples/doc-reference-query-language-clauses-omit.mdx:52,55

Quando dois campos projetados têm o mesmo nome de saída, o posterior substitui o anterior. samples/doc-reference-query-language-statements-select.mdx:362

## `ORDER BY`, `LIMIT` e `START`

```surql
SELECT * FROM user ORDER BY rand();
SELECT * FROM song ORDER BY rating DESC;
SELECT * FROM song ORDER BY artist ASC, rating DESC;
SELECT * FROM article ORDER BY title COLLATE ASC;
SELECT * FROM article ORDER BY title NUMERIC ASC;
SELECT * FROM article ORDER BY title COLLATE NUMERIC ASC;
```

samples/doc-reference-query-language-clauses-order.mdx:173,176,179,182,185,188

- `COLLATE` usa colação Unicode (ou lexical): 'á' vem depois de 'z' por default (Unicode) e antes com `COLLATE`. samples/doc-reference-query-language-clauses-order.mdx:13,15
- `NUMERIC` ordena texto que contém números corretamente ('Article 2' antes de 'Article 10'). samples/doc-reference-query-language-clauses-order.mdx:13
- Desde 3.3, campos só de ordenação não precisam aparecer no `SELECT`: a ordenação roda antes da projeção. samples/doc-reference-query-language-clauses-order.mdx:17,37
- Desde o 4.0, a chave de ordenação pode ser chamada de função: `ORDER BY string::len(name) DESC`. samples/doc-reference-query-language-clauses-order.mdx:40,67
- `ORDER BY $field` não parseia; use `type::field($field)` para ordenar por um nome vindo de parâmetro. samples/doc-reference-query-language-clauses-order.mdx:78,110
- `ORDER BY id DESC LIMIT 1` varre a tabela de trás para frente e para no primeiro registro, mantendo-se rápido (desde 2.3.0). samples/doc-reference-query-language-clauses-order.mdx:123
- A direção (`ASC`/`DESC`) não vem de parâmetro, e `SPLIT`/`GROUP` continuam exigindo seus campos na seleção. samples/doc-reference-query-language-clauses-order.mdx:151,153

`LIMIT` corta o número de resultados; `START` define o índice inicial (base 0) e juntos fazem paginação:

```surql
SELECT * FROM person LIMIT 10;
SELECT * FROM person LIMIT 10 START 50;
SELECT * FROM [1,2,3,4,5,6,7,8,9,10] LIMIT 5 START 4;
```

samples/doc-reference-query-language-clauses-limit.mdx:36,39,51

`START` lê e descarta os registros pulados, então uma página distante custa mais que a primeira. `LIMIT`/`START` não mudam o que `count()` vê; para total + página em uma resposta, conte a mesma condição `WHERE` em outra statement:

```surql
{
	total: (SELECT count() FROM person WHERE age >= $min_age GROUP ALL)[0].count,
	page: (SELECT name, age FROM person WHERE age >= $min_age ORDER BY name LIMIT 25 START 50)
};
```

samples/doc-reference-query-language-clauses-limit.mdx:120,152,153,154,155,156,157,158,159,160

## `GROUP BY` / `GROUP ALL`

`GROUP BY` colapsa registros em um resultado por valor distinto dos campos nomeados, e funções de agregação resumem cada grupo; `GROUP ALL` agrupa tudo em um agregado único. Todo campo da projeção que não é agregado deve estar no `GROUP BY`. samples/doc-reference-query-language-statements-select.mdx:1426 samples/doc-reference-query-language-clauses-group.mdx:17,19,20,25

```surql
SELECT
	country,
	count() AS orders,
	math::sum(total) AS revenue,
	math::mean(total) AS average
FROM order
GROUP BY country;
```

samples/doc-learn-querying-surrealql-sample-queries.mdx:239,240,241,242,243,244,245

| Regra de projeção após `GROUP` | Resultado |
| --- | --- |
| Campo do `GROUP BY` | um valor, compartilhado pelo grupo samples/doc-reference-query-language-clauses-group.mdx:281 |
| Nome de agregação (`count()`, `math::sum(1)`) | agrega, mesmo sobre constante samples/doc-reference-query-language-clauses-group.mdx:282 |
| Expressão que não lê o registro (`4 + 3 AS constant`) | avaliada uma vez samples/doc-reference-query-language-clauses-group.mdx:283 |
| Expressão que lê o registro (`name`, `id`) | array com um elemento por registro samples/doc-reference-query-language-clauses-group.mdx:283,285 |

O array coletado mantém duplicatas e segue a ordem dos record IDs, então use `array::group()` se quiser valores únicos. samples/doc-reference-query-language-clauses-group.mdx:351

Agregados numéricos ignoram valores que não são números, incluindo arrays; um grupo sem números dá `0` para `math::sum()`, `Infinity` para `math::min()`, `-Infinity` para `math::max()`, `NaN` para `math::mean()`/`math::stddev()`/`math::variance()` e `NONE` para `math::median()`. samples/doc-reference-query-language-clauses-group.mdx:129

```surql
SELECT team, math::mean(scores) AS mean FROM player GROUP BY team;
```

samples/doc-reference-query-language-clauses-group.mdx:156

Agregar um agregado (`math::mean(math::mean(...))`) falha com `Nested aggregate functions are not supported`; calcule na subquery e agregue o resultado. samples/doc-reference-query-language-clauses-group.mdx:166,193,194

`array::join()` é agregado (como `GROUP_CONCAT`): `SELECT team, array::join(name, ', ') AS names FROM person GROUP BY team;`. Já `string::join()` não é, e roda uma vez por registro. samples/doc-reference-query-language-clauses-group.mdx:207,229,239

### `GROUP` e `SPLIT` não se combinam

`SPLIT` multiplica a saída e `GROUP` a colapsa; desde o 3.0.0 usá-los juntos é erro de parse (`SPLIT and GROUP are mutually exclusive`), forçando um deles em subquery. samples/doc-reference-query-language-statements-select.mdx:1570,1572,1579

```surql
SELECT age, emails FROM (SELECT * FROM user SPLIT emails) GROUP BY age;
SELECT age, emails
FROM (
	SELECT age, array::group(emails) AS emails
	FROM user
	GROUP BY age
)
SPLIT emails;
```

samples/doc-reference-query-language-statements-select.mdx:1627,1629,1630,1631,1632,1633,1634,1635

## `SPLIT`

`SPLIT [ON] @field` expande cada valor de um array em um resultado separado, mantendo o conteúdo do registro:

```surql
CREATE user SET name = "John Doe", emails = ["john@example.com", "doe@example.com"];
SELECT * FROM user SPLIT emails;
```

samples/doc-reference-query-language-clauses-split.mdx:14,33,34,35,38

Em graph queries, `SPLIT` transforma caminhos coletados em todas as combinações possíveis: `SELECT id AS country, <-in<-province AS province, <-in<-province<-in<-city AS city FROM country:canada SPLIT city, province;`. samples/doc-reference-query-language-clauses-split.mdx:202,203,204,205,206

## `FETCH`: resolver links sem JOIN

`FETCH` substitui record links (ou arestas) pelos dados dos registros remotos in-place; é funcionalmente idêntico ao idiom `.*`. samples/doc-reference-query-language-clauses-fetch.mdx:9,11

```surql
SELECT * FROM person FETCH posts;
SELECT *, posts.* FROM person;
```

samples/doc-reference-query-language-clauses-fetch.mdx:42,45

- Paths com pontos buscam vários níveis: `FETCH author.role` busca o author e o role do author, e um link dentro de array é buscado em cada elemento. samples/doc-reference-query-language-clauses-fetch.mdx:88
- `SELECT * FROM post:one FETCH author.role.permissions, category.parent;`. samples/doc-reference-query-language-clauses-fetch.mdx:151
- `FETCH` não tem `LIMIT`: para poucos links, use subquery no campo (`(SELECT title, at FROM ->wrote->post ORDER BY at DESC LIMIT 2) AS latest`). samples/doc-reference-query-language-clauses-fetch.mdx:237,276,277,278
- Campos escolhidos em runtime: `FETCH type::fields($fields)` com `LET $fields = ['author', 'meta.reviewer'];`. samples/doc-reference-query-language-clauses-fetch.mdx:331,332
- Desde o 4.1, um índice no path de `FETCH` pode ser computado do registro (`FETCH authors[lead]`); trate como dependente de versão. samples/doc-reference-query-language-clauses-fetch.mdx:350,382

## Funções de agregação e transformação

### `count()`

`count()` conta quantas vezes a função é chamada: com `GROUP BY`/`GROUP ALL` é o tamanho do grupo; sem eles, retorna `1` por registro. Com argumento, conta valores truthy (útil para contar registros que casam uma condição); com array, conta itens truthy. samples/doc-reference-query-language-functions-database-functions-count.mdx:29,34,40

```surql
SELECT count() FROM [ { age: 33 }, { age: 45 }, { age: 39 } ] GROUP ALL;
SELECT count(age > 35) FROM [ { age: 33 }, { age: 45 }, { age: 39 } ] GROUP ALL;
SELECT country, count(age > 30) AS total
FROM [
	{ age: 33, country: 'GBR' },
	{ age: 45, country: 'GBR' },
	{ age: 39, country: 'USA' },
	{ age: 29, country: 'GBR' },
	{ age: 43, country: 'USA' }
]
GROUP BY country;
```

samples/doc-reference-query-language-functions-database-functions-count.mdx:118,119,120,121,122,123,124,125,142,143,144,145,146,147,148,149,168,169,170,171,172,173,174,175,176,177,178

Um índice `COUNT` acelera `count()` com `GROUP ALL`, lendo um valor armazenado em vez de iterar a tabela. samples/doc-reference-query-language-functions-database-functions-count.mdx:283

### `math`

`math::sum()`, `math::mean()`, `math::min()`, `math::max()`, `math::stddev()` e `math::variance()` recebem um array de números; fora de um `GROUP`, `math::sum(money)` recebe um inteiro por vez e falha com `Expected `array<number>` but found `10``. samples/doc-reference-query-language-functions-database-functions-math.mdx:1350,1380,1385,1936,2228 samples/doc-reference-query-language-clauses-group.mdx:43,43,52,65,67,81,129

```surql
math::sum([ { name: "Billy", money: 10 }, { name: "Tommy", money: 20 } ].money);
```

samples/doc-reference-query-language-clauses-group.mdx:43,44,45,46,47,48,49,50,51,52

### `array`

Funções para manipular arrays: sort, distinct, filter, map, join, len, slice, push, concat/union, intersect, flatten, find.

```surql
array::group([1, 2, 3, 4, [3, 5, 6], [2, 4, 5, 6], 7, 8, 8, 9]);
array::filter([ 1, 2, 1, 3, 3, 4 ], 1);
[true, false, false, false, true, true].filter(true);
[1,2,3,NONE,0,"",{},[]].filter(|$v| $v);
```

samples/doc-reference-query-language-functions-database-functions-array.mdx:259,260,261,262,263,264,265,266,267,268,269,270,271,272,1529,969,972,1020

`array::group()` achata e retorna itens únicos (`[1..9]`). `array::filter` aceita um valor a casar ou closure; a closure é julgada por truthiness, não por `bool`, então `[1,2,3,NONE,0,"",{},[]].filter(|$v| $v)` retorna `[1, 2, 3]`. samples/doc-reference-query-language-functions-database-functions-array.mdx:1513,1010,1020,1024

### `object` e `string`

`object::entries()` transforma objeto em array de pares chave-valor, `object::from_entries()` o inverso, `object::extend()` mescla, `object::remove()` remove, e `object::keys()/values()/len()/is_empty()` inspecionam. samples/doc-reference-query-language-functions-database-functions-object.mdx:21,22,25,26,29,30,33,34,37,38,41,42,45,46,49,50

`string::len()` retorna o comprimento em caracteres (`string::len('this is a test')` → `14`), `string::join()` junta com delimitador, `string::matches()` faz match de regex. samples/doc-reference-query-language-functions-database-functions-string.mdx:423,452,454,475,506

## Ver o plano com `EXPLAIN`

`@query EXPLAIN [FULL]` retorna o plano de execução em vez do resultado; `FULL` também executa a query e adiciona `metrics` a cada operador. samples/doc-reference-query-language-clauses-explain.mdx:9,11,16,19

```surql
SELECT * FROM person WHERE email='tobie@surrealdb.com' EXPLAIN;
SELECT * FROM person WHERE email='tobie@surrealdb.com' EXPLAIN FULL;
```

samples/doc-reference-query-language-clauses-explain.mdx:44,45

Sem índice, o plano mostra `TableScan`; com `DEFINE INDEX fast_email ON TABLE person FIELDS email;`, mostra `IndexScan` com `access: "= 'tobie@surrealdb.com'"`. samples/doc-reference-query-language-clauses-explain.mdx:63,122,129,130,149

Desde 3.3.0, duas condições com índices distintos podem ser respondidas por **bitmap index fusion**: cada índice vira um bitmap de IDs, os bitmaps se combinam com operações de conjunto (sem ler registros) e só os registros restantes são buscados. O `EXPLAIN ANALYZE` mostra `BitmapResolve`, `BitmapAnd` e dois `BitmapIndexScan`. samples/doc-reference-query-language-clauses-explain.mdx:194,232,233,237,238,239,240,241,242

| Operador bitmap | O que produz |
| --- | --- |
| `BitmapResolve` | avalia a árvore de bitmaps e busca os registros restantes samples/doc-reference-query-language-clauses-explain.mdx:251 |
| `BitmapIndexScan` | registros que casam a condição `access` em um índice comum ou único samples/doc-reference-query-language-clauses-explain.mdx:252 |
| `BitmapFullTextScan` | registros que casam a `query` de um índice full-text, para `@@` samples/doc-reference-query-language-clauses-explain.mdx:253 |
| `BitmapGraphScan` | registros conectados à origem por um hop, para `->wrote->post CONTAINS post:one` samples/doc-reference-query-language-clauses-explain.mdx:254 |
| `BitmapAnd` / `BitmapOr` / `BitmapAndNot` | interseção / união / diferença dos filhos samples/doc-reference-query-language-clauses-explain.mdx:255,256,257 |

O `Filter` acima do plano recheca o `WHERE` inteiro em cada registro buscado, então uma condição deixada fora dos bitmaps ainda é aplicada. samples/doc-reference-query-language-clauses-explain.mdx:247

## Otimização de query

| Prática | Efeito | Fonte |
| --- | --- | --- |
| `EXPLAIN` antes de otimizar | mostra o plano real; não dependa da forma exata entre versões | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:13,22 |
| Record range em vez de `WHERE` sobre o ID | evita table scan | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:27,42 |
| Projetar só os campos necessários; `VALUE` quando couber | menos dados ao cliente | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:49,68 |
| `ASYNC` em eventos pesados | handler roda depois do commit, menor latência de escrita, mas sem ACID | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:79 |
| `INSERT` de array em vez de um `CREATE` por registro | uma transação em vez de N round trips | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:85 |
| Campo pré-calculado (flag denormalizada) | evita lookup repetido em leitura | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:89,91 |
| Índices que casam filtros/sorts reais | planner pode escolher index scan | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:95 |
| `WITH INDEX` / `WITH NOINDEX` | força ou restringe o índice para comportamento previsível | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:96 |
| Índice `COUNT` para `count() ... GROUP ALL` | total mantido em vez de varredura | samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:168 |

Como os índices se combinam no `WHERE`:

- `AND` intersecciona bitmaps, começando pelo índice mais seletivo. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:104
- `OR` no topo (ou dentro de `AND`) pode virar união quando cada branch tem índice, buscando cada registro uma vez. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:105
- `AND NOT` subtrai um bitmap de outro; a condição subtraída deve ser um `@@` full-text ou estar em campo cujo índice nunca armazenou array. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:106
- Uma condição de grafo de um hop (`->wrote->post CONTAINS post:one`) vira bitmap que se intersecta com os bitmaps de índice; exige ao menos uma condição indexada ao lado. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:107
- `count()` com `GROUP ALL` é o tamanho do bitmap final quando toda condição está representada exatamente; o count então não lê registros. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:108,142,143,144

O planner mantém outros planos onde são mais rápidos: quando um índice já retorna na ordem do `ORDER BY` (inclusive `ORDER BY id`), quando um `LIMIT` sem `ORDER BY` pode parar cedo, e quando há `WITH` ou `VERSION`. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:160 Leituras de índice são limitadas por `SURREAL_BITMAP_BRANCH_BUDGET` (250.000 entradas por default), para que uma condição que casa a maior parte da tabela não torne o plano combinado mais lento. samples/doc-learn-querying-concepts-and-guides-query-optimisation.mdx:162

## Resumo de Pontos-Chave

- `SELECT` retorna array de objetos por default; `ONLY` devolve o valor único e `VALUE` devolve valores em vez de objetos. samples/doc-reference-query-language-statements-select.mdx:51,97,179
- `FROM` aceita tabela, ID, array, objeto, parâmetro e subquery; tabelas listadas juntas mantêm duplicatas (`UNION ALL`). samples/doc-reference-query-language-clauses-from.mdx:9 samples/doc-reference-query-language-statements-select.mdx:1259
- Ranges de record ID no `FROM` evitam table scan. samples/doc-reference-query-language-statements-select.mdx:1378
- `WHERE` filtra por truthiness; `IN` com range lê a tabela, comparações usam índice. samples/doc-reference-query-language-statements-select.mdx:540,649
- Todo campo não-agregado da projeção precisa estar no `GROUP BY`; `GROUP ALL` produz um resultado único. samples/doc-reference-query-language-statements-select.mdx:1426
- `GROUP` e `SPLIT` são mutuamente exclusivos desde 3.0.0. samples/doc-reference-query-language-statements-select.mdx:1572
- `FETCH` resolve links in-place sem JOIN e não tem `LIMIT`. samples/doc-reference-query-language-clauses-fetch.mdx:9,237
- `EXPLAIN` mostra `TableScan` vs `IndexScan`, e desde 3.3.0 a fusão de bitmaps combina índices. samples/doc-reference-query-language-clauses-explain.mdx:194
