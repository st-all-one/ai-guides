# 16 - Cobertura e limites

A cobertura é medida por tópico, nunca como percentual global. Sete tópicos, 20 itens cada. Um item é
`documented` quando o guia o responde com uma citação `path:LINE` resolvida; é `unverified` quando só
um programa vivo, um build real ou um ambiente de usuário pode responder. Cobertura = `documented/20`,
com piso de 85% (17 itens). O verificador `verify.py` falha qualquer tópico abaixo do piso e qualquer
evidência que não resolva.

Escopo da métrica (**derived**): mede cobertura documental de um checklist curado, não validação de
runtime. Itens `unverified` contam como lacuna, não como sucesso.

## 1. Implementação

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| I01 | implementation | JSX é extensão sintática sem semântica própria | documented | `01-jsx-model-and-transform.md:3` |
| I02 | implementation | entradas do runtime `jsx`/`jsxs`/`jsxDEV` | documented | `01-jsx-model-and-transform.md:15` |
| I03 | implementation | `jsx` e `jsxs` idênticos em produção | documented | `01-jsx-model-and-transform.md:18` |
| I04 | implementation | children estático vira array + `jsxs` | documented | `01-jsx-model-and-transform.md:38` |
| I05 | implementation | `key` é sempre string no elemento | documented | `02-elements-props-children.md:41` |
| I06 | implementation | `key` via spread cai no `createElement` | documented | `02-elements-props-children.md:125` |
| I07 | implementation | `ref` deixou de ser campo do elemento na 19 | documented | `02-elements-props-children.md:49` |
| I08 | implementation | Fragment `<>` e quando usar | documented | `02-elements-props-children.md:91` |
| I09 | implementation | minúscula = tag nativa, maiúscula = componente | documented | `01-jsx-model-and-transform.md:102` |
| I10 | implementation | namespaced tag é erro por padrão | documented | `01-jsx-model-and-transform.md:105` |
| I11 | implementation | anotações `@jsxImportSource`/`@jsxRuntime` | documented | `01-jsx-model-and-transform.md:122` |
| I12 | implementation | entrypoints `react-server` do runtime | documented | `01-jsx-model-and-transform.md:131` |
| I13 | implementation | dev passa source/self ao `jsxDEV` | documented | `01-jsx-model-and-transform.md:33` |
| I14 | implementation | composição por `children` como slot | documented | `03-composition-patterns.md:9` |
| I15 | implementation | compound components | documented | `03-composition-patterns.md:47` |
| I16 | implementation | `key` para resetar estado | documented | `03-composition-patterns.md:102` |
| I17 | implementation | não definir componente dentro de componente | documented | `03-composition-patterns.md:120` |
| I18 | implementation | condicional sem `&&` com número | documented | `03-composition-patterns.md:141` |
| I19 | implementation | whitespace entre linhas em JSX | documented | `02-elements-props-children.md:138` |
| I20 | implementation | `dangerouslySetInnerHTML` é a única porta de HTML | documented | `02-elements-props-children.md:102` |

## 2. Tipagem

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| TY01 | typing | `namespace JSX` é o contrato do compilador | documented | `05-strict-typing.md:3` |
| TY02 | typing | `IntrinsicElements` tipa tags minúsculas | documented | `05-strict-typing.md:31` |
| TY03 | typing | componente maiúsculo usa construtor JSX | documented | `05-strict-typing.md:26` |
| TY04 | typing | `ElementChildrenAttribute` define `children` | documented | `05-strict-typing.md:28` |
| TY05 | typing | `IntrinsicAttributes` cobre `key`/`ref` | documented | `05-strict-typing.md:30` |
| TY06 | typing | `LibraryManagedAttributes` para memo/lazy | documented | `05-strict-typing.md:29` |
| TY07 | typing | `ComponentProps<typeof X>` | documented | `05-strict-typing.md:74` |
| TY08 | typing | `ComponentPropsWithoutRef<"button">` | documented | `05-strict-typing.md:75` |
| TY09 | typing | children explícitos `ReactNode` vs `ReactElement` | documented | `05-strict-typing.md:88` |
| TY10 | typing | render prop tipada como função | documented | `05-strict-typing.md:85` |
| TY11 | typing | discriminated union por variante | documented | `05-strict-typing.md:91` |
| TY12 | typing | componente genérico `<List<T>>` | documented | `05-strict-typing.md:116` |
| TY13 | typing | modos `jsx` do TS | documented | `05-strict-typing.md:9` |
| TY14 | typing | `jsxImportSource` e resolução de runtime | documented | `05-strict-typing.md:143` |
| TY15 | typing | `JSX.Element` global vs `React.JSX.Element` | documented | `05-strict-typing.md:96` |
| TY16 | typing | `noUncheckedIndexedAccess` em listas | documented | `05-strict-typing.md:163` |
| TY17 | typing | proibir `any` na fronteira de props | documented | `05-strict-typing.md:5` |
| TY18 | typing | `satisfies` para props literais | documented | `05-strict-typing.md:110` |
| TY19 | typing | tipar ref com `useRef<HTMLDivElement>` | documented | `05-strict-typing.md:112` |
| TY20 | typing | tipar callback de evento DOM | documented | `05-strict-typing.md:113` |

## 3. Validação

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| VA01 | validation | React não valida props em runtime | documented | `06-runtime-validation.md:3` |
| VA02 | validation | aviso de key só em dev | documented | `06-runtime-validation.md:20` |
| VA03 | validation | atributo desconhecido gera sugestão | documented | `06-runtime-validation.md:5` |
| VA04 | validation | schema na borda de rede, não no render | documented | `06-runtime-validation.md:39` |
| VA05 | validation | narrowing com type guard | documented | `06-runtime-validation.md:80` |
| VA06 | validation | Result tipado em vez de throw | documented | `06-runtime-validation.md:88` |
| VA07 | validation | validar env no boot | documented | `06-runtime-validation.md:31` |
| VA08 | validation | validar `localStorage` ao ler | documented | `06-runtime-validation.md:30` |
| VA09 | validation | validar argumento de Server Function | documented | `06-runtime-validation.md:36` |
| VA10 | validation | validar payload de formulário | documented | `06-runtime-validation.md:33` |
| VA11 | validation | erro tipado sobe até o boundary | documented | `06-runtime-validation.md:97` |
| VA12 | validation | não `JSON.parse` sem schema | documented | `06-runtime-validation.md:30` |
| VA13 | validation | default seguro em prop opcional | documented | `06-runtime-validation.md:81` |
| VA14 | validation | `suppressHydrationWarning` é escape hatch | documented | `06-runtime-validation.md:106` |
| VA15 | validation | `suppressContentEditableWarning` só em editor | documented | `06-runtime-validation.md:107` |
| VA16 | validation | validar URL antes de `href`/`src` | documented | `06-runtime-validation.md:32` |
| VA17 | validation | não confiar em tipo do cliente | documented | `06-runtime-validation.md:75` |
| VA18 | validation | teste de schema é teste de contrato | documented | `06-runtime-validation.md:85` |
| VA19 | validation | limitar tamanho antes de parse | documented | `06-runtime-validation.md:85` |
| VA20 | validation | schema de versão em dados persistidos | unverified | `06-runtime-validation.md` — exige programa/build real |

## 4. Lint

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| L01 | lint | plugin hooks 7.1.1 traz regras do compiler | documented | `07-lint-and-static-gates.md:3` |
| L02 | lint | `configs.flat.recommended` | documented | `07-lint-and-static-gates.md:34` |
| L03 | lint | 17 regras no preset `recommended` | documented | `07-lint-and-static-gates.md:5` |
| L04 | lint | `rules-of-hooks` | documented | `07-lint-and-static-gates.md:13` |
| L05 | lint | `exhaustive-deps` | documented | `07-lint-and-static-gates.md:12` |
| L06 | lint | `purity` detecta função impura | documented | `07-lint-and-static-gates.md:22` |
| L07 | lint | `immutability` | documented | `07-lint-and-static-gates.md:19` |
| L08 | lint | `set-state-in-render` | documented | `07-lint-and-static-gates.md:25` |
| L09 | lint | `set-state-in-effect` | documented | `07-lint-and-static-gates.md:24` |
| L10 | lint | `refs` durante render | documented | `07-lint-and-static-gates.md:23` |
| L11 | lint | `static-components` | documented | `07-lint-and-static-gates.md:26` |
| L12 | lint | `error-boundaries` | documented | `07-lint-and-static-gates.md:16` |
| L13 | lint | `incompatible-library` | documented | `07-lint-and-static-gates.md:20` |
| L14 | lint | `unsupported-syntax` | documented | `07-lint-and-static-gates.md:27` |
| L15 | lint | `preserve-manual-memoization` | documented | `07-lint-and-static-gates.md:21` |
| L16 | lint | `use-memo` | documented | `07-lint-and-static-gates.md:28` |
| L17 | lint | `component-hook-factories` | documented | `07-lint-and-static-gates.md:14` |
| L18 | lint | `globals` | documented | `07-lint-and-static-gates.md:18` |
| L19 | lint | `gating` e `config` | documented | `07-lint-and-static-gates.md:17` |
| L20 | lint | `eslint-plugin-react` (`jsx-key`, `no-unknown-property`) | unverified | `07-lint-and-static-gates.md` — exige programa/build real |

## 5. Performance

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| P01 | performance | pai re-renderiza filho por padrão | documented | `08-performance.md:11` |
| P02 | performance | `memo` compara com `Object.is` | documented | `08-performance.md:24` |
| P03 | performance | `arePropsEqual` só quando necessário | documented | `08-performance.md:14` |
| P04 | performance | identidade nova a cada render | documented | `08-performance.md:38` |
| P05 | performance | `useMemo` estabiliza valor | documented | `08-performance.md:57` |
| P06 | performance | `useCallback` estabiliza função | documented | `08-performance.md:70` |
| P07 | performance | Compiler reduz necessidade de memo manual | documented | `08-performance.md:71` |
| P08 | performance | key estável e custo de key por índice | documented | `08-performance.md:18` |
| P09 | performance | virtualizar lista longa | documented | `08-performance.md:97` |
| P10 | performance | `lazy` + `Suspense` para chunk | documented | `08-performance.md:4` |
| P11 | performance | promise de `lazy` é cacheada | documented | `08-performance.md:64` |
| P12 | performance | `useDeferredValue` para input | documented | `08-performance.md:70` |
| P13 | performance | `startTransition` para update não urgente | documented | `08-performance.md:71` |
| P14 | performance | `<Profiler>` mede commit | documented | `08-performance.md:89` |
| P15 | performance | `actualDuration` vs `baseDuration` | documented | `08-performance.md:90` |
| P16 | performance | Profiler desligado em produção | documented | `08-performance.md:91` |
| P17 | performance | profiling build `react-dom/profiling` | documented | `08-performance.md:87` |
| P18 | performance | `<Activity>` preserva estado oculto | documented | `08-performance.md:97` |
| P19 | performance | não otimizar sem medir | documented | `08-performance.md:102` |
| P20 | performance | custo real de benchmark no seu app | unverified | `08-performance.md` — exige programa/build real |

## 6. Erros, logs e telemetria

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| E01 | errors-logs-telemetry | `onCaughtError` | documented | `09-errors-and-recovery.md:12` |
| E02 | errors-logs-telemetry | `onUncaughtError` | documented | `09-errors-and-recovery.md:13` |
| E03 | errors-logs-telemetry | `onRecoverableError` com `cause` | documented | `09-errors-and-recovery.md:14` |
| E04 | errors-logs-telemetry | `onShellError` no SSR | documented | `09-errors-and-recovery.md:15` |
| E05 | errors-logs-telemetry | `onError` do SSR | documented | `09-errors-and-recovery.md:16` |
| E06 | errors-logs-telemetry | `onBrowserBailout` | documented | `09-errors-and-recovery.md:17` |
| E07 | errors-logs-telemetry | boundary com `getDerivedStateFromError` | documented | `09-errors-and-recovery.md:26` |
| E08 | errors-logs-telemetry | `componentDidCatch` só reporta | documented | `09-errors-and-recovery.md:27` |
| E09 | errors-logs-telemetry | `try/catch` não captura render | documented | `09-errors-and-recovery.md:53` |
| E10 | errors-logs-telemetry | hydration mismatch é bug | documented | `09-errors-and-recovery.md:57` |
| E11 | errors-logs-telemetry | `suppressHydrationWarning` um nível | documented | `09-errors-and-recovery.md:59` |
| E12 | errors-logs-telemetry | dados falham como estado, não throw | documented | `09-errors-and-recovery.md:74` |
| E13 | errors-logs-telemetry | `Profiler onRender` payload | documented | `10-logging-and-telemetry.md:14` |
| E14 | errors-logs-telemetry | razão `actualDuration/baseDuration` | documented | `10-logging-and-telemetry.md:25` |
| E15 | errors-logs-telemetry | `useDebugValue` | documented | `10-logging-and-telemetry.md:16` |
| E16 | errors-logs-telemetry | `captureOwnerStack` só em dev | documented | `10-logging-and-telemetry.md:58` |
| E17 | errors-logs-telemetry | Performance tracks dev/profiling | documented | `10-logging-and-telemetry.md:4` |
| E18 | errors-logs-telemetry | correlação por `traceId`/rota/build | documented | `10-logging-and-telemetry.md:53` |
| E19 | errors-logs-telemetry | mapeamento OTel mínimo | documented | `10-logging-and-telemetry.md:62` |
| E20 | errors-logs-telemetry | volume e custo do backend de telemetria | unverified | `09-errors-and-recovery.md` — exige programa/build real |

## 7. Segurança

| ID | Tópico | Requisito | Status | Evidência |
|---|---|---|---|---|
| S01 | security | child interpolado é escapado | documented | `11-security.md:4` |
| S02 | security | atributo é dado, não HTML | documented | `11-security.md:12` |
| S03 | security | `dangerouslySetInnerHTML` é `innerHTML` | documented | `11-security.md:4` |
| S04 | security | `TrustedHTML` na 19.3 | documented | `11-security.md:14` |
| S05 | security | `script`/`style`/`link` controlados | documented | `11-security.md:15` |
| S06 | security | argumentos de Server Function são hostis | documented | `11-security.md:16` |
| S07 | security | taint para valor sensível | documented | `11-security.md:17` |
| S08 | security | sanitizar com allow-list | documented | `11-security.md:33` |
| S09 | security | policy CSP de Trusted Types | documented | `11-security.md:34` |
| S10 | security | `'use client'` puxa dependências | documented | `11-security.md:66` |
| S11 | security | autorização por Server Function | documented | `11-security.md:69` |
| S12 | security | clone de objeto tainted não é tainted | documented | `11-security.md:70` |
| S13 | security | CVE-2025-55182 CVSS 10.0 | documented | `11-security.md:88` |
| S14 | security | versões corrigidas 19.0.1/19.1.2/19.2.1 | documented | `11-security.md:88` |
| S15 | security | DoS e source exposure seguintes | documented | `11-security.md:90` |
| S16 | security | frameworks afetados | documented | `11-security.md:98` |
| S17 | security | CSP como defesa em profundidade | documented | `11-security.md:14` |
| S18 | security | nunca confiar em “vem do backend” | documented | `11-security.md:35` |
| S19 | security | pinar versão do React | documented | `11-security.md:108` |
| S20 | security | política de sanitização específica do app | unverified | `11-security.md` — exige programa/build real |

## Agregado

| Tópico | Documented | Unverified | Cobertura |
|---|---:|---:|---:|
| implementation | 20 | 0 | 100% |
| typing | 20 | 0 | 100% |
| validation | 19 | 1 | 95% |
| lint | 19 | 1 | 95% |
| performance | 19 | 1 | 95% |
| errors-logs-telemetry | 19 | 1 | 95% |
| security | 19 | 1 | 95% |

**derived**: 135 de 140 itens documentados, 96,4% no agregado; todos os sete tópicos acima do piso
de 85%. Os cinco `unverified` exigem build real, backend de telemetria, biblioteca de terceiro ou
política organizacional, e por isso não são inventados aqui.

## Limites conhecidos

| Lacuna | Por que fica fora | Como fechar |
|---|---|---|
| `eslint-plugin-react` (regras `jsx-key`, `no-unknown-property`) | não está no corpus fixado | instalar e listar regras; `npx eslint --print-config` |
| Volume real de telemetria | depende do app e do backend | medir com o pipeline escolhido |
| Custos de memória/CPU do Compiler no seu código | exige build e benchmark | `--profile` no app, comparar com/sem compiler |
| Política de sanitização | decisão organizacional | threat model + review de `dangerouslySetInnerHTML` |
| Comportamento de frameworks RSC (Next, Waku, Parcel) | semver próprio, fora do alvo | docs do framework + pin de versão |

## Sources

- https://react.dev/learn
- https://react.dev/reference/react
- https://react.dev/reference/react-dom/components/common
- https://react.dev/reference/eslint-plugin-react-hooks
- https://react.dev/reference/react-compiler/configuration
- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://github.com/facebook/react/tree/v19.3.1
