# 08 - Transações, concorrência e idempotência

SurrealDB é ACID: o trabalho dentro de uma transação commita por inteiro ou sofre rollback sem
efeito parcial (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:9`). Por default,
**cada statement SurrealQL roda na própria transação**, incluindo efeitos colaterais como eventos
definidos; um único `CREATE`, `UPDATE` ou `SELECT` já é atômico
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:9`). Este capítulo cobre quando
agrupar statements, o que a concorrência permite ver e como tornar retries seguros.

## Transação implícita vs manual

| Necessidade | Forma | Fonte |
|---|---|---|
| Uma mudança cabe em um statement | Nada a fazer: já é atômica | `samples/doc-learn-database-basics-transactions.mdx:213` |
| Várias statements devem commitar juntas | `BEGIN` … `COMMIT` | `samples/doc-learn-database-basics-transactions.mdx:28` |
| Descartar o trabalho sem erro | `CANCEL` no lugar de `COMMIT` | `samples/doc-learn-database-basics-transactions.mdx:166` |
| Abortar condicionalmente | `THROW` dentro da transação | `samples/doc-learn-database-basics-transactions.mdx:93` |
| Bloco/expressão atômica sem `BEGIN` | `{ … }` ou corpo de função | `samples/doc-learn-querying-concepts-and-guides-transactions.mdx:284` |

Os três statements de controle são:

```text
BEGIN [ TRANSACTION ];
COMMIT [ TRANSACTION ];
CANCEL [ TRANSACTION ];
```
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:33-37`)

`BEGIN` abre, `COMMIT` torna as mudanças permanentes e `CANCEL` desfaz; se qualquer statement
falhar, a transação inteira sofre rollback
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:39`).

> ⚠️ `BEGIN`, `COMMIT` e `CANCEL` só valem como statements de topo. Dentro de bloco, `IF`/`ELSE`,
> loop, closure, função ou corpo de evento são erro de parse; para cancelar de dentro de um bloco,
> use `THROW` (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:41`).

### Transferência atômica

```surql
CREATE account:alice SET balance = 100;
CREATE account:bob SET balance = 20;

BEGIN;
UPDATE account:alice SET balance -= 30;
UPDATE account:bob SET balance += 30;
COMMIT;

SELECT id, balance FROM account;
```
(`samples/doc-learn-database-basics-transactions.mdx:67-75`)

### Rollback por regra de negócio

```surql
BEGIN;
UPDATE account:alice SET balance -= 150;
UPDATE account:bob SET balance += 150;
IF account:alice.balance < 0 {
	THROW 'Alice does not have enough money';
};
COMMIT;
```
(`samples/doc-learn-database-basics-transactions.mdx:136-142`)

As duas atualizações rodaram antes da checagem, mas os saldos ficam inalterados: dentro da
transação cada update reporta “The query was not executed due to a failed transaction”, o `THROW`
reporta a mensagem e o `COMMIT` reporta que a transação já estava abortada
(`samples/doc-learn-database-basics-transactions.mdx:160`).

### Implicit transactions e blocos

Blocos e corpos de função também são transações implícitas: commitam ao terminar e sofrem rollback
se algo falhar (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:284`). Um
`RETURN` cedo é controle de fluxo, não falha, e o que já foi feito fica
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:286`). Já um `THROW` desfaz tudo
o que o bloco escreveu (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:304`).

Uma sequência solta de statements não é um bloco: cada um commita sozinho, então um `THROW` no
meio reporta erro sem desfazer os anteriores
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:328`).

## Snapshot isolation

Toda transação roda sob **snapshot isolation**, salvo se pedir serializable
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:398`). Ela vê um ponto
consistente do banco no início, e essa visão fica estável durante toda a vida da transação: leituras
não observam escritas concorrentes até o commit
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:398`).

No commit, o engine checa **write conflicts**: se duas transações concorrentes modificaram a mesma
chave, o commit posterior falha com erro de conflito e precisa ser reexecutado; não há merge
silencioso de last-writer-wins (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:402`).

| Anomalia | Protegida? | Observação |
|---|---|---|
| Dirty reads | Sim | Nunca lê dado não commitado (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:414`) |
| Non-repeatable reads | Sim | Releitura na mesma transação devolve o mesmo valor (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:415`) |
| Lost updates na mesma chave | Sim | Duas escritas concorrentes não commitam; uma tenta de novo (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:416`) |
| Write skew | Opt-in | Coberta por `FOR UPDATE` ou `SERIALIZABLE` (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:417`) |

O nível é o mesmo em embedded, servidor, single-node e distribuído, em SurrealKV, SurrealMX,
SurrealDS e TiKV; a camada de query impõe o contrato qualquer que seja o storage
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:406`).

## Conflitos, retry e o servidor

Um statement fora de `BEGIN`/`COMMIT` que perde um write conflict é reexecutado pelo servidor: até
10 tentativas, com espera aleatória curta, dentro do timeout do statement; cada tentativa lê o dado
como está naquele momento (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:440`).
O erro chega ao cliente só quando todas falham ou o timeout estoura.

O servidor **não** reexecuta:

- um statement dentro de bloco `BEGIN … COMMIT`, onde o conflito é da transação e o cliente decide;
- algo com efeito fora da transação, como `http::` ou escrita em bucket, que seria repetido;
- quando o resultado do commit é desconhecido.
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:442`,
`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:443`,
`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:444`)

Portanto retry no aplicativo é obrigatório para blocos manuais e para statements que ainda retornam conflito depois das tentativas do servidor (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:448`). Sob carga, a taxa de conflitos aparece em métricas como `surrealdb_transaction_conflicts_total` (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:450`).

Mantenha transações curtas e toque o menor número de chaves possível: transações longas que se sobrepõem em chaves quentes geram mais conflitos (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:452`).

## Unicidade sob concorrência

Um índice `UNIQUE` é a forma de fazer um insert acontecer exatamente uma vez: duas transações concorrentes com o mesmo valor escrevem a mesma chave de índice, e a checagem de conflito no commit se aplica a ela (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:460`).

```surql
DEFINE INDEX unique_key ON notification FIELDS key UNIQUE;

BEGIN;
CREATE notification SET key = 'invoice-2041-sent';
COMMIT;
```
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:465-471`)

Nenhuma espera pela outra: cada uma checa o índice contra o próprio snapshot, onde o registro não commitado da outra não existe. A primeira que commita vence; a segunda falha no `COMMIT` com conflito retentável e nenhuma escrita é mantida. No retry, o snapshot já contém o registro commitado e o insert falha com o erro de unicidade (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:462`).

`INSERT IGNORE` e `INSERT ... ON DUPLICATE KEY UPDATE` são seguros da mesma forma, mas decidem contra o snapshot: se outra transação commitar antes, esta falha com conflito retentável em vez de pular/atualizar. No retry, o statement vê o registro e age normalmente (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:478`).

Uma checagem de existência escrita na query **não** dá essa garantia: sem índice único, duas transações veem “não existe” e ambas criam (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:480`).

## Write skew e `FOR UPDATE`

Write skew acontece quando duas transações leem estados sobrepostos, decidem independentemente e ambas commitam, embora o efeito combinado quebre um invariante (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:513`). Exemplo: dois médicos de plantão, cada um confere que o outro continua e assina saída; juntos, ninguém fica de plantão (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:515`).

`SELECT ... FOR UPDATE` inscreve um registro que a transação só leu na mesma checagem de conflito do commit. Ela só commita se ninguém escreveu naquele registro depois do snapshot; caso contrário `COMMIT` falha e a transação é retentada (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:527`).

```surql
CREATE doctor:ana SET on_call = true;
CREATE doctor:ben SET on_call = true;

BEGIN;
LET $other = SELECT * FROM ONLY doctor:ben FOR UPDATE;
IF $other.on_call {
    UPDATE doctor:ana SET on_call = false;
};
COMMIT;
```
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:552-566`)

Três propriedades além da garantia básica
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:571`,
`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:572`,
`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:573`):

- Não bloqueia escritores concorrentes; o custo cai na transação leitora, que falha no commit e retenta.
- Um registro ausente também é coberto: ler um ID inexistente registra o ID, então uma criação concorrente invalida o commit; é o que torna `FOR UPDATE` seguro para get-or-create.
- A statement que contém o `FOR UPDATE` passa a ser classificada como escrita.

| Aspecto | Comportamento |
|---|---|
| Alvos | Só record IDs, literais ou por parâmetro (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:577`) |
| Modelo | Otimista: sem lock, sem espera; conflito no `COMMIT` de quem leu (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:578`) |
| Granularidade | Um registro por vez; tabelas, ranges e predicados não são travados (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:579`) |
| Requisito | Transação que commita; contexto read-only rejeita (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:580`) |
| Backends | Todos os storages; sem caminho de conflito, a cláusula é recusada, nunca rebaixada (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:581`) |
| Conflitos de cláusula | Não combina com `VERSION`, `GROUP BY`, `SPLIT` ou `LIMIT` multi-target (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:582`) |

## Serializable isolation

`BEGIN ISOLATION LEVEL SERIALIZABLE` adiciona todo registro e range lido à checagem de conflito do commit, não só o que foi escrito. Se outra transação escreveu algo que esta leu depois do snapshot, `COMMIT` falha com conflito retentável; isso elimina write skew inclusive quando a regra depende de uma query, não de registros nomeados (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:589`).

```surql
DEFINE TABLE booking;

BEGIN ISOLATION LEVEL SERIALIZABLE;
LET $booked = SELECT VALUE id FROM booking WHERE day = 'monday';
IF $booked.is_empty() {
    CREATE booking SET doctor = doctor:ana, day = 'monday';
};
COMMIT;
```
(`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:595-604`)

| Storage | Default | `SERIALIZABLE` | Snapshots para `MAX STALENESS` |
|---|---|---|---|
| In-memory (SurrealMX) | `SNAPSHOT` | Sim | Não (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:623`) |
| SurrealDS | `SNAPSHOT` | Sim | Sim (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:624`) |
| SurrealKV | `SNAPSHOT` | Não | Não (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:625`) |
| TiKV | `SNAPSHOT` | Não | Não (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:626`) |

Em engine sem serializable, `BEGIN ISOLATION LEVEL SERIALIZABLE` falha nomeando os níveis disponíveis, em vez de rebaixar silenciosamente (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:615`). Nesses casos use `FOR UPDATE` nos registros dos quais a decisão depende (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:634`).

## Idempotência

Uma operação é idempotente se rodar várias vezes produz o mesmo resultado que rodar uma
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:9`). Em sistemas reais,
requests são retentados, mensagens chegam mais de uma vez e a rede falha
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:18`).

### `UPSERT` é o padrão

```surql
UPSERT user:123 SET name = "Alice", age = 30;
```
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:35`)

Ele cria se não existe e atualiza se existe; rodar de novo leva ao mesmo estado para esses campos
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:38`).

### `DELETE` tem estado idempotente, resposta nem sempre

O primeiro `DELETE` remove; o segundo não tem efeito
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:42`). Mas com
`RETURN BEFORE` a primeira execução devolve o registro e a repetição devolve `[]`
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:60`).

### `RELATE` precisa de unicidade

`RELATE user:123->likes->post:456` não é idempotente sozinho, porque várias relações podem ser
criadas entre os mesmos registros
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:86`). Defina um índice
único em `in, out`:

```surql
DEFINE INDEX only_one ON likes FIELDS in, out UNIQUE;
```
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:107`)

Ou use um edge record ID explícito, como `->likes:[person:one, post:one]->`, ou `INSERT RELATION`
com `ON DUPLICATE KEY UPDATE`
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:110`,
`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:112`).

### Não idempotente por natureza

`UPDATE user:123 SET login_count += 1` muda a cada execução; `tags += "new"` duplica em array. Um
campo `set<string>` resolve o segundo, porque um set guarda cada valor uma vez
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:160`,
`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:164`). Timestamp escrito
pelo statement também muda a cada retry; um `DEFAULT` em campo `READONLY` grava uma vez na criação
(`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:189`).

## Sequências: monotônicas, mas com gaps

Uma sequence é um gerador durável e compartilhado de números monotônicos, útil para linha de pedido,
ticket ou auditoria, em nó único ou cluster
(`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:9`).

```surql
DEFINE SEQUENCE order_line;
sequence::nextval('order_line');
```
(`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:72-75`)

Uma sequence **nunca sofre rollback**: cada número é único e maior que os anteriores, mas números
consumidos por transação falha simplesmente não são usados
(`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:78`). Use para identidade e ordem,
não para um contador que precisa fechar sem buracos
(`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:138`). O último valor é
`9223372036854775806`; depois disso `sequence::nextval()` falha em vez de dar a volta
(`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:144`).

## O que a transação não cobre

| Feature | Após `CANCEL` ou erro | Por quê |
|---|---|---|
| Registros, índices, `DEFINE`, eventos síncronos | Rollback (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:13`) | É o dado que a transação protege |
| Sequences | O valor foi usado (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:14`) | Cada escritor precisa de valor único |
| Arquivos em bucket | Permanecem (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:15`) | Filesystem/objeto não participa da transação |
| `http::` | Já enviado (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:16`) | A request saiu do servidor |
| Eventos `ASYNC` | Nada enfileirado por transação cancelada; o que foi enfileirado roda depois (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:17`) | Escolha do autor para não segurar a escrita |
| API handlers | Escritas do próprio handler sofrem rollback (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:18`) | O handler está dentro da transação |

Trabalho externo deve rodar depois do commit, ser seguro para repetir e ser limpo por você quando
falhar (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:117`,
`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:118`,
`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:119`).

## Tabela de decisão

| Situação | Escolha | Motivo |
|---|---|---|
| Uma escrita em um registro | Statement simples | Já é transação |
| Duas escritas que devem valer juntas | `BEGIN`/`COMMIT` | Atomicidade |
| Regra de negócio que pode cancelar | `THROW` dentro de transação | Rollback condicional |
| Bloco curto com guard clause | `{ … }` | Transação implícita sem `BEGIN` |
| Retry de request | `UPSERT` + índice único | Idempotência real |
| Contador com gaps aceitáveis | `DEFINE SEQUENCE` | Único e monotônico |
| Contador sem gaps | Registro contador + transação curta | Sequence não volta atrás |
| Duas decisões sobrepostas | `FOR UPDATE` nos registros lidos | Evita write skew |
| Invariante sobre predicado | `SERIALIZABLE` (se o engine suportar) | Checa leituras e ranges |
| Efeito externo | Depois do commit + idempotente | Não há rollback de HTTP/arquivo |

## Modos de falha

| Sintoma | Causa | Correção |
|---|---|---|
| Conflito no `COMMIT` manual | Transações sobrepostas em chave quente | Retry do bloco inteiro, backoff com jitter (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:448`) |
| Duplicata criada por “checar e inserir” | Sem índice único | Criar `UNIQUE` (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:480`) |
| Número de pedido sumiu | Sequence consumida em transação cancelada | Esperar gaps (`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:78`) |
| Arquivo existe após rollback | Bucket fora da transação | Escrever depois do commit ou compensar (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:87`) |
| Efeito externo repetido | Retry reexecutou `http::` | Idempotency key no destino (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:93`) |
| Evento assíncrono duplicado | `ASYNC` pode rodar mais de uma vez | Handler idempotente (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:102`) |

## Resumo de Pontos-Chave

- Cada statement já é uma transação; `BEGIN`/`COMMIT` só para agrupar várias (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:9`).
- O isolamento default é snapshot; conflitos de escrita aparecem no commit, sem last-writer-wins (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:402`).
- `BEGIN`/`COMMIT`/`CANCEL` só valem no topo; dentro de bloco use `THROW` (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:41`).
- Retry do bloco é responsabilidade do cliente; statements soltos têm até 10 tentativas no servidor (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:440`, `samples/doc-learn-querying-concepts-and-guides-transactions.mdx:448`).
- `UNIQUE` é o que garante insert exatamente uma vez sob concorrência (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:460`).
- `FOR UPDATE` cobre registros só lidos; `SERIALIZABLE` cobre reads e ranges onde o engine oferece (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:527`, `samples/doc-learn-querying-concepts-and-guides-transactions.mdx:589`).
- `UPSERT` e índice único tornam retries seguros; `DELETE` idempotente não garante resposta idempotente (`samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:38`, `samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:60`).
- Sequences não sofrem rollback e podem ter gaps (`samples/doc-learn-querying-concepts-and-guides-sequences.mdx:78`).
- HTTP, buckets e eventos `ASYNC` não são cobertos pela transação (`samples/doc-learn-querying-concepts-and-guides-outside-the-transaction.mdx:13`).
