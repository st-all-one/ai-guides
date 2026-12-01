---
name: jsx
description: >-
  JSX on React 19.3.1 audited reference: what JSX is and what the transform emits (jsx, jsxs,
  jsxDEV, createElement), element/props/key/ref/children semantics, composition patterns,
  functional purity, strict TypeScript typing of the JSX namespace and IntrinsicElements,
  boundary validation, rigorous lint with eslint-plugin-react-hooks 7.1.1 and React Compiler,
  render performance and Profiler measurement, error boundaries and root callbacks, structured
  telemetry, XSS and Trusted Types hardening, RSC server/client structure, compiler migration,
  diagnostics and testing. Load when writing, typing, reviewing, optimizing, securing or
  debugging JSX/TSX code or its build and lint configuration.
category: libraries
version: React 19.3.1 / TS 7.0.2 jsx modes
tags: [jsx, tsx, react19, react-compiler, typescript, typing, lint, performance, telemetry, security, rsc, babel]
license: MIT
---

# JSX (React 19.3.1)

Auditable snapshot of the JSX surface as defined by React 19.3.1: the react.dev documentation
captured 2026-12-01 (181 Markdown pages plus 24 blog posts), the `facebook/react` tag `v19.3.1`
checkout, `@types/react` 19.3.3, `eslint-plugin-react-hooks` 7.1.1, `babel-plugin-react-compiler`
1.0.0 and the draft JSX specification. Four transforms were executed locally (`@babel/preset-react`
7.27.1 automatic prod/dev and classic; classic dev inline) and three recorded byte-for-byte in `samples/`. Every factual claim resolves
to a file and line in the pinned corpus; anything that would need a live program is marked
`unverified` in `16-coverage-and-limits.md`.

## When to load this skill

- Deciding which runtime your build emits (`jsx`/`jsxs` vs `jsxDEV` vs `createElement`).
- Explaining why `key` is missing from `props`, or why `ref` is not a prop in React 19.
- Typing props, children, refs and polymorphic components without `any`.
- Making render pure and lint-clean under `eslint-plugin-react-hooks@7` and React Compiler.
- Fixing re-render storms, unstable keys, oversized bundles or unmeasured memoization.
- Wiring error boundaries, root error callbacks, `<Profiler>`, Performance tracks and OTel.
- Hardening `dangerouslySetInnerHTML`, Trusted Types, `'use client'` boundaries and Server Functions.
- Diagnosing a hydration mismatch, a missing `key` warning or a wrong attribute name.

## Measured surface

| Surface | Measurement |
|---|---|
| Documentation corpus | 205 Markdown pages (181 docs + 24 blog), 3,890,076 bytes, SHA-256 `8a394bb6d6bb655b34f823db42ad3245f95466be8eba2029f6c55c5e491171f2` |
| React checkout | tag `v19.3.1`, 7,222 files, 41 packages |
| JSX runtime | `packages/react/src/jsx/ReactJSXElement.js` (905 lines), `ReactJSX.js` (28 lines) |
| Types | `@types/react` 19.3.3 `index.d.ts` (4,471 lines), `namespace JSX` at line 4234 |
| Guide | 18 chapters, 10 samples (6 byte-identical slices + 3 observed transforms + 1 source input), 1 verifier |
| Coverage | seven 20-item checklists, all above the 85% floor |

## Four focus themes

| Theme | Primary chapters | Core claim |
|---|---|---|
| Syntax to semantics | 01, 02, 03 | The transform is the API; `key` is identity, not data |
| Determinism and types | 04, 05, 06 | Pure render plus explicit types at the boundary is the whole contract |
| Gates and speed | 07, 08, 13 | Lint and the compiler catch what review misses; measure before memoizing |
| Operations | 09, 10, 11, 12 | Errors go to boundaries, signals to one reporter, HTML through one sanitizer |

## Six invariants worth memorizing

1. **The transform is the contract.** Know which helper your build emits before debugging behavior.
2. **`key` is identity.** It never reaches `props`; never spread it, never index a reorderable list.
3. **Render must be pure.** Compiler and lint both assume it; impurity is the root of most bugs.
4. **Types at the edge, schemas at the boundary.** React does not validate props at runtime.
5. **One error policy, one reporter.** Boundary for UI, root callbacks for observability.
6. **Text is escaped; HTML is a decision.** Every `dangerouslySetInnerHTML` is a reviewed allow-list.

## File Map

| File | Content |
|---|---|
| `00-index.md` | Scope, citation contract, measured surface, reading order, non-goals |
| `01-jsx-model-and-transform.md` | Spec status, three transform outputs, fragments, namespaces, annotations, entrypoints |
| `02-elements-props-children.md` | Element shape, key coercion and spread, ref in 19, children handling, whitespace |
| `03-composition-patterns.md` | Slots, compound components, key-based reset, static components, conditionals |
| `04-functional-core.md` | Purity, render/effect separation, immutable state, derivation over duplication |
| `05-strict-typing.md` | JSX namespace, IntrinsicElements, ComponentProps, children types, generics, jsx modes |
| `06-runtime-validation.md` | What React does not validate, boundary schemas, typed failures, env and storage |
| `07-lint-and-static-gates.md` | eslint-plugin-react-hooks 7.1.1 rule set, flat config, CI ordering |
| `08-performance.md` | Re-render causes, memo, keys, lazy/Suspense, deferred values, Profiler |
| `09-errors-and-recovery.md` | Root callbacks, error boundaries, hydration policy, SSR error hooks |
| `10-logging-and-telemetry.md` | Profiler payload, correlation fields, OTel mapping, dev logging |
| `11-security.md` | Injection sinks, Trusted Types, sanitization, RSC CVEs, boundary leakage |
| `12-architecture-and-structure.md` | Server/client boundary, module seams, state placement, Server Functions |
| `13-compiler-and-migration.md` | React Compiler 1.0, compilation modes, directives, incremental adoption |
| `14-diagnostics-and-testing.md` | Warning-to-defect table, transform-first triage, act() and test targets |
| `15-quick-reference.md` | Lookup tables: transform, element, typing, commands, errors, performance |
| `16-coverage-and-limits.md` | Seven 20-item checklists, measured coverage, known limits |
| `17-minimal-verified-cut.md` | Gaps, artifact contract, simplest model, sufficiency test, spec budget |
| `samples/` | Six byte-identical slices, three observed Babel outputs and the exact input |
| `verify.py` | Mechanical verifier: tree, sources, citations, provenance, sample identity, coverage |

## Citation contract

- `docs/<file>.md:LINE` resolves into the captured react.dev corpus; `docs/blog/` into its subdirectory.
- `repo/<path>:LINE` resolves into the `v19.3.1` checkout; `types/`, `related/` and `spec/` into the
  remaining pinned directories listed in `VERSION`.
- `observed` marks executed output; `derived` marks author synthesis. A block without either and
  without a corpus path is a verifier failure.
- Numbers are inclusive and 1-based. Unread facts are `unverified`, never presented as confirmed.

Run `python3 verify.py` from this directory to re-check every citation, sample byte-identity and
coverage floor.
