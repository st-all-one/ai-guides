---
name: cargo
description: >-
  Cargo 1.100.1 audited reference: manifest identity for crates.io, SemVer
  requirements, dependency resolution, additive features, workspaces and
  inheritance, hierarchical configuration, profiles and build performance,
  build scripts and environment variables, lockfile reproducibility, registries
  and credential providers, publishing and packaging, supply-chain security,
  diagnostics, CI and troubleshooting. Load when creating, configuring,
  optimizing, publishing, auditing or debugging a Rust package or workspace.
category: runtimes
version: "1.100.1 / 0.100.0"
tags: [cargo, rust, crates-io, publishing, semver, workspaces, features, profiles, build-scripts, lockfile, registries, supply-chain, ci]
license: MIT OR Apache-2.0
---

# Cargo 1.100.1

Cargo is Rust's package manager and build orchestrator. It owns the manifest,
dependency resolution, the lockfile, build profiles, workspace layout, registry
authentication and publication. Rust version baseline in this guide: 1.100.1,
stable. Cargo Book source: `rust-lang/cargo` tag `0.100.0`, commit `5f94df4`.

## USE WHEN

- Creating or restructuring a package, workspace, library or binary.
- Filling `[package]` identity for crates.io: name, version, description,
  license, repository, readme, keywords, categories, rust-version.
- Choosing SemVer requirements, features, target-specific dependencies or a
  resolver version.
- Configuring `.cargo/config.toml`, `CARGO_*`, `--config`, registries,
  credential providers or source replacement.
- Tuning dev/release/bench profiles, LTO, codegen units, debug info, linkers or
  build caching.
- Writing `build.rs`, `cargo::` directives or consuming Cargo environment
  variables.
- Debugging lockfile drift, feature unification, duplicate crates, resolver
  conflicts, offline builds or linker errors.
- Packaging, dry-running, publishing, yanking or managing owners on crates.io
  or an alternate registry.
- Designing CI, MSRV checks, latest-dependency jobs or supply-chain gates.

## CORE RULES

1. **Three layers, no confusion.** `Cargo.toml` is intent; `Cargo.lock` is the
   exact snapshot; `.cargo/config.toml` is machine/developer policy.
2. **Identity is a contract.** crates.io requires `version`, `description` and
   `license`/`license-file`; fill repository, readme, keywords and categories
   deliberately (`samples/book/src/reference/manifest.md:59-310`).
3. **Publish is permanent.** A version cannot be overwritten and code cannot be
   deleted; yank only hides a version from new resolutions
   (`samples/book/src/reference/publishing.md:7-10`).
4. **Dry-run every release.** `cargo package --list`, then
   `cargo publish --dry-run --locked`, then publish
   (`samples/book/src/reference/publishing.md:77-93`).
5. **Declare the minimum version you need.** Default caret requirements; avoid
   `*`, overly broad or overly narrow ranges
   (`samples/book/src/reference/resolver.md:553-590`).
6. **Path and git dependencies need a version to publish.** crates.io rejects
   normal dependencies on code outside crates.io
   (`samples/book/src/reference/specifying-dependencies.md:203-204`).
7. **Features are additive.** Enabling one feature must not disable another;
   test `--no-default-features` and `--all-features`
   (`samples/book/src/reference/features.md:255-327`).
8. **Workspace root owns shared policy.** One lockfile, one target dir, root
   profiles, root patch, inherited metadata
   (`samples/book/src/reference/workspaces.md:1-15`).
9. **Config precedence is fixed.** closest `.cargo/config.toml` > ancestors >
   `$CARGO_HOME/config.toml`; env beats files; `--config` beats env
   (`samples/book/src/reference/config.md:7-32`, `:212-256`).
10. **Secrets never live in config.** Tokens go to `credentials.toml` or a
    credential provider, never a committed file
    (`samples/book/src/reference/config.md:377-400`).
11. **Measure builds.** `--timings` before changing profiles; prefer removing
    work over adding compiler flags
    (`samples/book/src/reference/timings.md:1-13`).
12. **Build scripts are code.** They run with user/CI privileges, write only to
    `OUT_DIR`, and must declare `rerun-if-*`
    (`samples/book/src/reference/build-scripts.md:40-99`).
13. **Lock determinism in CI.** Use `--locked`; `--frozen` adds offline
    (`samples/book/src/commands/cargo.md:216-245`).
14. **Vendor is a mirror, not a patch mechanism.** Checksums detect accidental
    edits, not malicious changes
    (`samples/book/src/reference/source-replacement.md:145-151`).

## IDENTITY CONTRACT

| Field | Rule | crates.io |
|---|---|---|
| `name` | ASCII, reserved/Windows names rejected, ≤64 chars | unique, first-come |
| `version` | SemVer `major.minor.patch[-pre][+meta]` | required |
| `edition` | `2024` for new projects | recommended |
| `rust-version` | Real MSRV; resolver 3 uses fallback | recommended |
| `description` | Plain text, one sentence | required |
| `license`/`license-file` | SPDX 2.3 expression or file | required |
| `readme` | Auto-detects `README.md`, `.txt`, or `README` | recommended |
| `repository` | Source URL | recommended |
| `homepage` | Only a dedicated site; not a duplicate | optional |
| `documentation` | Docs URL; crates.io falls back to docs.rs | optional |
| `keywords` | ≤5, ASCII, ≤20 chars | optional |
| `categories` | ≤5 exact slugs | optional |
| `include`/`exclude` | Mutually exclusive; include wins | packaging |
| `publish` | `false` or registry list | policy |
| `metadata` | Ignored by Cargo, read by tools | docs.rs etc. |

## PUBLISH PIPELINE

1. Bump `version` (SemVer) and update `CHANGELOG.md`.
2. Verify tests: `cargo test --workspace --all-features --locked`.
3. Inspect the artifact: `cargo package --list`; confirm no secrets, assets or
   test data; check `.crate` < 10 MB.
4. Verify the extracted package builds: `cargo package`.
5. Dry-run: `cargo publish --dry-run --locked`.
6. Publish: `cargo publish --locked`; in a workspace, leaf to root with `-p`.
7. Tag the published commit and push the tag.
8. If broken, publish a fix; `cargo yank --version X` only stops new resolutions.

## CONFIGURATION PRECEDENCE

```text
--config KEY=VALUE or --config path.toml
  > CARGO_* environment variables
    > closest .cargo/config.toml
      > ancestor .cargo/config.toml
        > $CARGO_HOME/config.toml
```

Arrays merge with higher-precedence entries later; scalars replace
(`samples/book/src/reference/config.md:28-32`). Cargo invoked from a workspace
root does not read member `.cargo/config.toml` files
(`samples/book/src/reference/config.md:34-40`).

## PROFILE DEFAULTS

| Profile | opt-level | debug | lto | incremental | codegen-units |
|---|---|---|---|---|---|
| `dev` | 0 | true | false | true | 256 |
| `release` | 3 | false | false | false | 16 |
| `test` | inherits dev | true | false | true | 256 |
| `bench` | inherits release | false | false | false | 16 |

(`samples/book/src/reference/profiles.md:261-330`)

Useful overrides: `[profile.dev.package."*"] opt-level = 2`,
`[profile.dev] debug = "line-tables-only"`,
`[profile.release] lto = "thin"`, `codegen-units = 1`, `strip = "symbols"`.

## FILE MAP

| Focus | File |
|---|---|
| Toolchain, Cargo home, PATH, env | `01-instalacao-e-ambiente.md` |
| Layout, targets, `src/bin`, tests | `02-estrutura-do-projeto.md` |
| Manifest identity, license, keywords, publish | `03-manifesto-e-identidade.md` |
| SemVer, sources, rename, target deps, resolver | `04-dependencias-e-semver.md` |
| Additive features, optional deps, unification | `05-features-e-cfg.md` |
| Members, inheritance, shared lock/target | `06-workspaces.md` |
| Config hierarchy, build/net/http/target, aliases | `07-configuracao-do-cargo.md` |
| Profiles, LTO, codegen, timing, cache layout | `08-perfis-e-performance.md` |
| Build scripts, directives, env vars, links | `09-build-scripts-e-ambiente.md` |
| Lockfile, VCS policy, `--locked`/`--frozen` | `10-lockfile-e-reprodutibilidade.md` |
| Registries, sparse/git, credentials, vendor | `11-registries-e-credenciais.md` |
| First publish, dry-run, yank, owners, release | `12-publicacao-no-crates-io.md` |
| `.crate` contents, include/exclude, size, quality | `13-empacotamento-e-qualidade.md` |
| Tokens, audit, vendor, CI hardening | `14-seguranca-e-supply-chain.md` |
| Verbose, `CARGO_LOG`, timings, metadata, tree | `15-observabilidade-e-diagnostico.md` |
| CI matrices, cache, MSRV, latest deps, publish job | `16-ci-cd-e-automacao.md` |
| Symptom → cause → fix | `17-troubleshooting.md` |
| Commands, templates, checklists | `18-cheatsheet.md` |
| Complete workspace example | `99-exemplo-completo.md` |
| Scope, version map, coverage | `00-index.md` |

## READ ORDER

- New package: `01` → `02` → `03` → `04` → `05`.
- Workspace: `06` → `03` → `10`.
- Build slow or wrong: `08` → `15` → `07`.
- Publish: `03` → `12` → `13` → `14`.
- Private registry: `11` → `12` → `14`.
- CI: `16` → `10` → `14`.
- Broken: `17` → `15`; consult `18` for the command.

## PREREQS

Rust and Cargo 1.100+; basic TOML, shell and Git. A crates.io account is needed
only for real publication; `cargo package`, `cargo metadata` and `--dry-run`
work locally.
