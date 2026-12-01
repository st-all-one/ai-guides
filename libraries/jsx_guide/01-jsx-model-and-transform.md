# 01 - Modelo JSX e transform

A especificação do JSX é explícita: a sintaxe tem **no defined semantics** — nenhuma semântica própria —
e não deve ser implementada por motores ou browsers (slice em `samples/spec-introduction.html`). A primeira seção diz é uma extensão sintática XML-like
de ECMAScript, “not intended to be implemented by engines or browsers”, cujo único destino é ser
transformada por um preprocessador em JavaScript padrão (`spec/jsx-main/spec.emu:10-20`). Tudo o que
você observa em runtime vem do **runtime que o transform importa**, e é isso que precisa estar
correto antes de qualquer outra depuração.

## As três saídas

| Modo | Helper emitido | Import | Quando |
|---|---|---|---|
| classic | `React.createElement(type, props, ...children)` | global/`React` | legado, libs que exigem `pragma` |
| automatic (prod) | `_jsx` / `_jsxs` | `react/jsx-runtime` | padrão moderno |
| automatic (dev) | `_jsxDEV` | `react/jsx-dev-runtime` | desenvolvimento |

Em produção, `jsx` e `jsxs` são **a mesma função**: o runtime declara `jsxs` igual a `jsx` porque a
distinção de children estático não compensa uma chamada extra (`repo/packages/react/src/jsx/ReactJSX.js:18-28`).

`repo/packages/react/src/jsx/ReactJSX.js:18-28` (byte-idêntico: `samples/ReactJSX-entry.js`)
```js
const jsx: any = __DEV__
  ? jsxProdSignatureRunningInDevWithDynamicChildren
  : jsxProd;
// we may want to special case jsxs internally to take advantage of static children.
// for now we can ship identical prod functions
const jsxs: any = __DEV__
  ? jsxProdSignatureRunningInDevWithStaticChildren
  : jsxProd;
```

Em dev, o transform automático emite `jsxDEV` com seis argumentos — o quinto é o objeto de origem
(`fileName`/`lineNumber`/`columnNumber`) e o sexto é `this` —, o que explica stack traces de componente
em desenvolvimento e o custo extra de bundle em dev. `__source`/`__self` são o mecanismo equivalente
do modo classic.

### Prod: 2+ children estáticos viram array

`observed`: `@babel/preset-react` 7.27.1, `development:false`, entrada `samples/source-card.jsx` (13 linhas).
```
_jsxs("section", {
  ...rest,
  className: "card",
  children: [
    _jsx("h2", { children: title }),
    _jsx("ul", { children: items.map(it => _jsx("li", { children: it.label }, it.id)) }),
    _jsxs("p", { children: ["text", " ", 42, " ", null, " ", false, " ", undefined] })
  ]
});
```

Com dois ou mais children estáticos o transform emite `_jsxs` e um array; com um só child — estático ou
dinâmico — emite `_jsx` e o valor direto. Três fatos operacionais saem do bloco acima: o `key` do `li` é o **terceiro argumento** de `_jsx`; texto
literal e expressões viram itens distintos do array (inclusive `" "` entre eles); `null`, `false` e
`undefined` permanecem no array e são ignorados na renderização, não filtrados pelo transform.

### Dev: a assinatura muda

`observed`: mesma entrada, `development:true`.
```
_jsxDEV("section", { ...rest, className: "card", children: [...] },
  void 0, true,
  { fileName: "/tmp/jsx-lab/src/sample.jsx", lineNumber: 3, columnNumber: 5 },
  this);
```

O quarto argumento é `isStaticChildren`: `true` para `jsxs`, `false` para `jsx`. Em dev ele liga a
validação de keys de children estáticos e o congelamento do array
(`repo/packages/react/src/jsx/ReactJSXElement.js:489-510`).

### Classic: `createElement`

`observed`: `@babel/plugin-transform-react-jsx` 7.27.1, `runtime:"classic"` (`samples/babel-classic-transform.js`).
```
export const el = /*#__PURE__*/React.createElement("div", _extends({ id: "a" }, p, { key: "k" }), "hi");
```

Diferenças que importam: `key` entra no objeto de props; não há `jsx-runtime`; `_extends` vira polyfill
de `Object.assign` quando o target é antigo; e o pragma é resolvido no escopo, então `React` precisa
estar importado quando o modo é classic.

Com `preset-react` em `development:true` e `runtime:"classic"`, o Babel injeta `__self`/`__source` no
objeto de props (observed):

`observed`: `preset-react` `{runtime:"classic", development:true}`
```js
const el = /*#__PURE__*/React.createElement("div", {
  id: "a",
  __self: this,
  __source: { fileName: _jsxFileName, lineNumber: 1, columnNumber: 12 }
});
```

É esse caminho que produz o aviso “outdated JSX transform” quando o `__self` aparece sem `key`
(`repo/packages/react/src/jsx/ReactJSXElement.js:636-652`).

## Maiúscula, minúscula e membro

| Escrita | Emitido | Regra |
|---|---|---|
| `<div />` | `_jsx("div", {})` | minúscula = string = tag nativa |
| `<Comp />` | `_jsx(Comp, {})` | maiúscula = identificador no escopo |
| `<UI.Button />` | `_jsx(UI.Button, {})` | member expression avaliada como está |
| `<svg:path />` | erro do Babel | namespace desabilitado por padrão (`throwIfNamespace`) |

A documentação marca explicitamente que `<something />` vira `createElement('something')`, ou seja,
string, não componente (`docs/reference__react__createElement.md:62`). Um componente definido e não
importado, escrito em minúscula, não falha: vira uma tag desconhecida.

## Fragment

`<>…</>` importa `Fragment` do runtime e emite `_jsx(_Fragment, { children })`. Use quando o contêiner
é apenas agrupamento; quando precisa de `key`, use `<Fragment key={…}>` — a sintaxe curta não aceita
atributos.

## Anotações que sobrepõem a configuração

| Anotação | Efeito | Uso |
|---|---|---|
| `@jsxRuntime automatic` | força runtime automático no arquivo | migração parcial |
| `@jsxImportSource preact` | troca o pacote do runtime | JSX para outra lib |
| `@jsx h` | pragma classic | Preact/outros |
| `@jsxFrag Fragment` | fragment do pragma | classic |

O plugin do Babel reconhece as quatro por regex no topo do arquivo, e a anotação vence a opção do
plugin para aquele arquivo.

## Entrypoints do runtime

O pacote `react` expõe `./jsx-runtime` e `./jsx-dev-runtime`, cada um com uma variante `react-server`
selecionada pela condição de export (`related/react/package/package.json:25-37`). Um bundler que não
respeita a condição `react-server` pode acabar usando o runtime de cliente no servidor; é a primeira
coisa a verificar quando `useState` “funciona” onde não deveria.

## Sources

- https://github.com/facebook/jsx
- https://react.dev/reference/react/createElement
- https://react.dev/learn/writing-markup-with-jsx
- https://babeljs.io/docs/babel-plugin-transform-react-jsx
- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://github.com/facebook/react/tree/v19.3.1/packages/react/src/jsx
