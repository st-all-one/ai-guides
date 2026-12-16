# 03 - SurrealQL: sintaxe otimizada

Este capítulo cobre a linguagem com que se escreve tudo no SurrealDB 4.0.2: as três famílias de statements, os statements de escrita que se confundem entre si (`CREATE`, `INSERT`, `UPDATE`, `UPSERT`, `RELATE`), o fluxo de controle (`LET`, `IF ELSE`, `FOR`, `RETURN`, `THROW`), idioms de path e a precedência de operadores. A meta é escrever o statement certo, na forma mais curta que o engine executa sem work extra.

## Três famílias de statements

| Família | Exemplos | Uso |
| --- | --- | --- |
| Recursos do banco | `DEFINE`, `ALTER`, `REBUILD`, `USE`, `INFO` | definir, remover, alterar e inspecionar recursos samples/doc-learn-querying-surrealql-statements-and-values.mdx:23,24,25,29,30 |
| Fluxo de controle | `BEGIN`, `COMMIT`, `CANCEL`, `FOR`, `CONTINUE`, `BREAK`, `THROW` | progressão da execução e transações manuais samples/doc-learn-querying-surrealql-statements-and-values.mdx:38,39,40,44,45,46,47 |
| Query (CRUD) | `CREATE`, `INSERT`, `RELATE`, `LIVE SELECT`, `DELETE` | executar queries samples/doc-learn-querying-surrealql-statements-and-values.mdx:55,56,57,58,59 |

Todo statement roda dentro da própria transação por padrão; `BEGIN`/`COMMIT`/`CANCEL` agrupam vários em uma transação manual. samples/doc-learn-querying-surrealql-statements-and-values.mdx:36

## Qual statement de escrita usar

| Situação | Statement | Por quê |
| --- | --- | --- |
| Criar registro novo, ID pode existir? Não | `CREATE` | erra se o record já existe samples/doc-reference-query-language-statements-create.mdx:9 |
| Criar ou ignorar/atualizar duplicados em massa | `INSERT [IGNORE] ... [ON DUPLICATE KEY UPDATE]` | dados por registro, sem cláusula única samples/doc-reference-query-language-statements-insert.mdx:17,20 |
| Atualizar registros existentes | `UPDATE` | não cria registros ausentes samples/doc-reference-query-language-statements-update.mdx:9,15 |
| Criar se não existe, atualizar se existe | `UPSERT` | "INSERT, otherwise UPDATE" samples/doc-reference-query-language-statements-upsert.mdx:9,46 |
| Criar aresta de grafo | `RELATE` | só ele cria relações samples/doc-reference-query-language-statements-create.mdx:12 |

### `CREATE`

Sintaxe: `CREATE [ONLY] @targets [CONTENT @value | SET @field = @value ...] [RETURN ...] [TIMEOUT @duration];`. samples/doc-reference-query-language-statements-create.mdx:20,21,22,24,25,26

```surql
CREATE person;
CREATE person:one;
CREATE person:100 CONTENT {
	name: 'Tobie',
	company: 'SurrealDB',
	skills: ['Rust', 'Go', 'JavaScript'],
};
CREATE person:tobie SET
    name = 'Tobie',
    company = 'SurrealDB',
    skills = ['Rust', 'Go', 'JavaScript'];
```

samples/doc-reference-query-language-statements-create.mdx:53,74,117,118,119,120,121,135,136,137,138

`CONTENT` recebe um objeto SurrealQL/JSON inteiro; `SET` lê melhor quando cada campo é computado em uma linha. samples/doc-reference-query-language-statements-create.mdx:104

Criar vários registros de uma vez: `CREATE townsperson, cat, dog SET created_at = time::now();` aplica os mesmos valores a todos; para conteúdo distinto por registro, use `INSERT` sem `INTO` com IDs completos. samples/doc-reference-query-language-statements-create.mdx:158,178,179,180,181 O atalho `| |` cria N registros aleatórios (`CREATE |townsperson:3|;`) ou um range de IDs (`CREATE |townsperson:1..4|;` cria 1, 2 e 3, não 4 desde o 3.0.0). samples/doc-reference-query-language-statements-create.mdx:218,255,256,257

`ONLY` retorna o objeto sozinho em vez de dentro de um array. samples/doc-reference-query-language-statements-create.mdx:318,338,339,340,341 `RETURN` default é `AFTER` (o registro criado); `RETURN NONE` evita output massivo, `RETURN DIFF` retorna o changeset, e `RETURN BEFORE` equivale a `NONE` no `CREATE`. Pode retornar campos específicos, `VALUE` e expressões com alias. samples/doc-reference-query-language-statements-create.mdx:347,359,373,392,419,432,437,438,439,441,442,443

```surql
CREATE person
SET age = 46, username = "john-smith", interests = ['skiing', 'music']
RETURN
	age,
	interests,
	age + 1 AS age_next_year;
```

samples/doc-reference-query-language-statements-create.mdx:432,433,434,435,436,437,438,439

`TIMEOUT` limita a duração; estourar retorna erro como `'The query was not executed because it exceeded the timeout: 500ms'`. samples/doc-reference-query-language-statements-create.mdx:473,484,486,487,488

Em database não `STRICT` (o default), `CREATE` define namespace, database e tabela implicitamente. `DEFINE DB strict_db STRICT; USE DB strict_db; CREATE person;` falha com `"The table 'person' does not exist"` até `DEFINE TABLE person;`. samples/doc-reference-query-language-statements-create.mdx:496,601,619,620,673,679,706,708,709,711,714,715

### `INSERT`

`INSERT [RELATION] [IGNORE] INTO @what [@value | (@fields) VALUES (@values) [ON DUPLICATE KEY UPDATE ...]] [RETURN ...];`. samples/doc-reference-query-language-statements-insert.mdx:17,18,19,20,22

```surql
INSERT INTO company {
	name: 'SurrealDB',
	founded: "2021-09-10",
	founders: [person:tobie, person:jaime],
	tags: ['big data', 'database']
};
INSERT INTO company (name, founded) VALUES ('SurrealDB', '2021-09-10');
INSERT INTO company (name, founded) VALUES ('Acme Inc.', '1967-05-03'), ('Apple Inc.', '1976-04-01');
```

samples/doc-reference-query-language-statements-insert.mdx:48,49,50,51,52,53,82,83,84,87,88,89

O objeto vem logo após o nome da tabela, sem `CONTENT`; escrever `CONTENT` faz o parser lê-lo como valor e falhar (`Parse error: Unexpected token `{`, expected Eof`). samples/doc-reference-query-language-statements-insert.mdx:56,59,63

`ON DUPLICATE KEY UPDATE` atualiza registros existentes ou que violam índice único, com `+=`/`-=` para incrementar/decrementar número ou adicionar/remover de array; `$input` acessa os campos do novo registro: samples/doc-reference-query-language-statements-insert.mdx:92,103,104,107,118,119,120

```surql
INSERT INTO product (name, url) VALUES ('Salesforce', 'salesforce.com')
ON DUPLICATE KEY UPDATE tags += 'crm';
```

samples/doc-reference-query-language-statements-insert.mdx:103,104

### `UPDATE`

`UPDATE [ONLY] @targets [CONTENT | MERGE | PATCH | REPLACE | SET | UNSET] [WHERE] [RETURN ...] [TIMEOUT] [EXPLAIN];`. samples/doc-reference-query-language-statements-update.mdx:23,24,25,26,27,28,30,31,32,33,34

```surql
UPDATE person CONTENT {
	name: 'John',
	company: 'SurrealDB',
	skills: ['Rust', 'Go', 'JavaScript'],
};
```

samples/doc-reference-query-language-statements-update.mdx:888,889,890,891

- `CONTENT` substitui o registro pelo objeto e **ignora** campos `READONLY` em vez de errar. samples/doc-reference-query-language-statements-update.mdx:903,916,917,920
- `MERGE` atualiza só os campos do objeto, mantendo o resto. samples/doc-reference-query-language-statements-update.mdx:945
- `SET`/`UNSET` altera/remove campo a campo; `PATCH` aplica patches JSON.

Desde 3.3.0, a condição `WHERE` é avaliada antes da cláusula de dados, então efeitos colaterais só rodam para registros que casam com a condição: `UPDATE person SET last_audit = (CREATE ONLY audit ...).id WHERE false;` não cria nenhum `audit`. samples/doc-reference-query-language-statements-update.mdx:688,711,712,713 A validação da cláusula de dados é adiada da mesma forma. samples/doc-reference-query-language-statements-update.mdx:721

### `UPSERT`

Mesma sintaxe do `UPDATE`, mas cria o registro quando ele não existe. Sem `WHERE`, comporta-se como `INSERT`: duas execuções de `UPSERT person SET name = 'Billy'`/`'Bobby'` criam dois registros. samples/doc-reference-query-language-statements-upsert.mdx:20,21,50,69,70,74

Com `WHERE`, o banco checa se algum registro casa; se nenhum, cria **exatamente um** registro para o statement inteiro, e nenhum quando algum casa, independentemente do `RETURN`. samples/doc-reference-query-language-statements-upsert.mdx:110 No 4.0, a decisão de criar vem do que casou, não do que foi retornado. samples/doc-reference-query-language-statements-upsert.mdx:113

`UPSERT` com índice único é o caminho para idempotência: evita duplicados mesmo em concorrência. samples/doc-reference-query-language-statements-upsert.mdx:375

### `RELATE`

`RELATE [ONLY] [OR UPDATE] @from_record -> @table | @edge_record -> @to_record [CONTENT @value | SET ...] [RETURN ...] [TIMEOUT ...];`. samples/doc-reference-query-language-statements-relate.mdx:51,52,53,54,55,56,57

```surql
CREATE person:aristotle, article:on_sleep_and_sleeplessness;
RELATE person:aristotle->wrote->article:on_sleep_and_sleeplessness;
```

samples/doc-reference-query-language-statements-relate.mdx:92,93

Uma aresta é um registro comum com os campos obrigatórios `in` e `out`, que não podem ser modificados depois (um `UPDATE` que os seta os deixa como estavam, sem erro). samples/doc-reference-query-language-statements-relate.mdx:30,32,33 Dura mais que as tabelas normais: a tabela de aresta é apagada quando não sobra relação. samples/doc-reference-query-language-statements-relate.mdx:32

`RELATE` cria a relação mesmo que os registros não existam; a query sobre ela funciona mas retorna `[]`. `DEFINE TABLE ... ENFORCED` muda isso para erro. samples/doc-reference-query-language-statements-relate.mdx:71 Para uma única aresta entre dois registros, use índice `UNIQUE` em `in` e `out`; para ID de aresta que pode existir, `RELATE OR UPDATE`. samples/doc-reference-query-language-statements-relate.mdx:17,18 `ONLY` retorna uma aresta em vez de array. samples/doc-reference-query-language-statements-relate.mdx:19

### `DELETE`

`DELETE [FROM | ONLY] @targets [WHERE] [RETURN ...] [TIMEOUT] [EXPLAIN];`. samples/doc-reference-query-language-statements-delete.mdx:18,19,20,21,22,23

```surql
CREATE person:one, person:two;
DELETE person;
```

samples/doc-reference-query-language-statements-delete.mdx:57,59,60

`DELETE` retorna array vazio por padrão; `RETURN BEFORE` devolve os registros antes de apagá-los. samples/doc-reference-query-language-statements-delete.mdx:44,240 `DELETE city WHERE name = 'London';` apaga só o que casa com a condição. samples/doc-reference-query-language-statements-delete.mdx:234,237

## Fluxo de controle

### `LET`

`LET $parameter [: @type_name] = @value;`. Armazena qualquer valor, inclusive resultado de query ou closure. samples/doc-reference-query-language-statements-let.mdx:9,19

```surql
LET $name = "tobie";
CREATE person SET name = $name;
LET $adults = SELECT * FROM person WHERE age > 18;
UPDATE $adults SET adult = true;
```

samples/doc-reference-query-language-statements-let.mdx:50,52,71,73

Parâmetros são imutáveis, mas podem ser redeclarados com `LET`. A partir do 3.0, `=` sozinho como açúcar de `LET` é depreciado (`Variable declaration without `let` is deprecated`). samples/doc-reference-query-language-language-primitives-parameters.mdx:122,138,139,140,147,156,157

Tipagem opcional: `LET $number: int = "9";` falha com ``Tried to set `$number`, but couldn't coerce value: Expected `int` but found `'9'` ``; tipos múltiplos com `|` (`LET $number: int | string = "9";`). samples/doc-reference-query-language-statements-let.mdx:209,205,228

Protected e reservados: `$access`, `$auth`, `$token`, `$session` nunca podem ser setados. samples/doc-reference-query-language-language-primitives-parameters.mdx:264,283,284,285,286 Nomes que o banco liga internamente (`$this`, `$self`, `$parent`, `$value`, `$input`, `$before`, `$after`, `$event`) podem ser usados por um `LET` de topo de query, mas não dentro de bloco, branch `IF`, corpo de função ou closure (desde 4.0). samples/doc-reference-query-language-statements-let.mdx:179,188,195,192

### `IF ELSE`

```syntax
IF @condition { @expression; .. }
   [ ELSE IF @condition { @expression; .. } ] ...
   [ ELSE { @expression; .. } ]
```

samples/doc-reference-query-language-statements-if-else.mdx:22,23,24

```surql
RETURN IF $num < 0 {
    "Negative"
} ELSE IF $num = 0 {
    "Zero"
} ELSE {
    "Positive uninteresting number"
};
```

samples/doc-reference-query-language-statements-if-else.mdx:72,73,74,75,79,80

- `THROW`, `CONTINUE` e `BREAK` não retornam expressão, então precisam estar em um bloco dentro do `IF`. samples/doc-reference-query-language-statements-if-else.mdx:12
- A forma antiga `IF ... THEN ... ELSE ... END` ainda parseia, mas um branch `THEN` só aceita uma expressão (sem `LET`, `THROW`, `BREAK` ou duas statements); use a sintaxe de bloco em queries novas. samples/doc-reference-query-language-statements-if-else.mdx:36,37
- O `RETURN` pode preceder o `IF` inteiro ou ser omitido (o valor da última expressão é o retorno do scope). samples/doc-reference-query-language-statements-if-else.mdx:57,59,83,85
- `IF` serve como subquery em outro statement: `UPSERT person SET railcard = IF age <= 10 { 'junior' } ELSE IF age <= 21 { 'student' } ELSE IF age >= 65 { 'senior' } ELSE { NULL };`. samples/doc-reference-query-language-statements-if-else.mdx:167,176,177,178,179,180

### `FOR`

`FOR @item IN @iterable { @block };`. Itera valores de um array (ou range de inteiros). samples/doc-reference-query-language-statements-for.mdx:9,19,20,21

```surql
FOR $name IN ['Tobie', 'Jaime'] {
	CREATE type::record('person', $name) CONTENT {
		name: $name
	};
};
FOR $year IN 0..=2024 {
    CREATE historical_events SET
        for_year = $year,
        events = "To be added";
};
```

samples/doc-reference-query-language-statements-for.mdx:45,46,47,48,49,80,81,82,83

Limitação: um `FOR` não modifica itens fora do próprio scope, então `$init += $num` dentro do loop é erro de parse (`assignment operators are only allowed in SET and DUPLICATE KEY UPDATE clauses`). Use `array::fold`/`array::reduce`: `(<array>1..=3).reduce(|$one, $two| $one + $two);` retorna `6`. samples/doc-reference-query-language-statements-for.mdx:12,116,119,120,122,123,128,138,142

### `RETURN`

`RETURN @value` retorna um valor ou o resultado de uma query e encerra o contexto (função, closure, bloco). samples/doc-reference-query-language-statements-return.mdx:9,17

```surql
RETURN 123;
RETURN "I am a string!";
RETURN { prop: "value" };
RETURN SELECT * FROM person;
RETURN (CREATE person).id;
```

samples/doc-reference-query-language-statements-return.mdx:56,57,58,59,60,63,64

Valores sozinhos têm `RETURN` implícito, então `123;` retorna o mesmo. samples/doc-reference-query-language-statements-return.mdx:67,90

### `THROW`

`THROW @error` aborta a execução e retorna o erro ao cliente; aceita qualquer valor (string, objeto, até o resultado de um `SELECT`). samples/doc-reference-query-language-statements-throw.mdx:9,18,70,88

```surql
THROW "some error message";
```

samples/doc-reference-query-language-statements-throw.mdx:43

Dentro de uma transação ele cancela tudo: `BEGIN; ... IF account:one.dollars < 0 { THROW ... }; COMMIT;` faz o `COMMIT` falhar com `Cannot COMMIT: the transaction was aborted due to a prior error`. samples/doc-reference-query-language-statements-throw.mdx:120,126,127,129,111,115

## Idioms: paths que navegam e moldam

Um idiom é uma sequência de partes que define o caminho até um valor; cada parte é um field, index, all, last, where, method, graph, destructure, optional ou recurse. samples/doc-reference-query-language-language-primitives-idioms.mdx:11,13,15,16,17,18,19,20,21,22,23,24

| Tarefa | Parte | Exemplo |
| --- | --- | --- |
| Ler campo aninhado | `.field` | `SELECT address.city FROM person;` samples/doc-reference-query-language-language-primitives-idioms.mdx:32,115 |
| Ler elemento por posição | `[0]` | `[1,2,3][0]` samples/doc-reference-query-language-language-primitives-data-types-arrays.mdx:31 |
| Ler o último | `[$]` | `[76, 83, 69, 73][$]` → `73` samples/doc-reference-query-language-language-primitives-idioms.mdx:582 |
| Todos os elementos/campos | `.*` ou `[*]` | `SELECT results.* FROM student;` samples/doc-reference-query-language-language-primitives-idioms.mdx:275,321 |
| Chamar função | `.method()` | `SELECT *, name.uppercase() FROM person;` samples/doc-reference-query-language-language-primitives-idioms.mdx:38,728 |
| Achatar um nível | `...` | `[[1, 2], 3, [[4]], []]...` → `[1, 2, 3, [4]]` samples/doc-reference-query-language-language-primitives-idioms.mdx:642 |
| Parada segura em campo ausente | `.?` | `SELECT person.spouse.?.name FROM person;` samples/doc-reference-query-language-language-primitives-idioms.mdx:39,824 |
| Destruturar objeto | `.{ }` | `SELECT obj.{ a, c.{ e, f } } FROM ONLY person:1;` samples/doc-reference-query-language-language-primitives-idioms.mdx:40,1105 |
| Navegar grafo | `->` / `<-` | `RELATE ...` + `->knows->` samples/doc-reference-query-language-language-primitives-idioms.mdx:41 |
| Recursão | `{..}` e `@` | samples/doc-reference-query-language-language-primitives-idioms.mdx:42 |

Detalhes que mudam resultados:

- `.*` sobre `NONE`, `NULL` ou escalar resulta em `NONE`; em array misto, busca registros ligados e deixa não-registros intactos (registro inexistente → `NONE`). samples/doc-reference-query-language-language-primitives-idioms.mdx:399,415,416,417,420,442,448
- Desde 3.0, `.*` sobre objeto retorna o próprio objeto (no 2.x retornava array de valores). samples/doc-reference-query-language-language-primitives-idioms.mdx:456,465
- `...` remove só um nível; repita (`$value......`) para mais. Diferente de `.flatten()`, `...` devolve valores não-array inalterados. Em `post:3.comments.tags...` cada elemento achata separado; `(post:3.comments.tags)...` achata o resultado inteiro. samples/doc-reference-query-language-language-primitives-idioms.mdx:649,676,693,696
- `.?` era `?` antes do 3.0.0; método chamado em campo ausente falha, e `.?` antes do método pula a chamada. samples/doc-reference-query-language-language-primitives-idioms.mdx:800,858
- `name.uppercase()` é `string::uppercase(name)`. samples/doc-reference-query-language-language-primitives-idioms.mdx:745,747,769,792

## Operadores e precedência

`AND`/`OR` retornam o **valor**, não um booleano: `10 AND 20 AND 30;` → `30`, e `0 OR false OR 10;` → `10`. samples/doc-reference-query-language-language-primitives-operators.mdx:526,536,540,546,556,560

```surql
!(TRUE OR FALSE);   //- false
NULL ?? 0 ?? false ?? 10;   //- 0
NULL ?: 0 ?: false ?: 10;   //- 10
```

samples/doc-reference-query-language-language-primitives-operators.mdx:579,637,657

- `??` (null coalescing) devolve o valor da esquerda a menos que ele seja `NONE` ou `NULL`; um valor falsy mas presente (`0`, `''`, `false`) é mantido. `?:` substitui qualquer valor falsy. samples/doc-reference-query-language-language-primitives-operators.mdx:627
- `!!` é `!` duas vezes, para testar truthiness. samples/doc-reference-query-language-language-primitives-operators.mdx:609,619
- `INSIDE` (ou `∈`, `IN`) testa se um valor está contido em outro array/string/geometria, ou se uma chave existe em um objeto (com o nome do campo como string antes de `IN`). samples/doc-reference-query-language-language-primitives-operators.mdx:1404,1414,1429,1458
- `!` dentro de `UPDATE` alterna um booleano, porque o lado direito de `SET` lê o valor antes do statement: `UPDATE light:one SET on = !on;`. samples/doc-reference-query-language-language-primitives-operators.mdx:586,598,599

Precedência, do mais forte ao mais fraco: `Range` (`..`), `Unary` (`!`, `+`, `-`) e `Cast` (mesmo nível, aplicados da direita para a esquerda), `Power` (`**`), `MulDiv` (`*`, `/`, `÷`, `%`), `AddSub` (`+`, `-`), `Relation` (`<=`, `>=`, `CONTAINS`, `INSIDE`, `INTERSECTS`, `IN`…), `Equality` (`=`, `IS`, `==`, `!=`, `?=`, `@`…), `And` (`&&`, `AND`), `Or` (`||`, `OR`) e, o mais fraco, `Nullish` (`?:`, `??`). samples/doc-reference-query-language-language-primitives-operators.mdx:1959,1971,1982,1990,1998,2006,2014,2022,2030,2038,2046,2054

Por isso `1 ?? 2 AND false` parseia como `1 ?? (2 AND false)` e retorna `1`. samples/doc-reference-query-language-language-primitives-operators.mdx:2060

## Parâmetros no contexto de statements

Além de `LET`, cada statement expõe variáveis reservadas: `$before`/`$after` (valores antes/depois de uma mutação), `$session` (contexto da sessão), `$parent` (valor da query primária dentro de subquery), `$this`/`$self`, `$value`, `$input`, `$event`. samples/doc-learn-querying-surrealql-statements-and-values.mdx:69,70,71 samples/doc-reference-query-language-language-primitives-parameters.mdx:264

Parâmetros persistem pela conexão e podem ser reusados entre namespaces/databases; em outra namespace, o mesmo `$billy` pode ser recriado. samples/doc-reference-query-language-language-primitives-parameters.mdx:87,107,108,111,112,115 Redefinir dentro de um scope sombreia o valor até o scope terminar. samples/doc-reference-query-language-language-primitives-parameters.mdx:165,181,186,187,190,193,194

Clients passam parâmetros como JSON, convertido para tipos SurrealDB quando a query roda: samples/doc-reference-query-language-language-primitives-parameters.mdx:245

```javascript
let people = await surreal.query("SELECT * FROM article WHERE status INSIDE $status", {
  status: ["live", "draft"],
});
```

samples/doc-reference-query-language-language-primitives-parameters.mdx:248,249,250

## Resumo de Pontos-Chave

- Três famílias: recursos (`DEFINE`/`USE`/`INFO`), fluxo de controle (transações, loops, `THROW`) e query (`CREATE`/`INSERT`/`RELATE`/`DELETE`). samples/doc-learn-querying-surrealql-statements-and-values.mdx:13,15,16,17
- `CREATE` erra se o ID existe; `UPDATE` não cria; `UPSERT` cria ou atualiza; `INSERT` traz dados por registro; `RELATE` cria arestas. samples/doc-reference-query-language-statements-create.mdx:9 samples/doc-reference-query-language-statements-update.mdx:15 samples/doc-reference-query-language-statements-upsert.mdx:9
- `CONTENT` substitui (ignora `READONLY`) e `MERGE` atualiza parcialmente. samples/doc-reference-query-language-statements-update.mdx:903,945
- Desde 3.3.0, `WHERE` roda antes da cláusula de dados em `UPDATE`/`UPSERT`. samples/doc-reference-query-language-statements-update.mdx:688
- `FOR` não altera variáveis externas; use `array::fold`/`array::reduce`. samples/doc-reference-query-language-statements-for.mdx:12,128
- `AND`/`OR` retornam o valor; `??` só troca em `NONE`/`NULL`, `?:` troca em qualquer falsy. samples/doc-reference-query-language-language-primitives-operators.mdx:536,627
- `Nullish` (`??`, `?:`) é o operador de menor precedência. samples/doc-reference-query-language-language-primitives-operators.mdx:2054
- `$access`, `$auth`, `$token` e `$session` são protegidos e nunca podem ser setados. samples/doc-reference-query-language-language-primitives-parameters.mdx:264
