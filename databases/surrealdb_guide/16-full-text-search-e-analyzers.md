# 16 - Full-text search e analyzers

Full-text search (FTS) no SurrealDB indexa o texto já transformado por um **analyzer** e casa consultas contra esse índice invertido, em vez de comparar a string literal. A documentação ressalta que um banco de FTS recupera dados textuais "based on tokenized and modified parts of the text itself, rather than exact, literal matches" (samples/doc-learn-data-models-full-text-search-overview.mdx:9). O ponto de decisão central é: **o mesmo analyzer é usado ao indexar e ao casar a query** (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:21), então qualquer mudança nele muda simultaneamente o que é recuperável e o que a query consegue encontrar.

Este capítulo cobre a versão fixada (SurrealDB 4.0.2). Recursos marcados nos docs como 4.1 aparecem como `[não verificado]`.

## Pipeline: FUNCTION → tokenizers → filters

A ordem de processamento é fixa: (1) `FUNCTION` opcional transforma a string crua uma vez; (2) **tokenizers** dividem a string em tokens; (3) **filters** transformam cada token (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:17-19).

```surql
DEFINE ANALYZER words TOKENIZERS blank;

RETURN search::analyze("words", "hello   world");
```

O exemplo acima produz `['hello', 'world']` (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:33-57). Com `TOKENIZERS class FILTERS lowercase, ascii, snowball(english)`, a query `'café'` e o documento `'Cafés'` convergem para `'cafe'` (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:23).

### Tokenizers

| Tokenizer | O que faz | Quando usar |
| --- | --- | --- |
| `blank` | Novo token a cada espaço, tab ou newline | Texto já separado por espaços (samples/doc-reference-query-language-statements-define-analyzer.mdx:108) |
| `camel` | Novo token quando o próximo caractere é maiúsculo | `camelCase`/`PascalCase` de código (samples/doc-reference-query-language-statements-define-analyzer.mdx:137) |
| `class` | Novo token quando muda a classe Unicode (dígito, letra, pontuação, blank) | Padrão robusto: `123abc!XYZ` → `123`,`abc`,`!`,`XYZ` (samples/doc-reference-query-language-statements-define-analyzer.mdx:166) |
| `punct` | Quebra na pontuação | Frases, texto corrido (samples/doc-reference-query-language-statements-define-analyzer.mdx:199) |
| `segment(chinese\|japanese\|korean)` | Segmentação por dicionário morfológico | CJK, onde `blank`/`class` produzem um único token (samples/doc-reference-query-language-statements-define-analyzer.mdx:234-238) |

`segment` entrou na v3.3.0 (samples/doc-reference-query-language-statements-define-analyzer.mdx:232). O caso coreano importa: partículas gramaticais ficam grudadas à palavra, então `한국어를` só vira pesquisável por `한국어` quando segmentado (samples/doc-reference-query-language-statements-define-analyzer.mdx:236).

Tokenizers se combinam (`TOKENIZERS class, blank`, `blank,segment(korean)`), e o resultado é a união das quebras (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:117).

### Filters

| Filter | Efeito | Cuidado |
| --- | --- | --- |
| `lowercase` / `uppercase` | Normaliza caixa | Escolha um só; não ambos (samples/doc-reference-query-language-statements-define-analyzer.mdx:1152,1181) |
| `ascii` | Remove diacríticos: `résumé` → `resume` | Perde a distinção entre `café`/`cafe` (samples/doc-reference-query-language-statements-define-analyzer.mdx:1123) |
| `snowball(language)` | Stemming e lowercase | 18 idiomas suportados; resultados irreversíveis (`looking`→`look`) (samples/doc-reference-query-language-statements-define-analyzer.mdx:1684) |
| `edgengram(min,max)` | Prefixos para autocomplete | `max` > 64 é tratado como 64 (samples/doc-reference-query-language-statements-define-analyzer.mdx:1212) |
| `ngram(min,max)` | Todos os n-gramas | Explode o número de tokens; `max` > 64 é 64 (samples/doc-reference-query-language-statements-define-analyzer.mdx:1566) |
| `mapper(path)` | Lematização via dicionário TSV | Exige `SURREAL_FILE_ALLOWLIST` (samples/doc-reference-query-language-statements-define-analyzer.mdx:1253) |

`ngram` muda a semântica da query: palavra entre `min` e `max` casa como ela mesma; palavra maior que `max` só casa se o registro contém todos os n-gramas de tamanho `max`; palavra menor que `min` não casa nada (samples/doc-reference-query-language-statements-define-analyzer.mdx:1645-1647).

```surql
DEFINE ANALYZER ng TOKENIZERS blank FILTERS lowercase, ngram(2,2);
DEFINE INDEX iq ON q FIELDS body FULLTEXT ANALYZER ng BM25;
CREATE q:1 SET body = 'abcdefgh';
CREATE q:2 SET body = 'xbcdyz';
SELECT id FROM q WHERE body @1@ 'abc';
```

`q:1` casa porque contém `ab` e `bc` (samples/doc-reference-query-language-statements-define-analyzer.mdx:1671-1679).

`mapper(path)` lê o dicionário do **filesystem do host** no momento do `DEFINE ANALYZER`; caminhos fora do allowlist são rejeitados nesse instante (samples/doc-reference-query-language-statements-define-analyzer.mdx:1253,1273). O allowlist é separado por `:` no Linux e `;` no Windows (samples/doc-reference-query-language-statements-define-analyzer.mdx:1259-1267).

### FUNCTION

O `FUNCTION` roda antes dos tokenizers; o argumento é um **caminho de função** sem parênteses, que recebe e devolve `string` (samples/doc-reference-query-language-statements-define-analyzer.mdx:58).

```surql
DEFINE FUNCTION fn::backwardsify($input: string) -> string {
    $input.split('').fold('', |$a, $b| $b + $a);
};

DEFINE ANALYZER backwards FUNCTION fn::backwardsify TOKENIZERS blank;

search::analyze("backwards", "I like SurrealDB");
```

Saída `['BDlaerruS', 'ekil', 'I']` (samples/doc-reference-query-language-statements-define-analyzer.mdx:79-93). Funções `ext::` de extensões também são aceitas e exigem a capability experimental `surrealism` (samples/doc-reference-query-language-statements-define-analyzer.mdx:63).

## Ciclo de vida do analyzer

| Situação | Comando | Efeito |
| --- | --- | --- |
| Criar só se ausente | `DEFINE ANALYZER IF NOT EXISTS ...` | Se existe, faz nada e retorna `NONE`, mesmo com definição diferente (samples/doc-reference-query-language-statements-define-analyzer.mdx:1752) |
| Substituir definição | `DEFINE ANALYZER OVERWRITE ...` | Sobrescreve; **não** reconstrói índices (samples/doc-reference-query-language-statements-define-analyzer.mdx:1771,1784) |
| Redefinir sem `OVERWRITE` | `DEFINE ANALYZER ...` | Erro se já existe (samples/doc-reference-query-language-statements-define-analyzer.mdx:1752) |
| Remover | `REMOVE ANALYZER` | Falha enquanto qualquer índice full-text referenciar o analyzer (samples/doc-reference-query-language-statements-define-analyzer.mdx:1844) |

A armadilha: após `OVERWRITE` ou `ALTER ANALYZER`, registros já indexados mantêm os tokens antigos, enquanto novas escritas e queries usam os novos — buscas passam a perder ou achar registros errados (samples/doc-reference-query-language-statements-define-analyzer.mdx:1784). A correção é `REBUILD INDEX`, e desde a 4.0 redefinir o índice com `DEFINE INDEX OVERWRITE` e definição idêntica mantém o índice e seus tokens (samples/doc-reference-query-language-statements-define-analyzer.mdx:1784).

### Validação antes de indexar

`search::analyze($analyzer, $input)` retorna `array<string>` e é a forma de inspecionar tokens sem escrever nada (samples/doc-reference-query-language-functions-database-functions-search.mdx:77). Use-o para provar que a query e o documento convergem antes de criar o índice.

## Definindo o índice

```surql
DEFINE ANALYZER my_analyzer
  TOKENIZERS class
  FILTERS lowercase, ascii;

DEFINE INDEX body_index
  ON TABLE article
  FIELDS body
  FULLTEXT ANALYZER my_analyzer;
```

(samples/doc-learn-data-models-full-text-search-search-indexes.mdx:28-41)

Regras que o parser impõe:

- **Um campo por índice.** `FIELDS body, title` falha com `Parse error: Expected one column, found 2` (samples/doc-learn-data-models-full-text-search-search-indexes.mdx:43,62-68; samples/doc-reference-query-language-statements-define-indexes.mdx:1080). Crie um `DEFINE INDEX` por campo.
- **Um único tipo por índice.** Desde a 4.0, `DEFINE INDEX` aceita no máximo um entre `UNIQUE`, `COUNT`, `FULLTEXT`, `HNSW`, `DISKANN` e `SPATIAL`; combinar dá erro de parse (samples/doc-reference-query-language-statements-define-indexes.mdx:1119). Um campo único *e* pesquisável recebe dois índices (samples/doc-reference-query-language-statements-define-indexes.mdx:1105-1110).
- **Vários índices no mesmo campo são permitidos**, cada um com seu analyzer; o planner escolhe um, e `WITH INDEX` nomeia o desejado (samples/doc-learn-data-models-full-text-search-search-indexes.mdx:72).

```surql
DEFINE ANALYZER simple TOKENIZERS class FILTERS lowercase;
DEFINE ANALYZER english TOKENIZERS class FILTERS lowercase, snowball(english);

DEFINE INDEX body_simple ON article FIELDS body FULLTEXT ANALYZER simple;
DEFINE INDEX body_english ON article FIELDS body FULLTEXT ANALYZER english;

CREATE article:one SET body = 'Running dogs';

SELECT id FROM article WITH INDEX body_simple WHERE body @@ 'run';
//- []

SELECT id FROM article WITH INDEX body_english WHERE body @@ 'run';
//- [{ id: article:one }]
```

(samples/doc-learn-data-models-full-text-search-search-indexes.mdx:99-114)

### Opções do índice

```syntax title="Special index clauses"
FULLTEXT ANALYZER @analyzer [ BM25 [(@k1, @b)] ] [ HIGHLIGHTS ]
```

(samples/doc-reference-query-language-statements-define-indexes.mdx:55)

- `BM25 [(k1, b)]`: habilita score de relevância; os parâmetros são opcionais (exemplo histórico com `BM25(1.2,0.75)` em samples/doc-reference-query-language-statements-define-indexes.mdx:2260).
- `HIGHLIGHTS`: necessário para `search::highlight` e `search::offsets` (samples/doc-reference-query-language-statements-define-indexes.mdx:1079).
- `FULLTEXT` (em vez do antigo `SEARCH`) permite busca full-text concorrente mais performática e o operador `OR` (samples/doc-reference-query-language-statements-define-indexes.mdx:1239). Antes da 3.0.0 a cláusula se chamava `SEARCH ANALYZER` (samples/doc-reference-query-language-statements-define-analyzer.mdx:10).

### Custo de escrita

Atualizações de índice no SurrealDB são **síncronas** com a operação do documento, o que garante consistência imediata mas pode virar gargalo em ingestão paralela, especialmente em índices Full-Text e Vector, gerando conflitos write-write e latência (samples/doc-reference-query-language-statements-define-indexes.mdx:2244). `DEFER` (fila de background) existe só em 2.5–2.x; em 3.x+ a alternativa é `CONCURRENTLY`, que endereça a construção inicial, não a fila do write-path (samples/doc-reference-query-language-statements-define-indexes.mdx:2242).

## Consultando: `@@` e referências numeradas

`@@` (MATCHES) verifica se os termos existem num campo indexado (samples/doc-reference-query-language-language-primitives-operators.mdx:1681). Com referência numerada (`@0@`, `@1@`), ele também destaca termos e calcula o score, que `search::score(n)` e `search::highlight(n)` leem pelo mesmo número (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:94).

```surql
DEFINE ANALYZER my_analyzer
  TOKENIZERS class, blank
  FILTERS lowercase, ascii;

DEFINE INDEX text_index
  ON TABLE article
  FIELDS text
  FULLTEXT ANALYZER my_analyzer BM25 HIGHLIGHTS;

DEFINE INDEX title_index
  ON TABLE article
  FIELDS title
  FULLTEXT ANALYZER my_analyzer BM25 HIGHLIGHTS;

SELECT
  text,
  title,
  search::highlight("->", "<-", 0) AS title,
  search::score(0) AS text_score,
  search::score(1) AS title_score
FROM article
WHERE
  text @0@ "night"
  OR title @1@ "hound";
```

(samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:137-177)

Operadores booleanos: `@AND@` e `@OR@` aplicam AND/OR a uma única string (`text @AND@ "personal rare"`), enquanto `AND`/`OR` fora do `@@` exigem repetir o operador (`text @@ "personal" AND text @@ "rare"`) (samples/doc-reference-query-language-language-primitives-operators.mdx:1770-1819).

> [!WARNING]
> Antes da 3.3.1, o planner podia ignorar parte de uma condição com mais de um `MATCHES` dentro de `AND`: uma query usada para restringir visibilidade podia retornar registros que casavam apenas um termo. Verifique resultados em versões antigas (samples/doc-reference-query-language-language-primitives-operators.mdx:1822).

### Funções de busca

| Função | Assinatura | Uso |
| --- | --- | --- |
| `search::analyze` | `(string, string) -> array<string>` | Pré-visualizar tokens (samples/doc-reference-query-language-functions-database-functions-search.mdx:77) |
| `search::highlight` | `(prepend, append, predicate, highlight_all?) -> string \| string[]` | Destacar; requer `HIGHLIGHTS` (samples/doc-reference-query-language-functions-database-functions-search.mdx:160-164) |
| `search::offsets` | `(predicate, highlight_all?) -> object` | Posições `s`/`e` dos termos casados (samples/doc-reference-query-language-functions-database-functions-search.mdx:399) |
| `search::score` | `(number) -> number` | Score BM25 da referência (samples/doc-reference-query-language-functions-database-functions-search.mdx:584) |
| `search::rrf` | `(lists, limit, k?) -> array<object>` | Fusão por rank (samples/doc-reference-query-language-functions-database-functions-search.mdx:471) |
| `search::linear` | `(lists, weights, limit, norm) -> array<object>` | Fusão ponderada por score (samples/doc-reference-query-language-functions-database-functions-search.mdx:262-267) |

`search::highlight`/`offsets` tomam um `highlight_all` opcional (default `true`): `false` destaca só a sequência procurada, o que exige um filtro `edgengram` ou `ngram` (samples/doc-reference-query-language-functions-database-functions-search.mdx:210). Desde a 4.0, com a mesma referência repetida em várias condições (`body @1@ 'dog' OR body @1@ 'cat'`), highlight e offsets cobrem os termos de todas, mas `search::score` usa só a última (samples/doc-reference-query-language-functions-database-functions-search.mdx:212).

`search::score` também funciona no `RETURN` de um `UPDATE` com a mesma referência no `WHERE`; ali ele julga o registro como a instrução o deixou, e um registro cujo texto mudou casa `0` (samples/doc-reference-query-language-functions-database-functions-search.mdx:634).

### Ordenação e top-k

Query com `ORDER BY score DESC LIMIT n` evita ler registros que não podem entrar no topo; `EXPLAIN` mostra `topk_pushdown: score` no `FullTextScan` (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:205). Uma condição extra no `WHERE` (`body @1@ 'x' AND n > 3`) desliga o pushdown e lê todos os matches (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:205).

## BM25

O peso de cada termo é o IDF: `ln(1 + (N - n + 0.5) / (n + 0.5))`, com `N` documentos indexados e `n` os que contêm o termo (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:209). Dois efeitos práticos:

1. Todo termo tem peso > 0, então todo match pontua positivo (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:209).
2. O score depende do corpus inteiro: os mesmos dois registros sobem de `0.47` para `1.18` quando quatro documentos sem o termo entram na tabela (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:232-320). Meça relevância em corpus próximo do real (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:320).

> [!NOTE]
> Antes da 4.0, termos presentes em metade ou mais dos documentos tinham IDF zerado, então `search::score` podia retornar `0` com o match funcionando; desde a 4.0 todo match pontua acima de zero (samples/doc-reference-query-language-functions-database-functions-search.mdx:698-699).

## Full-text, vetorial ou grafo?

| Necessidade | Modelo | Por quê |
| --- | --- | --- |
| Encontrar palavras/variantes/frases exatas e ranquear por termos | FTS (`FULLTEXT` + `BM25`) | Casa termos após o analyzer e pondera por raridade (samples/doc-learn-data-models-full-text-search-overview.mdx:9-13) |
| Recuperar por significado, sinônimos, outro idioma | Vector search (`HNSW`/`DISKANN`) | "A vector search compares meaning instead of words" (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:45) |
| Navegar relações entre entidades | Graph (`RELATE`, record links) | Relações são cidadãs de primeira classe e podem ser percorridas diretamente (samples/doc-learn-data-models-graph-overview.mdx:14) |
| Melhor ranking que qualquer um sozinho | Híbrido (`search::rrf`, `search::linear`) | FTS e vetorial acham coisas diferentes (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:9) |

Exemplo canônico: buscar `lead` por FTS traz também "the team lead by Dr. Rose" (ambíguo), enquanto o vetorial distingue o metal do verbo (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:45). `search::rrf` funde listas só pela posição, dando `1/(k+rank)` por lista, com `k` default 60 (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:193). `search::linear` combina scores com pesos; listas sem campo de score são pontuadas por rank, e `'minmax'` normaliza cada lista a 0–1 antes dos pesos (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:256).

## Escaping e padrões seguros contra injeção

O risco de injeção em SurrealQL é o mesmo de SQL: sem bind, o servidor não separa sintaxe da entrada do usuário (samples/doc-learn-security-best-practices-security-best-practices.mdx:23).

| Prática | Regra | Fonte |
| --- | --- | --- |
| Bind de parâmetros | Sempre usar `bind`/`vars` para entrada não confiável | samples/doc-learn-security-best-practices-security-best-practices.mdx:23-25 |
| Template `surql` (JS SDK) | Cada `${...}` é enviado como parâmetro, nunca concatenado | samples/doc-learn-querying-concepts-and-guides-parameters-in-queries.mdx:191 |
| Precedência | `LET` na conexão vence `DEFINE PARAM` do banco | samples/doc-learn-querying-concepts-and-guides-parameters-in-queries.mdx:179 |
| Nomes reservados | Não usar `DEFINE PARAM` com nomes como `$session` | samples/doc-learn-querying-concepts-and-guides-parameters-in-queries.mdx:179 |
| Saída HTML | `string::html::encode` para conteúdo não confiável | samples/doc-learn-security-best-practices-security-best-practices.mdx:518 |
| HTML rico | `string::html::sanitize` só se HTML do usuário for exigido | samples/doc-learn-security-best-practices-security-best-practices.mdx:537 |
| Regex | `string::matches($text, $pattern)` aceita `string` ou `regex`; padrão vindo do usuário é vetor de ReDoS | samples/doc-reference-query-language-functions-database-functions-string.mdx:506-528 |

O exemplo de por que bind importa: um valor como `He said ", name = 'Gandalf';"` é armazenado como escrito porque nunca é lido como parte da query; concatenando, esses caracteres encerrariam a string e adicionariam uma instrução (samples/doc-learn-security-best-practices-security-best-practices.mdx:27).

Ponto específico de FTS: `search::highlight(prepend, append, ...)` insere strings arbitrárias no texto retornado. Se o resultado vai para HTML, prefira marcadores inertes ou passe a saída por `string::html::encode`/`sanitize`; o docs não trata esse caso diretamente `[não verificado]`.

```surql
-- Do this: user input as a bound parameter
CREATE person CONTENT name = $name;

-- Never this: string concatenation of user input
-- 'CREATE person CONTENT name = "' + $name + '";'
```

Forma de referência em Rust com `.bind(("name", name))` (samples/doc-learn-security-best-practices-security-best-practices.mdx:33-38).

## Resumo de Pontos-Chave

- O mesmo analyzer indexa e casa queries; mudá-lo exige `REBUILD INDEX` nos índices afetados (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:21; samples/doc-reference-query-language-statements-define-analyzer.mdx:1784).
- Pipeline fixo `FUNCTION → TOKENIZERS → FILTERS`; valide com `search::analyze` antes de criar o índice (samples/doc-learn-data-models-full-text-search-analyzers-and-tokenizers.mdx:17-19; samples/doc-reference-query-language-functions-database-functions-search.mdx:77).
- Um índice `FULLTEXT` cobre exatamente um campo e é de um único tipo; use um `DEFINE INDEX` por campo e dois índices para campo único e pesquisável (samples/doc-reference-query-language-statements-define-indexes.mdx:1080,1119).
- `BM25 [(k1,b)]` e `HIGHLIGHTS` habilitam score e destaque; referências numeradas `@N@` ligam `WHERE`, `search::score` e `search::highlight` (samples/doc-reference-query-language-statements-define-indexes.mdx:55; samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:94).
- BM25 usa `ln(1 + (N - n + 0.5)/(n + 0.5))`: todo match pontua positivo e o score depende do corpus inteiro (samples/doc-learn-data-models-full-text-search-scoring-and-ranking.mdx:209,320).
- FTS casa termos, vetorial casa significado, grafo percorre relações; combine com `search::rrf`/`search::linear` em vez de escolher um (samples/doc-learn-data-models-vector-search-hybrid-search.mdx:45,193).
- Entrada não confiável sempre via bind ou template `surql`; na saída HTML use `string::html::encode` e reserve `sanitize` para HTML exigido (samples/doc-learn-security-best-practices-security-best-practices.mdx:23,518,537).
- Atualizações de índice full-text são síncronas com a escrita: planeje `CONCURRENTLY` para builds iniciais e monitore o write-path (samples/doc-reference-query-language-statements-define-indexes.mdx:2242-2244).
