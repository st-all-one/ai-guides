# 14 — Referência: sintaxe, atributos, modos de prover e CLI

Referência condensada. A gramática completa está em `source/docs/guide/src` do repo oficial.

## Assinaturas de funções

### Exec (`fn` / `exec fn`)

```
[vis] [exec] fn nome<generics>(args) [-> (pat: T) | -> T]
    [where ...]
    [requires expr, ...]
    [ensures expr, ...]
    [returns expr]
    [opens_invariants any | none | ...]
    [no_unwind]
{ ... }
```

- `requires`: pré-condição.
- `ensures` + `returns`: pós-condição.
- `opens_invariants`: quais invariantes podem ser abertos (default exec: `any`; proof: `none`).
- `no_unwind`: não pode dar panic/unwind.
- Argumentos e retorno são exec; ghost/tracked via `Ghost<T>`/`Tracked<T>`.

```rust
fn f(x: u64) -> (r: u64)
    requires x < u64::MAX,
    ensures r == x + 1,
    no_unwind,
{ x + 1 }
```

### Proof (`proof fn`)

```
[vis] [broadcast] proof fn nome<generics>(args) [by(prover_mode)] [-> ret]
    [requires ...] [ensures ...] [returns ...] [opens_invariants ...] [decreases ...]
{ ... }

[broadcast] axiom fn nome(...) ... ;   // sem corpo = assunção
```

- Argumentos ghost por default; `tracked` explícito.
- `by(integer_ring | bit_vector | nonlinear_arith)`.
- `broadcast`: lemma ambiente; ative com `broadcast use caminho;`.
- `axiom fn`: lema sem prova (TCB).

### Spec (`spec fn`)

```
[vis] [uninterp] [open|open(vis)|closed] spec fn nome<generics>(args) -> T
    [where ...]
    [recommends ...]
    [decreases ...]
{ expr } | ;
```

- `open`: corpo visível a todos; `open(crate)`/`open(self)`/`open(in path)`;
  `closed` = `open(self)`.
- `uninterp` + `;`: função não interpretada.
- `recommends`: pré-condição consultiva.
- `decreases`: terminação; `when` restringe o domínio; `via fn` prova separada.

## Cláusulas e diretivas

| Item | Onde | Efeito |
|---|---|---|
| `requires` | exec/proof | pré-condição |
| `ensures` | exec/proof/trait | pós-condição |
| `returns expr` | exec/proof | açúcar: `r == expr` |
| `recommends` | spec | pré-condição leve |
| `decreases a, b when c via f` | spec/proof/exec/loop | terminação |
| `invariant` | loop / assinatura | invariante de loop / máscara |
| `invariant_except_break` | loop com break | invariante que pode falhar no break |
| `no_unwind` | exec | não dá panic |
| `opens_invariants any\|none\|...` | exec/proof | quais invariantes podem ser abertos |
| `default_ensures` | trait com default | garantia extra só com default |

## Statements de prova

| Sintaxe | Efeito |
|---|---|
| `assert(e);` | obrigação de prova |
| `assert(e) by { ... };` | prova isolada (contexto não vaza) |
| `assert(e) by(bit_vector);` | solver de bit vectors |
| `assert(e) by(nonlinear_arith) requires ...;` | solver não linear + contexto |
| `assert(e) by(compute);` / `by(compute_only);` | prova por computação |
| `assert forall|x: T| P(x) by { ... }` | prova de `forall` com `x` em escopo |
| `assume(e);` | axioma (TCB) |
| `admit();` | buraco de prova explícito |
| `proof { ... }` | bloco de prova em exec |
| `reveal(f);` / `hide(f);` | desdobra/esconde definição |
| `reveal_with_fuel(f, n);` | desdobra recursiva `n` vezes |
| `broadcast use f;` | ativa lema broadcast |
| `use_type_invariant(&x);` | obtém invariante de tipo |
| `calc! { (R) a; { } b; { } c; }` | prova estruturada por transitividade |

## Atributos (`#[verifier::...]`)

| Atributo | Aplica a | Efeito |
|---|---|---|
| `opaque` | spec fn | esconde corpo até `reveal` |
| `inline` | spec fn | desdobra sempre no encoding |
| `rlimit(n)` / `rlimit(infinity)` | função | limite de recursos SMT |
| `spinoff_prover` | proof/exec fn | instância SMT separada |
| `memoize` | spec fn | cache em `by(compute)` |
| `loop_isolation(false/true)` | módulo/fn/loop | herda contexto do loop ou não |
| `type_invariant` | spec fn | invariante de tipo |
| `ext_equal` | datatype | extensionalidade em campos |
| `external` | item | Verus ignora o item |
| `external_body` | fn/type | usa só a assinatura/spec (TCB) |
| `external_fn_specification` | spec de fn externa | associa spec a fn externa |
| `external_type_specification` | wrapper de tipo | torna tipo externo visível |
| `external_trait_specification` | trait wrapper | specs para trait externo |
| `external_trait_extension(Spec via Impl)` | trait wrapper | spec helpers de trait externo |
| `assume_specification` (diretiva) | item | spec para fn existente (TCB) |
| `assume_termination` | fn | assume terminação (TCB) |
| `assume_external_impl` | impl | assume impl externa (TCB) |
| `assume_compatibility_with_trait_spec` | impl | assume compatibilidade de spec (TCB) |
| `assume_unsupported_attributes` | item | ignora atributos não suportados (TCB) |
| `atomic` | exec fn | atômica para `open_atomic_invariant!` |
| `prophetic` | spec fn/var ghost | valor depende do futuro (`final`) |
| `truncate` | expr cast | silencia recomendação de truncamento |
| `when_used_as_spec(f)` | exec const/fn | usa `f` em contexto spec |
| `allow_in_spec` | exec fn com `returns` | usável em spec |
| `custom_err("txt")` / `proof_note("txt")` | assert/assume/requires/ensures | mensagens |
| `exec_allows_no_decreases_clause` | fn/módulo/crate | desliga check leve de terminação |
| `all_triggers`, `auto`, `trigger`, `trigger(n)` | quantificadores/expr | controle de trigger |
| `verus::trusted` / `verus::trusted(spec)` / `verus::untrusted` | arquivo/módulo/item | confiança explícita |

## Operadores e construtos de spec

| Sintaxe | Significado |
|---|---|
| `==>` / `<==` / `<==>` | implicação / inversa / bicondicional |
| `&&&` / `\|\|\|` | conjunção/disjunção com bindings |
| `forall\|x: T\| e`, `exists\|x: T\| e`, `choose\|x: T\| e` | quantificadores |
| `#[trigger] e`, `#![trigger e1, e2]`, `#![auto]` | triggers |
| `x@` | `View::view` |
| `x is V`, `x->f`, `x matches P` | enum helpers |
| `x has k` | pertinência em Map/Set/Multiset |
| `a === b`, `a =~= b`, `a =~~= b`, `a !== b` | igualdade pura/extensional/deep |
| `decreases_to!(a => b)` | passo de medida de terminação |
| `a as int`, `a as nat` | coerção para tipos matemáticos |
| `add(a,b)`, `sub(a,b)`, `mul(a,b)` | aritmética truncante |

Precedência: como Rust para operadores comuns; `==>` associa à direita e tem precedência
baixa; consulte `reference-spec-operator-precedence.md` em caso de dúvida (parênteses
nunca erram).

## Modos de prover

| Modo | Como invocar | Quando |
|---|---|---|
| default | `assert(e)` | lógica linear, igualdades, triggers |
| `bit_vector` | `assert(e) by(bit_vector)`, `proof fn ... by(bit_vector)` | `& \| ^ << >>`, truncamento, overflow |
| `nonlinear_arith` | `assert(e) by(nonlinear_arith) requires ...`, `proof fn ... by(nonlinear_arith)` | produtos/divisões de variáveis |
| `integer_ring` | `proof fn ... by(integer_ring)` | igualdades em anéis/modular (Singular) |
| `compute` | `assert(e) by(compute)` | reduzir expressões concretas |
| `compute_only` | `assert(e) by(compute_only)` | exigir redução total |

`bit_vector` e `nonlinear_arith` **não herdam contexto**: importe fatos via `requires`.

## CLI `verus`

| Flag | Efeito |
|---|---|
| `--version` | versão (com `--output-json`: JSON) |
| `--compile` | compila após verificar |
| `--crate-type T` | tipo de crate (`lib`, `bin`, ...) |
| `--verify-root` | só módulo raiz |
| `--verify-module M` / `--verify-only-module M` | módulo(s), com/sem descendentes |
| `--verify-function F` | uma função (substring ou `*glob*`) |
| `--no-verify` | não verifica (só type checking) |
| `--rlimit N` | limite de recursos SMT (≈ segundos) |
| `--smt-option K=V` | opção para o Z3 |
| `--multiple-errors N` | erros por função |
| `--expand-errors` | minimiza/expande predicado que falhou |
| `--no-cheating` | proíbe assunções fora de trusted |
| `--time`, `--time-expanded` | medição de tempo |
| `--output-json` | saída JSON |
| `--profile`, `--profile-all` | profiler de quantificadores |
| `--triggers`, `--triggers-mode M` | log de triggers |
| `--log ITEM`, `--log-all`, `--log-dir DIR` | logs do VIR/SMT |
| `--num-threads N` | paralelismo |
| `--export PATH`, `--import CRATE=PATH` | metadados de biblioteca |
| `--no-vstd` | não usa `vstd` (raro) |
| `--record` | zip de repro para bug report |
| `-V OPT[=V]` | opções experimentais (`check-api-safety`, `axiom-usage-info`, ...) |

## `cargo verus`

| Comando | Efeito |
|---|---|
| `cargo verus new --bin/--lib NAME` | novo projeto configurado |
| `cargo verus verify [-p C]` | verifica crates opt-in e dependências |
| `cargo verus focus [-p C]` | verifica só raízes (artefatos em `target/verus-partial`) |
| `cargo verus build [--release]` | verifica e compila |

Divisão de argumentos: antes de `--` → cargo; depois → verus. `--fwd-verus-args-to
all|roots|deps` controla quem recebe os argumentos.
