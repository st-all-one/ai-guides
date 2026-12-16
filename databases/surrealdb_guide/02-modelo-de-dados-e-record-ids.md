# 02 - Modelo de dados e record IDs

Este capítulo trata do que um registro é no SurrealDB 4.0.2: um documento em uma tabela, identificado por um record ID imutável, dentro de uma hierarquia namespace → database → table → field. Ele cobre a forma dos registros, os tipos de coleção (objetos, arrays, NONE vs NULL) e como os record IDs decidem ordenação, ranges e desempenho.

## Multi-model sobre um único store

O SurrealDB é um banco multi-model: documentos, grafos, vetores, texto, séries temporais, geoespacial e tabelas relacionais vivem em um engine, com uma única linguagem que lê e escreve entre todos dentro de uma transação. samples/doc-index-what-is-surrealdb.mdx:9

| Modelo | O que oferece |
| --- | --- |
| Document | Registros com objetos e arrays aninhados, em qualquer profundidade samples/doc-index-what-is-surrealdb.mdx:21 |
| Graph | Arestas tipadas entre registros, travessia recursiva e dados na própria aresta samples/doc-index-what-is-surrealdb.mdx:22 |
| Vector | Índices HNSW com distância cosine, Euclidiana e Manhattan samples/doc-index-what-is-surrealdb.mdx:23 |
| Full-text | Analisadores configuráveis, score BM25 e highlighting samples/doc-index-what-is-surrealdb.mdx:24 |
| Time series | Record IDs ordenados e leituras por faixa sobre janelas de tempo samples/doc-index-what-is-surrealdb.mdx:25 |
| Geospatial | Pontos, linhas, polígonos e coleções estilo GeoJSON samples/doc-index-what-is-surrealdb.mdx:26 |
| Relational | Tabelas definidas, campos tipados, assertions e views samples/doc-index-what-is-surrealdb.mdx:27 |

O ponto arquitetural: o SurrealDB é um banco de documentos no núcleo, e cada registro é um documento sobre um engine key-value. Os outros modelos vêm do layout das chaves, não de subsistemas separados: record IDs ordenam de forma definida (por isso série temporal é range scan), arestas de grafo são registros próprios criados por `RELATE`, e índices de vetor/full-text são entradas no mesmo store. samples/doc-learn-data-models-architecture.mdx:44,46,48,49,50 Uma escrita que toca um documento, suas arestas e seus índices é uma transação contra um store, então essas partes não divergem. samples/doc-learn-data-models-architecture.mdx:52

## Os quatro estilos em uma linguagem

Nenhum estilo é uma opção a habilitar: são queries que se parecem com bancos que você já conhece, rodando sobre as mesmas tabelas, registros e record IDs. samples/doc-learn-database-basics-data-models.mdx:23

| Estilo | Forma | Exemplo de idiom |
| --- | --- | --- |
| Relacional | Campo guarda o record ID de outro registro (record link), seguido por ponto | `SELECT title, author.name AS author FROM book;` samples/doc-learn-database-basics-data-models.mdx:27,31,54 |
| Documento | O registro carrega objetos e listas aninhadas | `SELECT title, author.born, tags FROM book:dispossessed;` samples/doc-learn-database-basics-data-models.mdx:70,99 |
| Grafo | Conexões são registros (edges), criados por `RELATE`, seguidas por `->` | `SELECT ->knows->reader->knows->reader->read->book.title AS titles FROM reader:ana;` samples/doc-learn-database-basics-data-models.mdx:121,125,162 |
| Key-value | Leitura por chave (o record ID) | `SELECT * FROM book:earthsea;` samples/doc-learn-database-basics-data-models.mdx:178,180,199 |

O custo do estilo documento é duplicação: se dez livros aninham o mesmo autor, uma mudança nos dados do autor é feita dez vezes, enquanto no relacional o nome fica em um lugar só. samples/doc-learn-database-basics-data-models.mdx:66,117 Cada estilo se encaixa melhor em um tipo de pergunta; um banco que suporta vários é multi-model. samples/doc-learn-database-basics-data-models.mdx:215,222

## Namespace, database, table, field

Recursos aninham em quatro níveis, cada um com seu `DEFINE`:

| Nível | Statement | Papel | Default |
| --- | --- | --- | --- |
| Namespace | `DEFINE NAMESPACE` | isolamento de organização, time ou ambiente; sem limite de quantidade samples/doc-learn-data-models-architecture.mdx:60 | `main` |
| Database | `DEFINE DATABASE` | unit que guarda dados: tabelas, índices, schema, permissões samples/doc-learn-data-models-architecture.mdx:61 | `main` |
| Table | `DEFINE TABLE` | coleção de registros samples/doc-learn-data-models-architecture.mdx:62 | criado no primeiro `CREATE` |
| Field | `DEFINE FIELD` | campo tipado, com assertions e permissões opcionais samples/doc-learn-data-models-architecture.mdx:63 | nenhum |

Uma instância nova cria namespace e database `main` por conveniência, o que pode ser desabilitado por flag ou variável de ambiente. samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:21 Namespaces são criados por root users; databases vivem dentro de um namespace e são criados por root ou owners/editors do namespace após `USE`. samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:15

```surql
DEFINE NAMESPACE dev_namespace COMMENT "Internal use only: do not use in prod";
USE NAMESPACE dev_namespace;
DEFINE DATABASE dev_db_1 COMMENT "First of many dev databases";
```

samples/doc-learn-data-models-architecture.mdx:91,92,93,94

`INFO FOR ROOT` lista namespaces, `INFO FOR NAMESPACE` as databases do namespace e `INFO FOR DATABASE` as tabelas, usuários, funções etc. Cada nível lista só o que guarda diretamente, e cada recurso aparece como o statement `DEFINE` que o recriaria. samples/doc-learn-data-models-architecture.mdx:103,104,105,107,109

### Multi-tenancy: três layouts

| | Database por tenant | Namespace por tenant | Instância por tenant |
| --- | --- | --- | --- |
| Quem alcança o tenant | database user só a seu database; namespace user alcança todos | namespace user só as databases do tenant | usuários da instância |
| Deletar tenant | `REMOVE DATABASE` | `REMOVE NAMESPACE` | apagar a instância |
| Uma transação manual entre tenants | Sim | Sim | Não (transação cobre uma instância) |
| Uma mudança de schema entre tenants | Um script com `USE` antes de cada tenant | idem | Uma execução por instância |

samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:137,138,140,141

Não há limite documentado de namespaces ou databases, e um tenant novo só adiciona definições e chaves, sem iniciar engine ou processo próprio. samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:145,147 `REMOVE DATABASE` tira a database do catálogo na hora e apaga as chaves em background; em datastore SurrealKV versionado, adicione `AND EXPUNGE` para apagar versões antigas também. samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:161

Um database pode ser `STRICT`, que não permite usar um recurso sem tê-lo definido antes; sem isso, `CREATE` define a tabela implicitamente.

```surql
DEFINE DATABASE new_db STRICT;
USE DATABASE new_db;
CREATE some_new_table;
```

samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:122,123,124,128

### Modos de schema por tabela

Schemaless é o default: os fields definidos ainda são checados, e qualquer outro campo é aceito. `SCHEMAFULL` não permite campos novos sem `DEFINE FIELD`. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:135,137,185

```surql
DEFINE TABLE customer SCHEMALESS;
DEFINE FIELD name ON TABLE customer TYPE string;
DEFINE FIELD email ON TABLE customer TYPE string
  ASSERT $value.is_email();
```

samples/doc-learn-schema-management-tables-and-fields-tables.mdx:158,159,160,161

Em `SCHEMAFULL`, criar um registro com o campo `newsletter` não definido falha com `"Found field 'newsletter', but no such field exists for table 'customer'"`. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:206,219,227 As `PERMISSIONS` de tabela default para `NONE` (nega SELECT/CREATE/UPDATE/DELETE a record users), e `FULL` libera as quatro operações. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:283

O `TYPE` da tabela pode ser `ANY` (default), `NORMAL` (só registros comuns) ou `RELATION` (só arestas, com `FROM`/`TO` ou `IN`/`OUT` restringindo os endpoints). samples/doc-learn-schema-management-tables-and-fields-tables.mdx:373,375,379,381 Quando uma relação vai no sentido errado, o write é recusado: `"Couldn't coerce value for field `in` ... Expected `record<customer>` but found `product:mug`"`. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:456,464

Uma tabela `TYPE RELATION ... ENFORCED` impede `RELATE` a registros inexistentes: `"The record 'product:lamp' does not exist"`. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:512,521

## Registros, objetos e arrays

Um objeto é uma coleção de campos nomeados e valores; um registro é essencialmente um objeto com o campo `id` obrigatório. Um campo pode ser de qualquer tipo, inclusive outro objeto ou array em vários níveis. samples/doc-reference-query-language-language-primitives-data-types-objects.mdx:9,11,13

Nomes de campo seguem a mesma regra dos record IDs: ASCII, underscores e números, com backticks para caracteres complexos. Ao combinar backticks com paths pontuados, mantenha os pontos **fora** dos backticks: tudo dentro de backticks é um nome literal, inclusive um `.`. samples/doc-reference-query-language-language-primitives-data-types-objects.mdx:47,49

```surql
CREATE project:one SET content = { "1.0": { tree: { key: "value" } } };
SELECT content.`1.0`.tree.key AS key FROM project;
SELECT content["1.0"].tree.key AS key FROM project;
```

samples/doc-reference-query-language-language-primitives-data-types-objects.mdx:120,122,125

Sem backticks, `content.1.0` é erro de parse. samples/doc-reference-query-language-language-primitives-data-types-objects.mdx:105

Objetos se mesclam com `+` ou `object::extend()`, e campos se removem com `object::remove()` (string ou array de strings):

```surql
{ name: "Venus", radius: 6000 } + { radius: 6051.8, orbital_period: 1y31w1d22h };
{ name: 'Venus', orbital_period: 1y31w1d22h, radius: 6051.8 }
	.remove(["radius", "orbital_period"]);
```

samples/doc-reference-query-language-language-primitives-data-types-objects.mdx:204,205,238,239,240,241

Arrays são coleções entre `[]`, indexadas por posição: `[0]` é o primeiro, `[$]` o último, `[0..=2]` os índices 0 a 2 inclusive. samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:9,31,33,35

```surql
[1,2,3,4,5][$];
[1,2,3,4,5][0..=2];
```

samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:33,35

`SELECT` retorna array por padrão; `ONLY` devolve o item único e erra quando há mais de um (`Expected a single result output when using the ONLY keyword`). samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:66,78,83,85,87 Um array dentro de um `SELECT`/`CREATE` pode ter comprimento exato declarado: `array<record<employee>, 5>`; desde 3.0.0 o número é comprimento exato, não máximo. samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:144,156

Para filtrar arrays, `[WHERE ...]` é avaliado diretamente, enquanto closures (`array::filter`, `.filter`) são invocadas uma vez por elemento e custam cerca de uma ordem de magnitude mais em arrays grandes:

```surql
[1,3,5].filter(|$val| $val > 2);
[1,3,5][WHERE $this > 2];
```

samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:254,255,262

## NONE e NULL

`None` denota "algo não existe" (ex.: campo ausente) e não pode ser armazenado em registros; `Null` denota "algo existe, mas não tem valor" e é armazenado. Setar um campo para `NONE` é equivalente a `UNSET` (remove o campo), enquanto `NULL` cria o campo vazio. samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:13,17,52,56

```surql
CREATE person:two;
CREATE person:one SET children = [person:two];
UPDATE person:one SET children = NONE;
SELECT * FROM person;
```

samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:36,37,38,39

```surql
CREATE person SET children = null;
```

samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:67

Desde 3.0, `NONE` é usável como tipo próprio: `DEFINE FIELD middle_name ON TABLE user TYPE string | NONE;` é equivalente a `option<string>`. samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:92,112,113,116

## Anatomia do record ID

Um record ID é `tabela:chave`, separados por `:`, usado para identificar registros na tabela, consultá-los e servi-los como links. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:12

| Tipo de chave | Exemplo | Regra |
| --- | --- | --- |
| Texto | `customer:ana`, `product:travel_mug_350` | letras, números e `_` samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:130 |
| Texto complexo | `order:`2026-11-0042``, `` `catégorie`:`thé-vert` `` | backticks ao redor da tabela e/ou da chave; aceita qualquer UTF-8 samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:148,160,163,167 |
| Número | `order:1001` vs `` order:`1001` `` | número inteiro de 64 bits vs string numérica; são IDs distintos samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:187,211,217 |
| Alta precisão | `` supplier_code:`40012345678901234567` `` | fora do range de int64, armazenado como string samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:219,233,234 |
| Array/objeto | `daily_sales:['London', d'2026-11-16']` | para ranges e lookups compostos samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:239,250 |
| Aleatório | `customer:6h3ksdnq0x7b2p4mzf1e` | default quando o ID não é dado samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:82 |

```surql
customer:ana;
customer:6h3ksdnq0x7b2p4mzf1e;
tag:`🎁`;
daily_sales:['London', d'2026-11-16'];
```

samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:31,33,35,37

O default é um ID de 20 caracteres sorteados de 36 (a–z, 0–9), cerca de 1,3 × 10³¹ valores; uma colisão na mesma tabela fica tão provável quanto não só depois de ~4 × 10¹⁵ IDs, e se ocorrer o `CREATE` falha com `Database record ... already exists`, deixando o registro existente intacto. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:72

Funções de geração: `rand()` (default, 20 chars de `abcdefghijklmnopqrstuvwxyz0123456789`), `ulid()` (ordenável por tempo) e `uuid()` (UUID v7 padrão):

```surql
CREATE order:rand() SET placed_at = time::now(), total = 42.5;
CREATE order SET placed_at = time::now(), total = 42.5;
CREATE order:ulid() SET placed_at = time::now(), total = 42.5;
CREATE order:uuid() SET placed_at = time::now(), total = 42.5;
```

samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:117,118,120,123,125

Record IDs são únicos, então criar um registro com ID existente erra; para criar ou modificar use `UPSERT` ou `INSERT ... ON DUPLICATE KEY UPDATE`. samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:41 O ID não pode ser alterado depois: setar `id` em `UPDATE` ou `CONTENT` de `UPSERT` falha com ``Found person:new for the `id` field, but a specific record has been specified``; mover um registro exige copiar com novo ID, apagar o original e atualizar os links. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:684,686

Parâmetros e chamadas de função podem compor IDs de array/objeto; para usar um parâmetro como identificador inteiro, `type::record()` (antes 3.0: `type::thing()`):

```surql
LET $now = time::now();
CREATE weather:['Seoul', $now] SET temperature = -2.3, conditions = "cloudy";
CREATE type::record("weather", $now) SET city = 'London';
```

samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:384,386,409,411,395

Atenção: o SurrealDB não converte uma string em record ansiosamente; é preciso prefixo implícito `r` ou cast. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:10

### Tipagem de record IDs em schema

O tipo `record` aceita qualquer registro; `record<product>` só aceita produtos. Use `record`, não `record<any>`, pois `<any>` implica registros de uma tabela chamada `any`. samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:45,63,64,71,75 O default do campo `id` não aceita `VALUE` em `DEFINE FIELD` (`Cannot use the `VALUE` keyword on the `id` field.`); para isso, sete o `id` no statement que cria o registro. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:630,636,640,647,659

## Ordenação e record ranges

Registros ficam armazenados na ordem dos IDs, e ler a tabela inteira os retorna nessa ordem; `ORDER BY id` dá a mesma ordem. A chave ordena primeiro por tipo e depois por valor: números por valor (`10` depois de `9`), strings caractere a caractere (`` `10` `` antes de `` `9` ``), arrays elemento a elemento e objetos. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:425,427,428,429,430

Ranges de registro leem por essa ordem natural sem table scan, e são a base de consultas de série temporal:

```surql
SELECT * FROM person:1..1000;
SELECT * FROM temperature:['London', NONE]..=['London', ..];
SELECT * FROM temperature:['London', NONE]..['London', '2022-08-29T08:09:31'];
SELECT * FROM temperature:['London', '2022-08-29T08:03:39']..=['London', ..];
```

samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:524,525,527,528,530,531,533,534,536,537

Um range compara o ID inteiro em ordem de sort, não cada elemento isolado: um range com fim aberto atravessa os registros de outra localidade, pois os arrays de `'Munich'` ordenam depois dos de `'London'`. Para ficar numa localidade, feche o range com `NONE` ou `..` no segundo elemento: `NONE` ordena antes de todo valor, `..` depois. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:540

Um ID de array só é rápido quando os elementos mais seletivos vêm primeiro: com `event:[datetime, user, 'debug']`, um range de datas ignora os outros elementos; orders que exatamente correspondem (um usuário, um nível) devem ir para a frente. samples/doc-learn-schema-management-tables-and-fields-record-id-best-practices.mdx:447,531,548,549,550

```surql
SELECT * FROM event:[d'2025-05-05', user:one, "debug"]..[d'2025-05-06', user:one, "debug"];
-- Same result! user name and "debug" are irrelevant
```

samples/doc-learn-schema-management-tables-and-fields-record-id-best-practices.mdx:496,498,499

O contraste com `WHERE` é o motivo de ranges serem performáticos: o banco sabe de antemão onde procurar, com "área de superfície" menor. Com 10.000 registros de uma classe a diferença é pequena, mas com dez classes a distância cresce, porque o `WHERE` percorre 10× mais registros. samples/doc-learn-schema-management-tables-and-fields-record-id-best-practices.mdx:361,363,365,390 samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:305,307,309

## Decisões rápidas

| Necessidade | Escolha |
| --- | --- |
| Isolar tenants com credenciais separadas | namespace ou database por tenant; instância se precisar de região/storage próprio samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:135,137,153 |
| Impedir criação implícita de recursos | database `STRICT` samples/doc-learn-schema-management-multi-tenancy-namespace-and-database-architecture.mdx:122 |
| Campo opcional vs campo vazio | `NONE`/`option<T>` vs `NULL` samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:84,86 |
| IDs ordenáveis por tempo | `ulid()` ou `uuid()` samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:72 |
| Lookup composto rápido | ID de array com o elemento mais seletivo primeiro samples/doc-learn-schema-management-tables-and-fields-record-id-best-practices.mdx:531 |
| Semântica de upsert | `UPSERT` em vez de `CREATE` repetido samples/doc-learn-schema-management-tables-and-fields-record-ids-and-addressing.mdx:41 |

## Resumo de Pontos-Chave

- Tudo é um registro; os outros modelos surgem do layout de chaves no mesmo store, não de subsistemas separados. samples/doc-learn-data-models-architecture.mdx:44,46
- A hierarquia é namespace → database → table → field, e cada nível tem seu `DEFINE`. samples/doc-learn-data-models-architecture.mdx:56,60,61,62,63
- Schemaless aceita campos extras; `SCHEMAFULL` exige `DEFINE FIELD` para cada campo. samples/doc-learn-schema-management-tables-and-fields-tables.mdx:135,185
- `NONE` significa ausência (não é armazenado); `NULL` é um valor vazio armazenado. samples/doc-reference-query-language-language-primitives-data-types-none-and-null.mdx:13,52
- Record IDs ordenam por tipo e depois valor, e ranges leem por essa ordem sem table scan. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:425,484
- Um ID de array deve pôr primeiro os elementos que são igualados exatamente. samples/doc-learn-schema-management-tables-and-fields-record-id-best-practices.mdx:531
- O ID é imutável; mover um registro exige copiar, apagar e atualizar links. samples/doc-reference-query-language-language-primitives-data-types-record-ids.mdx:684,686
