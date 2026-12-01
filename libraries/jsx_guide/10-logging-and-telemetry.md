# 10 - Logs e telemetria

JSX por si só não emite telemetria. O que existe é um conjunto pequeno de pontos de instrumentação no
runtime — root callbacks, `<Profiler>`, Performance tracks, `useDebugValue` e o `logger` do Compiler —
e a regra é escolher **qual** ponto responde à pergunta antes de instrumentar. Instrumentar render com
`console.log` é a fonte mais comum de ruído e de perda de performance.

## Pontos de emissão disponíveis

| id | Ponto | Dispara | Custo | Evidência |
|---|---|---|---|---|
| T01 | `onCaughtError` / `onUncaughtError` / `onRecoverableError` | erro de render, por commit | desprezível fora do erro | `docs/reference__react-dom__client__createRoot.md:48-50` |
| T02 | `<Profiler onRender>` | cada commit da subárvore | overhead; **desligado em produção** por padrão | `docs/reference__react__Profiler.md:38` |
| T03 | `onRender` payload | `id, phase, actualDuration, baseDuration, startTime, commitTime` | — | `docs/reference__react__Profiler.md:49-62` |
| T04 | React Performance tracks | sessão de trace no painel Performance | instrumentação extra; dev/profiling | `docs/reference__dev-tools__react-performance-tracks.md:24-33` |
| T05 | `useDebugValue` | rótulo do hook no DevTools | nenhum em produção (só DevTools) | `docs/reference__react__useDebugValue.md:7-30` |
| T06 | `logger.logEvent` do Compiler | `CompileSuccess` / `CompileError` no build | build-time | `docs/reference__react-compiler__logger.md:24-45` |
| T07 | `onError` do SSR | erro de render no servidor | por request | `docs/reference__react-dom__server__renderToPipeableStream.md:63` |
| T08 | `onBrowserBailout` | componente marcado `browser()` no SSR | por ocorrência | `docs/reference__react-dom__server__renderToPipeableStream.md:62` |

Os campos de `onRender` estão verbatim em `samples/profiler-onrender-params.md`.

## `actualDuration` contra `baseDuration`

O par responde “a memoização está funcionando?”: `baseDuration` soma a última duração de cada
componente da subárvore (pior caso, sem memo), `actualDuration` é o que realmente foi gasto no commit
(`docs/reference__react__Profiler.md:58-59`). A leitura correta é a **razão**, não o número absoluto:

derived: cálculo de razão sobre os campos de `onRender`
```jsx
const onRender = (id, phase, actualDuration, baseDuration, startTime, commitTime) => {
  // derived: taxa de reuso do commit; 1.0 = nenhum trabalho evitado
  const reuse = baseDuration === 0 ? 1 : actualDuration / baseDuration;
  reporter.metric("react.render", { id, phase, reuse, actualDuration, commitTime });
};

<Profiler id="Editor" onRender={onRender}>
  <Editor />
</Profiler>
```

`<Profiler>` está desligado em produção por padrão; para medir lá é preciso um build com profiling
habilitado (`docs/reference__react__Profiler.md:38-40`). Em produção o histograma por commit é mais barato e
mais estável que amostrar render individual.

## Correlação: o que falta e como compensar

React não gera trace id nem span. Três campos resolvem quase tudo em produção e precisam ser passados
de fora:

| Campo | Origem | Por que |
|---|---|---|
| `traceId` | seu request/handler | correlaciona erro de render com a request que o produziu |
| `route` + `component` | router/`Profiler id` | agrupa ruído por superfície |
| `build` (sha) | CI | separa regressão de ruído entre deploys |

O erro já traz `componentStack` nos três callbacks (`docs/reference__react-dom__client__createRoot.md:48-50`);
em desenvolvimento `captureOwnerStack()` devolve a owner stack — quem **criou** o elemento — e é
diferente da component stack, que mostra onde falhou (`docs/reference__react__captureOwnerStack.md:49-56`).
Em produção ele retorna sempre `null` (`docs/reference__react__captureOwnerStack.md:45`).

## OpenTelemetry: mapeamento mínimo

| Sinal React | Span/atributo OTel sugerido | Quando |
|---|---|---|
| erro em boundary | evento `exception` em span atual + `react.component_stack` | `onCaughtError` |
| erro sem boundary | span de erro + status `ERROR` | `onUncaughtError` |
| commit lento | histograma `react.commit.duration` com `react.profiler_id`, `react.phase` | `onRender` |
| erro SSR | span `http.server` com `react.ssr.error` | `onError` |

Não se instrumenta render individual: o volume domina e o sinal não diferencia causa de sintoma.
Um histograma por commit e um evento por erro cobrem o diagnóstico.

derived: reporter único ligado aos três callbacks do root (`docs/reference__react-dom__client__createRoot.md:358-382`)
```js
// root.tsx — reporter único, sem duplicar o que o boundary já reporta
createRoot(el, {
  onCaughtError: (error, info) => otel.recordException(error, { componentStack: info.componentStack }),
  onUncaughtError: (error, info) => otel.recordFatal(error, { componentStack: info.componentStack }),
  onRecoverableError: (error, info) => otel.recordWarning(error, { cause: error.cause }),
});
```

## Log em desenvolvimento

StrictMode re-renderiza e reexecuta efeitos de propósito para expor impureza
(`docs/reference__react__StrictMode.md:45-47`); então um `console.log` no corpo do componente aparece
duas vezes e um efeito dispara duas vezes. Isso não é bug de logging, é o teste. Em produção os
efeitos rodam uma vez por commit real.

## Sources

- https://react.dev/reference/react/Profiler
- https://react.dev/reference/react-dom/client/createRoot#error-logging-in-production
- https://react.dev/reference/dev-tools/react-performance-tracks
- https://react.dev/reference/react/useDebugValue
- https://react.dev/reference/react/captureOwnerStack
- https://react.dev/reference/react-compiler/logger
- https://react.dev/reference/react/StrictMode
