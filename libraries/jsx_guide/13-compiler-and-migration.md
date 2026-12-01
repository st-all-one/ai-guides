# 13 - React Compiler e migração

O React Compiler 1.0 é um passo de build que memoiza automaticamente o que antes você escrevia à mão:
`useMemo`, `useCallback` e `React.memo` no caso comum (`docs/learn__react-compiler__introduction.md:19-21`).
Ele não muda a semântica do JSX: muda o código gerado em volta dele, e **pula** funções que violam as
Rules of React em vez de compilá-las de forma insegura.

## O que muda no seu código

| Antes | Depois do compiler | Observação |
|---|---|---|
| `useMemo` para cálculo derivado | memoizado pelo compiler | mantenha se a identidade for observável por lib externa |
| `useCallback` para handler passado a filho | memoizado pelo compiler | idem |
| `memo(Component)` para evitar re-render | memoização automática | `memo` continua válido, só redundante |
| `useMemo` como garantia de correção | nunca foi garantia | memoização é otimização (`docs/reference__react__memo.md:29`) |

O ganho reportado em produção pela equipe é de até 12% em carregamento inicial e navegação, com
interações específicas mais de 2,5× mais rápidas (`docs/blog/blog__2025__10__07__react-compiler-1.md:89-91`).

## Configuração

| Opção | Valores | Padrão | Efeito | Evidência |
|---|---|---|---|---|
| `compilationMode` | `infer` \| `syntax` \| `annotation` \| `all` | `infer` | seleciona o que compilar | `docs/reference__react-compiler__compilationMode.md:30-45` |
| `panicThreshold` | `none` \| `critical_errors` \| `all_errors` | `none` | falha ou pula no build | `docs/reference__react-compiler__panicThreshold.md:30-45` |
| `target` | `'17'` \| `'18'` \| `'19'` | `'19'` | versão de saída | `docs/reference__react-compiler__target.md:30-38` |
| `gating` | `{source, importSpecifierName}` | `null` | feature flag em runtime | `docs/reference__react-compiler__gating.md:26-37` |
| `logger` | `{logEvent}` | `null` | telemetria de build | `docs/reference__react-compiler__logger.md:24-45` |

Produção usa `panicThreshold: "none"`: componente problemático é pulado, o build continua
(`docs/reference__react-compiler__panicThreshold.md:39-47`). `"all_errors"` transforma qualquer
diagnóstico em falha de build e só faz sentido em CI de biblioteca.

## Diretivas

| Diretiva | Escopo | Uso |
|---|---|---|
| `"use memo"` | função | opt-in explícito em `annotation` |
| `"use no memo"` | função | excluir da compilação (escape hatch) |

Em `annotation`, só funções com `"use memo"` são compiladas; em `infer` (padrão), o compiler detecta
componentes PascalCase e hooks `use*` e a diretiva é desnecessária
(`docs/reference__react-compiler__directives__use-memo.md:14`).

derived: exemplo escrito para este capítulo (não copiado de fonte)
```jsx
function Chart({ data }) {
  "use no memo"; // lib externa muta o objeto; compiler não pode assumir imutabilidade
  return <Canvas data={data} />;
}
```

## Adoção incremental

Três caminhos, todos válidos e combináveis (`docs/learn__react-compiler__incremental-adoption.md:32-38`):

| Caminho | Como | Bom para |
|---|---|---|
| Babel `overrides` | aplicar plugin por diretório | migrar por área |
| `"use memo"` | opt-in por função | código legado sensível |
| `gating` | flag de runtime | A/B e rollout gradual |

derived: exemplo escrito para este capítulo (não copiado de fonte)
```js
// babel.config.js — derived: aplica o compiler só em src/features
module.exports = {
  plugins: [],
  overrides: [
    {
      test: "./src/features/**",
      plugins: [["babel-plugin-react-compiler", { panicThreshold: "none" }]],
    },
  ],
};
```

## Pré-requisitos reais

O compiler assume pureza: se o componente muta prop, escreve em módulo global ou lê `Date.now()` em
render, ele será pulado ou produzirá comportamento incorreto. A ordem correta é:

1. Ativar o lint `eslint-plugin-react-hooks@7` (sem o compiler) e zerar impurezas.
2. Rodar o build com o compiler em um diretório pequeno.
3. Medir com `<Profiler>`/Performance tracks antes e depois.
4. Expandir por diretório; manter `"use no memo"` só com justificativa escrita.

## O que remover na migração

| Item | Ação | Motivo |
|---|---|---|
| `forwardRef` desnecessário | remover, usar `ref` como prop (React 19) | `ref` já é prop |
| `propTypes` | remover | validação é typecheck + schema |
| `React.FC` com `children` implícito | tipar props explicitamente | `children` não é implícito |
| `defaultProps` em função | default em parâmetro | deprecado em função |
| `useMemo` de cálculo barato | remover | compiler cobre |
| `memo` sem medição | remover se o compiler cobre | menos código |

## Riscos

| Risco | Sinal | Mitigação |
|---|---|---|
| lib que muta argumentos | `incompatible-library` no lint | `"use no memo"` no wrapper |
| memoização muda identidade observada | teste que compara referência | teste de contrato, não de implementação |
| build lento | tempo de transform | medir por diretório |
| regressão sutil | comportamento diferente compilado/não compilado | `gating` para A/B |

## Sources

- https://react.dev/learn/react-compiler
- https://react.dev/learn/react-compiler/introduction
- https://react.dev/learn/react-compiler/incremental-adoption
- https://react.dev/reference/react-compiler/configuration
- https://react.dev/reference/react-compiler/compilationMode
- https://react.dev/reference/react-compiler/panicThreshold
- https://react.dev/blog/2025/10/07/react-compiler-1
