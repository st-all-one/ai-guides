# 05 - Tipagem estrita

O compilador TypeScript não sabe o que é JSX: ele delega a checagem a um **namespace `JSX`** resolvido
pelo `jsxImportSource`. Entender esse namespace é entender por que um `<div>` aceita `onClick` e um
`<MinhaCoisa>` não — e como tipar props sem `any` perder o contrato inteiro.

## O namespace que o compilador consulta

`types/react/index.d.ts:4234-4268` (byte-idêntico: `samples/react-jsx-namespace.d.ts`)
```ts
namespace JSX {
    type ElementType = string | React.JSXElementConstructor<any>;
    interface Element extends React.ReactElement<any, any> {}
    interface ElementClass extends React.Component<any> {
        render(): React.ReactNode;
    }
    interface ElementAttributesProperty { props: {}; }
    interface ElementChildrenAttribute { children: {}; }
    type LibraryManagedAttributes<C, P> = …;
    interface IntrinsicAttributes extends React.Attributes {}
    interface IntrinsicClassAttributes<T> extends React.ClassAttributes<T> {}
```

| id | Membro | Decide | Evidência |
|---|---|---|---|
| T01 | `ElementType` | o que pode aparecer como tag | `types/react/index.d.ts:4246` |
| T02 | `Element` | tipo de retorno de qualquer JSX | `types/react/index.d.ts:4247` |
| T03 | `ElementChildrenAttribute` | qual prop recebe children | `types/react/index.d.ts:4254-4256` |
| T04 | `LibraryManagedAttributes` | props após `memo`/`lazy` | `types/react/index.d.ts:4260-4265` |
| T05 | `IntrinsicAttributes` | `key` disponível em toda tag | `types/react/index.d.ts:4267`, `:258-260` |
| T06 | `IntrinsicElements` | mapa de tags minúsculas → props | `types/react/index.d.ts:4270-4272` |

`IntrinsicAttributes` herda de `React.Attributes`, cujo único membro é `key?: Key | null | undefined`
(`types/react/index.d.ts:258-260`). É por isso que `key` type-checka em qualquer elemento e não em
props de componente: ela não é prop.

## Tag minúscula versus componente

| Escrita | Tipo consultado | Erro típico |
|---|---|---|
| `<button onClick={…}>` | `JSX.IntrinsicElements["button"]` | handler com assinatura errada |
| `<Button onClick={…}>` | props do componente | prop inexistente |
| `<Foo.Bar />` | member type | `Foo` sem `Bar` |
| `<div ref={r}>` | `ClassAttributes<HTMLDivElement>` | `ref` com tipo errado |

Um componente que aceita `key` **não** declara `key` nas props: ela é retirada antes e vive em
`Attributes`. Declarar `key?: string` nas props cria uma prop morta que nunca chega.

## Props: cinco padrões que cobrem tudo

derived: exemplo escrito para este capítulo (não copiado de fonte)
```tsx
// 1. Props próprias + nativas (sem ref)
type ButtonProps = React.ComponentPropsWithoutRef<"button"> & { tone?: "solid" | "ghost" };
function Button({ tone = "solid", ...rest }: ButtonProps) {
  return <button data-tone={tone} {...rest} />;
}

// 2. Props de outro componente
type CardProps = React.ComponentProps<typeof Card> & { footer?: React.ReactNode };

// 3. Children explícito
type LayoutProps = { title: string; children: React.ReactNode };

// 4. Render prop
type MouseProps = { children: (pos: { x: number; y: number }) => React.ReactNode };

// 5. Variantes com discriminante
type AlertProps =
  | { kind: "error"; message: string; retry: () => void }
  | { kind: "info"; message: string };
```

`ComponentProps` resolve props a partir do construtor ou da tag
(`types/react/index.d.ts:1459-1462`); `ComponentPropsWithoutRef` remove o `ref`
(`types/react/index.d.ts:1537`), que é o que você quer ao repassar props nativas.

## Children: escolha o tipo pelo contrato

| Tipo | Aceita | Use quando |
|---|---|---|
| `React.ReactNode` | elementos, texto, números, `null`, arrays, promises | slot genérico |
| `React.ReactElement` | exatamente um elemento | precisa de `cloneElement`/inspeção |
| `string` | só texto | rótulo |
| `(x: T) => ReactNode` | função | render prop |
| `React.ReactNode \| undefined` | opcional | slot que pode faltar |

`ReactNode` inclui `Iterable` e `Promise` (`types/react/index.d.ts:436-449`). Restringir demais a
`ReactElement` é a causa mais comum de erro de tipo em componentes de layout.

## Discriminated union e narrow de variante

`kind` literal é o que permite ao TS estreitar no `switch`; um campo opcional solto não conecta
presença a variante. `AlertProps` acima é a forma canônica.

## `JSX.Element` versus `React.JSX.Element`

Em `@types/react` 19.3.3 o namespace é **`React.JSX`**, declarado dentro de `declare namespace React`
(`types/react/index.d.ts:67-70`, `:4234`); não existe `declare global` nem `JSX` global. Escrever
`JSX.Element` sem importar o namespace é erro de tipo. Use `React.JSX.Element`, exporte o namespace
(`export namespace JSX` no seu `jsx-runtime`) ou deixe o retorno ser inferido.

observed: `npx tsc --noEmit --jsx react-jsx --strict` com `const a: JSX.Element = <div />;`
```
t.tsx(1,10): error TS2503: Cannot find namespace 'JSX'.
```

## `satisfies`, `useRef` e eventos

- `satisfies` valida sem alargar o literal: `const cfg = { tone: "ghost" } satisfies { tone: "solid" | "ghost" }`
  mantém `tone` como `"ghost"` em vez de `string`, e `"nope"` falha com TS2322 (observed).
- `useRef<HTMLDivElement>(null)` tipa o nó; `useRef<number | null>(null)` tipa valor mutável.
- Eventos: `React.MouseEvent<HTMLButtonElement>`, `React.ChangeEvent<HTMLInputElement>`; handlers
  nativos herdam do `IntrinsicElements` e raramente precisam de anotação manual.

## Componente genérico

derived: exemplo escrito para este capítulo (não copiado de fonte)
```tsx
type ListProps<T> = {
  items: readonly T[];
  getKey: (item: T) => string;
  render: (item: T) => React.ReactNode;
};

export function List<T>({ items, getKey, render }: ListProps<T>) {
  return <ul>{items.map((it) => <li key={getKey(it)}>{render(it)}</li>)}</ul>;
}
```

Em `.tsx`, `<T>` é ambíguo com JSX; escreva `function List<T>(…)` (declaração) ou
`const List = <T,>(…) =>` com a vírgula. Sem `getKey`, o TS aceita índice — e o lint não impede o bug.

## Modos `jsx` do TypeScript

| `jsx` | Helper | Import necessário |
|---|---|---|
| `preserve` | nenhum (TS mantém) | outro passo transforma |
| `react` | `React.createElement` | `import * as React` |
| `react-jsx` | `jsx`/`jsxs` | `react/jsx-runtime` |
| `react-jsxdev` | `jsxDEV` | `react/jsx-dev-runtime` |

`jsxImportSource` define o pacote; o namespace `JSX` é lido de `${jsxImportSource}/jsx-runtime` em
`react-jsx` e de `${jsxImportSource}/jsx-dev-runtime` em `react-jsxdev`
(`related/ts/jsx-handbook.txt:451-459`). Um `jsxImportSource` errado produz “JSX element implicitly
has type any” mesmo com `@types/react` instalado.

## Estrito na prática

derived: exemplo escrito para este capítulo (não copiado de fonte)
```json
{
  "compilerOptions": {
    "jsx": "react-jsx",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "verbatimModuleSyntax": true
  }
}
```

`noUncheckedIndexedAccess` transforma `items[i]` em `T | undefined`, o que revela acesso fora de
faixa em listas; `exactOptionalPropertyTypes` impede passar `undefined` explícito a prop opcional,
que costuma indicar dado faltando em vez de ausente.

## Sources

- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://react.dev/learn/typescript
- https://react.dev/reference/react/Component
- https://www.npmjs.com/package/@types/react
- https://react.dev/reference/react/memo
- https://react.dev/reference/react/lazy
