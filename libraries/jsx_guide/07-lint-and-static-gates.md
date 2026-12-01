# 07 - Lint e gates estáticos

O `eslint-plugin-react-hooks` 7.1.1 deixou de ser só duas regras: ele carrega a validação das Rules of
React que o React Compiler usa, mesmo sem o compiler instalado (`docs/blog/blog__2025__10__07__react-compiler-1.md:96-98`).
O preset `recommended` traz 17 regras e é o gate mais barato que existe contra impureza, ref em
render e `setState` em efeito (`docs/reference__eslint-plugin-react-hooks.md:20-40`).

## O conjunto `recommended`

| Regra | Defeito que pega | Evidência |
|---|---|---|
| `exhaustive-deps` | dependência faltando/sobrando | `docs/reference__eslint-plugin-react-hooks.md:24` |
| `rules-of-hooks` | hook condicional/em loop | `docs/reference__eslint-plugin-react-hooks.md:25` |
| `component-hook-factories` | componente/hook criado por HOF | `:26` |
| `config` | configuração inválida do compiler | `:27` |
| `error-boundaries` | `try/catch` no lugar de boundary | `:28` |
| `gating` | modo de gating inconsistente | `:29` |
| `globals` | mutação de global em render | `:30` |
| `immutability` | mutação de prop/state | `:31` |
| `incompatible-library` | lib que quebra memoização | `:32` |
| `preserve-manual-memoization` | memo manual anulado | `:33` |
| `purity` | função impura em render | `:34` |
| `refs` | leitura/escrita de ref em render | `:35` |
| `set-state-in-effect` | `setState` síncrono em efeito | `:36` |
| `set-state-in-render` | `setState` em render | `:37` |
| `static-components` | componente recriado a cada render | `:38` |
| `unsupported-syntax` | sintaxe que o compiler não suporta | `:39` |
| `use-memo` | `useMemo` sem retorno | `:40` |

`eslint-plugin-react` (regras de JSX como `jsx-key`, `no-unknown-property`, `no-danger`) é um pacote
**separado** e não está no corpus fixado deste guia — marcado `unverified` na cobertura; verifique no
seu projeto com `npx eslint --print-config`.

## Configuração flat

`docs/blog/blog__2025__10__07__react-compiler-1.md:117-125`
```js
// eslint.config.js (Flat Config)
import reactHooks from 'eslint-plugin-react-hooks';
import { defineConfig } from 'eslint/config';

export default defineConfig([
  reactHooks.configs.flat.recommended,
]);
```

Com TypeScript, o mesmo arquivo recebe o preset do `typescript-eslint` antes:

derived: exemplo escrito para este capítulo (não copiado de fonte)
```js
// eslint.config.js — derived: ordem recomendada
import tseslint from "typescript-eslint";
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig } from "eslint/config";

export default defineConfig([
  tseslint.configs.strictTypeChecked,
  reactHooks.configs.flat.recommended,
  {
    rules: {
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/no-floating-promises": "error",
    },
  },
]);
```

Type-aware lint (`strictTypeChecked`) exige `parserOptions.projectService`; sem ele, regras que
dependem de tipo são silenciosamente desligadas — o pior modo de falha.

## Ordem dos gates no CI

| Ordem | Comando | Falha por |
|---|---|---|
| 1 | `tsc --noEmit` | tipo errado, prop inexistente, JSX sem tipo |
| 2 | `eslint . --max-warnings=0` | impureza, hook mal usado, memo anulado |
| 3 | `vitest run` / `jest` | comportamento |
| 4 | build | bundle, import de servidor no cliente |

Typecheck antes de lint porque erro de tipo é mais barato de corrigir e evita ruído no lint. Lint
antes de teste porque um `setState` em render produz teste intermitente.

## O que o lint não pega

| Classe | Exemplo | Gate que cobre |
|---|---|---|
| key instável | `key={index}` em lista reordenável | revisão + teste de reordenação |
| bundle grande | import pesado em `'use client'` | análise de bundle |
| acessibilidade | `div` clicável sem role | `eslint-plugin-jsx-a11y` |
| atributo DOM errado | `classname` | aviso de dev do React |
| XSS em `__html` | `dangerouslySetInnerHTML` sem sanitizar | revisão + cap. 11 |

## Supressão disciplinada

`eslint-disable-next-line` precisa de justificativa no mesmo bloco e de um teste que cubra o caso.
Suprimir `exhaustive-deps` é o mais comum e quase sempre esconde uma dependência instável: estabilize
com `useEffectEvent` ou mova o valor para dentro do efeito, em vez de desligar a regra.

## Sources

- https://react.dev/reference/eslint-plugin-react-hooks
- https://react.dev/reference/eslint-plugin-react-hooks/lints/rules-of-hooks
- https://react.dev/reference/eslint-plugin-react-hooks/lints/exhaustive-deps
- https://react.dev/blog/2025/10/07/react-compiler-1
- https://typescript-eslint.io/getting-started/typed-linting
- https://eslint.org/docs/latest/use/configure/configuration-files
