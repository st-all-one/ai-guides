# 04 — Recursão, loops e indução

## Spec functions recursivas e `decreases`

Uma spec function recursiva precisa terminar em **todas** as entradas; caso contrário,
a lógica fica inconsistente (você poderia provar `false`). O Verus exige `decreases`:

```rust
spec fn triangle(n: nat) -> nat
    decreases n,
{
    if n == 0 { 0 } else { n + triangle((n - 1) as nat) }
}
```

Regras: cada chamada recursiva deve decrescer a medida em pelo menos 1 e nunca ficar
abaixo de 0. A medida pode ser uma tupla (ordem lexicográfica):

```rust
spec fn ack(m: nat, n: nat) -> nat
    decreases m, n,
{
    if m == 0 { n + 1 }
    else if n == 0 { ack((m - 1) as nat, 1) }
    else { ack((m - 1) as nat, ack(m, (n - 1) as nat)) }
}
```

Recursão mútua: todas as funções do ciclo devem ter `decreases` com o mesmo número de
elementos. A medida pode usar `when <expr>` (assume a condição ao provar terminação e
restringe a definição àquele domínio) e `via <proof_fn>` (prova de terminação separada).

```rust
spec fn floor_log2(n: u64) -> int
    decreases n,
{
    if n <= 1 { 0 } else { floor_log2(n >> 1) + 1 }
}
```

O Verus pode não provar `n >> 1 < n` sozinho. Duas soluções: um bloco `proof { ... }`
dentro da spec function (apenas para terminação) ou `via`:

```rust
spec fn floor_log2(n: u64) -> int
    decreases n,
    via floor_log2_decreases_proof,
{
    if n <= 1 { 0 } else { floor_log2(n >> 1) + 1 }
}

#[via_fn]
proof fn floor_log2_decreases_proof(n: u64) {
    if n > 1 {
        assert(n >> 1 < n) by(bit_vector);
    }
}
```

## Fuel: por que fatos sobre recursão não saem sozinhos

O SMT não pode desdobrar uma função recursiva indefinidamente. O Verus limita o
desdobramento por *fuel*: por padrão, **1** unidade por chamada. Com isso:

```rust
proof fn test() {
    assert(triangle(0) == 0);  // ok com fuel 1
    assert(triangle(10) == 55); // FALHA por falta de fuel
}
```

Soluções, em ordem de preferência:

1. **Lema indutivo** (o mais robusto e legível):

```rust
proof fn lemma_triangle(n: nat)
    ensures triangle(n) == n * (n + 1) / 2,
    decreases n,
{
    if n > 0 {
        lemma_triangle((n - 1) as nat);
    }
}
```

2. **`reveal_with_fuel(triangle, 11);`** para provar `triangle(10) == 55` num passo.
3. **`assert(...) by { reveal_with_fuel(...); }`** para limitar o escopo.
4. Uma série de asserções intermediárias (`triangle(1)`, `triangle(2)`, ...).

`reveal(f)` desdobra uma função `opaque`; `hide(f)` a esconde de novo. `#[verifier::opaque]`
faz o corpo não ser revelado automaticamente (ver `09-performance.md`).

Regra prática: prefira **lemas** a fuel alto. Fuel alto desdobra muitas vezes em todas as
expressões e explode o contexto SMT; um lema dá exatamente o fato necessário.

## Funções exec e proof recursivas; indução

`exec fn` recursiva também precisa de `decreases` por padrão (checagem leve de
terminação; pode ser desligada com `#![verifier::exec_allows_no_decreases_clause]`).
`proof fn` recursiva **precisa** terminar.

Prova por indução em Verus = proof function recursiva:

```rust
proof fn lemma_sum_monotonic(i: nat, j: nat)
    requires i <= j,
    ensures triangle(i) <= triangle(j),
    decreases j,
{
    if j == 0 {
    } else if i == j {
    } else {
        lemma_sum_monotonic(i, (j - 1) as nat);
    }
}
```

O caso base é `i == j` (ou `j == 0`); o passo indutivo é a chamada recursiva, que assume
a hipótese de indução. O `decreases j` garante que a prova não é circular. Uma proof
function recursiva sem `decreases` (ou com chamada que não decresce) seria rejeitada,
justamente porque permitiria provar `false`.

Exemplo completo de `exec` recursiva com overflow:

```rust
fn rec_triangle(n: u32) -> (sum: u32)
    requires triangle(n as nat) < 0x1_0000_0000,
    ensures sum == triangle(n as nat),
    decreases n,
{
    if n == 0 {
        0
    } else {
        let rest = rec_triangle(n - 1);
        n + rest
    }
}
```

O `requires` sobre `triangle(n)` é passado adiante na chamada recursiva: ao provar
`triangle(n) < 2^32` e desdobrar uma vez, o Verus conclui `triangle(n-1) < 2^32`
(porque `n >= 0`), satisfazendo a pré-condição da chamada. Em `tail_triangle`
(itertools com índice crescente), a mesma prova não sai sozinha porque a ordem soma/recursão
foi invertida; é preciso o lema de monotonicidade acima.

## Ordem de datatypes e definições cíclicas

O `decreases` não precisa ser um inteiro: qualquer valor de datatype tem uma ordem
estrutural bem-fundada. Para `Option<Box<Node>>`, `self` de um `Node`, tuplas e enums, um
valor é sempre menor que o valor que o contém. É por isso que:

```rust
enum Tree { Leaf, Node(Box<Tree>) }

spec fn size(t: Tree) -> nat
    decreases t,
{
    match t {
        Tree::Leaf => 0,
        Tree::Node(child) => 1 + size(*child),
    }
}
```

verifica sem medida numérica: recursão em campo estrutural é aceita. Medidas compostas
são comparadas lexicograficamente: `decreases m, n` decresce se `m` diminui (qualquer `n`)
ou se `m` empata e `n` diminui.

Uma definição **cíclica** (`spec fn f() -> int { f() }`, ou recursão que não passa por um
valor estruturalmente menor) é rejeitada: sem boa fundamentação ela tornaria a lógica
inconsistente. Se a terminação é verdadeira mas o Verus não vê, prove-a:

```rust
spec fn floor_log2(n: u64) -> int
    decreases n,
{
    if n <= 1 { 0 } else { floor_log2(n >> 1) + 1 }
}
```

pode precisar de `proof { assert(n >> 1 < n) by(bit_vector); }` dentro da função ou do
cláusula `via` com uma proof function `#[via_fn]` (ver `reference-decreases.md`).

O operador `decreases_to!(a => b)` afirma exatamente esse passo: que `b` é menor que `a`
na ordem de `decreases` relevante. É útil para documentar/provar a medida em pontos
específicos:

```rust
proof fn step(n: u64)
    requires n > 1,
{
    assert(decreases_to!(n => n >> 1)) by(bit_vector);
}
```

## Loops `while`

Um loop é verificado como se fosse uma função própria. A especificação é composta por:

- `invariant` — vale na entrada, ao final de cada iteração e na saída;
- `decreases` — terminação (opcional em `exec`, mas recomendado);
- `ensures` / `invariant_except_break` — necessários quando há `break`/`return`.

```rust
fn loop_triangle(n: u32) -> (sum: u32)
    requires triangle(n as nat) < 0x1_0000_0000,
    ensures sum == triangle(n as nat),
{
    let mut idx: u32 = 0;
    let mut sum: u32 = 0;
    while idx < n
        invariant
            idx <= n,
            sum == triangle(idx as nat),
            triangle(n as nat) < 0x1_0000_0000,
        decreases n - idx,
    {
        idx = idx + 1;
        sum = sum + idx;
    }
    sum
}
```

Regras para achar invariantes:

1. **Inicialização**: o invariante vale antes da primeira iteração (estado inicial).
2. **Manutenção**: vale ao final de cada corpo (para qualquer estado que o satisfaça).
3. **Suficiência**: invariante + negação da condição do loop deve provar a pós-condição.
4. Não pode ser forte demais (`invariant false` é "mantido" trivialmente mas inútil) nem
   fraca demais (`invariant true` não prova nada).

Pontos de atenção:

- O invariante deve valer também na iteração que faz `idx == n`: use `idx <= n`, não
  `idx < n`.
- O loop **não herda** automaticamente as pré-condições da função. Fatos externos
  necessários (como o bound de overflow) precisam ser repetidos como invariantes.
  Para desligar esse isolamento: `#[verifier::loop_isolation(false)]` (função/módulo/crate
  ou no próprio loop).
- O loop não sabe nada sobre variáveis mutadas fora do loop além do que está no invariante.

## `break`, `return` e loops `loop {}`

Com `break`, a condição do loop não pode ser assumida falsa após a saída. Então:

- `while` com `break` e `loop {}` precisam de `ensures` explícito para o estado pós-loop;
- invariantes que não valem após um `break` devem ser `invariant_except_break`.

```rust
fn find(v: &Vec<u64>, target: u64) -> (r: Option<usize>)
    ensures
        r.is_some() ==> v@[r->Some_0 as int] == target,
        r.is_none() ==> !v@.contains(target),
{
    let mut i: usize = 0;
    while i < v.len()
        invariant
            i <= v.len(),
            forall|j: int| 0 <= j < i ==> v@[j] != target,
        decreases v.len() - i,
    {
        if v[i] == target {
            return Some(i);
        }
        i = i + 1;
    }
    None
}
```

Para um `loop` infinito intencional:

```rust
fn spin() -> (r: u64)
    ensures r == 30,
{
    let mut a = 0;
    loop
        decreases 0nat,
    {
        a = 30;
        return a;
    }
}
```

`decreases 0nat` não decresce, mas o `return` garante a saída em todas as execuções
consideradas; o Verus aceita porque o caminho de volta ao topo do loop é irrealizável.

## `for` loops e iteradores

`for` é suportado quando o iterador tem specs Verus:

```rust
// sempre_não_negativo(operations@): o saldo nunca fica negativo em nenhum prefixo
fn non_negative(operations: &[i64]) -> (r: bool)
    ensures r == always_non_negative(operations@),
{
    let mut s = 0i128;
    for i in 0usize..operations.len()
        invariant
            s == sum(operations@[..i]),
            forall|j: int| 0 <= j <= i ==> sum(#[trigger] operations@[..j]) >= 0,
            i64::MIN <= s <= i64::MAX * i,
    {
        assert(operations@[..i] =~= operations@.take((i + 1) as int).drop_last());
        s = s + operations[i] as i128;
        if s < 0 {
            return false;
        }
    }
    true
}
```

Você pode **nomear** o iterador para acessar seu estado ghost:

```rust
for x in my_iter: some_expression
    invariant
        // my_iter.index() : quantos itens já foram consumidos
        // my_iter.seq()   : sequência completa de itens (valor profético)
{
}
```

- `iter.index()` = número de iterações feitas.
- `iter.seq()` = sequência total que o iterador vai produzir.
- Sem `break`, ao final vale `iter.index() == iter.seq().len()`.
- `for` sobre ranges (`0..n`) tem `seq()[k] == k`.
- `for` sobre `v` (`&Vec<T>`) usa as specs de `Iterator` em `vstd`; adaptadores como
  `.rev()` (DoubleEndedIterator) também funcionam.

Para iteradores próprios, implemente e especifique o trait `IteratorSpecImpl` (ver
`05-datatypes-vstd.md` e `10-references-traits-invariants.md`).

## Padrões de indução fortes vs fracas

- Indução simples sobre `nat` (`decreases j`) resolve somas, fatoriais, monotonicidade.
- Indução estrutural sobre `Seq<T>`: `decreases seq.len()` e remova um elemento
  (`.drop_last()`, `.remove(i)`).
- Indução sobre conjuntos: escolha um elemento (`s.choose()`) e remova
  (`s.remove(a)`), como em `lemma_len_intersect` (ver `07-proof-development.md`).
- Para duas medidas, use tupla no `decreases` (lexicográfico).
- Se o passo indutivo precisa de uma hipótese mais forte, **fortaleça o `ensures`** do
  lema (generalize) em vez de adicionar fuel.

## Checklist

- [ ] Toda spec/proof recursiva tem `decreases` e a medida realmente decresce
- [ ] Lemas indutivos em vez de fuel alto sempre que possível
- [ ] Loop com `invariant` que vale na entrada, no corpo e na saída
- [ ] `decreases` no loop quando a terminação é relevante
- [ ] Pré-condições externas repetidas no invariante (ou loop isolation desligado)
- [ ] `invariant_except_break`/`ensures` em loops com `break`/`return`
- [ ] `for` com iterador nomeado quando o invariante precisa de `index()`/`seq()`
