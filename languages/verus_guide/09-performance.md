# 09 — Performance de verificação

## Por que performance é parte da correção da prova

Uma verificação lenta quase sempre tem uma causa: quantificador explodindo, contexto
gigante, função recursiva sem fuel controlado, trigger em loop. Consertar cedo é muito
mais fácil que consertar depois de acumular dezenas de provas lentas. Além disso:

- prova lenta = prova frágil: qualquer mudança no módulo pode fazê-la estourar o rlimit;
- o tempo do solver cresce de forma **não linear** com o tamanho do contexto;
- ciclo curto de feedback é o que permite desenvolver provas grandes.

Regra: se uma função demora mais que alguns segundos, investigue agora.

## Medindo

```bash
verus arquivo.rs --time              # tempo por função
verus arquivo.rs --time-expanded     # detalhamento
verus arquivo.rs --output-json       # resultados e tempos legíveis por máquina
```

O `--time` também reporta o *rlimit* consumido: uma medida grosseira (e independente da
máquina) de quanto trabalho o SMT fez. Compare rlimits entre funções para achar as caras.

## rlimit

O Verus limita o trabalho do Z3 por *resource limit* (rlimit), não por segundos de
parede. Default: `--rlimit 10`, calibrado para ≈ 2 s. Configurável:

```bash
verus arquivo.rs --rlimit 60
```

```rust
#[verifier::rlimit(60)]
fn hard_function() { ... }

#[verifier::rlimit(infinity)]
fn very_hard_function() { ... }
```

Aumentar rlimit é o último recurso: ele só permite que o solver demore mais. A ordem
correta é reduzir o problema.

## Profiler de quantificadores

Sintoma: `Resource limit (rlimit) exceeded` ou verificação lenta.

```bash
verus arquivo.rs --profile --rlimit 1 --verify-function my_fn
verus arquivo.rs --profile-all --verify-function my_fn
```

O profiler reexecuta com log do Z3 e reporta, por quantificador:

```
Observed 17,963 total instantiations of user-level quantifiers
Cost * Instantiations: 2269911826 (Instantiated 8,981 times - 49% of the total, cost 252746) top 1 of 3 user-level quantifiers.
```

- **Instantiated**: quantas vezes o quantificador foi instanciado.
- **Cost**: soma do custo das instanciações; uma instanciação que gera outras custa
  proporcionalmente ao que gera.
- Ordenação default: `cost * instantiations`.

Leitura: o topo da lista é o culpado provável. Se todos têm poucas instanciações, o
problema não é quantificador (pode ser aritmética não linear, contexto gigante, etc).

## Reduzindo instanciações

1. **Trigger mais restritivo** (mais expressões no grupo): menos matches.
2. **Menos triggers por quantificador** (não use múltiplos grupos sem necessidade).
3. **Evite fatos ambientes universais**: `broadcast` demais custa em todo lugar;
   `broadcast use` dentro do escopo mínimo.
4. **Mova quantificadores para perto de onde são usados**: `assert forall ... by`,
   lema local, `assert ... by { ... }`.
5. **Evite `==` no corpo de `forall`**: escolha a forma que dá trigger natural.

## Controlando desdobramento: `opaque`, `reveal`, `hide`, `inline`

```rust
#[verifier::opaque]
spec fn expensive(x: int) -> int { ... }

proof fn use_it(x: int)
    ensures expensive(x) > 0,
{
    reveal(expensive);          // desdobra nesta prova
    // ...
    hide(expensive);            // esconde de novo
}
```

- `opaque` esconde o corpo até no módulo de definição.
- `reveal(f)` / `hide(f)` liga/desliga dentro do escopo.
- `reveal_with_fuel(f, n)` para recursivas.
- `#[verifier::inline]` faz o contrário: força desdobrar sempre (pode piorar triggers).
- `open`/`closed` em spec functions: `closed` esconde de outros módulos; `opaque` é para
  performance, não modularidade.

Use `opaque` quando a definição é grande e só algumas provas precisam dela.

## Isolando contexto

```rust
assert(F) by {
    lemma_cara();   // fatos caros ficam restritos a F
};
```

```rust
calc! {
    (==)
    a; { lemma_a(); }
    b; { lemma_b(); }
    c;
}
```

`calc!` mostra só `a == c` para o resto da função.

## `spinoff_prover`

```rust
#[verifier::spinoff_prover]
fn slow_fn() { ... }
```

Cria uma instância SMT separada para a função:

- menos fatos irrelevantes ⇒ prova mais estável;
- paralelismo: enquanto o solver principal segue, `slow_fn` roda em paralelo;
- custo: setup duplicado e processamento dos fatos comuns de novo.

Use quando a função é lenta/instável e o módulo tem muitas outras funções. Exemplo: módulo
com 9 funções de 0.1 s e uma de 1 s; com spinoff, a de 1 s roda em paralelo e o módulo
termina em ~1 s em vez de 1.9 s.

## Quebrar provas em pedaços

Duas técnicas (detalhe no guia oficial):

1. **Extrair um sublema**: pegue um trecho `P` que estabelece fatos `S`, mova para
   `proof fn helper(...) requires <contexto necessário> ensures S`, e chame-o. Muitas
   vezes o lema isolado precisa de menos passos do que o trecho original.
2. **Dividir em partes 1..n**: cada lema recebe os `ensures` do anterior como `requires`
   e resume o que estabeleceu. O corpo principal vira uma sequência de chamadas.

Isso reduz o contexto de cada consulta SMT e costuma transformar timeout em prova rápida.

## Loop isolation

```rust
#[verifier::loop_isolation(false)]
fn f() { ... }

#![verifier::loop_isolation(false)] // módulo/crate
```

Por padrão, loops são verificados isoladamente e não herdam fatos de fora. Desligar
simplifica invariantes (não precisa repetir pré-condições), mas pode aumentar muito o tempo
em funções médias/grandes. Prefira manter isolado e repetir os invariantes necessários.

## Prova por computação e memoização

`assert(e) by(compute)` executa um interpretador interno em vez de mandar para o Z3;
`by(compute_only)` exige redução completa. Para definições recursivas caras (fib ingênuo),
`#[verifier::memoize]` na spec function faz cache dos resultados durante a computação.
O custo de interpretação é limitado pelo `--rlimit`.

## Paralelismo

```bash
verus arquivo.rs --num-threads 8
```

O Verus verifica módulos/funções em paralelo (default: CPUs disponíveis). Combinar com
`spinoff_prover` dá paralelismo no nível de função dentro de um módulo.

## Logs de performance

```bash
verus arquivo.rs --log smt --log-dir .verus-log
```

O log `.smt`/`.air` permite rodar o Z3 isolado, medir tempo por consulta e testar opções:

```bash
verus arquivo.rs --smt-option smt.random_seed=7
```

`--smt-option` é útil para instabilidade (provas que passam/falham com pequenas mudanças),
mas não substitui a redução do contexto.

## Playbook

1. Meça (`--time`), encontre as funções caras.
2. Timeout? `--profile --rlimit 1 --verify-function fn`.
3. Quantificador no topo? Ajuste trigger/escopo (ver `06-quantifiers-triggers.md`).
4. Nada dominante? Olhe desdobramento (`opaque`/`reveal`), contexto, não linear.
5. Reduza a função: `assert ... by`, lemas, `calc!`.
6. Ainda lento? `spinoff_prover`, aumentar rlimit só se justificado, e documente.
7. Rode a suíte novamente para garantir que a mudança não quebrou outras provas.
