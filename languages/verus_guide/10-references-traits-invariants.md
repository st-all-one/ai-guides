# 10 — Referências mutáveis, traits e invariantes de tipo

## Referências mutáveis em specs

Para usos simples (uma função, sem loops), o Verus acompanha `&mut` precisamente:

```rust
fn example_basic() {
    let mut a = 0;
    let a_ref = &mut a;
    *a_ref = 5;
    assert(a == 5);
}
```

Em funções que recebem ou retornam `&mut`, escreva a relação entre o valor de entrada e o
de saída:

```rust
fn add_1(x: &mut u8)
    requires *x < 255,
    ensures *final(x) == *old(x) + 1,
{
    *x += 1;
}
```

Semântica:

- `*x` em `requires`/`ensures` refere o valor **na entrada** da função (parâmetros são
  avaliados no momento da chamada), como qualquer parâmetro.
- `old(x)` = valor na entrada; `final(x)` = valor ao final.
- Por isso o `ensures` acima é escrito com `old`/`final`: `*x` sozinho seria ambíguo para
  o leitor (embora signifique o valor inicial).
- `*final(x)` é um valor *profético*: conhecido só quando o borrow retornado é resolvido
  pelo chamador.

### Retornando referências mutáveis

A pós-condição precisa expressar o valor final do dono **em termos** do valor final da
referência retornada:

```rust
fn get_mut_fst<A, B>(pair: &mut (A, B)) -> (ret: &mut A)
    ensures
        *ret == old(pair).0,
        *final(pair) == (*final(ret), old(pair).1),
{
    &mut pair.0
}

fn get_mut_fst_test() {
    let mut p = (10, 20);
    let r = get_mut_fst(&mut p);
    *r = 100;
    assert(p === (100, 20));
}
```

Múltiplas referências:

```rust
fn pair_split<T, U>(pair: &mut (T, U)) -> ((fst, snd): (&mut T, &mut U))
    ensures
        *fst == old(pair).0,
        *snd == old(pair).1,
        *final(pair) == (*final(fst), *final(snd)),
{
    (&mut pair.0, &mut pair.1)
}
```

Indexação mutável em `Vec`:

```rust
fn vec_index_mut<T>(vec: &mut Vec<T>, i: usize) -> (element: &mut T)
    requires 0 <= i < vec.len(),
    ensures
        *element == old(vec)@[i as int],
        final(vec)@ == old(vec)@.update(i as int, *final(element)),
{
    &mut vec[i]
}
```

### `after_borrow`

Enquanto `x` está mutuamente emprestado, o Verus **proíbe** ler `x` até em spec (o borrow
checker trata `x` como emprestado também para a leitura de spec). `after_borrow(x)` dá o
valor que `x` terá depois que os borrows expirarem:

```rust
fn main() {
    let mut x = 0;
    let x_ref = &mut x;
    assert(after_borrow(x) == *final(x_ref)); // relação conhecida
    // assert(after_borrow(x) == 20);         // FALHA: ainda não se sabe
    *x_ref = 20;
    assert(after_borrow(x) == 20);            // ok
}
```

É especialmente útil em invariantes de loop que relacionam uma variável local a uma
referência mutável viva.

### Invariantes de loop com referências

No invariante, use `after_borrow` para relacionar o dono à referência, e `*x` para o
valor atual por trás dela. Loops com `&mut` seguem as mesmas regras: `invariant`,
`decreases`, e `ensures` se houver `break`/`return`.

## Traits

Funções de trait podem ter `requires`/`ensures`; elas formam um **contrato** que toda
implementação deve cumprir e que chamadores com bound `C: Trait` podem assumir:

```rust
trait Compressor {
    fn compress(&self, input: u8) -> (output: u8)
        ensures output <= input;
}

struct HalfCompressor;

impl Compressor for HalfCompressor {
    fn compress(&self, input: u8) -> (output: u8)
        ensures output == input / 2,   // pode FORTALECER a pós-condição
    {
        input / 2
    }
}
```

Regras:

- A impl **herda** todos os `requires`/`ensures` da trait.
- A impl **pode adicionar `ensures`** mais fortes.
- A impl **não pode adicionar `requires`**: o chamador com bound de trait não teria como
  satisfazê-los (seria unsound).
- Chamada com tipo concreto: o Verus pode usar a spec mais forte da impl. Chamada via
  parâmetro genérico: só a spec da trait.
- Não repita requires/ensures herdados na impl.

### `default_ensures`

Quando a trait tem implementação default, `ensures` (nível da trait) deve valer para
qualquer override; `default_ensures` é uma garantia adicional que só vale quando o tipo
usa o default:

```rust
trait Halves {
    fn half(&self, x: u8) -> (r: u8)
        ensures r <= x,
        default_ensures r == x / 2,
    {
        x / 2
    }
}
```

Chamadores que sabem estaticamente que o tipo herda o default ganham `ensures` +
`default_ensures`; chamadores genéricos ganham só `ensures`.

### Spec e proof functions em traits

Uma trait pode declarar `spec fn` e `proof fn`; a impl deve fornecer/implementar:

```rust
trait Distance {
    spec fn dist(self, other: Self) -> int;
    proof fn valid_distance_metric(self, other: Self)
        ensures dist(self, other) >= 0;
    fn distance(&self, other: &Self) -> (d: u64)
        ensures d == dist(*self, *other);
}
```

### O trait `View`

```rust
pub trait View {
    type V;
    spec fn view(&self) -> Self::V;
}
```

`x@` = `x.view()`. Implemente para dar uma abstração matemática ao seu tipo. Se o campo é
privado, `view` fica `closed`; use `open spec fn view` se a definição é pública. `DeepView`
aplica recursivamente em elementos aninhados.

### Trait objects e `impl Trait`

Parcialmente suportados. Prefira generics/bounds explícitos; `dyn Trait` limita o que o Verus sabe sobre a implementação concreta.

### Specs em FnOnce

Traits de função (`Fn`, `FnMut`, `FnOnce`) têm specs no `vstd`. Para `FnOnce`, a chamada
consome o valor, e a pós-condição fala do retorno via `call_ensures` (ver
`03-modes-and-functions.md`). Ao receber `F: FnOnce(u64) -> T`, declare em `requires` a
pré-condição (`call_requires(f, (x,))`) e o que quer assumir do retorno na forma
`forall|ret| call_ensures(f, (x,), ret) ==> ret <= 100`.

### Specs de iteradores para tipos próprios

Para verificar `for` sobre um tipo seu:

1. defina a struct do iterador;
2. implemente `Iterator` (o `next()`);
3. implemente `IteratorSpecImpl`, declarando a sequência de itens (`seq()`) e o índice
   (`index()`);
4. escreva um construtor com pós-condições úteis sobre `seq()`/`index()`.

Iteradores **finitos** eventualmente retornam `None`; **infinitos** sempre retornam
`Some`. O Verus não suporta iteradores que retornam `None` e depois voltam a `Some`.
O `for` usa essas specs, e o invariante pode nomear o iterador para falar de
`it.index()`/`it.seq()` (ver `04-recursion-loops-induction.md`).

## Invariantes de tipo

Um `spec fn` sobre um struct/enum pode ser declarado **invariante de tipo**:

```rust
struct X { i: u8, j: u8 }

impl X {
    #[verifier::type_invariant]
    spec fn type_inv(self) -> bool {
        self.i <= self.j
    }
}
```

Requisitos:

- assinatura `(X) -> bool` ou `(&X) -> bool`, aplicada a um datatype do mesmo crate;
- nenhum campo público fora do crate;
- pode ser item de topo ou método de `impl`;
- visibilidade livre, mas recomendável privada (é encapsulamento).

O que muda:

1. **Passa a ser obrigação**: todo objeto exec/tracked de `X` deve satisfazê-la em:
   construção (`X { ... }`), atribuição a campo e chamada que recebe `&mut X`
   (incluindo unwind-safety: se a função pode dar panic, o invariante precisa valer em
   qualquer saída).
2. **Não é assumida automaticamente**: você a obtém com o pseudo-lema
   `use_type_invariant(&x);`.

```rust
fn example(x: X) {
    proof { use_type_invariant(&x); }
    assert(x.i <= x.j);
}

fn caller_ok() { let x = X { i: 20, j: 30 }; example(x); }
fn caller_bad() { let x = X { i: 30, j: 20 }; example(x); } // falha na construção
```

Padrão de container: encapsule `well_formed()` como type invariant e remova as pré-condições `requires self.well_formed()` da API pública. Isso simplifica o cliente e torna a API "segura" no sentido Rust.

### Trabalhando com invariantes de tipo

- Para modificar um campo de um objeto que deve manter o invariante durante a operação,
  faça `mem::swap` com um valor trivialmente válido (ex.: árvore vazia), opere, e troque
  de volta.
- Uma chamada `&mut` que pode dar panic exige `no_unwind` (ou `opens_invariants none`)
  para garantir que o invariante vale mesmo na saída por panic. `Box::new` pode alocar e
  dar panic, o que complica inserções em árvores; daí o padrão `swap`.
- Limitação atual: não é possível "quebrar temporariamente" o invariante. Workaround:
  pegue `&mut` para os campos individuais.
- `#[verifier::prophetic]` em spec functions/valores que dependem de `final`/profecia;
  valores proféticos não podem aparecer em `decreases`, em `Ghost`, nem influenciar
  estado tracked.

## Specs para traits externos

Para traits de crates externos (inclusive `std`), use
`#[verifier::external_trait_specification]` (requires/ensures) e
`#[verifier::external_trait_extension(SpecTrait via SpecImplTrait)]` (spec helpers).
O `vstd` usa isso extensivamente com o padrão `obeys_*`:

```rust
#[verifier::external_trait_specification]
#[verifier::external_trait_extension(PartialEqSpec via PartialEqSpecImpl)]
pub trait ExPartialEq<Rhs = Self> {
    type ExternalTraitSpecificationFor: PartialEq<Rhs>;

    spec fn obeys_eq_spec() -> bool;
    spec fn eq_spec(&self, other: &Rhs) -> bool;

    fn eq(&self, other: &Rhs) -> (r: bool)
        ensures Self::obeys_eq_spec() ==> r == self.eq_spec(other);
}
```

Isso evita assumir que **todo** tipo externo se comporta como igualdade funcional: só os
que comprovadamente obedecem. Detalhes e avisos de soundness em
`13-tooling-and-integration.md`.

## Checklist

- [ ] `requires`/`ensures` de `&mut` usando `old`/`final` (não `*x` ambíguo)
- [ ] Relação `*final(pair) == (*final(ret), ...)` ao retornar borrow
- [ ] `after_borrow` em invariantes que cruzam borrows vivos
- [ ] Traits com contrato mínimo; impls só fortalecem `ensures`
- [ ] `default_ensures` quando há implementação default
- [ ] `View` implementado para tipos de container
- [ ] Type invariants privados, com `use_type_invariant` onde necessário
- [ ] Consciência de unwind-safety (`no_unwind`, `swap`) com invariantes de tipo
