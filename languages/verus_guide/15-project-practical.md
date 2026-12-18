# 15 — Prática de projeto

Este capítulo fecha o guia com o que separa código Verus que verifica de código Verus que
é *mantenível*: arquitetura, disciplina de specs, engenharia de provas e orçamento de
performance.

## Arquitetura em camadas

```
src/
  lib.rs                  // use vstd::prelude::*; verus! { ... }
  model/                  // tipos de spec puros (Seq, Map, datatypes)
    map_model.rs          // spec fn as_map, well_formed, lemas de modelo
  impl/                   // exec + provas
    tree.rs               // TreeMap<V> (type invariant, métodos)
  api.rs                  // superfície pública mínima (sem requires, se possível)
  trusted/                // fronteira não verificada, #[verus::trusted]
    io.rs                 // external_body documentado
```

Regras:

1. **Modelo primeiro.** Defina o estado abstrato (`View`, `as_map`, `well_formed`) e as
   operações como spec antes da implementação. O modelo é a especificação executável do
   seu design.
2. **Lemas separados da implementação.** Um arquivo/módulo `_lib` com `proof fn`s
   reutilizáveis (como `vstd::seq_lib`) evita duplicação e mantém funções exec curtas.
3. **API pública pequena e sem `requires`.** Encapsule bem-formação em type invariant;
   deixe pré-condições para funções internas.
4. **Fronteira trusted isolada.** Um módulo `trusted/` com `#[verus::trusted]`,
   documentado item a item, e `--no-cheating` no CI.
5. **`verus!` no centro, atributos na borda.** Use `verus!` para código novo; use
   `#[verus_spec]`/`#[verus_verify]` ao adotar Verus em código Rust existente.

## Disciplina de especificações

- **Specs relacionais, não operacionais.** `ensures v@ == old(v)@.insert(k, x)` em vez de
  descrever como o loop funciona.
- **Especifique o que o chamador precisa**, não o que a implementação faz por dentro.
  Detalhes internos em `closed`/`opaque`.
- **Funções de spec totais.** Não deixe casos indefinidos: `recommends` documenta
  hipóteses, mas a spec continua definida (o SMT atribui um valor arbitrário).
- **Uma spec, uma fonte de verdade.** Não duplique a mesma propriedade em `requires`,
  `ensures`, invariante e type invariant; derive as mais fracas das mais fortes.
- **Use os tipos certos.** `nat` para tamanhos/índices, `int` para aritmética geral,
  `Seq`/`Map` para coleções abstratas, tipos fixos só para dados de bytes.
- **View como contrato.** Clientes raciocinam por `@`, nunca pelo layout.
- **Documente as specs.** `///` explicando por que cada pós-condição existe e que
  hipóteses de segurança ela carrega.

## Engenharia de provas

Regras que escalam:

1. **LeMAS pequenos, um fato cada.** `lemma_sorted_implies_min`, `lemma_push_len`.
   `ensures` é o teorema; o corpo é a prova.
2. **Prefira indução a fuel.** Prove o lema geral (`triangle(n) == n*(n+1)/2`) em vez de
   desdobrar um caso concreto.
3. **`assert(F) by { ... }` para isolar.** Não deixe um `forall` caro no contexto global.
4. **Nenhum `assume` em código fechado.** Desenvolvimento pode usar; o commit final não.
   `admit()` é contado e documentado.
5. **Triggers revisados.** Todo `forall`/`exists` em posição crítica deve ter trigger
   consciente; rode `--triggers` uma vez.
6. **Prova estável > prova esperta.** Se passa só com rlimit alto, resolva a causa.
7. **Meça.** `--time`/`--profile` por função; defina um orçamento (ex.: nenhuma função acima
   de poucos segundos) e trate regressões como bugs.
8. **`spinoff_prover` em funções caras** e em módulos cheios de funções independentes.
9. **Quebre funções longas.** Tempo do solver cresce não linearmente com o contexto.

## Verificação vs testes

Verificação prova propriedades universais sobre **todas** as entradas; testes executam
entradas concretas. Os dois se complementam:

- Testes continuam valiosos para partes não verificadas, integração, I/O, parsing e para
  a fronteira trusted.
- O código verificado continua compilando com `cargo test`; rode a suíte normalmente.
- `exec_spec_verified!`/`exec_spec_unverified!` geram código exec a partir de specs:
  útil para testar a spec em exemplos concretos (o `_unverified!` marca o exec gerado como
  `external_body`, sem prova de equivalência).
- `assert(...) by(compute)` é uma forma de teste *dentro* da prova: reduz expressões
  concretas e falha se a computação não bater.
- Para propriedades sobre entradas concretas, um teste normal (com `#[test]`) que chama a
  função verificada fecha o ciclo.

## Anti-padrões

| Anti-padrão | Por quê é ruim | Correção |
|---|---|---|
| `ensures true` / spec tautológica | não prova nada | escreva a propriedade real |
| `requires` gigante na API pública | cliente precisa provar o mundo | type invariant/wrapper que valida |
| `assume` para "terminar logo" | entra na TCB e pode ser falso | prove ou isole em trusted |
| `external_body` em toda parte | TCB vira o projeto | verifique o núcleo, isole só a borda |
| Função com 500 linhas de prova | solver explode/lento | quebre em lemas |
| `reveal_with_fuel(f, 100)` | desdobra tudo em todo lugar | lema indutivo ou `assert by` |
| Trigger que casa com tudo | matching loop/timeout | trigger mais específico |
| `#[verifier::rlimit(infinity)]` | esconde o problema | profile e reduza |
| Provar a implementação em vez da spec | specs acopladas a detalhes | specs abstratas com `View` |
| Duplicar axiomas de `vstd` | conflito/unsoundness | use o que já existe |
| `#[cfg(verus_only)]` em código | verificação ≠ execução | só em `use`/atributos |
| Ignorar unwind-safety | invariantes violados em panic | `no_unwind`/`swap`/design |

## Adoção incremental

1. **Comece pelo núcleo.** Um algoritmo crítico ou uma estrutura de dados pequena, não o
   projeto todo.
2. **Escreva a spec primeiro**, valide-a com testes executáveis.
3. **Verifique funções folha** (puras, pequenas) e suba.
4. **Use atributos** (`#[verus_spec]`) se o código já existe e você quer diff pequeno.
5. **Meça o custo**: tempo de build, tempo de prova, esforço por função.
6. **Estabilize**: CI com versão fixa, `--no-cheating`, orçamento de tempo.
7. **Expanda por valor**: onde a garantia paga o custo (segurança, contratos de biblioteca,
   invariantes de estado, código `unsafe`).

## Limitações e contornos

| Limitação | Contorno |
|---|---|
| Sem `async`/`await` | verifique o núcleo síncrono; async na borda não verificada |
| Suporte parcial a iterators/for | specs de iterator (`IteratorSpecImpl`) ou `while` |
| `Cell`/`RefCell` sem specs diretas | `InvCell`, `PCell`, tracked |
| Traits externas sem spec | `external_trait_specification` + `obeys_*` |
| `usize` 32/64 ambíguo | provar para ambos (default) ou `global layout` |
| Aritmética não linear limitada | lemas de `vstd::arithmetic`, `nonlinear_arith` |
| Prova lenta | profiler, spinoff, quebrar, opaque |
| Prova frágil | redesenhar lemas; raramente seed do Z3 |
| Sem verificação de terminação de exec | provar à mão se necessário; documentar |
| Sem specs para toda a stdlib | `assume_specification` mínimo e trusted |

## Checklist de um projeto Verus saudável

- [ ] Modelo abstrato (`View`, specs) separado da implementação
- [ ] API pública sem `requires` (ou justificado), type invariants encapsulando bem-formação
- [ ] Cada função com `ensures` significativo e documentado
- [ ] Lemas pequenos, nomeados pelo fato, em módulo próprio
- [ ] Nenhum `assume`/`admit` fora de `#[verus::trusted]`
- [ ] `--no-cheating` no CI
- [ ] Triggers revisados; nenhum aviso de trigger ignorado sem justificativa
- [ ] Orçamento de tempo de verificação por função e regressões tratadas
- [ ] `verusfmt`, `--expand-errors`, `--profile` disponíveis no fluxo
- [ ] Versão do Verus fixada e documentada
- [ ] Fronteira não verificada documentada item a item
- [ ] Testes de runtime para a borda e para a spec
- [ ] Código ainda compila com `cargo build` sem Verus
- [ ] `Drop`/unwinding/API safety considerados
- [ ] README explica o que é verificado, com quais assunções, e como reproduzir

## Roteiro de aprendizado

1. Escreva specs e funções exec simples com `requires`/`ensures` e provas de overflow.
2. Aprenda loops com invariantes e recursão com lemas indutivos.
3. Domine quantificadores e triggers (a maior fonte de dor).
4. Praticue o ciclo `assert`/`assume` em provas de biblioteca (`Set`, `Seq`).
5. Aprenda a perfilar e reduzir rlimit.
6. Trabalhe com `&mut`, traits e type invariants.
7. Por fim, interior mutabilidade e concorrência (state machines).

O restante é prática: cada prova difícil ensina um padrão que a próxima reutiliza.
