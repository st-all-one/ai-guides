# 06 — Quantificadores e triggers

## `forall`, `exists`, `choose`

Quantificadores são conjunções/disjunções infinitas:

```
(forall|i: int| f(i)) = ... f(-2) && f(-1) && f(0) && f(1) && ...
(exists|i: int| f(i)) = ... f(-2) || f(-1) || f(0) || f(1) || ...
```

```rust
spec fn all_even(s: Seq<u64>) -> bool {
    forall|i: int| 0 <= i < s.len() ==> is_even(s[i])
}

spec fn some_even(s: Seq<u64>) -> bool {
    exists|i: int| 0 <= i < s.len() && is_even(s[i])
}

spec fn first_even(s: Seq<u64>) -> int {
    choose|i: int| 0 <= i < s.len() && is_even(s[i])
}
```

`choose|i| f(i)` é o operador de escolha de Hilbert (epsilon): retorna uma testemunha
de `f` se `exists|i| f(i)` é conhecido; caso contrário, retorna um valor arbitrário.
Ele é determinístico: `choose|i| f(i)` é sempre o mesmo valor para o mesmo predicado.
Múltiplos binders retornam tupla: `choose|i: int, j: int| less_than(i, j)`.

## Por que triggers existem

O raciocínio sobre quantificadores é indecidível. O Z3 usa **instanciação guiada por
padrões**: quando uma expressão do programa "casa" com o trigger de um quantificador,
ele instancia o quantificador com os valores que casaram.

```rust
proof fn test_use_forall(s: Seq<u64>)
    requires forall|i: int| 0 <= i < s.len() ==> #[trigger] is_even(s[i]),
{
    assert(is_even(s[3])); // casa com is_even(s[i]) em i = 3
}
```

O trigger `is_even(s[i])` marca o padrão. A expressão `is_even(s[3])` no código gera a
instância `0 <= 3 < s.len() ==> is_even(s[3])`, que fecha a prova.

Se a asserção fosse `s[3] % 2 == 0`, nada casaria com `is_even(s[i])` e a prova falharia,
mesmo sendo matematicamente equivalente. Para consertar: mencione `is_even(s[3])`, ou
escolha um trigger menos restritivo como `s[i]`.

## Regras de triggers

Um trigger válido:

1. **Cobre todas as variáveis** quantificadas (pode ser um grupo de várias expressões).
2. **Não pode conter** igualdade/desigualdade (`==`, `!=`, `===`), operadores aritméticos
   básicos (`+`, `<=`, ...) nem operadores booleanos básicos (`&&`, `||`).
3. É uma chamada de função, acesso a campo ou operador bitwise.

```rust
// inválido: trigger é 0 <= i
forall|i: int| (#[trigger](0 <= i)) && i < s.len() ==> is_even(s[i])

// válido (mas ruim): função inventada que não aparece no código
forall|i: int| nonnegative(i) && i < s.len() ==> #[trigger] is_even(s[i])
```

Um trigger **ruim** casa com muita coisa irrelevante ou não menciona os dados que
importam. `0 <= i` casaria com qualquer valor não negativo; `nonnegative(i)` não fala de
`s`. Prefira triggers que mencionem as estruturas sobre as quais você raciocina
(`s[i]`, `m.dom()`, `f(x)`).

## Sintaxe

```rust
forall|i: int| #[trigger] f(i) ==> g(i)          // marca uma expressão
forall|i: int, j: int| #![trigger a[i], b[j]] ... // grupo de trigger no início
forall|i: int| #![auto] ...                      // heurística automática, silencia aviso
forall|i: int| #![all_triggers] ...              // seleção agressiva de todos os grupos
forall|i: int| #[trigger(1)] f(i) && #[trigger(1)] g(i) // agrupa por número
```

Sem anotação, o Verus escolhe um trigger por heurística e frequentemente avisa quando
não está confiante:

```
note: automatically chose triggers for this expression:
...
note:   trigger 1 of 1:
```

`#![auto]` suprime o aviso aceitando a escolha. `--triggers` mostra todos os triggers dos
módulos verificados; `--triggers-mode silent|selective|verbose` controla o log.

## Múltiplos triggers e matching loops

- Mais **expressões** num trigger ⇒ trigger mais restritivo ⇒ **menos** instanciações.
- Mais **triggers** (grupos) ⇒ quantificador dispara se qualquer grupo casar ⇒ **mais**
  instanciações.

```rust
forall|i: int, j: int|
    0 <= i < j < s.len() ==> s[i] != s[j]
```

Trigger natural: par `s[i], s[j]`. Com quatro matches possíveis (`2,2`, `2,4`, `4,2`,
`4,4`), só o relevante (`2,4`) ajuda; os outros morrem nas hipóteses de ordem.

Matching loop: um trigger cuja instância gera uma expressão que casa com ele mesmo.
Exemplo clássico:

```rust
forall|i: int| 0 <= i < s.len() - 1 ==> #[trigger] s[i] <= s[i + 1]
```

`s[i]` gera `s[i+1]`, que gera `s[i+2]`, etc. O solver pode loopar até o cutoff. Prefira
o trigger par `s[i], s[j]` com `i < j`:

```rust
forall|i: int, j: int| 0 <= i < j < s.len() ==> s[i] <= s[j]
```

## Provar e usar: quem depende de triggers

| | provando | usando |
|---|---|---|
| `forall` | geralmente sai sozinho; senão `assert ... by` | triggers |
| `exists` | triggers (busca testemunha) | geralmente sai sozinho; senão `choose` |

Provar `forall` normalmente é fácil (introduza variáveis frescas); **usar** um `forall`
depende de trigger. Provar `exists` é que depende de trigger (achar testemunha); **usar**
um `exists` é fácil (extraia um `choose`).

### `assert forall ... by`

Quando o passo indutivo precisa invocar um lema para cada `i`, as variáveis do `forall`
precisam estar em escopo:

```rust
assert forall|i: int| is_even(i) ==> f(i) by {
    lemma_even_f(i);   // i está em escopo aqui, e is_even(i) é assumido
}
```

A forma geral `assert forall|x: T, y: U| P(x, y) by { ... }` assume o lado esquerdo da
implicação dentro do bloco e prova o corpo.

### `choose` para extrair de um `exists`

```rust
proof fn use_exists(x: int)
    requires exists|j: int| g(x, j),
{
    let j = choose|j: int| g(x, j);
    lemma_g_proves_f(x, j);
}
```

## Lemas `broadcast`

Um `proof fn` pode ser marcado `broadcast` e ativado globalmente:

```rust
pub broadcast proof fn seq_contains_orig_elems_after_push<A>(s: Seq<A>, v: A, x: A)
    requires s.contains(x),
    ensures #[trigger] s.push(v).contains(x),
{
}

proof fn example<A>(s: Seq<A>, v: A, x: A)
    requires s.contains(x),
{
    broadcast use seq_contains_orig_elems_after_push;
    assert(s.push(v).contains(x));
}
```

O efeito é introduzir o fato quantificado
`forall|s, v, x| s.contains(x) ==> s.push(v).contains(x)` no ambiente da prova. Grupos
prontos do `vstd` existem, por exemplo `vstd::seq_lib::group_seq_properties`. Use com
parcimônia: cada axioma ambiente custa performance em todo o contexto. `-V axiom-usage-info`
mostra (de forma sobre-aproximada) quais lemas broadcast foram usados por função.

## Padrões práticos

1. **Escreva a propriedade de forma que o trigger natural exista.** `forall i, j. 0 <= i <
   j < len ==> s[i] <= s[j]` é melhor que quantificar `i` e falar de `s[i+1]`.
2. **Mencione a expressão do trigger no código** quando precisar da instância (um
   `assert` da mesma forma da função).
3. **Evite quantificadores em contexto ambiente amplo.** Um `forall` em `requires` de uma função enorme é instanciado em toda parte; isole em lema.
4. **Prefira `choose` a tentar provar `exists` diretamente** quando você já sabe que existe.
5. **Use `assert forall ... by`** para provas indutivas sobre `forall`.
6. **Cuidado com `==` dentro do corpo**: `forall|x| f(x) == g(x)` não tem trigger em `==`; geralmente o trigger escolhido é `f(x)`/`g(x)` e o aviso aparece.
7. **Profiling** (ver `09-performance.md`) identifica qual quantificador explode.

## Checklist

- [ ] Quantificadores com trigger que cobre todas as variáveis
- [ ] Trigger menciona as estruturas relevantes e não gera matching loop
- [ ] `#![auto]` só quando a escolha automática é aceitável
- [ ] Lemas broadcast mínimos, agrupados quando fizer sentido
- [ ] `assert forall ... by` em induções sobre quantificadores
- [ ] `choose` ao usar hipóteses existenciais
