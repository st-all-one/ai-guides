# 08 - Perfis, performance de build e de runtime

## Regra

Meça antes de otimizar. O perfil `dev` prioriza feedback rápido; `release` prioriza runtime. Não ligue LTO no `dev`,
não desligue debug assertions no `release` sem entender o custo, e configure overrides de dependências em vez de
recompilar tudo com `opt-level = 3`.

## Perfis embutidos

Cargo tem `dev`, `release`, `test` e `bench` (`samples/book/src/reference/profiles.md:1-7`).

| Perfil | Default de | `opt-level` | `debug` | `lto` | `incremental` | `codegen-units` |
|---|---|---|---|---|---|---|
| `dev` | `build`, `run`, `check` | 0 | true | false | true | 256 |
| `release` | `install`, `--release` | 3 | false | false | false | 16 |
| `test` | `cargo test` | herda `dev` | true | false | true | 256 |
| `bench` | `cargo bench` | herda `release` | false | false | false | 16 |

Fonte: `samples/book/src/reference/profiles.md:261-330`.

## Ajustes por tipo de trabalho

### Desenvolvimento rápido

```toml
[profile.dev]
debug = "line-tables-only"

[profile.dev.package."*"]
debug = false
opt-level = 2

[profile.debugging]
inherits = "dev"
debug = true
```

Reduzir debug info acelera codegen e link; otimizar dependências uma vez acelera a execução de testes, mas aumenta o tempo
de compilação delas (`samples/book/src/guide/build-performance.md:26-55`). O perfil `debugging` é opt-in para depurar.

### Release de produção

```toml
[profile.release]
lto = "thin"
codegen-units = 1
strip = "symbols"
panic = "abort"
```

- `lto = "thin"` costuma equilibrar ganho e tempo; `"fat"` otimiza mais e demora mais
  (`samples/book/src/reference/profiles.md:162-190`).
- `codegen-units = 1` melhora código gerado e reduz paralelismo
  (`samples/book/src/reference/profiles.md:239-252`).
- `strip` remove símbolos/debug info (`samples/book/src/reference/profiles.md:108-129`).
- `panic = "abort"` elimina unwinding; testes, benches, build scripts e proc-macros ignoram o setting
  (`samples/book/src/reference/profiles.md:192-214`).

### Benchmark honesto

Perfis e defaults (`samples/book/src/reference/profiles.md:261-330`):
```toml
[profile.bench]
inherits = "release"
debug = 1
```

```bash
cargo bench
```

## Overrides

- Pacote específico: `[profile.dev.package.foo] opt-level = 3`
  (`samples/book/src/reference/profiles.md:433-448`).
- Todas as dependências: `[profile.dev.package."*"]`
  (`samples/book/src/reference/profiles.md:453-459`).
- Build scripts e proc-macros: `[profile.dev.build-override]`
  (`samples/book/src/reference/profiles.md:462-470`).

Perfis só são lidos no manifesto raiz do workspace
(`samples/book/src/reference/profiles.md:21-23`). Config `.toml` pode sobrepor um perfil do manifesto
(`samples/book/src/reference/profiles.md:25-30`).

## Performance de build

| Técnica | Ganho | Custo | Fonte |
|---|---|---|---|
| `debug = "line-tables-only"` no dev | Codegen e link mais rápidos | Debug de variáveis pior | `samples/book/src/guide/build-performance.md:26-55` |
| Linker alternativo (mold, lld, wild) | Link mais rápido | Pode faltar suporte a C/C++ | `samples/book/src/guide/build-performance.md:103-122` |
| Remover deps/features não usadas | Build menor | Esforço de análise | `samples/book/src/guide/build-performance.md:150-199` |
| `sccache` via `RUSTC_WRAPPER` | Cache compartilhado | Cache frio/erros de hash | `samples/book/src/reference/build-cache.md:91-97` |
| Cranelift no dev | Codegen mais rápido | Nightly, runtime pior | `samples/book/src/guide/build-performance.md:56-83` |
| Frontend paralelo | Build mais rápido | Nightly, `-Zthreads` | `samples/book/src/guide/build-performance.md:84-102` |
| Unificação de features do workspace | Menos rebuilds | Nightly; pode mascarar bugs | `samples/book/src/guide/build-performance.md:123-149` |

## Diagnóstico

```bash
cargo build --timings
cargo tree --duplicates
cargo tree -e features -i serde
cargo build -v
CARGO_LOG=cargo::core::compiler=trace cargo build
```

`--timings` gera `target/cargo-timings/cargo-timing.html` com unidades, concorrência, tempo de codegen e build scripts
(`samples/book/src/reference/timings.md:1-13`). Leia o caminho crítico e as dependências lentas antes de mexer em flags
(`samples/book/src/reference/timings.md:45-55`).

## Layout de artefatos

Sem `--target`, `dev` e `test` vão para `target/debug/`, `release` e `bench` para `target/release/`, e perfis customizados
para `target/<profile>/`. Com `--target`, tudo vai para `target/<triple>/<profile>/`
(`samples/book/src/reference/build-cache.md:1-50`). Isso importa: com `--target`, build scripts e proc-macros são
compilados separadamente para o host e não compartilham `RUSTFLAGS`
(`samples/book/src/reference/build-cache.md:51-55`).

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `dev` lento após override | `opt-level` alto nas deps | Meça com `--timings`; use `package."*"` só se valer |
| Release não ficou menor | `strip` não configurado | `strip = "symbols"` |
| LTO explode tempo de link | `lto = true` em projeto grande | Tente `"thin"` |
| Benchmark instável | Perfil de teste/debug | Use `--release`/`bench` e fixe CPU |
| Build duplica dependências | Features divergentes | `cargo tree --duplicates`, alinhe features |

## Limpeza e flags locais

```bash
cargo clean                 # apaga target/ inteiro
cargo clean -p my-crate     # só um pacote
cargo clean --doc          # só target/doc
cargo clean --release      # só artefatos de release
cargo rustc --release --bin app -- -C target-cpu=native
```

`cargo clean` sem opções apaga todo o `target/` (`samples/book/src/commands/cargo-clean.md:10-15`); `-p` limita a pacotes (`samples/book/src/commands/cargo-clean.md:26-29`); `--doc` e `--release` limitam o escopo (`samples/book/src/commands/cargo-clean.md:50-58`).

`cargo rustc` compila o pacote e passa argumentos extras **apenas à invocação final** do compilador, não às dependências. Exige um único target; use `--lib`/`--bin` para selecionar (`samples/book/src/commands/cargo-rustc.md:10-29`). Para flags em todos os processos, use `RUSTFLAGS` ou `build.rustflags`.
