# 00 — Verus: verificação formal para Rust

Verus verifica **correção funcional** de código Rust de forma estática: você escreve
especificações sobre o que o código deve fazer e o Verus prova, com um solver SMT (Z3),
que o código executável as satisfaz para **todas** as entradas possíveis. Não há checks
em tempo de execução: todo o código de especificação e prova é apagado antes da compilação
(*ghost erasure*), então o binário final não paga nada pela verificação.

O objetivo do projeto é verificar código de sistemas de baixo nível, combinando:

- uma linguagem matemática pura para **especificações** (como Dafny, F*, Rocq, Isabelle);
- uma linguagem para **provas** em lógica clássica (como Dafny);
- uma linguagem imperativa de baixo nível para **código executável**, que é Rust;
- geração de *verification conditions* pequenas e simples para o SMT, mantendo a
  linguagem de especificação próxima da linguagem matemática do solver e usando
  *type checking* linear leve (o borrow checker) para raciocinar sobre memória e aliasing.

A consequência prática: se o programa verifica, ele é **memory-safe, livre de UB e livre de
pânicos** (módulo esgotamento de recursos) **e satisfaz sua especificação**. Se não verifica,
"tudo pode acontecer" do ponto de vista dos contratos que você declarou.

## Como o Verus funciona

```
fonte Rust + verus!  ──►  rustc (fork do Verus)  ──►  VIR  ──►  AIR  ──►  Z3
       │                                              │        │
       │  ghost code é apagado antes da compilação    │        └─ formato intermediário
       │                                              └─ IR de verificação de médio nível
       └─ executável final (sem specs, sem provas)
```

Pipeline conceitual:

1. `verus! { ... }` (ou atributos como `#[verus_spec]`) marca o que deve ser verificado e
   estende a sintaxe Rust com `requires`, `ensures`, `forall`, `exists`, `assert`, `proof`, etc.
2. O front-end (fork do rustc) faz type checking e borrow checking normais e constrói o **VIR**
   (*Verification Intermediate Representation*), em `source/vir/`.
3. O VIR é traduzido para **AIR** (`source/air/`), um formato intermediário de verificação.
4. O AIR gera consultas SMT para o **Z3**; o `rust_verify` (`source/rust_verify/`) orquestra tudo
   e reporta erros apontando para a linha do fonte.
5. Código de spec/prova é apagado; o restante é compilado normalmente.

Layout do repositório (útil para diagnosticar erros e entender capacidades):

| Diretório | Papel |
|---|---|
| `source/rust_verify` | Verificador, CLI `verus`, trait/type checking de specs |
| `source/vir` | IR de verificação de médio nível |
| `source/air` | IR de baixo nível e encoding para SMT |
| `source/vstd` | Biblioteca padrão verificada do Verus (escrita em Verus) |
| `source/builtin`, `builtin_macros` | Tipos primitivos de ghost e macros (`verus!`) |
| `source/state_machines_macros` | Macros do framework de concorrência VerusSync |
| `source/rustc_*` | Patch/fork do rustc |
| `source/cargo-verus` | Integração com Cargo |
| `examples/` | Exemplos; `examples/guide` acompanha o tutorial oficial |

## Os três modos

Todo código Verus pertence a um modo:

- **`spec`** — matemática pura: funções sem efeitos, tipos como `int`, `nat`, `Seq<T>`,
  `Set<T>`, `Map<K,V>`. Usado em `requires`, `ensures`, invariantes, `assert`.
- **`proof`** — ghost, mas pode manipular variáveis, chamar lemas, usar `tracked`/`ghost`.
  Não é compilado.
- **`exec`** — Rust executável, com mutação e chamadas a funções comuns. É o modo default
  de `fn`.

Hierarquia: `spec` ⊂ `proof` ⊂ `exec` em termo de o que pode chamar. Código `exec` pode conter
blocos `proof { ... }`; código `proof` pode conter qualquer coisa `spec`; código `spec` só
chama `spec`.

```rust
verus! {
spec fn f(x: int) -> int { x + 1 }               // spec

proof fn lemma(x: int)                            // proof
    ensures f(x) > x,
{}

fn g(x: u32) -> (r: u32)                          // exec (default)
    requires x < u32::MAX,
    ensures r == x + 1,
{
    proof { lemma(x as int); }                   // bloco de prova dentro de exec
    x + 1
}
}
```

Valores *ghost* só existem em código ghost; para transportar ghost/tracked por APIs exec
use os tipos `Ghost<T>` e `Tracked<T>` (ver `03-modes-and-functions.md`).

## O que o Verus garante (e o que não garante)

Para código que optou por verificação (`verus!` ou `#[verus_spec]`/`#[verus_verify]`), uma
execução bem-sucedida promete:

1. **Memória segura**, sem UB.
2. **Sem pânico**, módulo esgotamento de recursos.
3. **Correção**: o código satisfaz a especificação escrita.

O item 3 é tão forte quanto a especificação. Uma spec fraca (`ensures` que só fala de `Some`)
permite uma implementação que sempre retorna `None` e ainda verifica.

**Não** é garantido:

- performance (pode ser lento);
- ausência de esgotamento de memória/stack (mas há *exception safety* contra unwinding);
- terminação do código executável (só spec/proof são obrigados a terminar; `exec` tem
  apenas *lightweight termination checking*);
- robustez contra UB em código não verificado.

E os resultados dependem de: invocação confiável do Verus (sem `--no-verify` ou
`--verify-function` escondendo erros), premissas (`assume`, `external_body`,
`assume_specification`, axiomas) serem corretas, `vstd` corresponder à biblioteca padrão
Rust fixada, código verificado chamado de código não verificado respeitar os contratos,
e corretude do próprio Verus/Z3/rustc.

## Escopo: o que é suportado de Rust

Verus suporta um **subconjunto** de Rust e não pretende cobrir tudo. Panorama (a lista
completa está em `features.md` no repo oficial):

| Recurso | Estado |
|---|---|
| Funções/métodos, structs, enums, traits, genéricos, lifetimes | Suportado |
| `while`, `loop`, `if/match/if-let`, `?`, closures | Suportado (com nuances) |
| `for`/iterators | Parcialmente suportado (precisa de specs do iterator) |
| `async`/`await` | **Não suportado** |
| Índices | Parcialmente suportado |
| `usize`/`isize` | Suportado (assume 32 ou 64 bits por padrão) |
| Float | Parcialmente suportado |
| `Cell`/`RefCell` | Alternativas em `vstd` (`InvCell`, `PCell`, tracked) |
| Trait objects / `impl Trait` | Parcialmente suportado |
| Ponteiros crus | Parcialmente suportado via permissões (`PointsTo`) |
| `Vec`, `HashMap`, `HashSet`, `VecDeque`, `String`, `Option`, `Result` | Suportado com specs |
| Macros proc-macro | Funcionam, mas podem ver código diferente do que o rustc vê |

## Quando usar Verus

Verus brilha quando você precisa de **garantias fortes sobre algoritmos e estruturas de dados**:
containers (mapas, árvores, filas), código de sistemas, criptografia, protocolos, parsers,
bibliotecas de baixo nível com `unsafe`, e invariantes que o type system do Rust sozinho não
expressa (ordenação, correção de busca, consistência de estado).

Custo: escrever especificações e provas é trabalho de engenharia; provas quebram quando o
contexto SMT muda; o ciclo de feedback é mais lento que `cargo test`. A estratégia que
funciona é: comece com specs pequenas e precisas, verifique funções pequenas, mantenha o
contexto do solver enxuto e trate a base de confiança (TCB) como código a auditar.

## Como ler este guia

- `01` instala e configura o toolchain.
- `02`–`04` são os fundamentos: specs, modos, recursão/loops.
- `05`–`07` são a biblioteca padrão, quantificadores e método de desenvolvimento de provas.
- `08`–`09` são depuração e performance SMT (o que mais consome tempo no dia a dia).
- `10`–`12` são Rust avançado verificado: referências mutáveis, traits, invariantes,
  interior mutabilidade, concorrência e um estudo de caso de container.
- `13`–`15` são ferramental, referência de sintaxe/atributos e práticas de projeto.
- `16` é a matriz de cobertura em relação ao guia oficial, com limites declarados.

Os exemplos usam `use vstd::prelude::*;` e devem estar dentro de `verus! { ... }` salvo
indicação contrária. Os exemplos seguem a sintaxe documentada oficialmente; alguns são
fragmentos e assumem definições do próprio capítulo (ex.: `fib`, `sum`). Base auditada:
verus-lang/verus, commit `da30390a`, vstd `0.0.0-2026-12-13-1030`.

## Fontes e referências

- Tutorial e referência oficiais: <https://verus-lang.github.io/verus/guide/>
- Documentação da biblioteca padrão: <https://verus-lang.github.io/verus/verusdoc/vstd/>
- Guia de state machines/concorrência: <https://verus-lang.github.io/verus/state_machines/>
- Repositório: <https://github.com/verus-lang/verus> (commit `da30390a`)
- Playground: <https://play.verus-lang.org/>
- Formatador: <https://github.com/verus-lang/verusfmt>
- Exemplos e testes: `examples/` e `source/rust_verify_test/tests/` no repositório

