# 07 — Desenvolvimento de provas

Uma prova Verus é código que convence o SMT. O processo real é iterativo:
você pergunta ao solver o que ele já sabe com `assert`, isola o que falta com `assume`,
e substitui as suposições por provas. Este capítulo é o método; `08` e `09` são
depuração e performance.

## O ciclo `assert`/`assume`

Comece pelo erro:

```
error: postcondition not satisfied
   |
   |           s1.intersect(s2).len() <= s1.len(),
   |           ---------------------------------- failed this postcondition
```

Perguntas: (1) por que essa pós-condição falha? (2) se ela fosse verdadeira, o resto
verificaria? Responda a (2) primeiro: assuma a pós-condição.

```rust
pub proof fn lemma_len_intersect<A>(s1: Set<A>, s2: Set<A>)
    decreases s1.len(),
{
    if s1.is_empty() {
    } else {
        let a = s1.choose();
        lemma_len_intersect::<A>(s1.remove(a), s2);
    }
    assume(s1.intersect(s2).len() <= s1.len());
}
```

Se verifica, a pós-condição é o único problema. Separe por caminho:

```rust
if s1.is_empty() {
    assume(s1.intersect(s2).len() <= s1.len());
} else {
    let a = s1.choose();
    lemma_len_intersect::<A>(s1.remove(a), s2);
    assume(s1.intersect(s2).len() <= s1.len());
}
```

Troque um `assume` por `assert` por vez e refine o buraco:

```rust
if s1.is_empty() {
    // assert(s1.len() == 0);            // já sai sozinho?
    // assume(s1.intersect(s2).len() <= 0);
    // assert(s1.intersect(s2).len() <= s1.len());
    assume(s1.intersect(s2) == Set::<A>::empty());
    assert(s1.intersect(s2).len() == 0);
    assert(s1.intersect(s2).len() <= s1.len());
} else { ... }
```

Cada `assume` mais forte é uma hipótese sobre o que falta. Quando `s1.intersect(s2) ==
Set::<A>::empty()` for aceito, tente prová-lo: é igualdade extensional, então

```rust
assert(s1.intersect(s2) =~= Set::<A>::empty());
```

Remove os `assume` restantes um a um. No ramo recursivo, o mesmo processo comparando o
que você sabe (`s1.remove(a).intersect(s2).len() <= s1.remove(a).len()`) com o que quer
(`s1.intersect(s2).len() <= s1.len()`), descobrindo elos como
`s1.remove(a).len() == s1.len() - 1` e o passo extensional
`s1.intersect(s2).len() == s1.remove(a).intersect(s2).len() + 1`.

## Achar invariantes de loop

Receita (exemplo com Fibonacci, `fib: nat -> nat` recursiva):

1. Escreva o `ensures` ligando o resultado à spec.
2. Pergunte "o que o loop acumula?" e ponha como invariante:
   `cur == fib(i as nat)`.
3. A saída do loop não pode ligar `i` a `n` sozinho: adicione `0 < i <= n`.
4. Necessidades aritméticas (overflow, divisão) também viram invariantes:
   `fib(n as nat) <= u64::MAX`, `prev == fib((i - 1) as nat)`.
5. Se um fato externo é necessário dentro do loop, repita-o como invariante
   (ou desligue loop isolation conscientemente).
6. Se falta um fato matemático (monotonicidade de `fib`), escreva um lema e chame-o
   num `proof { }` na posição certa.

```rust
fn fib_impl(n: u64) -> (result: u64)
    requires fib(n as nat) <= u64::MAX,
    ensures result == fib(n as nat),
{
    if n == 0 { return 0; }
    let mut prev: u64 = 0;
    let mut cur: u64 = 1;
    let mut i: u64 = 1;
    while i < n
        invariant
            0 < i <= n,
            cur == fib(i as nat),
            prev == fib((i - 1) as nat),
            fib(n as nat) <= u64::MAX,
        decreases n - i,
    {
        i = i + 1;
        proof { lemma_fib_is_monotonic(i as nat, n as nat); }
        let new_cur = cur + prev;
        prev = cur;
        cur = new_cur;
    }
    cur
}
```

(Repare que `lemma_fib_is_monotonic` é chamado **depois** do incremento: com `i` já
incrementado, o lema estabelece `fib(i) <= fib(n)`, exatamente o bound necessário para
o `cur + prev` que calcula `fib(i)`; o `requires i <= n` vem do invariante.)

## Overflow: provar ausência de erro aritmético

O Verus exige, para cada operação executável, que o resultado caiba no tipo. Estratégias:

1. **Precondição** ligando o resultado a uma spec que cabe:
   `requires triangle(n as nat) < 0x1_0000_0000`.
2. **Invariante** repetindo a precondição dentro do loop.
3. **Lema** de monotonicidade quando o índice muda:
   `triangle(i) <= triangle(n)` se `i <= n`.
4. **Prover mode `bit_vector`** para fatos de bits/truncamento:
   `assert(x >> 1 < x) by(bit_vector);` exige `x > 0` como contexto explícito:

```rust
proof fn test_overflow(a: u8, b: u8)
{
    assert((a & b) == 0 ==> (a | b) == (a + b) && (a + b) < 256) by(bit_vector);
}
```

5. **`nonlinear_arith`** para produtos de variáveis:

```rust
proof fn bound(x: u64, y: u64)
    requires x <= 10, y <= 10,
    ensures x * y <= 100,
    by(nonlinear_arith)
{}
```

6. **`#[verifier::truncate]`** quando o truncamento é intencional (cast `as`), combinado
   com o solver de bit vectors para provar a propriedade desejada.

## Igualdade extensional

Se o passo que falta é igualdade de `Seq`/`Set`/`Map`, o solver pode precisar de:

```rust
assert(a =~= b);    // superficial
assert(a =~~= b);   // deep (coleções aninhadas)
assert(x == y);     // promovido a =~= dentro de assert para coleções
```

Para datatypes com coleções em campos, `#[verifier::ext_equal]` no struct/enum.

## `calc!`: provas estruturadas por cálculo

Quando a prova é uma cadeia transitiva `a1 R an`, `calc!` evita repetição e isola cada
passo:

```rust
calc! {
    (<=)
    a; { }
    a + 3; { }
    5;
}
```

Equivale a provar `a <= a + 3 <= 5`, logo `a <= 5`, sem poluir o contexto com os passos
intermediários. Pode-se misturar relações intermediárias (`==`, `<`, ...) desde que
consistentes com a relação principal:

```rust
calc! {
    (<=)
    x;
    { }
    x + 1;
    == { }
    y;
    { }
    y + 2;
}
```

O bloco `{ }` de cada passo pode conter uma prova arbitrária.

## `assert ... by { }`: isolar contexto

```rust
assert(F) by {
    lemma_A();
    lemma_B();
};
```

As informações extras obtidas em `lemma_A`/`lemma_B` valem **só** dentro do bloco,
para provar `F`. Isso evita que fatos caros (especialmente `forall`) contaminem o resto
da função. Prefira isso a criar um lema auxiliar quando o problema é só escopo local.

## Prova por computação

Para igualdades concretas que o SMT não desdobra bem:

```rust
assert(pow(2, 8) == 256) by(compute);      // simplifica por interpretação
assert(pow(2, 8) == 256) by(compute_only); // exige redução completa a true
```

`by(compute)` não herda contexto: `let x = ...; assert(f(x) == ...) by(compute)` trata
`x` simbolicamente. Mova o `let` para dentro da asserção ou prove concretamente.
`#[verifier::memoize]` em spec functions ajuda quando a computação repete chamadas.

## `assert ... by(prover_mode)`

```rust
assert(x < (1u64 << 40)) by { /* prova normal */ };
assert(prop) by(bit_vector);
assert(prop) by(nonlinear_arith)
    requires x <= 10, y <= 10;   // contexto explícito: o modo especializado não herda o ambiente
assert(prop) by(compute);
assert(prop) by(compute_only);
```

`by(bit_vector)`/`by(nonlinear_arith)` não incluem fatos ambientes (precondições,
atribuições anteriores) exceto tipos. Importe o que precisa via `requires`.

## Checklist oficial quando uma prova falha

- [ ] Rode com `--expand-errors` para ver o predicado exato que falhou.
- [ ] Leia as notas de `recommends`/`recommendation not met`.
- [ ] Adicione `assert`s intermediários (ou `assume`s temporários) para localizar o buraco.
- [ ] Usa quantificadores? Revise triggers (`06-quantifiers-triggers.md`).
- [ ] Usa aritmética não linear? Tente `nonlinear_arith`/lemas (`08-smt-debugging.md`).
- [ ] Usa bitwise ou cast truncante? Tente `by(bit_vector)`.
- [ ] Depende de igualdade entre coleções? Tente `=~=`/`=~~=`.
- [ ] Usa função recursiva? Reveja fuel/indução (`04-recursion-loops-induction.md`).
- [ ] "rlimit exceeded"? Profiler, quebrar a prova, ajustar rlimit (`09-performance.md`).
- [ ] Prova instável? `#[verifier::spinoff_prover]` ou quebre em lemas.

## Higiene de prova

- Remova `assume` de desenvolvimento antes de fechar (use `--no-cheating` no CI).
- Prefira lemas pequenos e com `ensures` claro a funções gigantes com 200 asserts.
- Nomeie lemas pelo fato provado (`lemma_len_intersect`, `fib_is_monotonic`).
- Documente cada `assume`/`admit` remanescente com o motivo e o link para a issue.
- Evite provas "por sorte": se quebra ao mudar código não relacionado, isole com
  `assert ... by`/lema ou `spinoff_prover`.
