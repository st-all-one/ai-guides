# 05 - Grafos e traversals

Sistema fixado: SurrealDB 4.0.2. O instantâneo de documentação descreve a série 4.x e, em alguns trechos, comportamento marcado como posterior (4.1); esses trechos são sinalizados ou marcados `[não verificado]` para a versão fixada.

## Modelo mental: nó, edge e propriedade

Um grafo em SurrealDB tem três elementos: **nós** (registros comuns em tabelas como `person`), **edges** (tabelas de relação criadas por `RELATE`) e **propriedades** em ambos, inclusive no edge (peso, carimbo de tempo). O modelo é o da tripla semântica `sujeito -> predicado -> objeto`, isto é, `in -> id -> out`.

```text
nó (in)  --  edge (id)  --  nó (out)
```

- Conexões são "cidadãs de primeira classe", não chaves estrangeiras: podem ser percorridas diretamente pela sintaxe de setas samples/doc-learn-data-models-graph-overview.mdx:14
- Edges também carregam propriedades, representando contexto ou metadados da relação samples/doc-learn-data-models-graph-overview.mdx:16
- Tripla `subject -> predicate -> object` ou `node -> edge -> node` samples/doc-learn-data-models-graph-overview.mdx:42-48

## `record link` versus `graph edge`

Um **record link** é apenas um campo que guarda um record id; um **graph edge** é uma tabela própria com `in`/`out`. A escolha é a primeira decisão de modelagem.

| Dimensão | Record link | Graph edge (`RELATE`) |
| --- | --- | --- |
| Onde mora | Campo dentro do registro | Tabela separada, um registro por relação |
| Metadados da relação | Só via campos da outra ponta ou `ON DELETE` | Campos nativos no edge (`SET`/`CONTENT`) |
| Sintaxe de consulta | Caminho de campo (`comments.text`) | Setas (`->wrote->comment`, `<-wrote<-user`) |
| Integridade referencial | `REFERENCE` + `ON DELETE` | Edge é removido se qualquer ponta for deletada |
| Segundo sentido | Precisa de `REFERENCE`/subquery | Nativo (`<-` e `<->`) |

Fontes da tabela:

- Um record link é um ponteiro direto, eficiente, que evita table scans samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:14
- Graph relations ficam em tabela separada, guardam dados junto da relação e têm sintaxe própria para construir e visualizar edges samples/doc-reference-query-language-statements-relate.mdx:39-41
- Bidirecionalidade e integridade referencial só existem em links se definidos com `REFERENCE` samples/doc-reference-query-language-statements-relate.mdx:43
- Edge records `in`/`out` são campos obrigatórios; uma edge table sempre tem exatamente um `in` e um `out` samples/doc-reference-query-language-statements-relate.mdx:33, samples/doc-reference-query-language-statements-relate.mdx:292

### Quando preferir cada um

Record links ganham quando performance é prioridade, não há consultas multi-hop complexas e o schema deve declarar o que acontece na deleção (`ON DELETE`):

> **Record links are preferred if:** Performance is the top priority. You do not need very complex multi-hop graph queries. You want the schema to declare what happens when a linked record is deleted (cascade, refuse, ignore, etc.)

samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:532-536

Graph relations ganham quando se quer criar links sem pré-definir cada campo, ligar vários tipos numa só instrução (`RELATE person:one->wrote->[blog:one, book:one, comment:one]`), fazer padrões multi-hop expressivos ou visualizar edges no Studio:

samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:540-544

Edge é **quase obrigatório** quando a relação carrega metadados que não pertencem nem à origem nem ao destino (momento em que um usuário postou um comentário, IP, dispositivo) samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:546.

### Semântica de deleção

- Record links: comportamento rico via `REFERENCE ON DELETE IGNORE|UNSET|CASCADE|REJECT|THEN`, permitindo mover o id para um histórico antes de removê-lo samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:587, samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:624-629
- Graph edges: se **qualquer** ponta é deletada, o edge é removido samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:589
- O padrão de `REFERENCE` sem cláusula é `ON DELETE IGNORE`: o link permanece apontando para um registro inexistente samples/doc-reference-query-language-language-primitives-record-references.mdx:352, samples/doc-reference-query-language-language-primitives-record-references.mdx:377

```surql
DEFINE FIELD comments ON person TYPE option<array<record<comment>>>
    REFERENCE ON DELETE THEN {
        UPDATE $this SET
            deleted_comments += $reference,
            comments -= $reference;
    };
```
samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:624-629

## Criando relações com `RELATE`

```syntax
RELATE [ ONLY ] [ OR UPDATE ] @from_record -> @table | @edge_record -> @to_record
	[ CONTENT @value | SET @field = @value ... ]
	[ RETURN NONE | RETURN BEFORE | RETURN AFTER | RETURN DIFF
	  | RETURN @statement_param, ... | RETURN VALUE @statement_param ]
	[ TIMEOUT @duration ]
;
```
samples/doc-reference-query-language-statements-relate.mdx:51-58

```surql
CREATE product:crystal_cave SET name = "The Crystal Cave", price = 5;
CREATE person:brian SET address = "555 Brian Street";
RELATE person:brian->order-> product:crystal_cave
  SET quantity = 2;
```
samples/doc-learn-data-models-graph-creating-relations.mdx:71-74

Após o `RELATE`, o edge tem `in` (lado esquerdo), `out` (lado direito) e `id` gerado samples/doc-learn-data-models-graph-creating-relations.mdx:42-44.

### Armadilhas do `RELATE`

| Armadilha | Comportamento | Mitigação |
| --- | --- | --- |
| Pontas inexistentes | `RELATE` cria a relação mesmo assim; consulta retorna `[]` até os registros existirem | `DEFINE TABLE ... ENFORCED` samples/doc-reference-query-language-statements-relate.mdx:71 |
| Edge duplicado com mesmo `id` | Erro "record exists" em vez de sobrescrever | `UPDATE` ou `RELATE OR UPDATE` samples/doc-reference-query-language-statements-relate.mdx:74 |
| Relação simétrica duplicada | `a->b` e `b->a` são dois edges | Índice `UNIQUE` sobre chave ordenada |
| Direção invertida | Nada impede `article->wrote->person` | `DEFINE FIELD in/out` com tipos |

`ENFORCED` transforma a relação em erro quando a ponta não existe:

```surql
DEFINE TABLE likes TYPE RELATION IN person OUT person ENFORCED;
RELATE person:one->likes->person:two;
-- erro: "The record 'person:one' does not exist"
```
samples/doc-learn-data-models-graph-creating-relations.mdx:724-729

Restringir direções com tipos de campo:

```surql
DEFINE FIELD in  ON TABLE wrote TYPE record<person>;
DEFINE FIELD out ON TABLE wrote TYPE record<article>;
```
samples/doc-reference-query-language-statements-relate.mdx:286-287

### Relação simétrica com índice único

Para "entre iguais" (amizade, casamento, cidades-irmãs), o lado `in`/`out` não importa, mas deve existir no máximo um edge por par. A chave é o par ordenado:

```surql
DEFINE FIELD key
    ON TABLE friends_with
    VALUE <string>array::sort([in, out]);
DEFINE INDEX only_one_friendship
    ON TABLE friends_with
    FIELDS key
    UNIQUE;
```
samples/doc-learn-data-models-graph-creating-relations.mdx:545-551

O segundo `RELATE` na direção oposta falha com "Database index `only_one_friendship` already contains '[person:one, person:two]'" samples/doc-learn-data-models-graph-creating-relations.mdx:586-590. Alternativa ad hoc: `INSERT RELATION` com `id` explícito derivado dos dois ids (erro "Database record ... already exists") samples/doc-learn-data-models-graph-creating-relations.mdx:611-640.

## Estrutura do edge

| Campo | Conteúdo | Observação |
| --- | --- | --- |
| `id` | id do edge (`wrote:bpbrj…`) | Gerado por padrão; pode ser escolhido |
| `in` | registro do lado esquerdo do `RELATE` | Obrigatório |
| `out` | registro do lado direito | Obrigatório |
| demais campos | `SET`/`CONTENT` | Livre, com schema opcional |

A seta apontando **para** o edge corresponde a `in`; na direção oposta, `out` samples/doc-reference-query-language-statements-relate.mdx:1097. As duas formas de consulta (seta e tabela do edge) alcançam os mesmos edges; a seta serve para continuar até as pontas, a tabela para perguntas sobre o próprio edge samples/doc-learn-data-models-graph-graph-traversal.mdx:614.

## Sintaxe de traversal

| Forma | Significado | Fonte |
| --- | --- | --- |
| `->wrote->post` | segue edges `wrote` saindo do registro | samples/doc-learn-data-models-graph-graph-traversal.mdx:35-40 |
| `<-wrote<-users` | segue edges `wrote` entrando, voltando para `users` | samples/doc-learn-data-models-graph-graph-traversal.mdx:65-69 |
| `<->friends_with<->person` | ambos os sentidos | samples/doc-learn-data-models-graph-graph-traversal.mdx:1156 |
| `->(wrote, likes)->?` | várias tabelas, `?` = qualquer | samples/doc-learn-data-models-graph-graph-traversal.mdx:483, samples/doc-learn-data-models-graph-graph-traversal.mdx:519 |
| `->(likes WHERE score > 8)` | filtro no edge durante o scan | samples/doc-learn-querying-performance-performance-best-practices.mdx:280 |
| `->(SELECT * FROM follows ORDER BY since LIMIT 2 START 0)` | página de edges com cláusulas | samples/doc-learn-data-models-graph-graph-traversal.mdx:650-652 |
| `user:mcuserson.{ name, cats: ->likes->cat }` | destructuring a partir do id | samples/doc-learn-data-models-graph-graph-traversal.mdx:320 |
| `comment:one<-wrote<-user` | traversal direto de um record id, sem `SELECT` | samples/doc-learn-data-models-graph-graph-traversal.mdx:286-287 |

### Filtro no parêntese versus colchetes

```surql
-- Parêntese: predicado do scan do edge
SELECT VALUE ->(wrote WHERE location = "Arizona")->comment FROM ONLY user:mcuserson;
-- Colchetes: filtro de array aplicado depois de percorrer todos os edges
->wrote[WHERE location = "Arizona"]->comment
```

Ambos retornam os mesmos registros, mas só o parêntese vira predicado do scan: "Inside the parentheses the condition is part of the path instead, and becomes the edge scan's own predicate, so edges that fail it are never followed" samples/doc-learn-data-models-graph-graph-traversal.mdx:428, samples/doc-learn-data-models-graph-graph-traversal.mdx:387. Em registro com milhares de edges, apenas o parêntese continua rápido samples/doc-learn-data-models-graph-graph-traversal.mdx:428. Com `INLINE` no campo do edge, o filtro é testado enquanto a travessia varre, sem ler o edge inteiro samples/doc-learn-querying-performance-performance-best-practices.mdx:280.

### Tipos de retorno e `ONLY`

- Uma traversal **sempre retorna array**, mesmo com um único edge samples/doc-learn-data-models-graph-graph-traversal.mdx:77
- `[0]` assume um único elemento e ignora silenciosamente os demais samples/doc-learn-data-models-graph-graph-traversal.mdx:123
- `SELECT ... FROM ONLY ->has_card->card` retorna um valor ou erro `Expected a single result output when using the ONLY keyword` samples/doc-learn-data-models-graph-graph-traversal.mdx:151, samples/doc-learn-data-models-graph-graph-traversal.mdx:184

### Records sem edges

Array vazio é falsy, então `!` seleciona quem não tem edge naquela direção:

```surql
SELECT VALUE id FROM thing WHERE !->child_of;  -- raízes
SELECT VALUE id FROM thing WHERE !<-child_of;  -- folhas
```
samples/doc-learn-data-models-graph-graph-traversal.mdx:743-748

Cada registro verifica apenas os próprios edges; não é preciso coletar ids de filhos antes samples/doc-learn-data-models-graph-graph-traversal.mdx:751.

## Fan-out, duplicatas e flattening

Uma traversal **achata** os resultados no formato do caminho. Partindo de quatro funcionários e subindo/descendo a hierarquia `works_for`, o resultado é um array por ponto de partida, cada um contendo todos os funcionários alcançados: "The result is four arrays, one for each starting employee" samples/doc-learn-data-models-graph-graph-traversal.mdx:796-798.

Consequências práticas:

1. **Fan-out multiplica**: um nível intermediário com N filhos produz N resultados por origem.
2. **Repeats contam caminhos**: "a path through a shared record returns a record once for every route that reaches it, so the repeats count the connections" samples/doc-learn-data-models-graph-graph-traversal.mdx:1083.
3. **Nível intermediário some**: `->has->category->has->item` devolve todos os items num único array, sem as categorias samples/doc-learn-data-models-graph-graph-traversal.mdx:895.
4. Para preservar a hierarquia, pare no nível intermediário e continue com destructuring `.{ }` samples/doc-learn-data-models-graph-graph-traversal.mdx:954.

Ranking por conexões compartilhadas usando as repetições:

```surql
LET $post = post:a;
SELECT title, count() AS shared
FROM ($post->tagged->tag<-tagged<-post).filter(|$p| $p != $post)
GROUP BY title
ORDER BY shared DESC;
```
samples/doc-learn-data-models-graph-graph-traversal.mdx:1136-1140

`flatten()` explícito em cada passo produz uma lista plana em vez da estrutura alinhada ao caminho samples/doc-learn-data-models-graph-graph-traversal.mdx:849.

## Caminhos recursivos

| Sintaxe | Efeito | Fonte |
| --- | --- | --- |
| `@.{n}` | repete o caminho até n níveis | samples/doc-learn-data-models-graph-recursive-traversals.mdx:161-163 |
| `@.{m..n}` / `.{..}` | faixa; aberta vai até 256 | samples/doc-learn-data-models-graph-recursive-traversals.mdx:390 |
| `.{..+collect}` | coleta todos os registros visitados | samples/doc-learn-data-models-graph-recursive-traversals.mdx:336-341 |
| `.{..+shortest=alvo}` | caminho mais curto | samples/doc-learn-data-models-graph-recursive-traversals.mdx:443 |
| `+weight=($l.cost)` | peso do edge nomeado com marker `$l` | samples/doc-learn-data-models-graph-recursive-traversals.mdx:449 |
| `+budget=30` | explora até o orçamento | samples/doc-learn-data-models-graph-recursive-traversals.mdx:496-500 |

Profundidade entre 1 e 256, número único ou faixa; a faixa para no último nível que tem registros samples/doc-reference-query-language-statements-relate.mdx:2162.

Caminhos recursivos não são exclusivos de grafos: um record link recursa com a mesma sintaxe, sem edges:

```surql
CREATE cat:one   SET likes = cat:two;
CREATE cat:two   SET likes = cat:three;
CREATE cat:three SET likes = cat:one;
cat:one.{1..3}.likes;
//- cat:one
```
samples/doc-learn-data-models-graph-recursive-traversals.mdx:291-295

Cada passo precisa produzir um registro ou array de registros; qualquer outro valor encerra a consulta samples/doc-learn-data-models-graph-recursive-traversals.mdx:302.

### Ciclos e explosão combinatória

Com dois registros que se curtem, `person:one.{..}->likes->person` roda até o limite e retorna `'Exceeded the idiom recursion limit of 256.'` samples/doc-learn-data-models-graph-recursive-traversals.mdx:538, samples/doc-learn-data-models-graph-recursive-traversals.mdx:542. Com três registros mutuamente ligados, o número de resultados dobra a cada nível; a 256 níveis seriam $2^{256}$ registros samples/doc-learn-data-models-graph-recursive-traversals.mdx:545, samples/doc-learn-data-models-graph-recursive-traversals.mdx:649.

Safeguard obrigatório em experimento com faixa aberta:

```surql
SELECT @.{..}.{ id, likes: ->likes->person.@ } FROM person TIMEOUT 1s;
```
samples/doc-learn-data-models-graph-recursive-traversals.mdx:675

Custo de rota com pesos. `+shortest` valida no binário 4.0.2; `+weight=...` aparece no
snapshot de docs, mas o parser 4.0.2 o rejeita (`Unexpected option 'weight' expected
'inclusive'`), então as duas últimas linhas ficam `[não verificado]` para a versão fixada:

```surql
depot:hub.{..+shortest=depot:shop}(->lane->depot);                       -- menos lanes
-- 4.1+ [não verificado no binário 4.0.2]:
-- depot:hub.{..+shortest=depot:shop+weight=($l.days)}(->($l = lane)->depot); -- mais rápido
-- depot:hub.{..+shortest=depot:shop+weight=($l.cost)}(->($l = lane)->depot); -- mais barato
```
samples/doc-learn-data-models-graph-recursive-traversals.mdx:443-450

## Decisão: qual primitiva de grafo usar

| Necessidade | Escolha | Evidência |
| --- | --- | --- |
| Metadados na relação, multi-hop | Edge table | samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:546 |
| Máxima performance de leitura, relações simples | Record link | samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:534 |
| Segundo sentido frequente em links | `REFERENCE` + campo `COMPUTED <~` | samples/doc-reference-query-language-language-primitives-record-references.mdx:156-159 |
| Exatamente uma relação por par | Índice `UNIQUE` em `in, out` ou chave ordenada | samples/doc-reference-query-language-statements-relate.mdx:246-248, samples/doc-learn-data-models-graph-creating-relations.mdx:545-551 |
| Contar inversos por registro | `count(<~comment)` | samples/doc-reference-query-language-functions-database-functions-count.mdx:198 |
| Explorar conectividade desconhecida | `->?->?` | samples/doc-learn-data-models-graph-graph-traversal.mdx:526 |

## Padrões de knowledge graph

- Nós = records (`person`, `document`, `concept`); edges = tabelas de relação via `RELATE` samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:22-25
- Edges são registros de primeira classe, então metadados ficam na relação samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:27
- Tipos genéricos exigem filtro (`->(wrote WHERE type = "blog")->item`); tipos finos (`blogged`, `commented`) deixam a semântica explícita no grafo samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:135, samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:172
- Múltiplos edges cabem numa consulta só (`->(blogged, commented)->(blog, comment)`); o custo é apenas nomear mais tabelas samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:209, samples/doc-learn-data-models-graph-knowledge-graph-patterns.mdx:241-242

## Resumo de Pontos-Chave

- Um grafo SurrealDB é `nó -> edge -> nó`; edges são tabelas reais com `in`/`out` obrigatórios e exatamente um de cada samples/doc-reference-query-language-statements-relate.mdx:30-33, samples/doc-reference-query-language-statements-relate.mdx:292.
- Record link é ponteiro em campo, evita table scans; graph relation é tabela separada com dados próprios e sintaxe de setas samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:14, samples/doc-reference-query-language-statements-relate.mdx:39-41.
- Deletar qualquer ponta apaga o edge; record links seguem `REFERENCE ON DELETE` (padrão `IGNORE`) samples/doc-learn-data-models-graph-record-links-vs-graph-relations.mdx:589, samples/doc-reference-query-language-language-primitives-record-references.mdx:352.
- Traversal sempre retorna array; `ONLY` converte em valor único ou erro samples/doc-learn-data-models-graph-graph-traversal.mdx:77, samples/doc-learn-data-models-graph-graph-traversal.mdx:184.
- `->(edge WHERE cond)` filtra durante o scan; `->edge[WHERE cond]` filtra depois e escala mal samples/doc-learn-data-models-graph-graph-traversal.mdx:428.
- O caminho achata e repete por rota: repetições medem conexões compartilhadas samples/doc-learn-data-models-graph-graph-traversal.mdx:1083.
- Faixa recursiva aberta para em 256 níveis; em grafo com ciclo use `TIMEOUT` samples/doc-learn-data-models-graph-recursive-traversals.mdx:390, samples/doc-learn-data-models-graph-recursive-traversals.mdx:511.
