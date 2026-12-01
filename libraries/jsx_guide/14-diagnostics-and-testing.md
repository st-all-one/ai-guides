# 14 - Diagnóstico e testes

A maior parte do tempo de diagnóstico em JSX não é “o React quebrou”: é uma mensagem de
desenvolvimento apontando um defeito real de identidade, pureza ou hidratação, seguida de um `act()`
ausente no teste. Este capítulo mapeia sintoma → causa → reprodução.

## Avisos que são bugs, não ruído

| id | Mensagem | Causa real | Correção |
|---|---|---|---|
| D01 | `Each child in a list should have a unique "key" prop` | `map` devolvendo elemento sem `key`, ou com key duplicada/instável | `key={item.id}`, nunca índice em lista reordenável (`docs/learn__rendering-lists.md:92`) |
| D02 | `A props object containing a "key" prop is being spread into JSX` | `<Comp {...props} />` quando `props` carrega `key` | passe `key` explicitamente antes do spread (`repo/packages/react/src/jsx/ReactJSXElement.js:512-534`) |
| D03 | `Text content did not match` / diff de hidratação | servidor e cliente renderizam valores diferentes | eliminar a fonte de não-determinismo; `suppressHydrationWarning` só no caso inevitável (`docs/reference__react-dom__client__hydrateRoot.md:57-58`) |
| D04 | atributo desconhecido com sugestão | prop DOM escrita errada (`classname` em vez de `className`) | usar o nome documentado (`docs/learn__writing-markup-with-jsx.md:205-207`) |
| D05 | `The current testing environment is not configured to support act(...)` | update fora de `act()` | envolver render/evento em `await act()` (`docs/reference__react__act.md:156-160`) |
| D06 | efeito/efeito de ref rodando 2× | `<StrictMode>` em dev | é o teste de pureza, não desligar (`docs/reference__react__StrictMode.md:45-47`) |
| D07 | três erros no console para um único erro pego | comportamento do React 18 | a 19 registra um erro único e expõe callbacks no root (`docs/blog/blog__2024__12__05__react-19.md:729-733`) |

## Reproduzir: transform primeiro, React depois

Antes de suspeitar do runtime, confira o que o transform gerou. O script abaixo é exatamente o que
produziu `samples/babel-prod-transform.js` e `samples/babel-dev-transform.js` a partir de
`samples/source-card.jsx` (13 linhas):

observed: script de reprodução em `/tmp/jsx-research/repro/repro.mjs`
```js
const src = fs.readFileSync(here + "sample.jsx", "utf8");
const emit = (name, opts) =>
  fs.writeFileSync(here + "out/" + name,
    babel.transformSync(src, { filename: "src/sample.jsx", babelrc: false, configFile: false, ...opts }).code);
emit("sample.prod.js", { presets: [["@babel/preset-react", { runtime: "automatic", development: false }]] });
emit("sample.dev.js",  { presets: [["@babel/preset-react", { runtime: "automatic", development: true  }]] });
```

No automatic, `children` estático vira array e `jsxs`; um único child vira valor e `jsx`. Um
`children` que deveria ser array e chega escalar (ou o contrário) explica metade dos “meu `.map` não
renderiza”.

## Testar JSX

| Alvo | Ferramenta | Regra |
|---|---|---|
| render + efeito | `act()` / React Testing Library | toda renderização e evento dentro de `act` (`docs/reference__react__act.md:30-36`) |
| comportamento acessível | queries por role/label | não testar `className` nem estrutura de `<div>` |
| erro | boundary real com `onCaughtError` | afirmar fallback e relatório, não texto de exceção |
| regressão de hidratação | SSR + `hydrateRoot` em teste de integração | falhar em qualquer warning de mismatch |
| performance | `<Profiler>` em teste de integração | comparar `actualDuration/baseDuration`, nunca tempo absoluto (`docs/reference__react__Profiler.md:58-59`) |

Testes que afirmam estrutura de DOM (`container.firstChild.className`) quebram a cada refatoração
legítima e não pegam o bug que importa; queries por role testam o contrato que o usuário vê.

## Depurar com DevTools

`useDebugValue` rotula um custom hook no painel (`docs/reference__react__useDebugValue.md:7-30`);
`captureOwnerStack()` mostra a owner stack (quem criou o elemento) em dev e `null` em produção
(`docs/reference__react__captureOwnerStack.md:45-56`). Para timeline, use React Performance tracks,
que exigem build dev/profiling (`docs/reference__dev-tools__react-performance-tracks.md:24-33`).

## Sequência de triagem

1. Rodar typecheck — erro de prop é mais barato que erro de render.
2. Rodar lint do plugin hooks — pega impureza e `setState` em render/efeito.
3. Inspecionar o output do transform do arquivo suspeito.
4. Reproduzir em teste com `act()` e boundary real.
5. Só então instrumentar com `<Profiler>`.

## Sources

- https://react.dev/learn/rendering-lists
- https://react.dev/reference/react/act
- https://react.dev/reference/react/StrictMode
- https://react.dev/reference/react-dom/client/hydrateRoot
- https://react.dev/reference/react/Profiler
- https://react.dev/reference/react/useDebugValue
- https://react.dev/reference/react/captureOwnerStack
- https://react.dev/learn/writing-markup-with-jsx
