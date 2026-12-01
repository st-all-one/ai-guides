# 17 - Recorte mínimo verificado

O dossiê responde “como o JSX funciona e o que cada ponto do React 19 garante”. Este capítulo
responde “o que um time precisa decidir e escrever para não errar”. Ele é o contrato mínimo que
sobrevive à revisão: poucas decisões, cada uma com teste objetivo.

## 1. Lacunas do próprio dossiê

| Lacuna | Efeito | Como fechar |
|---|---|---|
| Nenhum app real foi construído | claims de runtime (hidratação, Suspense, RSC) são documentais, não observados em produção | montar um app de referência e medir com `<Profiler>` |
| `eslint-plugin-react` fora do corpus | regras de acessibilidade/atributo não foram enumeradas | `npx eslint --print-config` no projeto |
| Compiler sem benchmark | ganho de memoização não foi medido aqui | build com e sem compiler, comparar performance tracks |
| Frameworks RSC têm semver próprio | Next/Waku podem divergir de detalhe | pin de versão + changelog do framework |
| Sem teste de acessibilidade do JSX renderizado | semântica do HTML gerado não foi auditada | WCAG 2.2 AA sobre a árvore renderizada |

## 2. Contrato por artefato

| Artefato | Dados exibidos | Interação real | Exigência de modelo |
|---|---|---|---|
| Configuração de build | runtime escolhido, modo dev/prod | nenhuma | um único ponto de verdade: `jsx`/`runtime` + `jsxImportSource` |
| Biblioteca de componentes | props tipadas, children, slots | eventos, refs | `intrinsic` + construtor + `ComponentProps` |
| Lista | itens com identidade | reordenação, seleção | `key` estável = identidade de domínio |
| Formulário | valor + erro por campo | submit, validação | estado + schema na borda |
| Rota RSC | dados do servidor | ilhas de cliente | fronteira explícita `'use client'` |
| Painel de erro | fallback + retry | botão de retry | boundary + root callback |
| Telemetria | erro, commit, build | nenhuma | reporter único com `traceId` |
| Política de HTML | conteúdo rico | nenhuma | allow-list + Trusted Types |

Nota (**derived**): quase todos os artefatos são projeções do mesmo núcleo — elemento + props +
children + identidade. Só dois exigem modelo próprio: a fronteira RSC e a política de sanitização.

## 3. Modelo mais simples que cobre os artefatos

O núcleo é: **um componente é uma função pura de props tipadas para uma árvore de elementos com
identidade (`key`)**. Disso derivam layout, lista, formulário e composição. O que **não** entra no
núcleo, e por quê:

| Rejeitado | Por que não |
|---|---|
| Camada de “props runtime validation” genérica | React não valida; schema pertence à borda de dados |
| Wrapper próprio sobre `createElement` | o transform já é a API; wrapper quebra otimização e lint |
| Estado global de UI como padrão | eleva o estado e re-renderiza o que não mudou |
| `memo` em todos os componentes | custo sem medição; o compiler cobre o caso comum |
| Abstração própria de `'use client'` | a diretiva é a fronteira; esconder atrapalha o bundler |

## 4. Teste de suficiência

Perguntas que o recorte responde sem inventar nada novo:

1. O que é emitido para `<A><B/></A>`? — `jsxs` com array de children.
2. Por que `key` some de `props`? — é identidade, não dado; o runtime a coleta do config.
3. Qual a assinatura em dev? — `jsxDEV(type, props, key, isStaticChildren, source, self)`.
4. Como um child condicional renderiza `0`? — `&&` com número; usar ternário.
5. Como tipar um componente que repassa props nativas? — `ComponentPropsWithoutRef<"button">`.
6. Onde validar payload de Server Function? — na função, antes de mutar.
7. Qual regra de lint pega `setState` em render? — `set-state-in-render`.
8. Como medir se a memoização funciona? — razão `actualDuration/baseDuration`.
9. Onde tratar erro de render? — Error Boundary; root callback reporta.
10. Quando usar `suppressHydrationWarning`? — só divergência inevitável, um nível.
11. Como impedir XSS em HTML rico? — sanitização allow-list + Trusted Types.
12. Onde fica a fronteira servidor/cliente? — `'use client'`; server não tem diretiva.
13. O que o Compiler substitui? — memoização manual no caso comum.
14. Como diagnosticar key espalhada? — aviso do `jsxDEV` + `createElement`.
15. O que desligar em produção? — profiling e avisos; nunca os callbacks de erro.

## 5. Orçamento da spec

| Documento | Teto | Regra que impede recrescimento |
|---|---:|---|
| Decisões de arquitetura | 1 página | uma decisão por linha, com teste objetivo |
| Convenção de componentes | 1 página | derivar do núcleo; não listar todo componente |
| Política de dados | 1 página | validação na borda, nunca no render |
| Política de erro | 1 página | boundary por seção + três callbacks |
| Política de segurança | 1 página | enumerar sinks, não regras genéricas |
| Config de build/lint | os arquivos reais | config é o documento; nada duplicado em prose |

Regra de ouro: **se uma linha da spec não pode falhar num teste ou num lint, ela não pertence à
spec** — pertence à conversa.

## Sources

- https://react.dev/reference/rules
- https://react.dev/reference/react-dom/components/common
- https://react.dev/reference/rsc/use-client
- https://react.dev/reference/eslint-plugin-react-hooks
- https://react.dev/reference/react/Profiler
- https://react.dev/reference/react-compiler/configuration
- https://www.typescriptlang.org/docs/handbook/jsx.html
