# 11 - Segurança

JSX não é um mecanismo de segurança, mas define os pontos onde dados viram DOM. A regra é estreita e
verificável: **texto interpolado é escapado; HTML passado a `dangerouslySetInnerHTML` não é**. Todo o
resto da política é fechar essa segunda porta e não abrir portas novas na fronteira servidor/cliente.

## Superfícies de injeção

| id | Superfície | Comportamento real | Ação |
|---|---|---|---|
| S01 | `{userInput}` como child | React renderiza como texto; tags viram texto | nenhuma além de escapar no servidor se você montar HTML manualmente |
| S02 | atributo JSX `title={x}` | atributo tratado como dado, não HTML | nenhuma |
| S03 | `dangerouslySetInnerHTML={{__html: s}}` | passa string direto ao `innerHTML` | sanitizar com política própria; risco de XSS explícito |
| S04 | `TrustedHTML` em `__html` | 19.3 não faz `'' + value`; o browser valida | exige CSP `require-trusted-types-for 'script'` |
| S05 | `<script>`/`<style>`/`<link>`/`<meta>` renderizados | React 19 hoista e controla esses recursos | preferir `preload`/`preinit` a tags soltas |
| S06 | props de Server Function | argumentos totalmente controlados pelo cliente | validar e autorizar no servidor |
| S07 | valor sensível passado a Client Component | serializa para o cliente | `taintUniqueValue` / `taintObjectReference` (experimental) |

`docs/reference__react-dom__components__common.md:934`
```
**This is dangerous. As with the underlying DOM [`innerHTML`](...) property, you must exercise extreme
caution! Unless the markup is coming from a completely trusted source, it is trivial to introduce an
[XSS](https://en.wikipedia.org/wiki/Cross-site_scripting) vulnerability this way.**
```

## `dangerouslySetInnerHTML`: uma política, não uma exceção

O nome é a política. Duas saídas legítimas e uma errada:

| Estratégia | Quando | Garantia |
|---|---|---|
| Não usar; modelar como JSX | sempre que possível | escaping automático de children |
| Sanitizar com allow-list (ex.: DOMPurify) e passar `__html` | HTML de terceiro confiável porém arbitrário | tags/atributos fora da lista removidos |
| `TrustedHTML` de uma policy CSP | site com Trusted Types enforce | browser rejeita string crua |
| “confio porque vem do backend” | nunca sozinho | backend comprometido = XSS |

A 19.3 mudou o encaminhamento para aceitar `TrustedHTML`: antes o `'' + value` destruía o objeto e o
browser recusava; agora o valor passa e a policy decide (`docs/blog/blog__2026__09__09__react-19-3.md:1831-1837`).

derived: contraste mínimo entre child escapado e sink explícito
```jsx
// Só isto é seguro por construção: texto, não HTML
<p>{untrusted}</p>

// Isto exige sanitização explícita antes do render
<div dangerouslySetInnerHTML={{ __html: sanitize(untrustedHtml) }} />
```

## Trusted Types + CSP

Habilitar `require-trusted-types-for 'script'` transforma S03 em erro de runtime — o objetivo. A
policy deve ser criada uma vez e usada em todo `__html`; sem ela, o React 19.3 falha onde antes
silenciosamente convertia (`docs/blog/blog__2026__09__09__react-19-3.md:1835-1837`).

derived: policy Trusted Types única, fora de qualquer componente
```js
// policy.js — o único lugar que produz TrustedHTML
const policy = trustedTypes.createPolicy("app-html", {
  createHTML: (s) => DOMPurify.sanitize(s, { USE_PROFILES: { html: true } }),
});
export const toTrusted = (s) => policy.createHTML(s);
```

## Fronteira servidor/cliente

`'use client'` marca o módulo e **todas as dependências transitivas** como código de cliente; um erro
comum é importar um módulo pesado/sensível num arquivo client e mandá-lo no bundle
(`docs/reference__rsc__use-client.md:15-20`). Server Functions são endpoints públicos: cada uma precisa
de autorização própria, independentemente do que a UI mostra (`docs/reference__rsc__use-server.md:50-54`).
Valores que não podem vazar usam taint — sabendo que clonar o objeto cria um novo não-tainted, então
taint é camada, não garantia (`docs/reference__react__experimental_taintObjectReference.md:68-72`).

| Gate de revisão | Verificação |
|---|---|
| Fronteira | todo `'use client'` tem motivo e não importa segredo |
| Sink | todo `dangerouslySetInnerHTML` aponta para função de sanitização testada |
| CSP | `require-trusted-types-for 'script'` habilitado em produção |
| Autorização | cada Server Function valida sessão e permissão |
| Vazamento | objetos de usuário jamais atravessam para client sem projeção explícita |

## CVEs em RSC: o que a 19.x corrigiu

Quem usa Server Components herda a superfície de ataque do runtime de RSC, não só do JSX. A
divulgação de dezembro de 2025 é o caso concreto:

| Data | ID | Severidade | Correção |
|---|---|---|---|
| 2025-12-03 | CVE-2025-55182 — RCE não autenticado em RSC | CVSS 10.0 | 19.0.1, 19.1.2, 19.2.1 |
| 2025-12-11 | CVE-2025-55184 / CVE-2025-67779 — loop infinito em endpoint de Server Function | CVSS 7.5 | patch de 11/12 incompleto |
| 2025-12-11 | CVE-2025-55183 — source code exposure em Server Function | CVSS 5.3 | mesmo patch |
| 2026-01-26 | CVE-2026-23864 — DoS adicional | CVSS 7.5 | 19.0.4, 19.1.5, 19.2.4 |

A linha do tempo importa para operação: o patch de dezembro foi **incompleto** e um segundo ciclo, em
janeiro, corrigiu o restante — 19.0.4, 19.1.5 e 19.2.4 são as versões seguras dessa linha
(`docs/blog/blog__2025__12__11__denial-of-service-and-source-code-exposure-in-react-server-components.md:119-124`). O
guia fixa 19.3.1, que já é posterior a todos esses patches.

Pacotes afetados incluem `react-server-dom-webpack`, `-parcel` e `-turbopack`; frameworks e bundlers
que dependiam deles (Next, React Router, Waku, `@parcel/rsc`, `@vitejs/plugin-rsc`, rwsdk) herdaram o
problema (`docs/blog/blog__2025__12__11__denial-of-service-and-source-code-exposure-in-react-server-components.md:77-81`).
Mitigações de hospedagem existiram, mas a orientação oficial é não depender delas
(`docs/blog/blog__2025__12__11__denial-of-service-and-source-code-exposure-in-react-server-components.md:85-87`).

Consequências operacionais:

| Prática | Porquê |
|---|---|
| pinar `react`/`react-dom`/`react-server-dom-*` e checar advisories no CI | versão flutuante é a causa raiz |
| React Native só precisa atualizar `react-server-dom-*` | evita mismatch de versão |
| não expor RSC sem autorização em cada Server Function | o RCE inicial foi não autenticado |
| CSP + Trusted Types | reduz o impacto de qualquer sink de HTML que sobreviva |

## Sources

- https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html
- https://react.dev/blog/2026/09/09/react-19-3#trusted-types-support
- https://react.dev/reference/rsc/use-client
- https://react.dev/reference/rsc/use-server#security-considerations
- https://react.dev/reference/react/experimental_taintObjectReference
- https://react.dev/reference/react/experimental_taintUniqueValue
- https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components
