# 08 - Performance

Re-render não é lento por si só; é lento quando o trabalho repetido é caro ou quando a identidade
muda sem necessidade. O guia é sempre o mesmo: **nomeie a identidade que mudou**, meça com
`<Profiler>`, e só então escolha entre estabilizar, adiar ou virtualizar.

## O grafo causal

| id | Sintoma | Causa | Correção | Evidência |
|---|---|---|---|---|
| P01 | irmãos re-renderizam | estado mora alto demais | mover estado para baixo | `docs/reference__react__memo.md:29` |
| P02 | filho re-renderiza sem mudar props | pai renderizou | `memo` + props estáveis | `docs/reference__react__memo.md:27-29` |
| P03 | `memo` não ajuda | prop é objeto/função nova | `useMemo`/`useCallback` ou Compiler | `docs/reference__react__memo.md:45` |
| P04 | comparação errada | `arePropsEqual` com shallow enganoso | comparar o que muda o output | `docs/reference__react__memo.md:45` |
| P05 | lista lenta ao reordenar | `key` por índice | `key` por id estável | `docs/learn__rendering-lists.md:88-94` |
| P06 | input travado | render pesado no mesmo update | `useDeferredValue` | `docs/reference__react__useDeferredValue.md:21-40` |
| P07 | navegação bloqueia | update não urgente no caminho crítico | `startTransition` | `docs/reference__react__startTransition.md:21-23` |
| P08 | primeiro load grande | tudo no bundle inicial | `lazy` + `Suspense` | `docs/reference__react__lazy.md:23-39` |
| P09 | aba perde estado ao alternar | desmontagem | `<Activity mode>` | `docs/reference__react__Activity.md:33-39` |
| P10 | memoização invisível | ninguém mediu | `<Profiler>` | `docs/reference__react__Profiler.md:27-38` |

## `memo`: contrato e limites

`memo` compara props com `Object.is` por padrão e devolve um componente novo; ele **não modifica**
o original (`docs/reference__react__memo.md:43-45`). A documentação é cuidadosa: memoização é
otimização, não garantia, e o componente ainda re-renderiza quando state ou contexto próprio muda
(`docs/reference__react__memo.md:29`, `:69`).

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
const Row = memo(function Row({ item, onSelect }) {
  return <li onClick={() => onSelect(item.id)}>{item.label}</li>;
});
// onSelect precisa ser estável, senão memo nunca acerta
const onSelect = useCallback((id) => setSelected(id), []);
```

`arePropsEqual` customizado é a maior fonte de bug silencioso: comparar só `id` e ignorar `label`
renderiza dado velho. Só use quando a comparação for **exatamente** a condição de output igual.

## Identidade de props

| Tipo de prop | Estável entre renders? | Como estabilizar |
|---|---|---|
| primitivo | sim | — |
| objeto/array literal | não | `useMemo` ou elevar a constante |
| função inline | não | `useCallback` ou `useEffectEvent` |
| elemento JSX (`<Icon />`) | não | passar componente, não elemento |
| resultado de `.map` | não | memoizar a lista ou o item |
| `children` de fora | depende do pai | compor com slot |

Passar `<Icon />` como prop cria elemento novo a cada render e invalida `memo`; passar `Icon`
(componente) ou `icon: ReactNode` memoizado resolve.

## Keys e listas

`key` é identidade. Índice como key faz o estado seguir a posição quando a lista reordena ou filtra;
em listas puramente estáticas o índice é aceitável, em qualquer outra é bug
(`docs/learn__rendering-lists.md:88-94`). Para listas longas, virtualize: renderizar 10.000 `<li>`
custa mais que qualquer `memo`.

## `lazy`: promessa cacheada

`lazy(load)` não chama `load` até o primeiro render e cacheia **tanto a promise quanto o valor
resolvido**, então não há refetch a cada montagem; rejeição vai para o Error Boundary mais próximo
(`docs/reference__react__lazy.md:35-39`).

## Adiar em vez de otimizar

`useDeferredValue` mantém o input responsivo renderizando o valor antigo primeiro e depois o novo em
background (`docs/reference__react__useDeferredValue.md:21-40`); `startTransition` faz o mesmo para
um update inteiro. Ambos são preferíveis a `debounce` manual porque respeitam o modelo de render do
React e cancelam trabalho obsoleto.

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
const [query, setQuery] = useState("");
const deferred = useDeferredValue(query);
return (
  <>
    <input value={query} onChange={(e) => setQuery(e.target.value)} />
    <Results query={deferred} />
  </>
);
```

## Medir: `<Profiler>` e profiling build

`onRender` entrega `phase`, `actualDuration` e `baseDuration`
(`docs/reference__react__Profiler.md:49-62`). A razão `actualDuration/baseDuration` é o sinal: perto
de 1 significa que a memoização não ganhou nada. O Profiler está desligado em produção por padrão
(`docs/reference__react__Profiler.md:38`); medir produção exige build com profiling
(`docs/reference__dev-tools__react-performance-tracks.md:38-43`).

## `Activity`: performance por preservação

`<Activity mode="hidden">` esconde com `display:none`, destrói efeitos e preserva estado/DOM;
ao voltar a `visible`, restaura estado e recria efeitos
(`docs/reference__react__Activity.md:33-39`). Isso evita remontar abas e é a alternativa correta a
“guardar tudo em estado global para não perder”.

## O que não otimizar

- Componente que renderiza em <1ms: o custo de `memo` é maior que o ganho.
- Valor primitivo passado a filho: `Object.is` já resolve.
- `useMemo` de cálculo barato: piora legibilidade e memória.
- Qualquer coisa sem medição antes: o React Compiler cobre o caso comum e o resto é suposição.

## Sources

- https://react.dev/reference/react/memo
- https://react.dev/reference/react/useMemo
- https://react.dev/reference/react/useCallback
- https://react.dev/reference/react/useDeferredValue
- https://react.dev/reference/react/startTransition
- https://react.dev/reference/react/lazy
- https://react.dev/reference/react/Profiler
- https://react.dev/reference/react/Activity
