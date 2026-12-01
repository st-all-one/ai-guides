# 00 - Index

JSX is not a template language and not part of ECMAScript: it is an XML-like syntax extension with
**no defined semantics** of its own, meant to be transformed by a compiler into ordinary function
calls (`spec/jsx-main/spec.emu:12-20`). React 19.3.1 ships the semantics: the compiler emits
`jsx`/`jsxs` calls against `react/jsx-runtime`, and React's `jsx` functions build an element object
the reconciler later renders. This guide pins that whole path — grammar, transform, element shape,
typing, validation, lint, performance, errors, telemetry, security and structure — to
readable files, so a claim can be re-checked months later.

Pinned surface: react.dev documentation captured 2026-12-01 (181 Markdown pages plus 24 blog
posts), the `facebook/react` tag `v19.3.1` checkout, `@types/react` 19.3.3, `@types/react-dom`
19.3.0, `eslint-plugin-react-hooks` 7.1.1, `babel-plugin-react-compiler` 1.0.0, and the draft JSX
specification from `facebook/jsx`. Transforms quoted as **observed** were executed locally with
`@babel/preset-react` 7.27.1 and `@babel/plugin-transform-react-jsx` 7.27.1.

## Concept map

| Theme | Chapters | Decision it resolves | Primary evidence |
|---|---|---|---|
| What JSX is and what it becomes | `01` | Which runtime, payload and helper shape your build emits | `repo/packages/react/src/jsx/ReactJSX.js:18-26` |
| Elements, props, children | `02` | What `key`, `ref`, `children` and spread actually do | `repo/packages/react/src/jsx/ReactJSXElement.js:288-346` |
| Composition patterns | `03` | Which structure keeps components pure and reorder-safe | `docs/learn__preserving-and-resetting-state.md:926-946` |
| Functional core | `04` | Where render-time effects and mutation are illegal | `docs/reference__rules__components-and-hooks-must-be-pure.md:15-22` |
| Strict typing | `05` | How `JSX.IntrinsicElements` and `LibraryManagedAttributes` type a tag | `types/react/index.d.ts:4234-4268` |
| Runtime validation | `06` | Which props are parsed at the boundary and how failures stay typed | `docs/reference__rsc__use-server.md:49-54` |
| Lint and static gates | `07` | Which rules block impure render and unsafe JSX before review | `docs/blog/blog__2025__10__07__react-compiler-1.md:95-124` |
| Performance | `08` | Which identity change causes a re-render, and what costs it | `docs/reference__react__memo.md:1-60` |
| Errors and recovery | `09` | How a thrown render error becomes a boundary, a log and a retry | `docs/reference__react-dom__client__createRoot.md:358-404` |
| Logging and telemetry | `10` | Which signals exist and where they are emitted | `docs/reference__react__Profiler.md:1-80` |
| Security | `11` | Which sinks bypass escaping and how to close them | `docs/blog/blog__2026__09__09__react-19-3.md:1831-1837` |
| Structure at scale | `12` | Where the server/client boundary and module seams belong | `docs/reference__rsc__use-client.md:1-60` |
| Compiler and migration | `13` | What the compiler owns now, and what legacy JSX to remove | `docs/learn__react-compiler__incremental-adoption.md:1-80` |
| Diagnostics and tests | `14` | Which warning means which defect, and how to reproduce it | `docs/learn__rendering-lists.md:88-94` |
| Lookup | `15` | One table per recurring question | this guide |
| Evidence | `16`, `17` | What is covered, what is unverified, what to build first | `16-coverage-and-limits.md` |

## Reading order

| Task | Start | Then | Stop when |
|---|---|---|---|
| Set up or debug a transform | `01-jsx-model-and-transform.md` | `02-elements-props-children.md`, `15-quick-reference.md` | the emitted helper (`jsx`, `jsxs`, `jsxDEV`, `createElement`) and payload match the runtime you ship |
| Type a component library | `05-strict-typing.md` | `06-runtime-validation.md`, `07-lint-and-static-gates.md` | no `any` on a prop boundary, children are explicit and exhaustive unions are checked |
| Fix slow or re-rendering UI | `08-performance.md` | `13-compiler-and-migration.md`, `14-diagnostics-and-testing.md` | the identity change and the measured cost are named |
| Harden a product surface | `11-security.md` | `06-runtime-validation.md`, `12-architecture-and-structure.md` | every injection sink is enumerated and the RSC boundary is signed |
| Operate in production | `09-errors-and-recovery.md` | `10-logging-and-telemetry.md` | root error callbacks, boundary policy and a trace id exist |
| Decide the architecture | `12-architecture-and-structure.md` | `13-compiler-and-migration.md`, `17-minimal-verified-cut.md` | the server/client split and the module seams are documented |

## Measured surface

| Surface | Measurement | Source |
|---|---|---|
| Documentation corpus | 205 Markdown pages (181 docs + 24 blog), 3,890,076 bytes, SHA-256 `8a394bb6d6bb655b34f823db42ad3245f95466be8eba2029f6c55c5e491171f2` | `/tmp/jsx-research/docs` inventory |
| React checkout | tag `v19.3.1`, 7,222 files, 41 packages under `packages/` | `repo/` inventory |
| JSX runtime source | `packages/react/src/jsx/ReactJSXElement.js`, 905 lines; `ReactJSX.js`, 28 lines | `repo/` inventory |
| Type surface | `@types/react` 19.3.3 `index.d.ts`, 4,471 lines; JSX namespace at line 4234 | `types/react/index.d.ts` |
| Lint surface | `eslint-plugin-react-hooks` 7.1.1, 17 rules in the `recommended` preset | `docs/reference__eslint-plugin-react-hooks.md:20-40` |
| Executed transforms | 4 observed outputs: automatic prod/dev and classic (sampled), classic dev (inline in `01`) | `/tmp/jsx-research/repro`, reproducible |

## Verification contract

- A token of the form docs/PATH:LINE resolves into `/tmp/jsx-research/docs/`; a `docs/blog/` prefix
  resolves into its `blog/` subdirectory. Numbers are inclusive and 1-based.
- A repo/PATH:LINE token resolves into the `v19.3.1` checkout at `/tmp/jsx-research/repo/`.
- A types/react/index.d.ts:LINE token resolves into `@types/react` 19.3.3; `related/` and `spec/`
  resolve into the `eslint-plugin-react-hooks` 7.1.1 package, the `babel-plugin-react-compiler` 1.0.0
  package and the draft JSX specification directory listed in `VERSION`.
- A path without a line number supports a whole-file claim. Anything not read is `unverified`, and
  appears only in `16-coverage-and-limits.md`.
- **observed** marks output this guide executed; the exact command is reproduced beside it.
  **derived** marks arithmetic or synthesis by the author.
- A fenced block is verbatim or observed, at most 25 lines, and cites its origin on the line
  immediately above. A lone `…` marks omitted verified segments.
- Every chapter ends with `## Sources` linking at least six official pages.

## Sources

- https://react.dev/learn
- https://react.dev/reference/react
- https://react.dev/reference/react-dom/components/common
- https://github.com/facebook/react
- https://www.typescriptlang.org/docs/handbook/jsx.html
- https://github.com/facebook/jsx

## Non-goals

| Not here | Reason | Use instead |
|---|---|---|
| JSX tutorial from zero | Agents need decision density, not a first lesson | `docs/learn__writing-markup-with-jsx.md:7-8` |
| Framework-specific routing and data loading | Next.js/Remix own those APIs | `12-architecture-and-structure.md` for boundaries only |
| A React Compiler internals tour | Only observable configuration and directives are auditable here | `13-compiler-and-migration.md` |
| Alternative JSX implementations | The target is React 19 semantics; the spec chapter notes where implementations may diverge | `01-jsx-model-and-transform.md` |
| Benchmarks of third-party libraries | No benchmark was run; measured claims are Babel output shape only | `16-coverage-and-limits.md` |
