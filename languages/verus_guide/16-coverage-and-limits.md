# 16 — Cobertura, evidências e limites

Este capítulo audita o que este guia cobre em relação à documentação oficial e ao que é
realmente usado para construir verificação **a nível de função**. Ele existe para que a
cobertura seja conferível, não afirmada.

## Método

**Fonte:** `source/docs/guide/src/SUMMARY.md` do verus-lang/verus no commit `da30390a`
(188 entradas, contando seções e subpáginas), mais a documentação de `vstd` e os testes de
`source/rust_verify_test/tests/`.

**Denominador "em escopo":** todas as 188 entradas menos as que não documentam o uso do
Verus para verificação de código:

| Excluídas | Por quê |
|---|---|
| #62–64 (assistentes LLM) | ferramenta de desenvolvimento, não semântica do Verus |
| #188 (planned future work) | roadmap, não comportamento atual |

Total em escopo: **184** entradas.

**Classificação de cada grupo:**

- **Completa (C)** — o tema é explicado com regra de uso, sintaxe/semântica e, quando
  aplicável, exemplo ou receita.
- **Parcial (P)** — o conceito é explicado, mas detalhes da fonte oficial ficam de fora
  (ex.: internals de iteradores).
- **Ponteiro (P)** — resumo do conceito + direção para a fonte autoritativa (livro de
  state machines).
- **Fora (F)** — excluída do denominador.

## Matriz de cobertura

| # oficiais | Tema | Onde | Status |
|---|---|---|---|
| 1–4 | visão geral, getting started, CLI, VS Code | 00, 01, 13 | C |
| 5–10 | `verus!`, specs básicas, operadores, inteiros, igualdade | 02, 14 | C |
| 11–17 | modos, spec fn, proof fn/blocos, recommends, ghost vs exec, const, exemplo triangle | 03, 04, 07 | C |
| 18–26 | recursão/decreases/fuel, indução, terminação exec, loops/invariantes, break, for, iteradores, lex/mútuo | 04 | C |
| 27–29 | struct e enum | 05 | C |
| 30–32 | `vstd`, bibliotecas de spec, bibliotecas exec | 05 | C |
| 33 | spec closures | 03 | C |
| 34–40 | quantificadores/triggers, multigrupos, exists/choose, provas, binary search, broadcast | 06, 07 | 6 C + **P** (#39) |
| 41–44 | desenvolvimento de provas, assert/assume, invariantes, overflow | 07 | C |
| 45–52 | falhas de SMT, decidibilidade, não linear, bit vectors, triggers/inline, recursão, igualdade extensional, axiomas incompletos | 08 | C |
| 53–61 | performance: medição, profiler, opaque/reveal, assert-by, calc, compute, spinoff, quebrar provas | 09, 07 | C |
| 62–64 | assistentes LLM | — | **F** |
| 65 | checklist de provas que falham | 07 | C |
| 66–68 | mutação/referências/borrowing, `&mut`, asserções | 10 | C |
| 69 | traits | 10 | C |
| 70–72 | specs de iteradores (tipo próprio, finitos, infinitos) | 10 | **P** |
| 73–75 | funções de ordem superior, funções como valores, closures | 03 | C |
| 76 | variáveis ghost e tracked | 03, 14 | C |
| 77–79 | strings, biblioteca, literais | 05 | C |
| 80 | macros | 00, 14 | **P** |
| 81–84 | unsafe/ownership complexo, cells, ponteiros, concorrência | 10, 11 | 3 C + **P** (#84) |
| 85–88 | logical atomicity (spec, linearização, chamada) | 11 + livro de state machines | **P** (ponteiro) |
| 89–95 | container BST: rascunho, type invariant, genérico, `Clone`, `&mut`, fonte | 12 | C |
| 96–98 | interação com código não verificado (ambas direções) | 13 | C |
| 99–103 | garantias, TCB, memory safety, chamada de não verificado | 00, 13 | C |
| 104–110 | instalação, IDE, Singular, projetos, Cargo, rustdoc, erasure | 01, 13 | C |
| 111 | features Rust suportadas | 00 | C |
| 112 | sintaxe por exemplo | 14 | C |
| 113–115 | modos de função e de variável | 03, 14 | C |
| 116–119 | extensões contribuídas: `exec_spec`, `exec_attr`, `exec_to_spec` | 03, 13 | 3 C + **P** (#119) |
| 120–140 | linguagem de spec: tipos, expressões, precedência, aritmética, bits, `as`, igualdades, `&&&`/`\|\|\|`, encadeados, implicação, quantificadores, choose, triggers, `@`, `has`, `is`, `matches`, `decreases_to!` | 02, 05, 06, 14 | C |
| 141–155 | provas: statements, assert/assume, assert-by, assert forall, prover modes, reveal/hide, `reveal_strlit` | 07, 14, 05 | C |
| 156–168 | assinaturas exec/proof/spec, requires/ensures, returns, opens_invariants, no_unwind, recommends, herança de traits, FnOnce | 03, 10, 14 | C |
| 169 | specs para traits externos | 10, 13 | C |
| 170–172 | specs de loop: invariant, invariant_except_break, ensures | 04 | C |
| 173–176 | decreases `when`/`via`, ordem de datatypes, definições cíclicas | 04 | C |
| 177 | invariantes de tipo | 10 | C |
| 178 | lista de atributos | 14 | C |
| 179–181 | diretivas `assume_specification`, `global` | 13, 02, 14 | C |
| 182–185 | statics, unions, ponteiros e cells | 05, 11 | C |
| 186–187 | linha de comando, `--record` | 01, 14 | C |
| 188 | planned future work | — | **F** |

## Resultado

| Métrica | Valor |
|---|---|
| Entradas oficiais mapeadas | 188 |
| Em escopo (188 − 4) | 184 |
| Completas | 173 |
| Parciais/ponteiro | 11 |
| Fora de escopo | 4 |
| Cobertura estrita (só completas) | **173/184 = 94,0%** |
| Cobertura ponderada (parcial = 0,5) | **(173 + 5,5)/184 = 97,0%** |
| Meta mínima | 85% |

As duas leituras superam 85%. A mais conservadora (94%) já conta parciais como zero.

## Checagem mecânica de conceitos centrais

Além da matriz manual, 58 termos que aparecem na construção de verificação a nível de
função foram procurados mecanicamente no texto (`grep -F` em todos os capítulos):

```
requires ensures invariant decreases assert assume proof "spec fn" "proof fn"
trigger forall exists choose reveal opaque fuel rlimit spinoff_prover bit_vector
nonlinear_arith integer_ring compute broadcast type_invariant View Seq "Set<" "Map<"
Multiset "old(" "final(" after_borrow exec_spec external_body assume_specification
no_unwind opens_invariants recommends returns tracked ghost spec_fn call_requires
call_ensures IteratorSpecImpl reveal_strlit is_variant get_union_field "exec static"
"decreases_to!" "=~=" "=~~=" "===" "&&&" "|||" matches "has" "@"
```

Resultado após as revisões deste capítulo: **58/58 (100%)** presentes. Isso não prova
profundidade, mas prova que nenhum conceito central está ausente.

## Limites e o que fica de fora

**Não coberto (deliberadamente):** assistência por LLMs (#62–64), roadmap (#188), e os
detalhes do livro de state machines para concorrência (#85–88), que é uma obra própria.
Macros proc-macros são mencionados apenas quanto ao efeito na verificação; internals de
macros não são o foco deste guia.

**Não verificado em runtime:** não há binário `verus` nem toolchain Rust 1.100.1 neste
ambiente, então os exemplos não foram executados pelo verificador. Eles foram
confrontados com código real do repo (`examples/guide`, `source/vstd`,
`source/rust_verify_test`) e com o guia oficial. Onde um exemplo é fragmento ou depende
de definições do capítulo, isso é dito no texto.

**Deriva de versão:** o guia acompanha vstd `0.0.0-2026-12-13-1030`, commit `da30390a`,
Rust 1.100.1 e Z3 4.16.0. Verus está em desenvolvimento ativo; flags e sintaxe podem
mudar. Em caso de divergência, a fonte autoritativa é `verus-lang.github.io/verus/guide`
na versão do seu toolchain.

**Auditoria:** a matriz acima é reproduzível a partir do `SUMMARY.md` do commit citado;
a contagem por status pode ser recalculada somando os grupos da tabela.
