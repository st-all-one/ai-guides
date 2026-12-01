# 16 - Cobertura e limites

A cobertura é medida por tópico, nunca como percentual global. Sete tópicos, 20 itens cada. Um item é
`documented` quando o guia o responde com uma citação `path:LINE` resolvida; é `unverified` quando só
um programa vivo, um build real ou um ambiente de usuário pode responder. Cobertura = `documented/20`,
com piso de 85% (17 itens). O verificador `verify.py` falha qualquer tópico abaixo do piso e qualquer
evidência que não resolva.

Escopo da métrica (**derived**): mede cobertura documental de um checklist curado, não validação de
runtime. Itens `unverified` contam como lacuna, não como sucesso.

## 1. Implementação

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| I01 | JSX é extensão sintática sem semântica própria | documented | `01-jsx-model-and-transform.md:3` |
| I02 | entradas do runtime `jsx`/`jsxs`/`jsxDEV` | documented | `01-jsx-model-and-transform.md:15` |
| I03 | `jsx` e `jsxs` idênticos em produção | documented | `01-jsx-model-and-transform.md:18` |
| I04 | children estático vira array + `jsxs` | documented | `01-jsx-model-and-transform.md:38` |
| I05 | `key` é sempre string no elemento | documented | `02-elements-props-children.md:41` |
| I06 | `key` via spread cai no `createElement` | documented | `02-elements-props-children.md:125` |
| I07 | `ref` deixou de ser campo do elemento na 19 | documented | `02-elements-props-children.md:49` |
| I08 | Fragment `<>` e quando usar | documented | `02-elements-props-children.md:91` |
| I09 | minúscula = tag nativa, maiúscula = componente | documented | `01-jsx-model-and-transform.md:102` |
| I10 | namespaced tag é erro por padrão | documented | `01-jsx-model-and-transform.md:105` |
| I11 | anotações `@jsxImportSource`/`@jsxRuntime` | documented | `01-jsx-model-and-transform.md:122` |
| I12 | entrypoints `react-server` do runtime | documented | `01-jsx-model-and-transform.md:131` |
| I13 | dev passa source/self ao `jsxDEV` | documented | `01-jsx-model-and-transform.md:33` |
| I14 | composição por `children` como slot | documented | `03-composition-patterns.md:9` |
| I15 | compound components | documented | `03-composition-patterns.md:47` |
| I16 | `key` para resetar estado | documented | `03-composition-patterns.md:102` |
| I17 | não definir componente dentro de componente | documented | `03-composition-patterns.md:120` |
| I18 | condicional sem `&&` com número | documented | `03-composition-patterns.md:141` |
| I19 | whitespace entre linhas em JSX | documented | `02-elements-props-children.md:138` |
| I20 | `dangerouslySetInnerHTML` é a única porta de HTML | documented | `02-elements-props-children.md:102` |

## 2. Tipagem

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| TY01 | `namespace JSX` é o contrato do compilador | documented | `05-strict-typing.md:3` |
| TY02 | `IntrinsicElements` tipa tags minúsculas | documented | `05-strict-typing.md:31` |
| TY03 | componente maiúsculo usa construtor JSX | documented | `05-strict-typing.md:26` |
| TY04 | `ElementChildrenAttribute` define `children` | documented | `05-strict-typing.md:28` |
| TY05 | `IntrinsicAttributes` cobre `key`/`ref` | documented | `05-strict-typing.md:30` |
| TY06 | `LibraryManagedAttributes` para memo/lazy | documented | `05-strict-typing.md:29` |
| TY07 | `ComponentProps<typeof X>` | documented | `05-strict-typing.md:74` |
| TY08 | `ComponentPropsWithoutRef<"button">` | documented | `05-strict-typing.md:75` |
| TY09 | children explícitos `ReactNode` vs `ReactElement` | documented | `05-strict-typing.md:88` |
| TY10 | render prop tipada como função | documented | `05-strict-typing.md:85` |
| TY11 | discriminated union por variante | documented | `05-strict-typing.md:91` |
| TY12 | componente genérico `<List<T>>` | documented | `05-strict-typing.md:116` |
| TY13 | modos `jsx` do TS | documented | `05-strict-typing.md:9` |
| TY14 | `jsxImportSource` e resolução de runtime | documented | `05-strict-typing.md:143` |
| TY15 | `JSX.Element` global vs `React.JSX.Element` | documented | `05-strict-typing.md:96` |
| TY16 | `noUncheckedIndexedAccess` em listas | documented | `05-strict-typing.md:163` |
| TY17 | proibir `any` na fronteira de props | documented | `05-strict-typing.md:5` |
| TY18 | `satisfies` para props literais | documented | `05-strict-typing.md:110` |
| TY19 | tipar ref com `useRef<HTMLDivElement>` | documented | `05-strict-typing.md:112` |
| TY20 | tipar callback de evento DOM | documented | `05-strict-typing.md:113` |

## 3. Validação

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| VA01 | React não valida props em runtime | documented | `06-runtime-validation.md:3` |
| VA02 | aviso de key só em dev | documented | `06-runtime-validation.md:20` |
| VA03 | atributo desconhecido gera sugestão | documented | `06-runtime-validation.md:5` |
| VA04 | schema na borda de rede, não no render | documented | `06-runtime-validation.md:39` |
| VA05 | narrowing com type guard | documented | `06-runtime-validation.md:80` |
| VA06 | Result tipado em vez de throw | documented | `06-runtime-validation.md:88` |
| VA07 | validar env no boot | documented | `06-runtime-validation.md:31` |
| VA08 | validar `localStorage` ao ler | documented | `06-runtime-validation.md:30` |
| VA09 | validar argumento de Server Function | documented | `06-runtime-validation.md:36` |
| VA10 | validar payload de formulário | documented | `06-runtime-validation.md:33` |
| VA11 | erro tipado sobe até o boundary | documented | `06-runtime-validation.md:97` |
| VA12 | não `JSON.parse` sem schema | documented | `06-runtime-validation.md:30` |
| VA13 | default seguro em prop opcional | documented | `06-runtime-validation.md:81` |
| VA14 | `suppressHydrationWarning` é escape hatch | documented | `06-runtime-validation.md:106` |
| VA15 | `suppressContentEditableWarning` só em editor | documented | `06-runtime-validation.md:107` |
| VA16 | validar URL antes de `href`/`src` | documented | `06-runtime-validation.md:32` |
| VA17 | não confiar em tipo do cliente | documented | `06-runtime-validation.md:75` |
| VA18 | teste de schema é teste de contrato | documented | `06-runtime-validation.md:85` |
| VA19 | limitar tamanho antes de parse | documented | `06-runtime-validation.md:85` |
| VA20 | schema de versão em dados persistidos | unverified | `06-runtime-validation.md` — exige programa/build real |

## 4. Lint

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| L01 | plugin hooks 7.1.1 traz regras do compiler | documented | `07-lint-and-static-gates.md:3` |
| L02 | `configs.flat.recommended` | documented | `07-lint-and-static-gates.md:34` |
| L03 | 17 regras no preset `recommended` | documented | `07-lint-and-static-gates.md:5` |
| L04 | `rules-of-hooks` | documented | `07-lint-and-static-gates.md:13` |
| L05 | `exhaustive-deps` | documented | `07-lint-and-static-gates.md:12` |
| L06 | `purity` detecta função impura | documented | `07-lint-and-static-gates.md:22` |
| L07 | `immutability` | documented | `07-lint-and-static-gates.md:19` |
| L08 | `set-state-in-render` | documented | `07-lint-and-static-gates.md:25` |
| L09 | `set-state-in-effect` | documented | `07-lint-and-static-gates.md:24` |
| L10 | `refs` durante render | documented | `07-lint-and-static-gates.md:23` |
| L11 | `static-components` | documented | `07-lint-and-static-gates.md:26` |
| L12 | `error-boundaries` | documented | `07-lint-and-static-gates.md:16` |
| L13 | `incompatible-library` | documented | `07-lint-and-static-gates.md:20` |
| L14 | `unsupported-syntax` | documented | `07-lint-and-static-gates.md:27` |
| L15 | `preserve-manual-memoization` | documented | `07-lint-and-static-gates.md:21` |
| L16 | `use-memo` | documented | `07-lint-and-static-gates.md:28` |
| L17 | `component-hook-factories` | documented | `07-lint-and-static-gates.md:14` |
| L18 | `globals` | documented | `07-lint-and-static-gates.md:18` |
| L19 | `gating` e `config` | documented | `07-lint-and-static-gates.md:17` |
| L20 | `eslint-plugin-react` (`jsx-key`, `no-unknown-property`) | unverified | `07-lint-and-static-gates.md` — exige programa/build real |

## 5. Performance

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| P01 | pai re-renderiza filho por padrão | documented | `08-performance.md:11` |
| P02 | `memo` compara com `Object.is` | documented | `08-performance.md:24` |
| P03 | `arePropsEqual` só quando necessário | documented | `08-performance.md:14` |
| P04 | identidade nova a cada render | documented | `08-performance.md:38` |
| P05 | `useMemo` estabiliza valor | documented | `08-performance.md:57` |
| P06 | `useCallback` estabiliza função | documented | `08-performance.md:70` |
| P07 | Compiler reduz necessidade de memo manual | documented | `08-performance.md:71` |
| P08 | key estável e custo de key por índice | documented | `08-performance.md:18` |
| P09 | virtualizar lista longa | documented | `08-performance.md:97` |
| P10 | `lazy` + `Suspense` para chunk | documented | `08-performance.md:4` |
| P11 | promise de `lazy` é cacheada | documented | `08-performance.md:64` |
| P12 | `useDeferredValue` para input | documented | `08-performance.md:70` |
| P13 | `startTransition` para update não urgente | documented | `08-performance.md:71` |
| P14 | `<Profiler>` mede commit | documented | `08-performance.md:89` |
| P15 | `actualDuration` vs `baseDuration` | documented | `08-performance.md:90` |
| P16 | Profiler desligado em produção | documented | `08-performance.md:91` |
| P17 | profiling build `react-dom/profiling` | documented | `08-performance.md:87` |
| P18 | `<Activity>` preserva estado oculto | documented | `08-performance.md:97` |
| P19 | não otimizar sem medir | documented | `08-performance.md:102` |
| P20 | custo real de benchmark no seu app | unverified | `08-performance.md` — exige programa/build real |

## 6. Erros, logs e telemetria

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| E01 | `onCaughtError` | documented | `09-errors-and-recovery.md:12` |
| E02 | `onUncaughtError` | documented | `09-errors-and-recovery.md:13` |
| E03 | `onRecoverableError` com `cause` | documented | `09-errors-and-recovery.md:14` |
| E04 | `onShellError` no SSR | documented | `09-errors-and-recovery.md:15` |
| E05 | `onError` do SSR | documented | `09-errors-and-recovery.md:16` |
| E06 | `onBrowserBailout` | documented | `09-errors-and-recovery.md:17` |
| E07 | boundary com `getDerivedStateFromError` | documented | `09-errors-and-recovery.md:26` |
| E08 | `componentDidCatch` só reporta | documented | `09-errors-and-recovery.md:27` |
| E09 | `try/catch` não captura render | documented | `09-errors-and-recovery.md:53` |
| E10 | hydration mismatch é bug | documented | `09-errors-and-recovery.md:57` |
| E11 | `suppressHydrationWarning` um nível | documented | `09-errors-and-recovery.md:59` |
| E12 | dados falham como estado, não throw | documented | `09-errors-and-recovery.md:74` |
| E13 | `Profiler onRender` payload | documented | `10-logging-and-telemetry.md:14` |
| E14 | razão `actualDuration/baseDuration` | documented | `10-logging-and-telemetry.md:25` |
| E15 | `useDebugValue` | documented | `10-logging-and-telemetry.md:16` |
| E16 | `captureOwnerStack` só em dev | documented | `10-logging-and-telemetry.md:58` |
| E17 | Performance tracks dev/profiling | documented | `10-logging-and-telemetry.md:4` |
| E18 | correlação por `traceId`/rota/build | documented | `10-logging-and-telemetry.md:53` |
| E19 | mapeamento OTel mínimo | documented | `10-logging-and-telemetry.md:62` |
| E20 | volume e custo do backend de telemetria | unverified | `09-errors-and-recovery.md` — exige programa/build real |

## 7. Segurança

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| S01 | child interpolado é escapado | documented | `11-security.md:4` |
| S02 | atributo é dado, não HTML | documented | `11-security.md:12` |
| S03 | `dangerouslySetInnerHTML` é `innerHTML` | documented | `11-security.md:4` |
| S04 | `TrustedHTML` na 19.3 | documented | `11-security.md:14` |
| S05 | `script`/`style`/`link` controlados | documented | `11-security.md:15` |
| S06 | argumentos de Server Function são hostis | documented | `11-security.md:16` |
| S07 | taint para valor sensível | documented | `11-security.md:17` |
| S08 | sanitizar com allow-list | documented | `11-security.md:33` |
| S09 | policy CSP de Trusted Types | documented | `11-security.md:34` |
| S10 | `'use client'` puxa dependências | documented | `11-security.md:66` |
| S11 | autorização por Server Function | documented | `11-security.md:69` |
| S12 | clone de objeto tainted não é tainted | documented | `11-security.md:70` |
| S13 | CVE-2025-55182 CVSS 10.0 | documented | `11-security.md:88` |
| S14 | versões corrigidas 19.0.1/19.1.2/19.2.1 | documented | `11-security.md:88` |
| S15 | DoS e source exposure seguintes | documented | `11-security.md:90` |
| S16 | frameworks afetados | documented | `11-security.md:98` |
| S17 | CSP como defesa em profundidade | documented | `11-security.md:14` |
| S18 | nunca confiar em “vem do backend” | documented | `11-security.md:35` |
| S19 | pinar versão do React | documented | `11-security.md:108` |
| S20 | política de sanitização específica do app | unverified | `11-security.md` — exige programa/build real |

## Agregado

**derived**: 20/20, 20/20, 19/20, 19/20, 19/20, 19/20, 19/20 na ordem dos sete tópicos acima —
135 de 140 (96,4%), todos acima do piso de 85%. Os cinco `unverified` exigem build real, backend de
telemetria, biblioteca de terceiro ou política organizacional, e não são inventados aqui.

## Limites conhecidos

Os cinco `unverified` acima são o inventário: `eslint-plugin-react` fora do corpus, volume real de
telemetria, custo do Compiler no seu código, política de sanitização e comportamento de frameworks
RSC (semver próprio). Fecham-se com `npx eslint --print-config`, medição com o backend escolhido,
build comparativo com/sem compiler e threat model do app.

## Sources

- https://react.dev/learn
- https://react.dev/reference/react
- https://react.dev/reference/react-dom/components/common
- https://react.dev/reference/eslint-plugin-react-hooks
- https://react.dev/reference/react-compiler/configuration
- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://github.com/facebook/react/tree/v19.3.1
