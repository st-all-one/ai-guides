# 03 — Modos, funções e o sistema de tipos de ghost

## Os três modos de função

Toda função é `spec`, `proof` ou `exec`. `exec` é o default (`fn` e `exec fn` são iguais).

| | spec fn | proof fn | exec fn |
|---|---|---|---|
| Compilada? | ghost | ghost | sim |
| Estilo | puramente funcional | mutação permitida | mutação permitida |
| Pode chamar `spec` | sim | sim | sim |
| Pode chamar `proof` | não | sim | sim (dentro de `proof { }`) |
| Pode chamar `exec` | não | não | sim |
| Corpo visível a chamadores | talvez (`open`/`closed`) | nunca | nunca |
| Corpo obrigatório | não | sim | sim |
| Determinística | sim | não (em princípio) | não (em princípio) |
| Pré/pós | `recommends` | `requires`/`ensures` | `requires`/`ensures` |

```rust
verus! {
spec fn f(x: int) -> int { x + 1 }
proof fn p(x: int) -> int { x + 1 }
fn e(x: u64) -> (r: u64)
    requires x < u64::MAX,
    ensures r == x + 1,
{ x + 1 }

fn main() {
    assert(f(5) == 6);   // ok: spec chamada em contexto spec (assert)
    proof { let b = p(5); } // ok: proof dentro de bloco
    let c = e(5);        // ok
    // let d = p(5);     // ERRO: proof chamada fora de contexto proof
}
}
```

## `spec fn`: funções matemáticas

```rust
spec fn min(a: int, b: int) -> int {
    if a <= b { a } else { b }
}
```

O corpo é puramente funcional (sem mutação) e é **visível dentro do módulo** por
padrão. A visibilidade entre módulos é controlada por *openness*:

- `open` — corpo visível em todos os lugares (inclusive outros crates).
- `open(in path)`, `open(crate)`, `open(self)` etc. — corpo visível no escopo indicado.
- `closed` — corpo visível só no módulo de definição (equivale a `open(self)`).

`pub` torna a *declaração* pública; `open`/`closed` tornam o *corpo* público/privado.
Toda `pub spec fn` com corpo precisa de um dos dois.

```rust
pub open spec fn triple(x: int) -> int { 3 * x }   // abreviação pública
pub closed spec fn secret(x: int) -> int { x * 7 } // abstração: só a assinatura é pública
```

`closed` é abstração (o chamador só sabe o que os lemas provam); `open` é abreviação.
Para performance, `closed`/`opaque` reduzem o que o solver desdobra.

Uma spec function **sem corpo** é uma função não interpretada:

```rust
spec fn interpret(x: SomeType) -> Seq<u8>;
```

Use com axiomas/lemas que a definem (comum ao modelar bibliotecas externas).

### `recommends`

Spec functions não podem ter `requires`/`ensures` (mantém a spec próxima do SMT). Podem
ter `recommends`, uma pré-condição consultiva:

```rust
spec fn get(s: Seq<u8>, i: int) -> u8
    recommends 0 <= i < s.len(),
{
    s[i]
}

spec(checked) fn strict_get(s: Seq<u8>, i: int) -> u8
    recommends 0 <= i < s.len(),
{
    s[i]
}
```

`recommends` só é checado após uma falha (como nota de diagnóstico), ou em `spec(checked)`,
ou em funções de fronteira marcadas para isso.

### `decreases`

Toda spec function recursiva precisa de `decreases` (uma medida que decresce em toda
chamada recursiva). Detalhes e `when`/`via` em `04-recursion-loops-induction.md`.

## `proof fn`: lemas

Proof functions são ghost, podem ter parâmetros e retorno ghost/tracked, mutação local,
e `requires`/`ensures`. Recursivas devem terminar (`decreases`).

```rust
proof fn lemma_min_correct(a: int, b: int)
    ensures
        min(a, b) <= a,
        min(a, b) <= b,
        min(a, b) == a || min(a, b) == b,
{
}
```

Convenção: nome `lemma_*` ou `*_proof`, e a pós-condição é o teorema. O corpo pode ser
vazio quando o solver consegue provar sozinho.

Variantes:

- `broadcast proof fn` + `broadcast use f;` introduz o fato quantificado
  automaticamente no ambiente (ver `06-quantifiers-triggers.md`).
- `axiom fn` declara um lema sem prova (assunção; entra na TCB).
- `proof fn ... by(bit_vector | nonlinear_arith | integer_ring)` roda o corpo com um
  prover especializado (ver `08-smt-debugging.md`).

## `exec fn`: código real

Funções exec têm `requires`/`ensures`/`returns`/`invariant` (máscara de invariantes)/`no_unwind`.
O corpo é Rust comum mais blocos `proof { ... }`, `assert`, `assume`, loops com invariantes.

```rust
fn increment(x: &mut u64)
    requires *x < u64::MAX,
    ensures *final(x) == *old(x) + 1,
{
    *x = *x + 1;
}

fn first_positive(v: &Vec<i64>) -> (r: Option<i64>)
    ensures
        r.is_some() ==> r->Some_0 > 0,
        r.is_some() ==> v@.contains(r->Some_0),
{
    let mut i: usize = 0;
    while i < v.len()
        invariant i <= v.len(),
        decreases v.len() - i,
    {
        if v[i] > 0 { return Some(v[i]); }
        i = i + 1;
    }
    None
}
```

### `returns`

Açúcar para uma pós-condição de igualdade:

```rust
fn double(x: u64) -> u64
    requires x <= u64::MAX / 2,
    returns 2 * x,
{ x * 2 }
```

é equivalente a `-> (r: u64) ensures r == 2 * x`. Com
`#[verifier::allow_in_spec]`, a função exec pode ser usada em contexto spec como se
fosse o valor de retorno especificado.

### `no_unwind`

Declara que a função não pode dar panic/unwind (inclusive OOM). Necessário para
garantias de unwind-safety com type invariants.

```rust
fn checked_div(x: u64, y: u64) -> (r: u64)
    requires y != 0,
    ensures r == x / y,
    no_unwind,
{
    x / y
}
```

## Blocos de prova dentro de exec

```rust
fn use_lemma(x: u64) -> (r: u64)
    ensures r == min(x as int, 10) as u64,
{
    proof {
        lemma_min_correct(x as int, 10);
    }
    if x < 10 { x } else { 10 }
}
```

Fatos provados em um `proof { }` propagam para o resto da função. Para **limitar** o
escopo (evitar poluir o contexto SMT), use `assert(F) by { ... }`:

```rust
assert(min(10, 20) == 10) by {
    lemma_min_correct(10, 20);
};
// fatos extras do bloco não vazam daqui
```

## Modos de variável: `ghost` e `tracked`

Além do modo da função, variáveis têm modo:

```rust
let ghost mut x = 5;          // ghost em exec (só atribuível dentro de proof)
let tracked perm = ...;      // recurso linear (permissões, tokens)
```

| Contexto | Modo default | `ghost` | `tracked` | `exec` |
|---|---|---|---|---|
| spec code | ghost | sim | não | não |
| proof code | ghost | sim | sim | não |
| exec code | exec | sim | sim | sim |

Regras em código exec:

- Parâmetros e retornos de `exec fn` precisam ser exec; para carregar ghost/tracked use
  `Ghost<T>`/`Tracked<T>`.

```rust
fn example(Tracked(perm): Tracked<&mut PointsTo<u8>>, Ghost(x): Ghost<u64>) { ... }
```

- `let ghost x` pode ser declarado em qualquer ponto, mas só **atribuído** dentro de
  `proof { }`.
- Campos de struct exec são exec; use `Ghost<T>`/`Tracked<T>` para embutir ghost.

Em proof functions:

```rust
proof fn f(tracked x: X, ghost y: Y) -> (tracked ret: Z) { ... }
```

`tracked` marca recursos lineares que não podem ser duplicados nem descartados.

## Funções de ordem superior e closures

Funções podem ser passadas como valores via `FnOnce`, `FnMut` e `Fn`. O Verus raciocina
sobre suas pré e pós-condições com dois builtins de spec:

```rust
call_requires(f, args)          // pré-condição de f sobre `args` (tupla)
call_ensures(f, args, output)   // relação entrada/saída válida para f
```

`vstd` define os aliases `f.requires(args)` e `f.ensures(args, output)`.
`args` é sempre uma tupla: `(50,)` para um argumento, `()` para nenhum, `(a, b)` para dois.

Ao chamar `f(x)`, o Verus exige `call_requires(f, (x,))`. Em uma função que recebe `f`,
isso vira uma precondição:

```rust
fn higher_order_fn<F: Fn(u64) -> u64>(f: F) -> (r: u64)
    requires
        call_requires(f, (50,)),
        forall|ret: u64| call_ensures(f, (50,), ret) ==> ret % 2 == 0,
{
    f(50)
}
```

Padrão importante: `call_requires` aparece em posição **positiva** (é o que você pode
assumir ao chamar), enquanto `call_ensures` aparece do lado **esquerdo de uma implicação**
("se retornar `ret`, então..."). Escrever `requires call_ensures(f, args, expected)`
diz apenas que `expected` é *um* retorno possível (a função pode ser não determinística).
O que você quer é:

```rust
requires forall|ret| call_ensures(f, args, ret) ==> ret == expected
```

Closures em código exec também aceitam `requires`/`ensures`:

```rust
let f = |x: u64| -> (r: u64)
    requires x < 100,
    ensures r == x + 1,
{
    x + 1
};
```

Capturas: o Verus lida bem com `Fn` (captura por referência imutável) e `FnOnce`
(captura por move); suporte a `FnMut` (captura mutável) é limitado. Em código ghost,
closures têm tipo `spec_fn(T1, ..., Tn) -> R` (um **tipo**, não uma trait), então podem
ser retornadas diretamente:

```rust
spec fn adder(x: int) -> spec_fn(int) -> int {
    |y: int| x + y
}

proof fn use_adder() {
    let f = adder(10);
    assert(f(5) == 15);
}
```

## `const`

`const` é tratado como função de 0 argumentos e pode ter modo:

```rust
spec const N: int = 10;                // ghost, sempre
exec const BUF: usize = 1024;           // exec
const DUAL: u64 = 7;                    // dual spec/exec (precisa obedecer a ambos)
proof const P: int = 3;                // ghost
```

O modo dual exige que o valor seja compilável e que a definição só chame spec/const.
Para usar um `exec const` em contexto spec:
`#[verifier::when_used_as_spec(SPEC_DEF)]`, onde `SPEC_DEF` é uma spec fn/const de
mesma assinatura.

```rust
#[verifier::when_used_as_spec(usize_bytes_spec)]
const USIZE_BYTES: usize = size_of::<usize>();

spec fn usize_bytes_spec() -> usize { 8 }
```

## Sintaxe alternativa por atributos

Em vez de `verus!`, você pode anotar funções Rust existentes:

```rust
#[verus_spec(
    requires x < 255,
    ensures result == x + 1,
)]
fn add_one(x: u8) -> u8 { x + 1 }
```

`#[verus_verify(...)]` aceita `external`, `external_body`, `spinoff_prover`,
`rlimit(n)` e `dual_spec`. Dentro de funções anotadas: `proof!`, `proof_decl!`,
`proof_with!` (ver `13-tooling-and-integration.md`).

## Checklist

- [ ] Funções pequenas e com um propósito: exec separada da spec matemática
- [ ] Spec functions `open` quando são abreviação, `closed`/`opaque` quando são abstração
- [ ] Lemas com nome `lemma_*` e `ensures` = teorema
- [ ] `requires`/`ensures` de funções exec ligando resultado a `@`/spec
- [ ] Nenhuma chamada proof fora de bloco proof
- [ ] Ghost/tracked atravessando API exec via `Ghost<T>`/`Tracked<T>`
- [ ] Recursão com `decreases` e prova de terminação
