# 15 - Referência rápida

Tabelas de consulta. Cada linha responde uma pergunta recorrente com o ponto do corpus que a
sustenta.

## Transform: o que sai de cada forma

| JSX | Saída (automatic, prod) | Observação | Evidência |
|---|---|---|---|
| `<div />` | `_jsx("div", {})` | minúscula = string = tag nativa | `samples/babel-prod-transform.js` |
| `<Comp />` | `_jsx(Comp, {})` | maiúscula = identificador | `docs/reference__react__createElement.md:62` |
| `<a><b/><c/></a>` | `_jsxs("a", {children: [_jsx("b",{}), _jsx("c",{})]})` | 2+ children estáticos → `jsxs` + array | `samples/babel-prod-transform.js` |
| `<a><b/></a>` ou `<a>{x}</a>` | `_jsx("a", {children: …})` | 1 child (estático ou dinâmico) → `jsx`, sem array | observed |
| `<>x</>` | `_jsx(_Fragment, {children: "x"})` | `Fragment` importado do runtime | observed |
| `<UI.Button />` | `_jsx(UI.Button, {})` | member expression sem mudança | observed |
| `<div {...p} key="k"/>` | `_createElement("div", {...p, key: "k"})` | key via spread cai no `createElement` | observed |
| `<svg:path />` | erro do Babel | namespace desabilitado por padrão | observed (`throwIfNamespace`) |
| dev: `<div/>` | `_jsxDEV("div", {...}, void 0, false, {fileName, lineNumber, columnNumber}, this)` | 6 argumentos em dev | `samples/babel-dev-transform.js` |

## Elemento criado

| Campo | Valor | Evidência |
|---|---|---|
| `type` | string ou componente | `repo/packages/react/src/jsx/ReactJSXElement.js:288-295` |
| `key` | sempre string ou `null` (`'' + key`) | `repo/packages/react/src/jsx/ReactJSXElement.js:300-320` |
| `props` | objeto do compilador, reutilizado quando não há `key` espalhada | `repo/packages/react/src/jsx/ReactJSXElement.js:322-344` |
| `element.ref` | removido na 19; use `props.ref` | `repo/packages/react/src/jsx/ReactJSXElement.js:149-158` |
| `$$typeof` e `_owner` (dev) | marca e dono do elemento | `repo/packages/react/src/jsx/ReactJSXElement.js:188-200` |

## Typing

| Necessidade | Tipo | Evidência |
|---|---|---|
| props de um componente existente | `ComponentProps<typeof X>` | `types/react/index.d.ts` |
| props nativas sem `ref` | `ComponentPropsWithoutRef<"button">` | `types/react/index.d.ts` |
| children obrigatórios | `children: React.ReactNode` | `types/react/index.d.ts:4254-4256` |
| tag nativa tipada | `JSX.IntrinsicElements["div"]` | `types/react/index.d.ts:4270-4272` |
| atributos extras em componente | `IntrinsicAttributes` | `types/react/index.d.ts:4267` |
| modo do compilador | `jsx: "react-jsx"` + `jsxImportSource` | `related/ts/jsx-handbook.txt:451-459` |

## Comandos e configuração

| Objetivo | Comando/chave |
|---|---|
| transform automatic | `@babel/preset-react` `runtime: "automatic"` |
| dev transform | `development: true` → `jsxDEV` + `jsx-dev-runtime` |
| classic | `runtime: "classic"` → `React.createElement` |
| tipo de JSX no TS | `"jsx": "react-jsx"`, `"jsxImportSource": "react"` |
| lint | `eslint-plugin-react-hooks@7` → `configs.flat.recommended` |
| compiler | `babel-plugin-react-compiler@1`, `panicThreshold: "none"` |
| profiling build | `react-dom/profiling` |

## Erros

| Sintoma | Onde agir |
|---|---|
| key espalhada | mover `key` para antes do spread |
| erro sem boundary | `onUncaughtError` no root |
| hydration mismatch | remover não-determinismo no render |
| `try/catch` em JSX | substituir por Error Boundary |
| erro SSR fora do shell | `onError` + retry no cliente |
| erro SSR no shell | `onShellError` com HTML estático |

## Performance

| Sintoma | Causa | Correção |
|---|---|---|
| re-render de irmãos | estado alto demais | mover estado ou `memo` com props estáveis |
| lista lenta | re-render de itens | virtualizar, key estável, `memo` por item |
| input travado | trabalho pesado no mesmo render | `useDeferredValue` / `startTransition` |
| primeiro load grande | bundle único | `lazy` + `Suspense` |
| memoização não pega | prop nova a cada render | estabilizar com `useMemo`/`useCallback` ou Compiler |

## Sources

- https://react.dev/reference/react/createElement
- https://react.dev/learn/writing-markup-with-jsx
- https://react.dev/learn/typescript
- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://react.dev/reference/react/memo
- https://react.dev/reference/react/lazy
- https://react.dev/reference/eslint-plugin-react-hooks
