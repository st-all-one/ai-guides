# 00 - Index, version map and mental model

Dense Cargo reference for agents. It answers "what do I put in the manifest or
config, why, and how do I verify it?" rather than teaching Rust from scratch.
Every normative detail is pinned to a byte-identical copy of the Cargo Book in
`samples/book/src/...:line`.

## Version pin

| Fact | Value |
|---|---|
| Local Cargo | 1.100.1 (`cargo --version`) |
| Local rustc | 1.100.1 |
| Cargo Book source | `rust-lang/cargo` tag `0.100.0` |
| Source commit | `5f94df4789f005f9a352888e8355ffc645b7ed0e` |
| Captured | 2026-12-18 |
| Corpus | 99 Markdown pages from `doc/book/src`, 106 files, 1,967,595 bytes |
| Manifest | `samples/MANIFEST.json` (path, bytes, SHA-256) |
| Mechanical check | `python3 verify.py` |

The online book at <https://doc.rust-lang.org/cargo/index.html> is generated from
this source tree. Line citations use the pinned markdown, not the rendered HTML.

## Mental model

Cargo is four layers that must not be confused:

| Layer | File or surface | Owns |
|---|---|---|
| Package | `Cargo.toml` `[package]` | Identity, version, targets, publish policy |
| Resolution | `Cargo.toml` requirements + `Cargo.lock` | Which exact versions and features are built |
| Configuration | `.cargo/config.toml`, `CARGO_*`, `--config` | How this machine builds, fetches and authenticates |
| Workspace | root `Cargo.toml` `[workspace]` | Shared members, lockfile, target directory, profiles, inheritance |

Rule of thumb: `Cargo.toml` is intent, `Cargo.lock` is a reproducible snapshot,
`.cargo/config.toml` is machine or developer policy, and `credentials.toml` is
secret material.

## Chapter map

| File | Focus |
|---|---|
| `01-instalacao-e-ambiente.md` | Toolchain, rustup, Cargo home, binary layout, upgrades |
| `02-estrutura-do-projeto.md` | Package layout, targets, `src/bin`, tests, examples, benches |
| `03-manifesto-e-identidade.md` | `[package]` identity fields and crates.io-visible metadata |
| `04-dependencias-e-semver.md` | Version requirements, sources, rename, target-specific deps, resolver |
| `05-features-e-cfg.md` | Additive features, optional deps, default, unification, resolver v2 |
| `06-workspaces.md` | Members, virtual roots, inheritance, shared lock and target dir |
| `07-configuracao-do-cargo.md` | Hierarchical config, precedence, `[build]`, `[net]`, `[http]`, `[target]`, aliases |
| `08-perfis-e-performance.md` | Dev/release/bench/test profiles, LTO, codegen units, incremental, timing |
| `09-build-scripts-e-ambiente.md` | `build.rs`, `cargo::` directives, `OUT_DIR`, `links`, env vars |
| `10-lockfile-e-reprodutibilidade.md` | Lock semantics, VCS policy, `--locked`, `--frozen`, `cargo update` |
| `11-registries-e-credenciais.md` | crates.io protocol, alternate registries, source replacement, credential providers |
| `12-publicacao-no-crates-io.md` | First publish, token, dry-run, upload, yank, owners, release flow |
| `13-empacotamento-e-qualidade.md` | `.crate` contents, include/exclude, size, README/license, docs.rs metadata |
| `14-seguranca-e-supply-chain.md` | Least privilege, tokens, vendoring, checksums, yanked deps, audit tools |
| `15-observabilidade-e-diagnostico.md` | `-v`/`-vv`, `CARGO_LOG`, `--timings`, metadata, tree, future-incompat |
| `16-ci-cd-e-automacao.md` | CI matrices, caching, MSRV, latest deps, publish jobs, cross builds |
| `17-troubleshooting.md` | Symptom, cause, fix, verification |
| `18-cheatsheet.md` | Commands, config keys, manifest fields, publish checklist |
| `99-exemplo-completo.md` | A production-grade library and workspace, annotated |

## Coverage contract

Statuses: `documented` = a Cargo Book section supports the rule; `verified` =
also checked against the local Cargo 1.100.1; `unverified` = outside the pinned
corpus or not reproducible here. Each concept group has 10 items; the workflow table below adds 30 command-level items. The overall target is 85% or better non-unverified.

### Identity and manifest

| # | Item | Status | Chapter |
|---|---|---|---|
| 1 | Package name rules and crates.io restrictions | documented | 03 |
| 2 | SemVer version and pre-release ordering | documented | 03 |
| 3 | Edition and `rust-version` | documented | 03 |
| 4 | Description, documentation, homepage, repository | documented | 03 |
| 5 | README discovery and `readme = false` | documented | 03 |
| 6 | SPDX license expression or license file | documented | 03 |
| 7 | Keywords and categories limits | documented | 03 |
| 8 | `include`/`exclude` packaging rules | documented | 13 |
| 9 | `publish` policy and private crates | documented | 12 |
| 10 | `package.metadata` for external tools | documented | 13 |

### Dependencies, features and workspaces

| # | Item | Status | Chapter |
|---|---|---|---|
| 1 | Caret/tilde/wildcard/comparison requirements | documented | 04 |
| 2 | Registry, git and path sources | documented | 04 |
| 3 | Dependency renaming and multiple locations | documented | 04 |
| 4 | Target-specific and dev/build dependencies | documented | 04 |
| 5 | Resolver v1/v2/v3 and MSRV fallback | documented | 04 |
| 6 | Additive features and optional dependencies | documented | 05 |
| 7 | Default features and `--no-default-features` | documented | 05 |
| 8 | Feature unification and `cargo tree -e features` | documented | 05 |
| 9 | Workspace members, default-members and inheritance | documented | 06 |
| 10 | Shared lockfile, target directory and profiles | documented | 06 |

### Configuration and registries

| # | Item | Status | Chapter |
|---|---|---|---|
| 1 | Hierarchical config discovery and merge | documented | 07 |
| 2 | Environment variables and `--config` precedence | documented | 07 |
| 3 | `[build]` jobs, target-dir, rustflags, incremental | documented | 07 |
| 4 | `[net]`, `[http]` and offline behavior | documented | 07 |
| 5 | `[target]` linker, runner and rustflags | documented | 07 |
| 6 | Alias and `[env]` configuration | documented | 07 |
| 7 | Sparse vs git registry protocol | documented | 11 |
| 8 | Alternate registry index and token | documented | 11 |
| 9 | Source replacement and `cargo vendor` | documented | 11 |
| 10 | Credential providers and `credentials.toml` | documented | 11 |

### Build, performance and diagnostics

| # | Item | Status | Chapter |
|---|---|---|---|
| 1 | Dev/release/test/bench defaults | documented | 08 |
| 2 | LTO, codegen units, panic and strip | documented | 08 |
| 3 | Incremental and debug-info trade-offs | documented | 08 |
| 4 | `--timings` and critical-path reading | documented | 08 |
| 5 | Build-script lifecycle and `OUT_DIR` | documented | 09 |
| 6 | `cargo::` directives and rerun-if rules | documented | 09 |
| 7 | `links` uniqueness and build metadata | documented | 09 |
| 8 | `CARGO_LOG` and verbose output | documented | 15 |
| 9 | `cargo metadata` and `cargo tree` | documented | 15 |
| 10 | Future-incompat reports and `cargo fix` | documented | 15 |

### Publishing, security and CI

| # | Item | Status | Chapter |
|---|---|---|---|
| 1 | First-publish token flow | documented | 12 |
| 2 | `cargo package` and `cargo publish --dry-run` | documented | 12 |
| 3 | `.crate` size limit and file listing | documented | 13 |
| 4 | Publish is permanent; yank semantics | documented | 12 |
| 5 | Owner and GitHub team management | documented | 12 |
| 6 | crates.io rejects deps from other registries | documented | 11 |
| 7 | Token storage and credential providers | documented | 11 |
| 8 | Vendor, checksum and `--locked` supply chain | documented | 14 |
| 9 | CI matrix, MSRV and latest-deps jobs | documented | 16 |
| 10 | crates.io server-side policy and docs.rs rendering | unverified | - |

The concept table has 49 documented items and 1 unverified item.

### Effective crate-building workflow

| # | Workflow item | Status | Chapter |
|---|---|---|---|
| 1 | `cargo new` / `cargo init` | documented | 02 |
| 2 | `cargo build` / `cargo check` | documented | 02 |
| 3 | `cargo run` (bin, example, `--` args) | documented | 02 |
| 4 | `cargo test` (unit, integration, doc) | documented | 02 |
| 5 | `cargo bench` | documented | 02, 08 |
| 6 | `cargo doc` / `cargo clean --doc` | documented | 02, 13 |
| 7 | `cargo add` / `cargo remove` | documented | 04 |
| 8 | `cargo update` (full and `-p`) | documented | 10 |
| 9 | `cargo tree` (invert, features, duplicates) | documented | 04, 15 |
| 10 | `cargo metadata` | documented | 15 |
| 11 | `cargo info` / `cargo search` | documented | 15 |
| 12 | `cargo pkgid` / `cargo locate-project` | documented | 15 |
| 13 | `cargo fetch` and offline builds | documented | 10 |
| 14 | `cargo clean` (all, `-p`, `--doc`, `--release`) | documented | 08, 18 |
| 15 | `cargo install` / `cargo uninstall` | documented | 01 |
| 16 | `cargo vendor` | documented | 11 |
| 17 | `cargo package` / `--list` | documented | 13 |
| 18 | `cargo publish` / `--dry-run` | documented | 12 |
| 19 | `cargo login` / `cargo logout` | documented | 11, 12 |
| 20 | `cargo owner` | documented | 12 |
| 21 | `cargo yank` | documented | 12 |
| 22 | `cargo generate-lockfile` | documented | 10 |
| 23 | `cargo fix` / edition migration | documented | 15 |
| 24 | `cargo rustc` | documented | 08 |
| 25 | `cargo report future-incompatibilities` | documented | 15 |
| 26 | `cargo fmt` | documented | 16, 18 |
| 27 | `cargo clippy` | documented | 16, 18 |
| 28 | `cargo config get` | verified | 07 |
| 29 | `cargo miri` (nightly component) | unverified | - |
| 30 | crates.io server-side publish policy | unverified | - |

That is 27 documented, 1 verified and 2 unverified workflow items. Combined: **77 non-unverified (76 documented + 1 verified) and 3 unverified out of 80 rows (96.25%)**, above the 85% floor. The unverified rows are nightly-only Miri and external crates.io/docs.rs service behavior.


## Citation contract

- `samples/book/src/reference/manifest.md:59` = one line.
- `samples/book/src/reference/manifest.md:59-69` = inclusive range.
- `samples/book/src/reference/manifest.md:59,69,74-89` = several ranges.
- A claim without a citation is either operational advice or explicitly marked
  `[INFERENCE]`.
- The sample tree is read-only: never edit it; regenerate it from the pinned
  Cargo source if it must change.

## How to use

1. Read this file for scope and version.
2. Load only the chapter matching the task from the map above.
3. For a disputed detail, follow the chapter's citation into `samples/`.
4. For a publish decision, read `03`, `12`, `13` and `14` in that order.
5. For a build-speed problem, read `08`, `15` and `16`.
6. For a "works on my machine" problem, read `07`, `10` and `17`.
