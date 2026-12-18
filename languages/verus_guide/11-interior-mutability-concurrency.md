# 11 — Interior mutabilidade, permissões e concorrência

## O problema: `&T` não muda, mas `Cell<T>` muda

O encoding do Verus assume que um valor de tipo `&T` nunca muda. Mas `Cell<T>`/`RefCell<T>`
existem justamente para mutar através de `&`. Conclusão inevitável: o "valor SMT" de um
`Cell<T>` não pode depender do conteúdo; ele é apenas um identificador único da célula
(como um endereço). Consequência:

- `===` (igualdade pura) entre duas `Cell`s compara **identidade**, não conteúdo;
- `==` do Rust compara conteúdo; os dois não coincidem para `Cell`.

O `vstd` oferece alternativas verificáveis:

- **`InvCell<T, Pred>`** — célula com *data invariant*: o conteúdo sempre satisfaz um
  predicado.
- **`PCell<T>`** + **permissões `PointsTo<T>`** — estado tracked que dá acesso exclusivo
  ao conteúdo, na tradição de separation logic.
- **`PPtr`/`raw_ptr`** para ponteiros crus.

## `InvCell`: invariante de dados

`InvCell<T, Pred>` recebe um `Pred: Predicate<T>` que restringe os valores armazenáveis:

- ao construir (`InvCell::new(val, Ghost(pred))`), prove que `val` satisfaz o predicado;
- ao escrever, prove que o novo valor satisfaz;
- ao ler, o valor retornado satisfaz o predicado.

Exemplo de memoização:

```rust
use vstd::{cell::invcell::*, prelude::*};
use vstd::predicate::Predicate;

verus! {

spec fn result_of_computation() -> u64 { 2 }

fn expensive_computation() -> (res: u64)
    ensures res == result_of_computation(),
{ 1 + 1 }

struct MemoizedCellInvariant;
impl Predicate<Option<u64>> for MemoizedCellInvariant {
    closed spec fn predicate(&self, v: Option<u64>) -> bool {
        v matches Some(i) ==> i == result_of_computation()
    }
}

fn memoized_computation(cell: &InvCell<Option<u64>, MemoizedCellInvariant>) -> (res: u64)
    ensures res == result_of_computation(),
{
    let c = cell.get();
    match c {
        Option::Some(i) => i,
        Option::None => {
            let i = expensive_computation();
            cell.replace(Option::Some(i));
            i
        }
    }
}
}
```

O ponto: a corretude não depende de saber *qual* ramo cada chamada toma, só de que um dos dois ocorre e ambos levam ao resultado certo.

## `PCell` e permissões tracked

`PCell<T>` é uma célula cujo conteúdo só é acessível com uma permissão `PointsTo<T>`, um valor **tracked** (linear): não pode ser duplicado nem descartado. Operações:

```
PCell::new(v)                         -> (PCell<T>, Tracked<PointsTo<T>>)
cell.read(Tracked(&perm))             -> T
cell.write(Tracked(&mut perm), novo)   // sem retorno
cell.replace(Tracked(&mut perm), novo) -> T   // retorna o valor antigo
```

Exemplo mínimo de leitura:

```rust
fn pcell_read() {
    let (cell, Tracked(perm)) = PCell::new(5u64);
    let v = cell.read(Tracked(&perm));
    assert(v == 5);
}
```


Garantias: enquanto `perm` existir e for seu, ninguém mais pode ler/escrever a célula; o valor da célula é exatamente o valor modelado pela permissão. Tracked permite raciocinar sobre estado mutável compartilhado sem assumir que `&` é imutável.

Ponteiros crus (`*mut T`/`*const T`) usam o mesmo modelo: `PointsTo<T>` descreve o que está na memória, e `vstd::raw_ptr` oferece operações com specs (`ptr_mut_read`, `ptr_mut_write`, ...). `PPtr<T>` é o wrapper para alocações de tamanho fixo.

## Concorrência: VerusSync

Verus verifica concorrência com o framework **VerusSync** (macros em
`source/state_machines_macros`), documentado no livro separado
`https://verus-lang.github.io/verus/state_machines/`. A ideia central:

- uma **máquina de estados** descreve o estado global abstrato do sistema;
- **tokens** (tracked) representam permissões sobre partes do estado;
- **invariantes** ligam estado físico (ex.: conteúdo de um `AtomicU64`, um lock) ao estado abstrato;
- operações atômicas são justificadas por **atomic invariants** e por **logical atomicity**: uma operação pode ser linearizada num ponto (`open_atomic_invariant!`).

Elementos do `vstd` envolvidos:

| Item | Papel |
|---|---|
| `vstd::thread` | `JoinHandle` com specs de `join` |
| `vstd::atomic_ghost` | atômicos com ghost state |
| `vstd::invariant` | `Invariant`, tokens, `open_atomic_invariant!` |
| macros `state_machine!` / `tokenized_state_machine!` | máquinas de estado e máquinas tokenizadas |
| `vstd::logatom` | especificações logicamente atômicas |
| `vstd::rwlock`, `vstd::shared` | locks verificados |
| `vstd::cell` | `InvCell`, `PCell` e permissões |

O uso real é: você define uma máquina de estados com os macros, obtém tokens
`Tracked` para cada instância, e conecta o estado físico (um atômico, um lock, um
`PCell`) ao estado abstrato com invariantes. As specs do `vstd` para `spawn`/`join`
exigem que o corpo da thread seja verificado e que seu resultado apareça em `ensures`.

### Logically atomic

Uma função "logicamente atômica" parece atômica para quem a chama, mesmo sendo composta por vários passos. Em Verus:

- `logatom-spec` define a especificação (`atomic_enter`/`atomic_exit` ou equivalentes);
- `open_atomic_invariant!` abre o invariante no ponto de linearização;
- `logatom-call` mostra como usar a spec de uma função atômica em outro lugar.

Isso permite verificar, por exemplo, uma fila com lock: você prova que a operação inteira equivale a uma transição única do estado abstrato.

### `#[verifier::atomic]` e `no_unwind`

Funções exec marcadas `#[verifier::atomic]` são atômicas do ponto de vista do `open_atomic_invariant!`; o Verus checa que o corpo é atômico (ou assume, se `external_body`). Funções que não podem dar unwind são marcadas `no_unwind`; isso é necessário para compatibilidade com invariantes de tipo e atomicidade.

## Estratégia prática

1. **Prefira o mais simples**: `InvCell` para invariantes de dados; `PCell` + `PointsTo` para exclusividade.
2. **Modelo abstrato primeiro**: defina `View`/estado abstrato do recurso antes de pensar em atômicos.
3. **Minimize invariantes expostos**: invariantes de tipo encapsulam bem-formação.
4. **Use `Tracked` só onde há linearidade real** (permissões, tokens); ghost comum para o resto.
5. **Concorrência real**: siga o livro de state machines: comece por `state_machine!` simples, depois `tokenized_state_machine!` com invariantes de ligação.
6. **Cuidado com `Drop`**: o Verus trata `drop` como `opens_invariants none` e `no_unwind`; implementações verificadas de `Drop` precisam cumprir isso, e tipos genéricos não podem ser instanciados com tipos cujo destrutor pode dar panic.
7. **`#[verifier::prophetic]`** para valores que dependem do futuro (`final`, profecia), lembrando as restrições: não podem entrar em `decreases`, `Ghost`, nem influenciar tracked state.

## Checklist

- [ ] `Cell`/`RefCell` substituídos por `InvCell`/`PCell` quando verificados
- [ ] Predicado de `InvCell` forte o suficiente para o que o leitor assume
- [ ] Permissões `PointsTo` lineares: sem cópia, sem descarte
- [ ] Estado abstrato (`View`/state machine) definido antes da implementação
- [ ] Invariantes de tipo privados e mantidos em todas as operações
- [ ] `no_unwind`/`opens_invariants` corretos em funções que tocam invariantes
- [ ] `Drop` verificado compatível com `opens_invariants none` + `no_unwind`
