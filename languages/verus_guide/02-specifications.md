# 02 — Especificações básicas e aritmética

## O macro `verus!`

Todo arquivo Verus normalmente tem a forma:

```rust
use vstd::prelude::*;

verus! {
    // ...
}
```

`vstd::prelude` exporta o macro `verus!` e utilitários. Dentro do macro, a sintaxe é
estendida (`requires`, `ensures`, `forall`, `assert`, `proof`, ...) e o Verus **verifica
tudo** que está ali. Fora do macro, nada é verificado por padrão. A alternativa é a
sintaxe por atributos (`#[verus_spec]`, `#[verus_verify]`), útil para integrar Verus a
um projeto Rust existente sem reescrever tudo (ver `13-tooling-and-integration.md`).

## Precondições (`requires`)

`requires` é a pré-condição: assumida dentro da função, **obrigação do chamador**.

```rust
fn octuple(x1: i8) -> (x8: i8)
    requires -16 <= x1 < 16,
    ensures x8 == 8 * x1,
{
    let x2 = x1 + x1;
    let x4 = x2 + x2;
    x4 + x4
}
```

Sem `x1 < 16`, o Verus reporta `possible arithmetic underflow/overflow` em `x1 + x1`:
em código executável, toda operação aritmética precisa ter ausência de overflow provada.
Chamar `octuple(20)` sem satisfazer a pré-condição gera `precondition not satisfied`.

Múltiplas cláusulas são separadas por vírgula (semântica `&&`):

```rust
requires
    -16 <= x1,
    x1 < 16,
```

## Pós-condições (`ensures`)

`ensures` é a pós-condição: **provada** no corpo da função, **assumida** pelo chamador.
Para falar do valor de retorno, nomeie-o: `-> (x8: i8)`.

```rust
fn abs(x: i32) -> (r: i32)
    requires x != i32::MIN,
    ensures
        r >= 0,
        x >= 0 ==> r == x,
        x < 0 ==> r == -x,
{
    if x >= 0 { x } else { -x }
}
```

`ensures` pode usar `old(...)` para o valor de entrada de uma referência mutável
(ver `10-references-traits-invariants.md`) e `final(...)` para o valor ao final.

## `assert` e `assume`

`assert(e)` pede ao solver uma prova de `e` naquele ponto. `assume(e)` **admite** `e` sem
prova. `assume(false)` prova qualquer coisa:

```rust
assume(false);
assert(2 + 2 == 5); // verifica!
```

Uso correto: `assume` é ferramenta de desenvolvimento (isolar a causa de uma falha) ou
fronteira explícita e documentada com código não verificado. Uma prova terminada pode
conter `assert`, nunca `assume` solto. `admit()` é o buraco de prova explícito.

O `assert` também ajuda o solver ao guiar a instanciação de quantificadores e ao expor
fatos intermediários. Variantes especiais: `assert(...) by(bit_vector)`,
`by(nonlinear_arith)`, `by { ... }`, `by(compute)`.

## Tipos inteiros: exec vs spec

Tipos de exec: `i8..i128`, `u8..u128`, `isize`, `usize` (Rust). Tipos só de spec:

- **`int`** — todos os inteiros matemáticos, ilimitado.
- **`nat`** — inteiros ≥ 0.

Internamente o Verus representa todos como `int` + restrições de faixa. `u8`, por
exemplo, é um `int` entre 0 e 255. `usize`/`isize` são assumidos como 32 **ou** 64 bits
(ambas as possibilidades são provadas por padrão); isso pode ser fixado com a diretiva
`global layout usize is size == 8;` (ou `== 4`).

Recomendação de uso:

- `int` por padrão em specs (o solver é mais eficiente).
- `nat` em retornos e campos onde "≥ 0" agrega informação (ex.: `Seq::len()`).
- tipos fixos para dados de bytes/pacotes (`Seq<u8>`).

`int`/`nat` não existem em exec; o compilador rejeita:

```rust
fn main() {
    let i: int = 5; // ERRO: tipo ghost em variável executável
}
```

## Aritmética em ghost code

Em código de spec/prova, `+`, `-`, `*` **nunca dão overflow**: o resultado é alargado
para `int`. Exceção: `nat + nat` e `nat * nat` continuam `nat`.

```rust
fn sum(x: u8, y: u8) -> (s: u8)
    requires x + y < 256,   // x + y é int aqui, sem overflow
    ensures s == x + y,
{
    x + y                  // exec: o Verus prova ausência de overflow via a precondição
}
```

Tabela de tipagem em spec:

| Operação | Tipos | Resultado |
|---|---|---|
| `<= < >= >` | quaisquer inteiros | `bool` |
| `+` `-` `*` | t1, t2 | `int` (exceto `nat` op `nat` → `nat`) |
| `/` `%` | t, t | `int` para `i8..isize`/`int`; `t` para `u8..usize`/`nat` |
| `add/sub/mul(_, _)` | t, t | `t` (truncam!) |

Consequências:

- `/` e `%` em spec são **divisão euclidiana**: `a % b` é sempre ≥ 0 e `a / b` é floor
  quando `b > 0`, ceil quando `b < 0`. Diferente do `/` truncante do Rust para
  operandos negativos:

  | expressão | Verus spec | Rust exec |
  |---|---|---|
  | `(-7) / 3` | `-3` | `-2` |
  | `(-7) % 3` | `2` | `-1` |
  | `7 / (-3)` | `-2` | `-2` |
  | `7 % (-3)` | `1` | `1` |

- Divisão por zero em spec é **não especificada** (funções são totais); em exec é erro de verificação
  (`possible division by zero`).
- `add`, `sub`, `mul` truncam e não alargam; `wrapping_add`, `checked_add` etc. do Rust
  têm specs reconhecidas em qualquer modo.

## Coerções `as`

`as int`/`as nat` convertem para os tipos matemáticos. Em geral `v as t` fora do range
de `t` produz um valor **arbitrário** de `t`; o Verus insere uma checagem de
"recommendation" e avisa quando o cast pode truncar. Para truncamento intencional:

```rust
let u: u8 = #[verifier::truncate] (v as u8); // silencia o aviso; prove com bit_vector
```

Provas sobre truncamento são trabalho do solver `by(bit_vector)` (ver `08-smt-debugging.md`).

## Igualdade

Em exec, `==` é `PartialEq::eq` (pode ser qualquer coisa, inclusive com efeitos). Em spec,
`==` é sempre uma relação de equivalência:

- inteiros/booleanos: igualdade de valores;
- structs/enums: mesmo tipo e campos iguais;
- `&`, `Box`, `Rc`, `Arc`: valores apontados iguais;
- `Cell`/`RefCell`: igualdade do ponteiro interno, não do conteúdo;
- `Seq`, `Set`, `Map`: igualdade por elementos (extensional).

`===` é a igualdade "pura" do encoding (útil quando `==` do exec difere do spec), e
`=~=` força igualdade extensional em coleções (ver `05-datatypes-vstd.md`).

```rust
assert(s1 =~= s2);      // extensional: prova elemento a elemento
assert(s1 =~~= s2);     // deep: coleções aninhadas
assert(x === Some(20)); // igualdade pura
```

Dentro de `assert`, `ensures` e `invariant`, `==` é automaticamente promovido a `=~=`
quando os tipos são coleções (configurável com `#[verifier::auto_ext_equal(...)]`).

## Operadores de spec

Além dos operadores Rust comuns:

| Sintaxe | Significado |
|---|---|
| `a ==> b` | implicação |
| `a <== b` | implicação inversa |
| `a <==> b` | bicondicional |
| `a &&& b`, `a \|\|\| b` | conjunção/disjunção "lazy com bindings" (ver `matches`) |
| `forall\|x: T\| f(x)` | quantificador universal |
| `exists\|x: T\| f(x)` | quantificador existencial |
| `choose\|x: T\| f(x)` | testemunha de `exists` |
| `x@` | `View::view` (abstração matemática) |
| `s[i]` | índice de spec |
| `x has k` | pertinência (`Map`/`Set`/`Multiset`) |
| `x is Variante` | testa variante de enum |
| `x matches P` | pattern matching booleano |
| `decreases_to!(a => b)` | prova de medida de terminação |
| `a === b`, `a =~= b`, `a =~~= b` | igualdade pura/extensional/deep |

Precedência completa: `reference-spec-operator-precedence.md` no guia oficial.

### Comparações encadeadas

Em spec, comparações podem ser encadeadas e desaçucaram para a conjunção dos pares
adjacentes, compartilhando o valor intermediário:

```
a op1 b op2 c op3 d   ≡   a op1 b && b op2 c && c op3 d
```

Exemplo: `0 <= i < s.len()` equivale a `0 <= i && i < s.len()`. Só operandos de tipos
inteiros são permitidos (`< <= > >= ==`). Isso é usado o tempo todo em índices e
invariantes.

### Operadores bit a bit

`&`, `|`, `^`, `!`, `<<`, `>>` existem em spec com semântica definida sobre inteiros,
mas no modo de prover padrão são tratados como funções **não interpretadas**: nem
`x & y == y & x` é exportado. Para provar propriedades sobre eles, use
`assert(...) by(bit_vector)` (ver `08-smt-debugging.md`), que codifica os valores como
bit vectors e faz bit blasting. A semântica precisa de cada operador está em
`spec-bit-ops.md` no guia oficial.

### `&&&` e `|||`

São conjunção/disjunção de baixa precedência que **ligam nomes** de `matches` no lado
direito:

```rust
assert(m matches Mammal { legs, .. } &&& legs == 4);
```

Equivalem a `&&`/`||` no valor booleano, mas os bindings do `matches` sobrevivem à
direita.

## Recomendações (`recommends`)

`spec` functions não têm `requires`/`ensures` (isso mantém a linguagem de spec próxima
da do SMT). Em vez disso podem ter `recommends`, uma pré-condição "leve":

```rust
spec fn index(s: Seq<u8>, i: int) -> u8
    recommends 0 <= i < s.len(),
{
    s[i]
}
```

Chamadores não são obrigados a satisfazer; o Verus só recheca `recommends` quando já houve
uma falha de verificação, como diagnóstico ("recommendation not met"). `spec(checked)`
força a checagem em specs de fronteira.

## Checklist de specs

- [ ] Toda função exec tem `ensures` que conecta o resultado à spec matemática?
- [ ] Todo `requires` é realmente necessário (overflow, índices, divisor)?
- [ ] Especificações usam `int`/`nat` e tipos abstratos (`Seq`, `Map`) em vez de detalhes de exec?
- [ ] A spec distingue todos os casos relevantes (`Some`/`None`, `Ok`/`Err`, variantes)?
- [ ] Nenhum `assume` não justificado; `admit` contado e documentado?
- [ ] Precondições de funções públicas pensadas para chamadas de código não verificado?
