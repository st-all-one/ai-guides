# 02 - Elementos, props e children

O objeto que o transform produz é o contrato entre seu código e o reconciler. Ele tem quatro campos
observáveis no código de usuário — `type`, `key`, `ref` (na 19, apenas via `props`), `props` — e uma
marca interna `$$typeof`. Entender quem escreve cada um evita 80% das surpresas com `key`, spread e
`children`.

## O que `jsxProd` faz

`repo/packages/react/src/jsx/ReactJSXElement.js:288-346` (byte-idêntico: `samples/jsxProd.js`)
```
export function jsxProd(type, config, maybeKey) {
  let key = null;
  if (maybeKey !== undefined) {
    …
    key = '' + maybeKey;
  }
  if (hasValidKey(config)) {
    …
    key = '' + config.key;
  }

  let props;
  if (!('key' in config)) {
    props = config;
  } else {
    props = {};
    for (const propName in config) {
      if (propName !== 'key') {
        props[propName] = config[propName];
      }
    }
  }

  return ReactElement(type, key, props, getOwner(), undefined, undefined);
}
```

| id | Fato | Consequência | Evidência |
|---|---|---|---|
| E01 | `key` é sempre `'' + valor` (coerção a string) | `key={1}` e `key="1"` são a mesma identidade | `repo/packages/react/src/jsx/ReactJSXElement.js:307` |
| E02 | `key` nunca entra em `props` | `props.key` é `undefined`; leia `element.key` | `repo/packages/react/src/jsx/ReactJSXElement.js:339-343` |
| E03 | sem `key` espalhada, `props` é o objeto do compilador | zero cópia no caminho comum | `repo/packages/react/src/jsx/ReactJSXElement.js:323-333` |
| E04 | com `key` em `config`, cria objeto novo | custo O(n props) e aviso em dev | `repo/packages/react/src/jsx/ReactJSXElement.js:334-344` |
| E05 | cópia evita `delete` | `delete` desoptimiza o objeto no V8 | `repo/packages/react/src/jsx/ReactJSXElement.js:335-337` |

## `ref` na React 19

`element.ref` foi **removido**: acessar dispara aviso e devolve `props.ref` só por compatibilidade
(`repo/packages/react/src/jsx/ReactJSXElement.js:145-158`). Na prática: `ref` é prop normal, o que
permite passá-la adiante sem `forwardRef`, e `forwardRef` fica para compatibilidade.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
// 19: ref é prop como qualquer outra
function Field({ label, ref, ...rest }) {
  return (
    <label>
      {label}
      <input ref={ref} {...rest} />
    </label>
  );
}
```

Uma consequência de tipagem: o `ref` de um componente seu precisa estar declarado nas props — não há
mais um slot mágico. Em cap. 05 o `ComponentPropsWithoutRef` cobre estender elementos nativos.

## `children`: cinco formas, cinco comportamentos

| Escrita | Emitido | Renderiza |
|---|---|---|
| `<p>text</p>` | `children: "text"` | texto escapado |
| `<p>{x}</p>` | `children: x` | `x` conforme tipo (`0` e `""` aparecem) |
| `<p>{a}{b}</p>` | `children: [a, b]` (`jsxs`) | ambos, em ordem |
| `<p><b/></p>` | `children: _jsx("b", {})` (`jsx`) | um filho só, sem array |
| `<p />` | sem `children` | nada |
| `<p children={x} />` | `children: x` | equivalente à forma 2 |

`null`, `undefined`, `false` e `true` são ignorados na renderização, mas **ocupam posição** no array.
Isso explica por que `{cond && <X/>}` com `cond` numérico renderiza `0`.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
// errado: renderiza "0" quando count é 0
{count && <Badge count={count} />}
// correto:
{count > 0 ? <Badge count={count} /> : null}
```

## Fragment e agrupamento

`<>…</>` importa `Fragment` do runtime e emite `_jsx(_Fragment, { children })`; não cria nó no DOM.
Use quando o contêiner é apenas agrupamento e não há CSS/semântica envolvida. Quando precisa de
`key`, use `<Fragment key={…}>` — a sintaxe curta não aceita atributos.

Na 19.3, `<Fragment ref={…}>` entrega um `FragmentInstance` com métodos DOM limitados e resolve o caso
de componente que renderiza irmãos sem pai único (`docs/blog/blog__2026__09__09__react-19-3.md:1337-1341`).

## HTML cru: `dangerouslySetInnerHTML`

A única porta de HTML arbitrário é `dangerouslySetInnerHTML={{ __html }}`; ela pula o escaping de
children e é tratada em profundidade no cap. 11. Todo o resto do JSX trata texto como texto.

## Key: identidade, não dado

`key` só tem efeito entre irmãos, no mesmo pai. Ela diz ao reconciler “este é o mesmo item de antes”,
o que preserva estado e DOM; sem ela, a posição decide (`docs/learn__preserving-and-resetting-state.md:930`).
Usar índice como key numa lista que reordena faz o estado seguir a posição, não o item.

| Cenário | Key correta |
|---|---|
| lista vinda de API | `item.id` (estável, único no irmão) |
| lista filtrada/ordenada | mesma `item.id` |
| lista estática literal | ausente ou constante |
| reset de estado ao trocar de entidade | `key={entityId}` no componente |
| prefixo para escopo | `key={`${scope}-${id}`}` |

O aviso de key ausente é de desenvolvimento e vem do reconciler ao encontrar array de elementos
(`docs/learn__rendering-lists.md:88-94`). O runtime de dev **congela** o array de children estático e
marca cada elemento como posição válida (`repo/packages/react/src/jsx/ReactJSXElement.js:489-510`).

## Key espalhada

`<Comp {...props} />` com `key` dentro de `props` muda a precedência: o compilador cai no
`createElement`, porque só ele preserva a ordem entre `key` estática e spread
(`repo/packages/react/src/jsx/ReactJSXElement.js:639-645`), e o `jsxDEV` emite o aviso com o formato
correto (`repo/packages/react/src/jsx/ReactJSXElement.js:512-534`). A correção é sempre `key`
explícita antes do spread:

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
<Item key={item.id} {...item} />
```

## Whitespace

O Babel preserva texto literal exatamente como escrito entre tags, incluindo espaços e quebras que
separam expressões:

`observed`: `const a = <div>  a  {b}  c  </div>` → `children: ["  a  ", b, "  c  "]`

Quebras de linha acompanhadas só de espaço em branco são **colapsadas** (observed: `hello\n  world` → `"hello world"`);
espaço entre texto e expressão é mantido como string própria. Quando o espaçamento importa visualmente, use `{" "}` explícito em vez de
confiar na formatação do arquivo.

## Sources

- https://react.dev/reference/react/createElement
- https://react.dev/learn/rendering-lists
- https://react.dev/learn/preserving-and-resetting-state
- https://react.dev/learn/javascript-in-jsx-with-curly-braces
- https://react.dev/blog/2024/12/05/react-19#ref-as-a-prop
- https://github.com/facebook/react/tree/v19.3.1/packages/react/src/jsx
