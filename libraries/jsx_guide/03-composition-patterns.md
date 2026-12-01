# 03 - Padrões de composição

JSX compõe por três mecanismos apenas: **children**, **props nomeadas** e **identidade (`key`)**. Todo
padrão decorre disso. A escolha entre eles é sobre acoplamento e sobre o que precisa permanecer
montado entre renders — não sobre gosto.

## Children como slot

O padrão mais barato: o pai decide o que entra, o filho decide onde entra. Não há contrato de tipo
além de `ReactNode` e não há acoplamento de dados.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
function Card({ title, children }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
```

Vantagem decisiva em RSC: `children` renderizados no servidor atravessam a fronteira `'use client'`
como markup pronto, sem arrastar as dependências do pai para o bundle (`docs/reference__rsc__server-components.md:269-289`).

## Slot nomeado versus children

| Sinal | Use children | Use slot nomeado |
|---|---|---|
| Um único ponto de inserção | sim | — |
| Dois ou três pontos (header/body/footer) | — | sim (`header`, `footer`) |
| A ordem no markup importa | sim | — |
| O consumidor precisa injetar semântica (heading, nav) | — | sim |
| O conteúdo depende do estado interno do filho | — | render prop |

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
<Dialog
  header={<h2 id="t">Excluir item</h2>}
  footer={<button form="f">Confirmar</button>}
>
  <p>Tem certeza?</p>
</Dialog>
```

## Compound components

Quando várias partes precisam compartilhar estado sem o consumidor gerenciar a ligação, o padrão é um
contexto interno e componentes-irmãos exportados juntos. O ganho é ergonomia; o custo é uma API
implícita que precisa documentar a ordem.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
const TabsCtx = createContext(null);

export function Tabs({ defaultValue, children }) {
  const [value, setValue] = useState(defaultValue);
  return <TabsCtx value={{ value, setValue }}>{children}</TabsCtx>;
}

export function TabList({ children }) {
  return <div role="tablist">{children}</div>;
}

export function Tab({ value, children }) {
  const { value: active, setValue } = useContext(TabsCtx);
  return (
    <button role="tab" aria-selected={active === value} onClick={() => setValue(value)}>
      {children}
    </button>
  );
}
```

Regra prática: compound components pagam quando há **≥3 partes** e o consumidor não deve conhecer o
estado compartilhado. Abaixo disso, slot nomeado é mais simples e testável.

## Render prop: ainda legítima, cada vez mais rara

Render prop continua sendo a resposta quando o filho precisa **entregar um valor** ao consumidor
(medição, posição, estado de scroll). Hooks cobriram o caso de lógica; render prop cobre o caso de
lógica + markup parametrizado pelo pai.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
function Mouse({ children }) {
  const [pos, setPos] = useState({ x: 0, y: 0 });
  return (
    <div onPointerMove={(e) => setPos({ x: e.clientX, y: e.clientY })}>
      {children(pos)}
    </div>
  );
}
```

Tipagem: `children: (pos: { x: number; y: number }) => ReactNode`. Não use `ReactElement` — exclui
`null` e fragmentos legítimos.

## Key para resetar estado

`key` não é prop e não chega ao componente; ela força o React a tratar o elemento como uma **nova
identidade**, desmontando e remontando (`docs/learn__preserving-and-resetting-state.md:930-946`). Esse
é o mecanismo canônico de reset, mais confiável que efeitos que zeram estado.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
<Profile key={userId} userId={userId} />
```

| Objetivo | Mecanismo |
|---|---|
| Resetar formulário ao trocar de registro | `key={recordId}` |
| Resetar boundary de erro após retry | `key={attempt}` |
| Manter estado entre abas | **não** usar key; usar `<Activity>` (`docs/reference__react__Activity.md:57-70`) |
| Preservar ao reordenar lista | `key` estável por id, não índice |

## Componentes estáticos

Definir componente dentro de componente cria um tipo novo a cada render: o React desmonta o antigo e
monta o novo, perdendo estado e DOM. O lint `static-components` existe exatamente para isso
(`docs/reference__eslint-plugin-react-hooks__lints__static-components.md:7-13`).

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
// errado: tipo novo a cada render
function Parent() {
  const Child = () => <span />;
  return <Child />;
}
// correto: definido fora
function Child() { return <span />; }
function Parent() { return <Child />; }
```

## Condicionais

| Forma | Renderiza | Use quando |
|---|---|---|
| `cond ? <A/> : <B/>` | um dos dois | sempre preferível |
| `cond && <A/>` | `<A/>` ou `false`/`0`/`""` | só com `cond` boolean |
| `cond ? <A/> : null` | `<A/>` ou nada | quando não há alternativa |
| early return | nada do restante | guard clauses no topo |

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
if (!user) return <SignIn />;
return <Dashboard user={user} />;
```

Early return é o único que evita aninhamento profundo de ternários e é trivial de ler em revisão.

## Sources

- https://react.dev/learn/passing-props-to-a-component
- https://react.dev/learn/conditional-rendering
- https://react.dev/learn/preserving-and-resetting-state
- https://react.dev/reference/eslint-plugin-react-hooks/lints/static-components
- https://react.dev/reference/react/Activity
- https://react.dev/reference/rsc/server-components
