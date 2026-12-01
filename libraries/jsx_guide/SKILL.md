---
name: jsx
description: >-
  JSX on React 19.3.1 audited reference: what the transform emits (jsx/jsxs/jsxDEV/createElement),
  key/ref/children semantics, composition, purity, strict JSX typing, boundary validation,
  eslint-plugin-react-hooks 7.1.1 and React Compiler gates, Profiler-measured performance,
  error boundaries and root callbacks, telemetry, XSS/Trusted Types, RSC structure, migration,
  diagnostics. Load when writing, typing, reviewing, optimizing, securing or debugging JSX/TSX.

category: libraries
version: React 19.3.1 / TS 7.0.2 jsx modes
tags: [jsx, tsx, react19, react-compiler, typescript, typing, lint, performance, telemetry, security, rsc, babel]
license: MIT
---

# JSX (React 19.3.1)

Full scope, corpus hashes and the citation contract live in `00-index.md`. Every factual claim here
resolves to a `path:LINE` in the pinned corpus; anything needing a live program is `unverified` in
`16-coverage-and-limits.md`.

## When to load this skill

- Deciding which runtime your build emits (`jsx`/`jsxs` vs `jsxDEV` vs `createElement`).
- Explaining why `key` is missing from `props`, or why `ref` is not a prop in React 19.
- Typing props, children, refs and polymorphic components without `any`.
- Making render pure and lint-clean under `eslint-plugin-react-hooks@7` and React Compiler.
- Fixing re-render storms, unstable keys, oversized bundles or unmeasured memoization.
- Wiring error boundaries, root error callbacks, `<Profiler>`, Performance tracks and OTel.
- Hardening `dangerouslySetInnerHTML`, Trusted Types, `'use client'` boundaries and Server Functions.
- Diagnosing a hydration mismatch, a missing `key` warning or a wrong attribute name.

## Pinned surface

`react.dev` 205 pages (SHA-256 `8a394bb6…`) · `facebook/react` v19.3.1 · `@types/react` 19.3.3 ·
`eslint-plugin-react-hooks` 7.1.1 · `babel-plugin-react-compiler` 1.0.0 · JSX spec draft.
18 chapters, 10 samples, `verify.py`; seven 20-item checklists above the 85% floor.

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

`docs/`, `repo/`, `types/`, `related/`, `spec/` prefixes resolve into the pinned corpus (`VERSION`);
numbers are 1-based inclusive; `observed` = executed, `derived` = synthesis, unread = `unverified`.
Run `python3 verify.py` here to re-check citations, sample byte-identity and coverage floors.
