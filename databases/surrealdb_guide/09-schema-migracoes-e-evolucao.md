# 09 - Schema, migrações e evolução

SurrealDB começa permissivo e deve ficar mais estrito com o tempo: o schema é opcional por tabela,
mas é onde ficam tipo, invariante, default, permissão e comportamento automático. Este capítulo
cobre como definir, endurecer e versionar esse schema sem quebrar dados existentes.

## Schemaless vs schemafull

Schemaless é o default: os fields definidos ainda são checados, e qualquer outro campo é aceito.
`SCHEMAFULL` não permite campos novos sem `DEFINE FIELD`
(`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:135`,
`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:137`,
`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:185`).

```surql
DEFINE TABLE customer SCHEMALESS;
DEFINE FIELD name ON TABLE customer TYPE string;
DEFINE FIELD email ON TABLE customer TYPE string
  ASSERT $value.is_email();
```
(`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:158-161`)

Em `SCHEMAFULL`, criar um registro com campo não definido falha com “Found field 'newsletter',
but no such field exists for table 'customer'”
(`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:206`,
`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:219`,
`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:227`).

> ⚠️ Permissões default são assimétricas: **tabela** sem `PERMISSIONS` armazena `PERMISSIONS NONE`
> (nega SELECT/CREATE/UPDATE/DELETE a record users), enquanto **campo** sem cláusula é `FULL`
> (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:602`).

## Tipos e validação de campos

`DEFINE FIELD` descreve o que uma chave pode guardar: `TYPE`, `DEFAULT`, `VALUE`, `ASSERT` e
`PERMISSIONS` (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:9`).

```surql
DEFINE FIELD price    ON TABLE product TYPE decimal;
DEFINE FIELD on_sale  ON TABLE product TYPE bool;
DEFINE FIELD added_at ON TABLE product TYPE datetime;
```
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:97-99`)

Um valor do tipo errado falha na coerção: “Couldn't coerce value for field `price` of
`product:mug`: Expected `decimal` but found `'twelve'`”
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:110`).

### Formas úteis

| Forma | Exemplo | Efeito |
|---|---|---|
| União | `TYPE uuid | int` | Aceita mais de um tipo (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:128`) |
| Array tipado | `TYPE array<string>` | Lista homogênea (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:155`) |
| Array com tamanho | `TYPE array<int, 5>` | Exatamente cinco itens (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:164`) |
| Set | `TYPE set<string>` | Remove duplicatas e ordena (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:168`) |
| Opcional | `TYPE option<string>` | Aceita `NONE`; `string | null` aceita `NULL`; `option<string | null>` aceita ambos (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:191`, `samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:193`) |
| Objeto flexível | `TYPE object FLEXIBLE` | Em tabela schemafull, aceita chaves arbitrárias em todo objeto do tipo (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:229`) |
| Literal | valores ou tipos permitidos | Restringe a um conjunto fechado (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:697`) |

### `DEFAULT` vs `VALUE` vs `COMPUTED`

| Cláusula | Quando roda | Uso |
|---|---|---|
| `DEFAULT` | Só se nenhum valor foi dado (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:284`) | Preencher ausência |
| `DEFAULT ALWAYS` | Em `CREATE` e em `UPDATE` quando o valor é `NONE` (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:307`) | Garantir valor mesmo após update vazio |
| `VALUE` | Em toda escrita; ignora o valor enviado e normaliza | Derivar/forçar valor (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:410`) |
| `COMPUTED` | Em toda leitura | Derivado sempre fresco (`samples/doc-learn-schema-management-computed-data-computed-fields.mdx:9`) |

`COMPUTED` não pode ser `id` nem path aninhado como `meta.score`; só nomes top-level
(`samples/doc-learn-schema-management-computed-data-computed-fields.mdx:15`). Ele é ideal para
dado derivado que precisa refletir o estado atual sem job de update
(`samples/doc-learn-schema-management-computed-data-computed-fields.mdx:9`), mas não para valor
que precisa ser indexado ou buscado como campo normal
(`samples/doc-learn-schema-management-computed-data-computed-fields.mdx:127`).

### Assertions

```surql
DEFINE FIELD email ON TABLE customer TYPE string
  VALUE $value.lowercase()
  ASSERT $value.is_email();
```
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:528-530`)

`ASSERT` espera expressão booleana. Para mensagem própria, retorne `true` ou use `THROW`:

```surql
DEFINE FIELD quantity ON TABLE order TYPE int ASSERT {
    IF $value > 0 {
        RETURN true
    } ELSE {
        THROW "Order " + <string>$this.id + " needs a quantity of at least 1, not " + <string>$value
    }
};
```
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:551-557`)

### `READONLY`

`READONLY` impede updates no campo. Combine com `DEFAULT`, não com `VALUE`: um `VALUE` roda em toda
escrita e calcularia um novo valor no primeiro update, que então seria recusado
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:568`,
`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:598`).

### Ordem de avaliação

Campos cujo `VALUE`, `DEFAULT` ou `COMPUTED` leem outro campo são avaliados depois dele; campos
independentes seguem a ordem de definição; `ASSERT` roda por último, com todos os valores finais.
Dois campos que se leem mutuamente formam ciclo e são recusados quando o segundo é definido
(`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:659`,
`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:693`).

## Comportamento automático

| Para o banco… | Use | Roda |
|---|---|---|
| Preencher valor ausente | `DEFAULT` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:13`) | No create |
| Derivar dos outros campos | `VALUE` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:14`) | Em toda escrita |
| Calcular na leitura | `COMPUTED` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:15`) | Em toda leitura |
| Limpar/quebrar referência na deleção | `REFERENCE ... ON DELETE` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:16`) | Na deleção |
| Manter view resumida | `AS SELECT` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:17`) | Em toda escrita da fonte |
| Rodar lógica arbitrária | `DEFINE EVENT` (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:18`) | Em create/update/delete |

`ON DELETE CASCADE` apaga o registro que referencia, `UNSET` limpa o campo e `REJECT` recusa a
deleção (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:56`).

```surql
DEFINE FIELD author ON post TYPE record<user> REFERENCE ON DELETE CASCADE;
DEFINE FIELD editor ON post TYPE option<record<user>> REFERENCE ON DELETE UNSET;
```
(`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:83-84`)

Uma view `AS SELECT` se atualiza quando a tabela-fonte muda:

```surql
DEFINE TABLE review_stats AS
    SELECT product, count() AS reviews, math::mean(rating) AS average
    FROM review GROUP BY product;
```
(`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:130-132`)

Eventos rodam na mesma transação por default; `ASYNC` roda depois do commit em transação própria,
abrindo mão das garantias ACID para não atrasar a escrita (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:394`).

## Evolução sem downtime

`ALTER` muda definições no lugar sem reescrever um `DEFINE` inteiro
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:9`).

### Mudar o tipo de um campo

Mudar `TYPE` só muda a definição: registros antigos mantêm os valores antigos. Um registro que não casa com o novo tipo ainda pode ser lido, mas qualquer escrita posterior nele falha até o valor ser convertido (`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:19`).

```surql
DEFINE FIELD price ON product TYPE string;
CREATE product:1 SET price = '10';
CREATE product:2 SET price = '12.5';

ALTER FIELD price ON product TYPE number;

UPDATE product:1 SET name = 'Lamp';   -- falha: price ainda é string
UPDATE product SET price = <number> price;
```
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:43-55`)

O `UPDATE` falha para a tabela inteira se **um** valor não converter, e nada muda; em tabela grande,
rode em lotes com `WHERE`, como `WHERE price.is_string()`
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:58`).

### Endurecer tabela

```surql
DEFINE TABLE user SCHEMALESS;
DEFINE FIELD name ON TABLE user TYPE string;
CREATE user SET name = "LordofSalty";
ALTER TABLE user SCHEMAFULL;
```
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:80-85`)

### Alterações idempotentes

Em scripts, `IF EXISTS` evita falhar quando o recurso não existe naquele ambiente:

```surql
ALTER TABLE IF EXISTS user SCHEMAFULL;
REMOVE TABLE IF EXISTS writer;
```
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:121-122`)

### Remover definição

`REMOVE FIELD`, `REMOVE INDEX` e `REMOVE TABLE` apagam a definição. Remover campo ou índice **não**
apaga os dados dos registros; remover tabela apaga todos os registros. Ordem segura para aposentar um
campo: pare de escrevê-lo, remova o código que o lê, só então remova a definição
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:127`).

Depois da mudança, `INFO FOR TABLE` mostra as definições que valem agora
(`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:150`).

## Migrações versionadas: SurrealKit

SurrealKit é a CLI oficial de schema e migração: você define o schema em arquivos `.surql`, commita
junto do código e sincroniza cada ambiente (`samples/doc-operate-schema-migration-index.mdx:16`).

| Modo | O que faz | Quando usar |
|---|---|---|
| **Sync** | Empurra o schema direto para o banco conectado (`samples/doc-operate-schema-migration-index.mdx:20`) | Desenvolvimento local e ambientes efêmeros |
| **Rollouts** | Gera manifesto revisado e aplica em passes não-destrutivos e destrutivos, com rollback (`samples/doc-operate-schema-migration-index.mdx:21`) | Staging, produção e bancos compartilhados |

A maioria dos times usa Sync no dia a dia e Rollouts ao promover para ambientes compartilhados
(`samples/doc-operate-schema-migration-index.mdx:23`).

Além disso: templates (`surrealkit init`), módulos e targets de schema, seeding rastreado, geração
de tipos JSON/TypeScript, framework de testes e MCP server (`surrealkit mcp`)
(`samples/doc-operate-schema-migration-index.mdx:27`,
`samples/doc-operate-schema-migration-index.mdx:28`,
`samples/doc-operate-schema-migration-index.mdx:29`,
`samples/doc-operate-schema-migration-index.mdx:30`,
`samples/doc-operate-schema-migration-index.mdx:31`,
`samples/doc-operate-schema-migration-index.mdx:32`).

SurrealKit `1.0.0-rc.1` exige SurrealDB 4.0 ou posterior e checa a versão do servidor antes de mudar
qualquer coisa (`samples/doc-operate-schema-migration-index.mdx:39`). A conexão resolve nesta
ordem: flags da CLI, `SURREALDB_*`, `.env`/`.env.local`
(`samples/doc-operate-schema-migration-index.mdx:107`,
`samples/doc-operate-schema-migration-index.mdx:108`,
`samples/doc-operate-schema-migration-index.mdx:109`).

```bash
surrealkit init
surrealkit --user root --pass secret sync
surrealkit --json typegen > schema.json
```
(`samples/doc-operate-schema-migration-index.mdx:85`,
`samples/doc-operate-schema-migration-index.mdx:131`,
`samples/doc-operate-schema-migration-index.mdx:170`)

> ⚠️ O engine embutido do SurrealKit segura um lock exclusivo do datastore: rode a CLI com a aplicação
> parada, ou use a biblioteca SurrealKit se precisar migrar no startup da aplicação
> (`samples/doc-operate-schema-migration-index.mdx:157`).

## Closures e funções anônimas

Uma closure é uma função inline, geralmente ligada com `LET` ou passada a métodos como `.map()`,
`.filter()` e `.chain()`
(`samples/doc-learn-schema-management-computed-data-closures.mdx:9`,
`samples/doc-learn-schema-management-computed-data-closures.mdx:11`).

```surql
LET $with_vat = |$price: number| $price * 1.2;
$with_vat(10);
//- 12f
```
(`samples/doc-learn-schema-management-computed-data-closures.mdx:38-40`)

Elas podem declarar tipo de argumento e de retorno; um argumento do tipo errado falha
(`samples/doc-learn-schema-management-computed-data-closures.mdx:49`). Não substituem
`DEFINE FUNCTION` quando você precisa de rotina nomeada, reutilizável e com permissões
(`samples/doc-learn-schema-management-computed-data-closures.mdx:14`).

## Tabela de decisão

| Necessidade | Escolha | Motivo |
|---|---|---|
| Documento aberto em desenvolvimento | `SCHEMALESS` | Aceita campos novos |
| Contrato estável de API | `SCHEMAFULL` + `TYPE` + `ASSERT` | Invariantes no banco |
| Campo sempre derivado do estado atual | `COMPUTED` | Zero staleness na leitura |
| Campo normalizado para busca/índice | `VALUE` + campo armazenado | `COMPUTED` não é indexável como normal |
| Valor imutável após criação | `DEFAULT` + `READONLY` | `VALUE` recalcularia e falharia |
| Limpar referência ao deletar alvo | `REFERENCE ON DELETE UNSET` | Integridade declarativa |
| Resumo sempre atualizado | `DEFINE TABLE ... AS SELECT` | Atualiza com a fonte |
| Efeito colateral pós-write | `EVENT` ou `EVENT ... ASYNC` | Sync é ACID; async não atrasa |
| Mudança de schema em produção | SurrealKit Rollouts | Manifesto, fases, rollback |

## Modos de falha

| Sintoma | Causa | Correção |
|---|---|---|
| Escrita antiga quebra após `ALTER TYPE` | Valores antigos não convertidos (`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:19`) | Backfill em lotes antes de exigir o tipo |
| Backfill inteiro falha | Um valor inválido aborta a tabela (`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:58`) | `WHERE` por lote e correção dos inválidos |
| Leitura vê campo sumido após schemafull | Campo não definido (`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:206`) | Definir antes de endurecer |
| `VALUE` + `READONLY` recusa update | `VALUE` roda em toda escrita (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:598`) | Usar `DEFAULT` |
| Evento lento atrasa escrita | Evento síncrono (`samples/doc-learn-querying-concepts-and-guides-transactions.mdx:394`) | `ASYNC` se a semântica permitir |
| Migration CLI não abre o banco | Lock exclusivo do datastore (`samples/doc-operate-schema-migration-index.mdx:157`) | Parar a aplicação ou usar a biblioteca |

## Resumo de Pontos-Chave

- Schemaless é o default; `SCHEMAFULL` rejeita campos não definidos (`samples/doc-learn-schema-management-tables-and-fields-tables.mdx:135`, `samples/doc-learn-schema-management-tables-and-fields-tables.mdx:185`).
- Permissão default: tabela `NONE`, campo `FULL` (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:602`).
- `DEFAULT` preenche ausência, `VALUE` normaliza toda escrita, `COMPUTED` recalcula na leitura (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:284`, `samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:410`, `samples/doc-learn-schema-management-computed-data-computed-fields.mdx:9`).
- `ASSERT` roda depois de todos os campos; ciclos entre campos são recusados (`samples/doc-learn-schema-management-tables-and-fields-fields-and-validation.mdx:693`).
- `ALTER TYPE` não converte dados antigos; faça backfill em lotes (`samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:19`, `samples/doc-learn-schema-management-schema-design-schema-evolution.mdx:58`).
- SurrealKit: Sync para iteração, Rollouts para produção (`samples/doc-operate-schema-migration-index.mdx:20`, `samples/doc-operate-schema-migration-index.mdx:21`).
- Views `AS SELECT`, `REFERENCE ON DELETE` e eventos são comportamento automático do schema (`samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:16`, `samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:17`, `samples/doc-learn-schema-management-events-and-triggers-automatic-behaviour.mdx:18`).
