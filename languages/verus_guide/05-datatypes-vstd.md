# 05 — Tipos de dados e a biblioteca padrão `vstd`

## Structs e enums

Structs e enums são os mesmos de Rust, mas podem ser usados tanto em exec quanto em
spec (`datatypes`). Campos são acessíveis em ambos os modos.

```rust
struct Point {
    x: i64,
    y: i64,
}

impl Point {
    spec fn manhattan(self) -> int {
        (if self.x >= 0 { self.x as int } else { -(self.x as int) })
        + (if self.y >= 0 { self.y as int } else { -(self.y as int) })
    }

    fn translate(&mut self, dx: i64, dy: i64)
        requires
            i64::MIN <= self.x + dx <= i64::MAX,
            i64::MIN <= self.y + dy <= i64::MAX,
        ensures
            self.x == old(self).x + dx,
            self.y == old(self).y + dy,
    {
        self.x = self.x + dx;
        self.y = self.y + dy;
    }
}
```

Enums, com variantes:

```rust
enum Beverage {
    Coffee { creamers: u8 },
    Tea { sugar: u8 },
    Water,
}

enum Shape {
    Circle(int),   // campo posicional
    Rect(int, int),
}
```

Em spec:

```rust
spec fn count_creamers(b: Beverage) -> int {
    match b {
        Beverage::Coffee { creamers } => creamers as int,
        Beverage::Tea { .. } => 0,
        Beverage::Water => 0,
    }
}
```

Atalhos de spec úteis em enums:

- `x is Variante` / `x !is Variante` — testa a variante.
- `x->Campo` ou `x->Variante_Campo` — acessa campo (o segundo desambigua nomes repetidos).
- `x matches Pacote { campo, .. }` — matching booleano que **liga** nomes no resto da
  expressão:

```rust
assert(m matches Mammal { legs, .. } && legs == 4);
assert(m matches Mammal { legs, .. } ==> legs == 4); // ==> também liga
assert(m matches Mammal { legs, .. } &&& legs == 4); // &&& liga de forma "lazy"
```

`&&&` e `|||` são `&&`/`||` com a propriedade especial de que os bindings de um
`matches` à esquerda ficam disponíveis à direita.

## `View`: a ponte exec → spec

O trait mais importante do `vstd`:

```rust
pub trait View {
    type V;
    spec fn view(&self) -> Self::V;
}
```

`x@` é açúcar para `x.view()`. Mapeamentos comuns:

| Tipo exec | `V` |
|---|---|
| `Vec<T>` | `Seq<T>` |
| `HashMap<K, V>` | `Map<K, V>` |
| `HashSet<K>` | `Set<K>` |
| `u64`, `bool`, etc. | eles mesmos |
| `Option<T>`, `Result<T, E>` | `Option<T@>`, `Result<T@, E@>` |

Implemente para seus tipos, expondo a abstração matemática em vez do layout:

```rust
struct Stack<T> {
    data: Vec<T>,
}

impl<T> View for Stack<T> {
    type V = Seq<T>;
    closed spec fn view(&self) -> Seq<T> {
        self.data@
    }
}
```

Se o campo for privado, `view` fica `closed` (o chamador não vê a definição, só as
propriedades provadas pelos métodos). Use `open spec fn view` quando a definição é parte
da interface pública. `DeepView` aplica `View` recursivamente em elementos aninhados; a
maioria do código só precisa de `View`.

## Coleções de spec

`vstd` oferece coleções matemáticas de tamanho arbitrário:

| Tipo | Significado |
|---|---|
| `Seq<T>` | sequência finita, ordenada, indexável |
| `Set<T>` | conjunto finito |
| `ISet<T>` | conjunto possivelmente infinito |
| `Map<K, V>` | mapa finito |
| `IMap<K, V>` | mapa possivelmente infinito |
| `Multiset<T>` | multiconjunto finito (ocorrências) |

```rust
proof fn exemplo() {
    let s: Seq<int> = seq![1, 2, 3];
    let st: Set<int> = set![1, 2, 3];
    let m: Map<int, bool> = map![1 => true, 2 => false];
    let ms: Multiset<int> = Multiset::empty().insert(1).insert(1);

    assert(s.len() == 3 && s[0] == 1);
    assert(st.contains(2) && !st.contains(4));
    assert(m.dom().contains(1) && m[1] == true);
    assert(ms.count(1) == 2);
}
```

Construções úteis:

- `Seq::new(n, f)` com `f: spec_fn(int) -> T`; `ISet::new(f)`; `IMap::new(f)`.
- `Set::<T>::range(lo, hi)` (tipos numéricos) e `Set::<T>::full()` (tipos com
  `FiniteFull`) produzem conjuntos finitos.
- `Set::new(f)`/`complement`/`new_from_iset` retornam `Option<Set<T>>` porque podem ser
  infinitos.
- `set_build!` (em `builtin_macros/contrib`) para construir conjuntos.
- `Map::new(domínio)` cria mapa a partir do conjunto domínio.

Diferenças entre finito e infinito:

- `Seq`, `Set`, `Map` só representam coleções finitas; `ISet`/`IMap` podem ser infinitos.
- `ISet`/`IMap` não podem aparecer em tipos recursivos (ex.: `enum T` com campo
  `ISet<T>`); `Set`/`Map` podem.
- `Set` carrega a prova de finitude; em troca `len()` de `Set` se comporta bem
  (`insert` aumenta `len` em 1), o que não vale para `ISet`.

## Igualdade extensional em coleções

Duas coleções com os mesmos elementos são iguais, mas o SMT não descobre isso sozinho
quando elas foram construídas de formas diferentes. Force a checagem com `=~=`:

```rust
proof fn check_eq(s1: Seq<int>, s2: Seq<int>)
    requires s1 =~= s2,
    ensures s1 == s2,
{}
```

`=~=` aplica extensionalidade só no nível superficial; coleções aninhadas precisam de
`=~~=` (deep). Structs com campos de coleção podem ser marcadas
`#[verifier::ext_equal]` para habilitar `=~=` nos campos. Dentro de `assert`, `ensures`
e `invariant`, `==` entre coleções é promovido automaticamente a `=~=`.

## Coleções executáveis

O `vstd` dá specs verificadas para tipos do std:

| Exec | Abstração | Uso típico |
|---|---|---|
| `Vec<T>` | `Seq<T>` | listas dinâmicas |
| `HashMap<K, V>` | `Map<K, V>` | mapa hash |
| `HashSet<K>` | `Set<K>` | conjunto hash |
| `VecDeque<T>` | `Seq<T>` | fila dupla |
| `String`/`&str` | `Seq<char>` (via `@`) | texto UTF-8 |

Para usar `HashMap`/`HashSet` em verificação com chaves compostas, use
`vstd::hash_map::HashMapWithView`/`HashSetWithView`: eles exigem `K: View` e mantêm a
spec consistente com `Hash`/`Eq` (o padrão `obeys_key_model`). Sem isso, o Verus não
assume que a igualdade de hash concorda com a igualdade de spec.

```rust
use vstd::hash_map::HashMapWithView;

fn count_keys(m: &HashMapWithView<u64, bool>) -> (n: usize)
    ensures n == m@.dom().len(),
{
    m.len()
}
```

Operações de `Vec` têm specs: `push`, `pop`, `len`, `index`, `set`, `insert`, `remove`,
`resize`, etc., sempre relacionando `v@` e o estado antigo (`old(v)@`). Em caso de
dúvida, consulte a documentação de `vstd` ou o fonte (`source/vstd/vec.rs`).

## `Option`, `Result` e strings

`Option<T>` e `Result<T, E>` são suportados; em spec use `is_some`, `is_none`,
`->Some_0`, `->Ok_0`, `->Err_0`, `matches`, `unwrap` (com `recommends` de variante).

`String` e `str` são tipos abstratos com `view` sobrejetora para `Seq<char>`:

```rust
spec fn first_char(s: &str) -> (r: Option<char>)
    recommends s@.len() > 0,
{
    if s@.len() > 0 { Some(s@[0]) } else { None }
}
```

- UTF-8 válido é assumido; strings malformadas (via `unsafe`) não são suportadas.
- `String`/`str` **não** têm igualdade extensional: compare sempre via `@`
  (`assert(s1@ == s2@)`).
- Literais de string são opacos ao prover por padrão; `reveal_strlit` expõe o conteúdo
  quando a prova precisa comparar caracteres.
- Funções de manipulação ficam em `vstd::string` (e `utf8` para conversões).

## `static` e `union`

`static` só existe em modo exec e precisa ser explícito:

```rust
exec static GLOBAL: u64 = 0;
```

Diferente de `const` (que tem modo dual spec/exec por default), um `static` não tem modo
dual. Limitação atual: `static` não pode ser referenciado em expressão de spec, então
duas leituras do mesmo static em funções diferentes não são provadas iguais.

`union` é suportado:

```rust
union U { x: u8, y: bool }

fn union_example() {
    let u = U { x: 3 };
    assert(is_variant(u, "x"));
    assert(get_union_field::<U, u8>(u, "x") == 3);
    unsafe {
        let j = u.x;   // ok: Verus sabe que "x" é a variante ativa
        // let k = u.y; // rejeitado: variante errada
        assert(j == 3);
    }
}
```

`is_variant(u, "campo")` e `get_union_field::<U, T>(u, "campo")` são os operadores de
spec; o acesso direto a campo é exec e checado (o `unsafe` é exigência do Rust, não do
Verus).

## Interpretação matemática dos tipos

Toda spec é definida sobre um modelo matemático:

| Tipo | Domínio/interpretação |
|---|---|
| inteiros | ℤ com predicado de faixa (`uN`: `[0, 2^N)`, `iN`: `[-2^(N-1), 2^(N-1))`) |
| `nat`/`int` | `[0, ∞)` / `(-∞, ∞)` |
| `bool` | `{true, false}` |
| `char` | inteiro no range Unicode escalar |
| `Box<T>`, `&T` | idênticos a `T` (box/borrow/deref são a identidade) |
| `&mut T` | tipo abstrato com `*x` (atual) e `*final(x)` (profético) |
| `*const T`/`*mut T` | tripla `(addr, metadata, provenance)` |
| `String`/`str` | abstrato, consistente com `Seq<char>` |

Essa é a base para entender por que `==` de spec difere de `==` de exec em certos tipos
(ver `02-specifications.md`).

## Organização de `vstd`

`use vstd::prelude::*;` traz o essencial (`verus!`, `View`, `Seq`, `Set`, `Map`,
`Option`/`Result` specs, traits comuns). Módulos principais em `source/vstd/`:

| Módulo | Conteúdo |
|---|---|
| `seq.rs`, `seq_lib.rs` | `Seq` e lemas |
| `set.rs`, `set_lib.rs`, `iset.rs`, `map.rs`, `map_lib.rs`, `imap.rs` | coleções de spec |
| `multiset.rs` | multiconjuntos |
| `vec.rs`, `slice.rs`, `array.rs` | coleções exec |
| `hash_map.rs`, `hash_set.rs` | mapas/sets exec com `View` |
| `string.rs`, `utf8.rs` | strings |
| `cell.rs`, `cell/` | `InvCell`, `PCell` (interior mutabilidade) |
| `tokens.rs`, `resource/` | permissões/tracked (concorrência) |
| `logatom.rs`, `atomic*.rs`, `rwlock.rs`, `thread.rs` | concorrência |
| `raw_ptr.rs`, `simple_pptr.rs` | ponteiros crus |
| `std_specs/` | specs para a biblioteca padrão Rust |
| `arithmetic/` | lemas de aritmética (mul, div, mod, power, ...) |
| `pervasive.rs` | `vec!`, utilitários, `arbitrary` |
| `view.rs`, `modes.rs` | `View`, `Ghost`, `Tracked` |

Lemas de biblioteca: quando o solver não sabe algo "óbvio" de aritmética (ex.:
comutatividade da multiplicação), procure em `vstd::arithmetic` (ex.:
`lemma_mul_is_commutative`) e invoque o lema. O mesmo vale para `seq_lib`, `set_lib`,
`map_lib`: muitas propriedades são lemas, não axiomas automáticos.

## Checklist

- [ ] `View` implementado para tipos próprios, expondo abstração (não layout)
- [ ] Escolha consciente entre `Seq`/`Set`/`Map` (finitos) e `ISet`/`IMap` (possivelmente infinitos)
- [ ] Igualdade de coleções provada com `=~=`/`=~~=` quando necessário
- [ ] `HashMapWithView`/`HashSetWithView` para chaves compostas
- [ ] Lemas de `vstd` invocados em vez de reescrever aritmética básica
- [ ] Precondições de indexação e bounds respeitadas (o `Vec` de `vstd` exige índices em range)
