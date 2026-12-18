# 12 — Estudo de caso: um `TreeMap` verificado

Este capítulo reconstrói, em etapas, o desenvolvimento de um container `TreeMap<V>`
(árvore binária de busca) verificado, como no guia oficial. O valor está no **processo**:
spec primeiro, implementação depois, invariantes por último.

## Etapa 0: modelo abstrato antes de código

```rust
pub struct TreeMap<V> {
    root: Option<Box<Node<V>>>,
}

struct Node<V> {
    key: u64,
    value: V,
    left: Option<Box<Node<V>>>,
    right: Option<Box<Node<V>>>,
}
```

A especificação é uma função matemática sobre a árvore:

```rust
impl<V> Node<V> {
    spec fn optional_as_map(node_opt: Option<Box<Node<V>>>) -> Map<u64, V>
        decreases node_opt,
    {
        match node_opt {
            None => Map::empty(),
            Some(node) => node.as_map(),
        }
    }

    spec fn as_map(self) -> Map<u64, V>
        decreases self,
    {
        Node::<V>::optional_as_map(self.left)
          .union_prefer_right(Node::<V>::optional_as_map(self.right))
          .insert(self.key, self.value)
    }
}

impl<V> TreeMap<V> {
    pub closed spec fn as_map(self) -> Map<u64, V> {
        Node::<V>::optional_as_map(self.root)
    }
}
```

Detalhes que importam:

- `decreases` em recursões sobre `Option<Box<Node>>` e sobre `self` (a ordem de datatypes
  é estrutural).
- `closed`: o cliente vê `as_map`, não o corpo; ele raciocina pelas pós-condições.
- `union_prefer_right`: a árvore pode ter a mesma chave nos dois lados? O `well_formed`
  abaixo garante que não; a escolha da união precisa ser coerente com a ordem das
  operações (`insert` por último).

O `View` liga exec a spec:

```rust
impl<V> View for TreeMap<V> {
    type V = Map<u64, V>;

    open spec fn view(&self) -> Map<u64, V> {
        self.as_map()
    }
}
```

## Etapa 1: bem-formação como spec

Uma BST precisa da propriedade de ordem:

```rust
impl<V> Node<V> {
    spec fn well_formed(self) -> bool
        decreases self,
    {
        &&& (forall|elem| Node::<V>::optional_as_map(self.left).dom().contains(elem) ==> elem < self.key)
        &&& (forall|elem| Node::<V>::optional_as_map(self.right).dom().contains(elem) ==> elem > self.key)
        &&& (self.left matches Some(left_node) ==> left_node.well_formed())
        &&& (self.right matches Some(right_node) ==> right_node.well_formed())
    }
}
```

Note o uso de `&&&` (conjunção com bindings de `matches`) e de quantificadores com
trigger natural no `dom().contains(elem)`.

Nesta fase, toda API pública carrega `requires self.well_formed()` / `ensures
final(self).well_formed()`. O cliente precisa manter o predicado vivo no próprio código,
o que é inconveniente: por encapsulamento, ele não consegue sequer construir uma árvore
mal-formada.

## Etapa 2: invariante de tipo elimina o `requires` do cliente

```rust
impl<V> TreeMap<V> {
    #[verifier::type_invariant]
    closed spec fn well_formed(self) -> bool {
        Node::<V>::optional_as_map(self.root) == self.as_map()
            && (self.root matches Some(node) ==> node.well_formed())
    }
}
```

(No exemplo oficial, `well_formed` deixa de ser `pub`.)

Efeitos:

- O Verus exige `well_formed` em toda construção de `TreeMap` e após todo `&mut`.
- O cliente pode **assumir** `well_formed` em qualquer ponto, mas só após
  `proof { use_type_invariant(&self); }`.

Com isso as assinaturas públicas ficam:

```rust
pub fn new() -> (tree_map: Self)
    ensures tree_map@ == Map::<u64, V>::empty();

pub fn insert(&mut self, key: u64, value: V)
    ensures final(self)@ == old(self)@.insert(key, value);
```

Sem `requires`, a API é utilizável de qualquer lugar (e o `-V check-api-safety` fica
satisfeito).

### O truque do `swap`

O invariante precisa valer em **todo** ponto do programa, inclusive se uma operação dar
panic no meio de uma modificação. Em `insert`, a alternativa seria marcar a função
interna como `no_unwind`, mas isso é impossível se ela aloca (`Box::new` pode falhar).
Solução: troque o `root` por `None` (estado trivialmente válido), opere, e troque de
volta:

```rust
let mut root = core::mem::replace(&mut self.root, None);
// ... opera em root ...
self.root = root;
```

## Etapa 3: implementação e provas

`insert` interno precisa manter o invariante e a igualdade de mapa:

```rust
fn insert(&mut self, key: u64, value: V)
    requires old(self).well_formed(),
    ensures
        final(self).well_formed(),
        final(self).as_map() =~= old(self).as_map().insert(key, value),
    decreases *old(self),
{
    if key == self.key {
        self.value = value;
        assert(!Node::<V>::optional_as_map(self.left).dom().contains(key));
        assert(!Node::<V>::optional_as_map(self.right).dom().contains(key));
    } else if key < self.key {
        Self::insert_into_optional(&mut self.left, key, value);
        assert(!Node::<V>::optional_as_map(self.right).dom().contains(key));
    } else {
        Self::insert_into_optional(&mut self.right, key, value);
        assert(!Node::<V>::optional_as_map(self.left).dom().contains(key));
    }
}
```

Padrões:

- `decreases *old(self)` para recursão em `&mut`.
- `=~=` para igualdade de `Map` (o passo chave de cada ramo).
- `assert`s pontuais informam o solver sobre o lado que não mudou (o domínio do outro
  lado não contém a chave inserida).
- `take()` em `Option` para mover o valor e devolvê-lo depois, mantendo invariantes.

`get_mut` retorna `Option<&mut V>` e usa `*final(ret)`/`final(self)` para relacionar a
saída ao estado do mapa:

```rust
pub fn get_mut(&mut self, key: u64) -> (ret: Option<&mut V>)
    ensures
        match ret {
            Some(r) =>
                old(self)@.dom().contains(key)
                && *r == old(self)@[key]
                && final(self).as_map() == old(self)@.insert(key, *final(r)),
            None =>
                !old(self)@.dom().contains(key)
                && *final(self) == *old(self),
        }
```

Na versão anterior ao type invariant, esta assinatura tinha
`requires self.well_formed()` e `final(self).well_formed()` no `ensures`. Com o
invariante de tipo, ambos são implícitos: a relação restante diz que `Some(r)` devolve
o valor antigo da chave e que o mapa final é o inicial com essa chave atualizada para
`*final(r)`.

## Etapa 4: genericidade sobre a chave

Para `TreeMap<K, V>` com `K` arbitrário, defina uma trait de ordem total que combine
spec e código executável:

```rust
pub enum Cmp { Less, Equal, Greater }

pub trait TotalOrdered: Sized {
    spec fn le(self, other: Self) -> bool;

    proof fn reflexive(x: Self) ensures Self::le(x, x);
    proof fn transitive(x: Self, y: Self, z: Self)
        requires Self::le(x, y), Self::le(y, z),
        ensures Self::le(x, z);
    proof fn antisymmetric(x: Self, y: Self)
        requires Self::le(x, y), Self::le(y, x),
        ensures x == y;
    proof fn total(x: Self, y: Self)
        ensures Self::le(x, y) || Self::le(y, x);

    fn compare(&self, other: &Self) -> (c: Cmp)
        ensures (match c {
            Cmp::Less => self.le(*other) && self != other,
            Cmp::Equal => self == other,
            Cmp::Greater => other.le(*self) && self != other,
        }),
        no_unwind;
}
```

O `well_formed` genérico troca `a < b` por `a.le(b) && a != b`. A diferença prática:
o solver tem ótima automação para `<=` de inteiros e **nenhuma** para sua trait. Cada
propriedade usada precisa ser um lema explícito (`antisymmetric`, `transitive`, ...)
invocado no ponto certo:

```rust
// supondo key < self.key e (por absurdo) key na subárvore direita:
// well_formed dá self.key < key; a hipótese dá key < self.key;
// antisymmetry fecha a contradição.
self.compare(other);
T::antisymmetric(*key, self.key);
```

Esse é o padrão geral ao trocar aritmética embutida por abstrações: você paga com
chamadas de lema.

## Etapa 5: `Clone`

`Clone` é a parte onde a especificação precisa ser *genérica sobre o comportamento de
outro `Clone`*. O Verus não impõe nada às implementações de `Clone`: `clone()` pode
retornar algo diferente da entrada, ou até ser não determinístico. Portanto não se pode
simplesmente garantir `res@ == self@`.

A solução do guia oficial: para `TreeMap<K, V>` com `K: Copy` (simplificação para não
precisar provar que `K::clone` respeita a ordem total) e `V: Clone`, especifique
`TreeMap::clone` **em termos da pós-condição de `V::clone`**:

```rust
fn clone(&self) -> (res: Self)
    ensures
        self@.dom() =~= res@.dom(),   // K: Copy, logo as chaves são preservadas
        forall|key: K| self@.dom().contains(key) ==>
            cloned::<V>(self@[key], res@[key]),
```

`cloned::<V>(a, b)` é o helper de `vstd` para
`call_ensures(V::clone, (&a,), b)`: "`a` e `b` são um par entrada/saída possível de
`V::clone`". Consequências:

- Para `TreeMap<u64, u32>`, o `vstd` sabe que `u32::clone` equivale a copy, então dá para
  provar `res@ == self@` (igualdade extensional).
- Para um tipo `IntWrapper` cuja impl declara `ensures s == *self`, a pós-condição se
  propaga por toda a árvore: `TreeMap<u64, IntWrapper>::clone` preserva o `view`.
- Para um `WeirdInt` cujo `clone` só preserva `int_value`, o `TreeMap` clonado preserva
  os valores no sentido mais fraco que a impl permitir.

Na implementação, `Node<K, V>` também implementa `Clone` recursivamente; assim
`Option<Box<Node<K,V>>>::clone` usa a spec de `Option::clone` do `vstd`. Há detalhes a
contornar (por exemplo, manter a bem-formação da árvore enquanto os filhos são clonados
e lidar com o fato de que campos privados exigem `View` para raciocinar sobre o resultado).
O invariante de tipo é preservado pela cópia porque ele depende da estrutura/ordem, e a
ordem das chaves não muda (`K: Copy`).

## Lições

1. **Spec primeiro**: `as_map` e `View` antes de qualquer código.
2. **Well-formedness é parte do tipo**, não um fardo do cliente: type invariant.
3. **Pós-condições devem ser relações**, não valores concretos, quando há `&mut`
   (`final(x)` em termos de `final(ret)`).
4. **Recursão em `&mut`** usa `decreases *old(x)` e `take`/`swap` para preservar
   invariantes.
5. **Automação não vem de graça** para traits abstratas: cada propriedade é um lema.
6. **Igualdade de mapas** exige `=~=`.
7. **Construa em camadas**: primeiro o caso concreto (`u64`), depois genericidade, depois
   `Clone`, depois `get_mut`.

## Checklist

- [ ] `View`/spec abstrata antes da implementação
- [ ] `well_formed` modelado (type invariant quando encapsulado)
- [ ] Cada método com `ensures` relacional ao estado abstrato
- [ ] `=~=` nos passos de igualdade de coleções
- [ ] `decreases` estrutural em recursões e em `&mut`
- [ ] Invariantes preservados em cada ponto de panic potencial
- [ ] Propriedades de traits abstratas viram lemas explícitos
