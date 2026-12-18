# 08 — Entendendo e depurando o solver SMT

## Por que uma prova falha

O Verus gera *verification conditions* a partir de asserções e especificações; se elas
são sempre verdadeiras, as obrigações valem. O Z3 decide. As causas de falha, em ordem
de frequência:

1. **A afirmação é falsa** (bug na spec ou no código) — o caso que você *quer* que falhe.
2. **Indecidibilidade**: quantificadores, funções não interpretadas, aritmética mista.
3. **Funções opacas/fechadas**: o corpo não foi desdobrado (por design).
4. **Invariante indutivo ausente**: loops e recursão precisam de invariante; o Z3 não o inventa.
5. **Igualdade extensional**: precisa de `=~=`/`=~~=` explícito.
6. **Axiomas incompletos** da biblioteca (`Seq`, `Map`, ...): falta um lema.
7. **Timeout/rlimit**: a prova existe mas é cara demais.

Diagnóstico inicial:

```bash
verus arquivo.rs --expand-errors      # tenta minimizar o predicado que falhou
verus arquivo.rs --multiple-errors 3  # mais de um erro por função
verus arquivo.rs --time              # tempo por função
```

## Mensagens de erro e o que significam

| Mensagem | Significado | Ação |
|---|---|---|
| `assertion failed` | `assert` não provado | adicionar fatos intermediários, lema, trigger |
| `precondition not satisfied` | chamada não garante `requires` | provar a pré-condição antes da chamada |
| `postcondition not satisfied` | corpo não garante `ensures` | invariante/lema/assume temporário |
| `invariant not satisfied at end of loop body` | invariante não é mantido | fortalecer/ajustar invariante |
| `invariant not satisfied on entry` | não vale na entrada | checar inicialização |
| `possible arithmetic underflow/overflow` | operação exec pode estourar | precondição/invariante/lema |
| `possible division by zero` | divisor pode ser 0 | `requires divisor != 0` |
| `trigger does not cover variable i` | trigger inválido | incluir a variável no grupo |
| `Could not automatically infer triggers` | heurística desistiu | `#[trigger]` manual |
| `recommendation not met` | `recommends` violado (nota) | diagnóstico, não é o erro principal |
| `Resource limit (rlimit) exceeded` | timeout do solver | `09-performance.md` |
| `function body check: Resource limit...` | idem, no corpo | profiler/spinoff/quebrar |
| `assertion failed` após `recommendation not met` | cast/índice suspeito | ver a recomendação |

## Contexto, escopo e o que o solver "vê"

O solver vê todos os fatos do módulo (tipos, traits, funções) somados ao contexto local.
Isso explica instabilidade: mudar uma função não relacionada pode mudar o resultado de
outra. Ferramentas para controlar isso:

- `#[verifier::spinoff_prover]` na função: instância SMT nova e isolada.
- `assert(F) by { ... }`: fatos do bloco não vazam.
- `opaque`/`reveal`/`hide`: controla desdobramento.
- quebrar a função em lemas com `ensures` precisos.

## Aritmética não linear

O modo padrão **desliga** as teorias não lineares: fatos como `x*y == y*x`,
`x*(y+z) == x*y + x*z` e `0<=x<=y && 0<=z<=w ==> x*z <= y*w` não saem sozinhos.

Soluções, em ordem:

1. **Lemas de `vstd::arithmetic`**:

```rust
proof fn mul_props(x: int, y: int)
    ensures x * y == y * x,
{
    lemma_mul_is_commutative(x, y);
}
```

   (ex.: `lemma_mul_is_associative`, `lemma_mul_is_distributive_add`, `lemma_mul_upper_bound`).

2. **`by(nonlinear_arith)`** para um `assert` ou `proof fn`:

```rust
proof fn bound(x: u64, y: u64)
    requires x <= 10, y <= 10,
    ensures x * y <= 100,
    by(nonlinear_arith)
{}
```

   O modo não herda o ambiente: passe tudo que importa em `requires`.

3. **`by(integer_ring)`** para igualdades/modular em anéis (requer Singular):

```rust
proof fn lemma_mod_after_mul(x: int, y: int, z: int, m: int) by (integer_ring)
    requires (x - y) % m == 0,
    ensures (x*z - y*z) % m == 0,
{}
```

   Limitações: só `int`, sem desigualdades, sem divisão; `%` é tratado como congruência
   (`a % b == x` vira `a ≡ x (mod b)`), o que não implica `0 <= x < b`. Padrão comum:
   um lema auxiliar `integer_ring` + um lema principal `nonlinear_arith`.

4. **Reescrever para linearizar**: prove a desigualdade por casos, corte o problema em
   pedaços, introduza variáveis auxiliares (`ac = a * c`) e prove igualdades separadas.

## Bit vectors e operações bitwise

No modo padrão, `&`, `|`, `^`, `<<`, `>>` são **não interpretadas**: nem `x & y == y & x`
é exportado. Para provar propriedades sobre bits, use `by(bit_vector)`:

```rust
proof fn de_morgan(x: u32, y: u32)
    ensures !(x & y) == (!x | !y),
    by(bit_vector)
{}

proof fn truncation(a: u64)
{
    assert(a as u32 == a & 0xffff_ffff) by(bit_vector);
    assert(a as u32 == a % 0x1_0000_0000) by(bit_vector);
}

proof fn truncating_add(a: u64, b: u64)
{
    assert(add(a, b) == (a + b) as u64) by(bit_vector);
}
```

Como funciona: o Verus codifica os inteiros como o tipo `bv` do Z3 e faz *bit blasting*.
Consegue provar propriedades sobre `& | ^ << >>`, sobre aritmética de inteiros limitados e
sobre truncamento, mas **não** raciocina sobre valores `int` simbólicos ilimitados.
A largura é fixada pelo tipo (ou inferida para resultados); `usize`/`isize` geram duas
consultas (32 e 64 bits), a menos que a plataforma seja configurada com `global`.

Assim como `nonlinear_arith`, `by(bit_vector)` não herda contexto:

```rust
proof fn needs_context(x: u32)
    requires x < 256,
{
    // assert(x as u8 == x & 0xff) by(bit_vector); // FALHA: x < 256 não é herdado
    assert(x as u8 == x & 0xff) by(bit_vector)
        requires x < 256;                          // ok
}
```

Funções `spec` podem ser usadas dentro de `by(bit_vector)` (o corpo é inlinado); funções
recursivas só se terminam estaticamente (ex.: fibonacci em constante). Para manter uma
função opaca, atribua a uma variável ghost antes: `let c = complex_f(a, b); assert(...)
by(bit_vector)`.

Cuidado com deslocamento à esquerda: o resultado depende da largura do operando:
`1u32 << y != 1u64 << y`.

## Fuel: recursão não desdobra indefinidamente

Por padrão, 1 desdobramento por chamada. Sintomas: você sabe `triangle(10) == 55` mas o
`assert` falha. Soluções:

```rust
proof fn proof() {
    reveal_with_fuel(triangle, 11);
    assert(triangle(10) == 55);
}
```

- `reveal_with_fuel(f, n)` dentro de `assert ... by { }` limita o custo ao escopo.
- `#[verifier::opaque]` esconde por completo até `reveal(f)`; `hide(f)` desfaz.
- Lema indutivo é preferível: ver `04-recursion-loops-induction.md`.

## Axiomas incompletos e lemas de biblioteca

`Seq`, `Set`, `Map`, `Multiset` são definidos por axiomas; algumas propriedades
"óbvias" não seguem deles automaticamente. Antes de inventar, procure:

- `vstd::seq_lib`, `set_lib`, `map_lib`, `multiset_lib` (lemas prontos);
- grupos de lemas `broadcast` (ex.: `vstd::seq_lib::group_seq_properties`);
- `vstd::arithmetic` para aritmética;
- a documentação de `vstd` para a função que você espera.

Se o lema não existe, escreva-o (indução) ou contribua no `vstd`.

## Logs e opções do solver

```bash
verus arquivo.rs --log smt --log-dir .verus-log
verus arquivo.rs --log vir --log smt --log-all
verus arquivo.rs --smt-option smt.random_seed=7
verus arquivo.rs --time --time-expanded --output-json
```

Os `.air`/`.smt` gerados em `.verus-log` permitem executar o Z3 manualmente, inspecionar
quais axiomas entraram na consulta e comparar versões. `--smt-option` passa opções ao
solver (seed, timeout interno etc.). Mudar opções é último recurso: primeiro reduza o
contexto.

## Ordem de depuração (receita)

1. Leia o erro e a linha. A asserção é falsa? Corrija código/spec.
2. `--expand-errors`; veja qual subexpressão falhou.
3. Adicione `assert`s intermediários (ou `assume`s temporários) até isolar o passo.
4. O passo faltante é matemática conhecida? Procure lema em `vstd`.
5. É igualdade de coleção? `=~=`.
6. É quantificador? Ajuste trigger (`06-quantifiers-triggers.md`).
7. É não linear/bitwise? `by(nonlinear_arith)`/`by(bit_vector)`/`integer_ring`.
8. É recursão? Fuel/lema indutivo.
9. É timeout? `09-performance.md` (profiler, spinoff, quebrar, rlimit).
10. Persistiu? `--record` gera um zip com fontes, argumentos e saída para reportar.
