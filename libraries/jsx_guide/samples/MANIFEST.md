# Samples

Byte-identical slices of the pinned corpus plus three observed transform outputs. `cmp` against the
origin must succeed: nothing here is edited or annotated.

Origin paths resolve from `/tmp/jsx-research/`. Slice samples use inclusive 1-based ranges.

| Sample | Origin | Range | Purpose |
|---|---|---:|---|
| `ReactJSX-entry.js` | `repo/packages/react/src/jsx/ReactJSX.js` | 18-28 | `jsx`/`jsxs` are the same function in production; `jsxDEV` is dev-only |
| `jsxProd.js` | `repo/packages/react/src/jsx/ReactJSXElement.js` | 288-346 | key coercion, spread handling, props reuse in the production `jsx` |
| `react-jsx-namespace.d.ts` | `types/react/index.d.ts` | 4234-4268 | the `JSX` namespace the compiler checks against |
| `spec-introduction.html` | `spec/jsx-main/spec.emu` | 12-20 | JSX has no defined semantics; it is transformed by preprocessors |
| `profiler-onrender-params.md` | `docs/reference__react__Profiler.md` | 49-70 | `onRender` payload fields, including `actualDuration` vs `baseDuration` |
| `root-error-options.md` | `docs/reference__react-dom__client__createRoot.md` | 356-382 | `onCaughtError` / `onUncaughtError` / `onRecoverableError` contract |

## Observed transforms

Produced in `/tmp/jsx-lab` with `@babel/preset-react` 7.27.1, `development: true` for the dev output
and `false` for production; `@babel/plugin-transform-react-jsx` 7.27.1 with `runtime: "classic"` for
the classic output. Input is `source-card.jsx` (verbatim in this directory).

| Sample | Command |
|---|---|
| `babel-prod-transform.js` | `preset-react` `{runtime:"automatic", development:false}` |
| `babel-dev-transform.js` | `preset-react` `{runtime:"automatic", development:true}` |
| `babel-classic-transform.js` | `plugin-transform-react-jsx` `{runtime:"classic"}` |

Reproduce with `node repro.mjs` and `node classic.mjs` in `/tmp/jsx-research/repro/` (dependencies in
its `node_modules` symlink); `source-card.jsx` is the exact input and the three files are the recorded
output.
