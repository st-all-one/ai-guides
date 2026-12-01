# 09 - Erros e recuperação

No React 19, um erro de render não é uma exceção que você captura no lugar: ele sobe pela árvore
até o boundary mais próximo, e o root decide o que fazer com os que ninguém pegou. A política é
**dois níveis** — boundary para UI, root callback para observabilidade — e `try/catch` em volta de
JSX não faz parte dela (`docs/reference__eslint-plugin-react-hooks__lints__error-boundaries.md:9-12`).

## Onde cada erro aparece

| id | Situação | Quem recebe | Payload | Evidência |
|---|---|---|---|---|
| E01 | erro em render pego por Error Boundary | `onCaughtError` no root | `(error, {componentStack})` | `docs/reference__react-dom__client__createRoot.md:48` |
| E02 | erro em render sem boundary | `onUncaughtError` | `(error, {componentStack})`; nenhum boundary trata | `docs/reference__react-dom__client__createRoot.md:49` |
| E03 | erro que React recupera sozinho (ex.: hydration/`Suspense` retry) | `onRecoverableError` | `(error, {componentStack})`, com `error.cause` quando existir | `docs/reference__react-dom__client__createRoot.md:50` |
| E04 | erro do shell no SSR | `onShellError` no `renderToPipeableStream` | `error`; nenhum byte emitido | `docs/reference__react-dom__server__renderToPipeableStream.md:66` |
| E05 | erro dentro de boundary no SSR | `onError`, segue streamando e recupera no cliente | `error`; o cliente dispara `onRecoverableError` | `docs/reference__react-dom__server__renderToPipeableStream.md:63-64`, `docs/reference__react-dom__server__renderToPipeableStream.md:467` |
| E06 | `browser()` bailout no SSR | `onBrowserBailout` | `error` com `error.cause` e `componentStack` | `docs/reference__react-dom__server__renderToPipeableStream.md:62` |

Os três callbacks do root vieram na 19 justamente porque antes um erro pego gerava três linhas no
console para o mesmo evento (`docs/blog/blog__2024__12__05__react-19.md:729-733`, `:787-791`).

Os três callbacks do root aparecem verbatim em `samples/root-error-options.md`.

## Boundary: o único catch que funciona

Um boundary é uma classe com `static getDerivedStateFromError` (troca o estado para renderizar o
fallback) e `componentDidCatch` (reporta). Não existe equivalente em função; a documentação manda
escrever uma classe e reutilizá-la (`docs/reference__react__Component.md:207-231`).

O contrato mínimo é curto: `getDerivedStateFromError` devolve o próximo estado e `componentDidCatch`
recebe `(error, info)` para reportar (`docs/reference__react__Component.md:205-209`, `:931-935`).

derived: boundary mínimo reutilizável
```jsx
class Boundary extends React.Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(error, info) { reporter.error(error, { stack: info.componentStack }); }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}
```

Duas propriedades operacionais: em desenvolvimento o erro ainda borbulha até `window`, então um
`window.onerror` global intercepta o que o `componentDidCatch` já viu; em produção isso não
acontece (`docs/reference__react__Component.md:227`). O fallback precisa ser local e idempotente —
o React tenta recriar a subárvore do zero com o boundary.

| Decisão | Escolha | Porquê |
|---|---|---|
| Escopo do boundary | por rota/seção, não um no root | o boundary do root apaga a página inteira |
| Retry | mudar a `key` do boundary | remonta a subárvore e reexecuta loaders/efeitos |
| Reportar | `componentDidCatch` apenas para enriquecer com contexto local | o root callback já recebe tudo; duplicar gera eventos repetidos |
| `try/catch` em volta de JSX | proibido | não captura erro de render, só erro síncrono do seu código |

## Hydration: mismatch é bug, não aviso

`hydrateRoot` exige conteúdo idêntico ao do servidor e trata divergência como bug; em dev ele avisa,
mas não garante patch de atributos (`docs/reference__react-dom__client__hydrateRoot.md:57-58`). A
saída cirúrgica é `suppressHydrationWarning` em **um** elemento e **um** nível de profundidade, para
casos como timestamp, e não para esconder dados divergentes — o React não tenta corrigir texto
divergente (`docs/reference__react-dom__client__hydrateRoot.md:274`).

derived: exemplo mínimo de uso aceitável de `suppressHydrationWarning`
```jsx
// Único uso aceitável: valor que não pode coincidir entre servidor e cliente
<time suppressHydrationWarning dateTime={iso}>{new Date(iso).toLocaleString()}</time>
```

A 19 melhorou a mensagem mostrando o diff servidor/cliente em vez de várias linhas repetidas
(`docs/blog/blog__2024__12__05__react-19.md:417-425`).

## Falhas de dados não são falhas de render

Um `fetch` que retorna 500 não lança em render: vira estado (`Result`/union) e o componente renderiza
o ramo de erro. Só lance quando a árvore não tem como continuar — e então deixe o boundary tratar.
Na fronteira de Server Functions, argumentos são “fully client-controlled” e precisam de validação
e autorização antes de mutar (`docs/reference__rsc__use-server.md:50-54`).

## Checklist de política

| Gate | Verificação |
|---|---|
| Todo root tem os três callbacks e eles chamam um reporter único | `docs/reference__react-dom__client__createRoot.md:358-382` |
| Todo segmento de UI tem boundary com fallback útil e ação de retry | `docs/reference__react__Component.md:207-231` |
| `onError` do SSR sempre chama `console.error` além do reporter | `docs/reference__react-dom__server__renderToPipeableStream.md:366` |
| `onShellError` devolve HTML estático que não depende de SSR | `docs/reference__react-dom__server__renderToPipeableStream.md:387-401` |
| Nenhum `try/catch` em volta de JSX | `docs/reference__eslint-plugin-react-hooks__lints__error-boundaries.md:9-12` |
| `suppressHydrationWarning` aparece no máximo onde é inevitável | `docs/reference__react-dom__client__hydrateRoot.md:274` |

## Sources

- https://react.dev/reference/react-dom/client/createRoot#error-logging-in-production
- https://react.dev/reference/react-dom/client/hydrateRoot
- https://react.dev/reference/react/Component#catching-rendering-errors-with-an-error-boundary
- https://react.dev/reference/react-dom/server/renderToPipeableStream
- https://react.dev/reference/eslint-plugin-react-hooks/lints/error-boundaries
- https://react.dev/blog/2024/12/05/react-19#better-error-reporting
- https://react.dev/reference/rsc/use-server#security-considerations
