# 04 - Núcleo funcional

Pureza não é estilo em React: é a premissa que permite ao runtime pausar, reexecutar e paralelizar
render. Um componente puro é idempotente, não tem efeito em render e não muta valor que não criou
(`docs/reference__rules__components-and-hooks-must-be-pure.md:15-21`). Tudo o que este capítulo diz
deriva dessa premissa, e o React Compiler depende dela para otimizar.

## As três fases

| Fase | O que roda | Pode efeito? |
|---|---|---|
| Render | corpo do componente, hooks de cálculo | não |
| Commit | mutação de DOM, refs | — |
| Effects | `useEffect`/`useLayoutEffect` após commit | sim, com cleanup |

A documentação é explícita que render e commit são separados e que efeitos rodam depois
(`docs/learn__render-and-commit.md:78-80`). Na prática: código no topo do componente roda em render; código
dentro de handler de evento roda na interação; código em `useEffect` roda após o commit.

## O que quebra pureza

| id | Violação | Efeito observável | Correção | Evidência |
|---|---|---|---|---|
| F01 | `Math.random()` em render | hidratação divergente, memo quebrada | gerar em handler/loader | `docs/reference__eslint-plugin-react-hooks__lints__purity.md:13-19` |
| F02 | `Date.now()` em render | mesmo defeito, mais comum | passar `now` como prop | idem |
| F03 | mutar prop/state | UI não atualiza ou atualiza errado | criar novo objeto | `docs/reference__eslint-plugin-react-hooks__lints__immutability.md:11-13` |
| F04 | escrever em variável de módulo | estado entre renders/instâncias | mover para state/contexto | `docs/reference__eslint-plugin-react-hooks__lints__globals.md:11-13` |
| F05 | `setState` em render | loop de render | derivar do state existente | `docs/reference__eslint-plugin-react-hooks__lints__set-state-in-render.md:11-13` |
| F06 | ler/escrever `ref` em render | valor instável | usar `useEffect`/handler | `docs/reference__eslint-plugin-react-hooks__lints__refs.md:11-13` |

StrictMode executa render duas vezes de propósito para expor F01–F06
(`docs/reference__react__StrictMode.md:133-143`). Se o seu componente se comporta diferente na segunda
execução, ele é impuro — e isso é o teste, não um bug do StrictMode.

## Estado imutável

Estado é snapshot: atribuir a um objeto existente não agenda render, porque a referência não mudou.
O padrão é sempre criar nova estrutura (`docs/learn__updating-objects-in-state.md:50`,
`docs/learn__updating-arrays-in-state.md:1-20`).

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
// errado: mutação
items.push(next);
// correto: nova referência
setItems((prev) => [...prev, next]);
// correto: atualização de item por id
setItems((prev) => prev.map((it) => (it.id === id ? { ...it, done: true } : it)));
```

Em listas, `map` com spread preserva identidade dos itens não alterados — o que importa para `memo`
e para o Compiler.

## Derivar em vez de duplicar

| Sintoma | Estado desnecessário | Correção |
|---|---|---|
| total que “desatualiza” | `total` em state | calcular de `items` no render |
| filtro que “trava” | lista filtrada em state | filtrar no render ou `useMemo` |
| erro que “fica” após corrigir | `error` separado de `value` | modelar como union |
| “carregando” inconsistente | booleans independentes | union `idle \| loading \| ok \| error` |

Estado redundante ou duplicado cria duas fontes de verdade; a documentação de estruturação de estado é
explícita: se dá para calcular de props/state, não coloque em state
(`docs/learn__choosing-the-state-structure.md:25-26`). Union com discriminante elimina estados
impossíveis — e o `switch` exaustivo garante que um novo caso quebra o typecheck.

## Memoização: identidade, não performance

`useMemo`/`useCallback` existem para preservar **identidade** entre renders, o que só importa quando
outro componente compara referências (`memo`, dependência de efeito, contexto). O React documenta que
o Compiler memoiza automaticamente e reduz a necessidade de chamadas manuais
(`docs/reference__react__useMemo.md:15-19`).

| Situação | Precisa de memo manual? |
|---|---|
| cálculo caro, resultado usado em render | sim, se medido caro |
| objeto passado a filho `memo` | sim, ou o Compiler |
| função em dependência de efeito | sim (ou `useEffectEvent`) |
| valor primitivo | não |

## Efeitos: só para sincronizar com o mundo externo

Efeito não é lugar de transformar dados em estado. Se o valor pode ser calculado de props/state, é
render, não efeito. A documentação dedica uma página inteira a isso
(`docs/learn__you-might-not-need-an-effect.md:7-14`). Regra de bolso: se o efeito só chama `setState` com
um valor derivável, ele é o bug.

## Sources

- https://react.dev/reference/rules/components-and-hooks-must-be-pure
- https://react.dev/learn/keeping-components-pure
- https://react.dev/learn/render-and-commit
- https://react.dev/learn/updating-objects-in-state
- https://react.dev/learn/updating-arrays-in-state
- https://react.dev/learn/you-might-not-need-an-effect
- https://react.dev/reference/react/useMemo
