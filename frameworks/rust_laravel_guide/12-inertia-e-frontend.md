# 12 - Inertia e frontend

`rust-laravel` (Laravel for Rust) v0.3.0 habilita Inertia por padrão; aplicativos novos já vêm com React, TypeScript, Tailwind e Vite Plus e com o middleware registrado (`samples/doc-inertia.md:72`). O guia local cobre a integração servidor↔cliente e delega layouts persistentes, visitas manuais e adaptadores Vue/Svelte à documentação externa (`samples/doc-inertia.md:74`). Edição beta: APIs podem mudar antes de 1.0 (`samples/doc-installation.md:18`); a workspace fixa `0.3.0`, edition 2024 e Rust 1.99 (`samples/doc-Cargo.toml:218`).

| Superfície | Fato documentado | Evidência |
|---|
| Fluxo | SPA sem API separada: handler entrega componente + props. | `samples/doc-inertia.md:39` |
| Backend | `inertia::render("Users/Show", props!{user})`. | `samples/doc-inertia.md:177` |
| Frontend | Componente em `resources/js/pages/Users/Show.tsx`. | `samples/doc-inertia.md:182` |
| Middleware | Registrado no grupo `web`. | `samples/doc-inertia.md:105` |
| Fora do `web` | `inertia::render` retorna erro do servidor. | `samples/doc-inertia.md:113` |
| Escopo não coberto | Vue/Svelte, layouts, visitas manuais. | `samples/doc-inertia.md:74` |

`samples/doc-inertia.md:177`
```rust
pub async fn show(user: User) -> Page {
    inertia::render("Users/Show", props! { user })
}
```

## 1. Middleware e dados compartilhados

O trait tem defaults; o scaffold compartilha `config().app.name` e usa `Error` para erros (`samples/doc-inertia.md:80`, `samples/doc-inertia.md:88`). `share` roda antes do handler, pode consultar DB com `?`, e deve ser enxuta porque toda resposta a carrega (`samples/doc-inertia.md:365`). Usuários guest recebem `null` (`samples/doc-inertia.md:367`); por isso login/logout devem redirecionar (`samples/doc-inertia.md:401`). Props caras ou mutáveis usam `inertia::lazy` com `Session` clonada na closure (`samples/doc-inertia.md:387`, `samples/doc-inertia.md:389`).

| Método | Efeito | Evidência |
|---|
| `share` | Props globais; `Result`, assíncrono. | `samples/doc-inertia.md:365` |
| `error_page` | Nome do componente de erro. | `samples/doc-inertia.md:95` |
| `root_view` | Troca template raiz com `page.view(...)`. | `samples/doc-inertia.md:154`, `samples/doc-inertia.md:160` |
| `version` | Override do hash do manifest Vite. | `samples/doc-inertia.md:938` |
| `configure` | `encrypt_history(true)`. | `samples/doc-inertia.md:916` |

## 2. Root view, entrypoints e build

Root view padrão: `resources/views/app.html`; visitas seguintes trazem JSON (`samples/doc-inertia.md:118`). O documento padrão inclui `vite_react_refresh()`, os entrypoints, `inertia_head` e `{{ inertia }}` (`samples/doc-inertia.md:120`). Cada entrypoint precisa constar em `input` no `vite.config.ts`; o scaffold lista `resources/js/app.tsx` (que importa `resources/css/app.css`) e exige `vite_react_refresh()` antes de `vite(...)` (`samples/doc-templates.md:491`). `with_view_data` envia dados só à root view (`samples/doc-inertia.md:143`, `samples/doc-inertia.md:145`). Fora de debug, root view e manifest são cacheados no startup (`samples/doc-inertia.md:149`).

| Helper da root view | Papel | Evidência |
|---|
| `{{ inertia }}` | Montagem da página. | `samples/doc-inertia.md:135` |
| `{{ inertia_head }}` | Metadados de `<head>`. | `samples/doc-inertia.md:138` |
| `{{ vite(...) }}` | Tags de assets. | `samples/doc-inertia.md:140` |
| `{{ page }}` | `component`, `props`, `url`, `version`. | `samples/doc-inertia.md:139` |
| `laravel dev` | Servidor + worker + Vite Plus. | `samples/doc-installation.md:120` |

## 3. Props e contrato React

`props!` aceita variáveis locais por nome e pares `name => value`; nomes mantêm a casing exata e o par faz ownership (`samples/doc-inertia.md:189`). Ramos condicionais omitem props — não enviam `null` (`samples/doc-inertia.md:202`, `samples/doc-inertia.md:214`); `inertia::null()` uniformiza tipos (`samples/doc-inertia.md:216`). Structs `Serialize` são alternativa tipada (`samples/doc-inertia.md:226`). Toda prop é visível no navegador: use `#[serde(skip)]` em campos privados; `PasswordHash`/`RememberToken` não serializam (`samples/doc-inertia.md:238`).

| Helper | Comportamento | Evidência |
|---|
| `defer` | Buscado após mount; `async move` obrigatório. | `samples/doc-inertia.md:243` |
| `optional` | Par de `<WhenVisible>`. | `samples/doc-inertia.md:299` |
| `lazy`/`always`/`merge`/`once`/`scroll_with` | Eval e atualização controlados. | `samples/doc-inertia.md:347` |
| `.group`/`.rescue` | Paralelismo e isolamento de falha. | `samples/doc-inertia.md:272` |
| `.when`/`or_abort` | Modificadores condicionais e erros. | `samples/doc-inertia.md:332` |

O componente React tipa suas props (`samples/doc-inertia.md:55`). Callbacks rodam depois do handler, então capturam valores owned (`samples/doc-inertia.md:262`).

## 4. Links, prefetch e navegação

`<Link>` substitui `<a>` para visitas SPA; métodos não-GET exigem `as="button"` (`samples/doc-inertia.md:406`, `samples/doc-inertia.md:411`, `samples/doc-inertia.md:424`). `prefetch` usa hover > 75 ms; `prefetch="mount"` e `cacheFor="1m"` antecipam e controlam TTL (`samples/doc-inertia.md:429`). `request.prefetch()` no handler evita efeitos colaterais em visitas que não viram clique (`samples/doc-inertia.md:447`).

| Padrão | Resultado | Evidência |
|---|
| `<Link href>` | Navegação sem reload. | `samples/doc-inertia.md:411` |
| `method="post" as="button"` | Semântica de ação mutante. | `samples/doc-inertia.md:424` |
| `prefetch` | Hover 75 ms + cache curto. | `samples/doc-inertia.md:429` |
| `prefetch="mount"` | Prefetch ao montar. | `samples/doc-inertia.md:439` |

## 5. Formulários, validação e flash

`<Form>` expõe `errors`/`processing`; `useForm` dá controle programático (`samples/doc-inertia.md:454`, `samples/doc-inertia.md:484`). No servidor, `Valid<T>` valida e redireciona de volta preenchendo `errors` (`samples/doc-inertia.md:527`); `invalid!` cobre erros de negócio (`samples/doc-inertia.md:564`). `inertia::flash` entrega dados no campo `flash` da página, não nas props, evitando reaparecer ao voltar (`samples/doc-inertia.md:575`); o layout lê `usePage().flash` com valores `unknown` (`samples/doc-inertia.md:608`, `samples/doc-inertia.md:617`). `inertia::location` força reload/redirect externo (`samples/doc-inertia.md:629`).

| Peça | Contrato | Evidência |
|---|
| `<Form>` / `useForm` | `errors`, `processing`, `setData`. | `samples/doc-inertia.md:459` |
| `Valid<T>` | 302 de volta + erros e old input. | `samples/doc-inertia.md:527` |
| `invalid!` | Erro por campo fora das regras. | `samples/doc-inertia.md:564` |
| `flash` | Toast por página; não em props. | `samples/doc-inertia.md:575` |

**Recomendação de UX (não documentada pelo framework):** o `<Form>` do exemplo usa `placeholder` e `errors.title` (`samples/doc-inertia.md:459`), mas não associa `<label for>`/`<aria-describedby>`, não marca `aria-invalid` e não move foco. O guia `forms` do modern-web-guidance determina “DO move focus to the first invalid field (or an error summary) when a form submission fails validation”; `accessible-error-announcement` orienta “Set `aria-invalid=\"false\"` until `:user-invalid` matches”; `forms` acrescenta “DO announce AJAX submission results via `role=\"status\"` or `aria-live`” — o exemplo `role="status"` para toast já existe em `samples/doc-inertia.md:617`. CSRF é automático no cliente Inertia via cookie `XSRF-TOKEN` → `X-XSRF-TOKEN` (`samples/doc-csrf.md:60`); `fetch` direto deve reler `<meta name="csrf-token">` a cada chamada (`samples/doc-csrf.md:65`, `samples/doc-csrf.md:73`).

## 6. Polling, live props e broadcasts

`usePoll(ms)` recarrega e para no unmount (`samples/doc-inertia.md:644`); com `{ only }` recarrega props específicas e expõe `start`/`stop` (`samples/doc-inertia.md:661`). Live props exigem cliente Inertia ≥ 3.11 e `live: echo()` em `createInertiaApp` (`samples/doc-inertia.md:708`); `on_channel` e `.throttle(5.seconds())` refinam canal e frequência (`samples/doc-inertia.md:732`, `samples/doc-inertia.md:751`). `broadcast_props` entrega valores no payload sem HTTP extra (`samples/doc-inertia.md:757`), mas o próprio guia alerta: todos os assinantes recebem o mesmo payload (`samples/doc-inertia.md:779`). `inertia::on` não dispara eventos (`samples/doc-inertia.md:684`), e `merge` não pode ser live (`samples/doc-inertia.md:712`).

| Recurso | Uso | Evidência |
|---|
| `usePoll(5000)` | Reload periódico. | `samples/doc-inertia.md:644` |
| `usePoll(...,{only},...)` | Reload parcial e controle manual. | `samples/doc-inertia.md:661` |
| `.live(on(&event))` | Refresh por evento broadcast. | `samples/doc-inertia.md:684` |
| `echo()` | Transport Reverb no cliente. | `samples/doc-inertia.md:708` |
| `broadcast_props` | Valores embutidos no broadcast. | `samples/doc-inertia.md:758` |

Recomendação `motion`: animações de indicadores de carregamento devem entrar em `@media (prefers-reduced-motion: no-preference)`, sem `animation-duration: 0.01ms` global; o framework não documenta token de movimento.

## 7. Erros, páginas expiradas e histórico

`error_page()` usa `Error` com prop `error` (status/message); shared props podem faltar (`samples/doc-inertia.md:795`). Renderers por tipo usam `request.inertia()?`, que é `None` fora do middleware (`samples/doc-inertia.md:814`). Para CSRF expirado, o renderer de `TokenMismatch` verifica `X-Inertia` e devolve `303` — necessário porque `HandleInertiaRequests` ainda não rodou (`samples/doc-inertia.md:855`); alternativa client-side via `router.on("httpException")` (`samples/doc-inertia.md:895`). `encrypt_history(true)` + `clear_history()` no logout impedem que o botão Voltar revele dados privados; Web Crypto exige HTTPS/localhost (`samples/doc-inertia.md:911`).

| Caso | Solução documentada | Evidência |
|---|
| Erro HTTP | Componente `Error`. | `samples/doc-inertia.md:795` |
| Erro tipado | `render` com status via `request.inertia()`. | `samples/doc-inertia.md:814` |
| Token expirado | Redirect `303` com `status` em flash. | `samples/doc-inertia.md:855` |
| Histórico | `encrypt_history` + `clear_history`. | `samples/doc-inertia.md:911` |
| Fallback de rota | `route.fallback(|| abort(404))`. | `samples/doc-inertia.md:809` |

## 8. SSR, versionamento e DevTools

SSR é opt-in: `INERTIA_SSR=true` (`samples/doc-inertia.md:953`). Em dev, Vite renderiza sob demanda; em produção, `npm run build:ssr` e `node bootstrap/ssr/app.js` (`samples/doc-inertia.md:33`). Falha do SSR cai para CSR (`samples/doc-inertia.md:963`); Cloud pode gerenciar o servidor SSR (`samples/doc-inertia.md:965`). Asset version usa hash do manifest Vite, substituível em `version()` (`samples/doc-inertia.md:936`). DevTools exigem `INERTIA_DEVTOOLS_ENABLED=true`, `APP_ENV=local` e loopback (`samples/doc-inertia.md:971`). **Não verificado:** SSG e `head.md`/`images.md` isolados (fora do corpus copiado).

| Tema | Estado | Evidência |
|---|
| SSR | Opt-in e fallback automático. | `samples/doc-inertia.md:953` |
| Build SSR | `npm run build:ssr`. | `samples/doc-deployment.md:33` |
| Versão de assets | Hash do manifest Vite. | `samples/doc-inertia.md:936` |
| DevTools | Loopback + env local. | `samples/doc-inertia.md:971` |
| SSG | `não verificado`. | — |

## 9. CSP, SRI e metadados

Middleware de CSP gera nonce por requisição (`str::random(32)`), registra `view::use_csp_nonce` e replica o valor no header; `vite(...)` e `vite_react_refresh()` estampam `nonce`, e inline scripts usam `csp_nonce()` (`samples/doc-templates.md:498`). `vite-plugin-manifest-sri` adiciona `integrity` aos tags após build; em dev, `integrity` é omitido (`samples/doc-templates.md:532`). `head()` no servidor renderiza title/description/canonical em views (`samples/doc-templates.md:587`); em Inertia, `inertia_head` faz esse papel (`samples/doc-inertia.md:138`, `samples/doc-testing.md:714`).

| Mecanismo | Documentado no framework | Recomendação complementar |
|---|
| Nonce CSP | `use_csp_nonce` + header. | `security`: `script-src 'nonce-{RANDOM}' 'strict-dynamic' 'report-sample'`; não estampar nonce por regex no HTML renderizado. |
| SRI | Manifest via `vite-plugin-manifest-sri`. | `secure-external-subresources`: `sha384` + `crossorigin="anonymous"` para terceiros; SRI só em assets imutáveis. |
| Imagens | Sem helper documentado. | `optimize-image-priority`: `fetchpriority="high"` na LCP, nunca `loading="lazy"` nela; abaixo da dobra, `lazy` sem `fetchpriority="low"`. |
| Contraste | Sem tokens documentados. | WCAG 2.2 AA: 4.5:1 para texto, 3:1 para componentes; não usar cor como único sinal. |

| Contrato de UX | Orientação | Natureza |
|---|
| Foco/erro | Mover foco ao 1.º inválido ou resumo; `aria-describedby`/`aria-invalid`. | Recomendação (`forms`, `accessible-error-announcement`). |
| Anúncio | `role="status"` no toast (`samples/doc-inertia.md:617`). | Exemplo do guia + recomendação (`forms`). |
| Teclado/contraste | `:focus-visible` visível; 4.5:1 texto, 3:1 UI; nunca cor sozinha. | Recomendação WCAG 2.2 AA, não documentada no corpus. |
| Movimento | `@media (prefers-reduced-motion: no-preference)` para animações. | Recomendação (`motion`). |

Recomendações acima não são comportamento do `rust-laravel`. Links: [arquitetura](02-arquitetura-e-ciclo-de-vida.md), [templates](11-templates-e-ui.md), [testes](14-testes-e-qualidade.md), [deploy](15-deploy-e-operacao.md).

## Resumo de Pontos-Chave

- Inertia v3 vem habilitado; React + TS + Tailwind + Vite Plus no scaffold (`samples/doc-inertia.md:72`).
- `HandleInertiaRequests` só funciona no grupo `web`; fora dele `inertia::render` falha (`samples/doc-inertia.md:113`).
- Props são públicas: `props!`/`Serialize` e helpers `defer`/`lazy`/`merge`/`once` definem o contrato (`samples/doc-inertia.md:238`, `samples/doc-inertia.md:347`).
- `<Form>` recebe erros do `Valid<T>`; foco, `aria-invalid` e live region são obrigações de UX do componente (`samples/doc-inertia.md:459`).
- SSR é opt-in com fallback para CSR; SSG não foi verificado (`samples/doc-inertia.md:953`).
- CSP nonce e SRI estão integrados ao `vite(...)`; reforços de `security`/`secure-external-subresources` são recomendações (`samples/doc-templates.md:498`).
- v0.3.0 é beta: APIs podem mudar antes de 1.0 (`samples/doc-installation.md:18`).
