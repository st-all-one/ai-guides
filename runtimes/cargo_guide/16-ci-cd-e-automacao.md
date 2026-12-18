# 16 - CI/CD e automação

## Regra

O CI deve provar quatro coisas separadamente: build/test no lock, compatibilidade com toolchains/plataformas, MSRV, e artefato de publicação. Rode `--locked` no caminho principal, cacheie só o necessário, e restrinja o job de publicação a tags protegidas.

## Job mínimo

O exemplo abaixo é o padrão do Cargo Book para GitHub Actions, com matriz de canais (`samples/book/src/guide/continuous-integration.md:5-25`):

```yaml
name: Cargo Build & Test
on: [push, pull_request]
env:
  CARGO_TERM_COLOR: always
jobs:
  build_and_test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        toolchain: [stable, beta, nightly]
    steps:
      - uses: actions/checkout@v6
      - run: rustup update ${{ matrix.toolchain }} && rustup default ${{ matrix.toolchain }}
      - run: cargo build --verbose --locked
      - run: cargo test --verbose --locked
```

Falha em qualquer canal derruba o job inteiro; se beta/nightly não devem bloquear, use `continue-on-error`.

## Cache

Cacheie o subset recomendado, não `$CARGO_HOME` inteiro:

- `.crates.toml`, `.crates2.json`, `bin/`
- `registry/index/`, `registry/cache/`, `git/db/`

(`samples/book/src/guide/cargo-home.md:54-70`)

Para `target/`, use chave que inclua `Cargo.lock`, toolchain e target. Cache de `target/` acelera, mas pode mascarar rebuilds; tenha um job sem cache para validar de vez em quando.

## Jobs que valem a pena

| Job | Comando | Objetivo |
|---|---|---|
| Build/test | `cargo test --workspace --all-targets --locked` | Correção no lock |
| All features | `cargo test --workspace --all-features` | Combinações de features |
| No default | `cargo check --workspace --no-default-features` | `no_std`/base |
| Clippy | `cargo clippy --workspace --all-targets -- -D warnings` | Lints |
| Format | `cargo fmt --all -- --check` | Estilo |
| Docs | `cargo doc --workspace --no-deps` | Doc quebra build |
| MSRV | `cargo hack check --rust-version --workspace --all-targets --ignore-private` | `rust-version` honesta (`samples/book/src/guide/continuous-integration.md:135-170`) |
| Latest deps | `cargo update && cargo test` com `continue-on-error` | Detecta quebra futura (`samples/book/src/guide/continuous-integration.md:100-135`) |
| Warnings | `CARGO_BUILD_WARNINGS=deny cargo build --locked` | Sem warnings no branch (`samples/book/src/guide/continuous-integration.md:170-200`) |
| Package | `cargo package --list && cargo package` | Artefato publicável |
| Publish dry-run | `cargo publish --dry-run --locked` | Valida manifesto/token sem upload |

Os jobs de MSRV e latest-deps usam ferramentas/flags conforme o exemplo oficial; adapte à sua matriz.

## Publicação

Base do exemplo oficial (`samples/book/src/guide/continuous-integration.md:5-25`):
```yaml
name: release
on:
  push:
    tags: ["v*"]
permissions:
  contents: read
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: crates-io
    steps:
      - uses: actions/checkout@v6
      - run: rustup update stable && rustup default stable
      - run: cargo test --workspace --all-features --locked
      - run: cargo package --list
      - run: cargo publish --locked
        env:
          CARGO_REGISTRY_TOKEN: ${{ secrets.CARGO_REGISTRY_TOKEN }}
```

Boas práticas:

- Job só em tag (`v*`) e ambiente protegido.
- Token em secret, nunca em `Cargo.toml`/config.
- `--locked` para não resolver deps novas no release.
- `cargo package --list` antes do upload.
- `--dry-run` em PR; publish real só em tag.
- Para workspace, publique na ordem de dependência (`cargo publish -p ...`).

## Matriz de plataforma e cross

- Declare dependências por target no manifesto (`samples/book/src/reference/specifying-dependencies.md:419-441`).
- Use `cargo build --target <triple>`; os artefatos vão para `target/<triple>/<profile>/` (`samples/book/src/reference/build-cache.md:40-55`).
- Configure linker/runner em `.cargo/config.toml` (`samples/book/src/reference/config.md:1341-1453`).
- Ferramentas externas: `cross`, `cargo-zigbuild`, `cargo-nextest`, `cargo-hack`, `cargo-msrv`.

## Determinismo

```bash
cargo fetch --locked
cargo build --frozen --offline
cargo test --frozen --offline
```

`--frozen` equivale a `--locked` + `--offline` (`samples/book/src/commands/cargo.md:243-245`). Use em jobs que precisam provar que nada da rede foi necessário.

## Artefatos do CI

- `target/cargo-timings/cargo-timing.html` em jobs de performance.
- `target/package/*.crate` no job de release.
- `cargo metadata`/`cargo tree` quando precisar explicar uma resolução.
- Logs `-vv` só em falha (ruído).

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| CI passa, release falha | Token/permissão só no job de publish | Teste `--dry-run` no mesmo ambiente |
| Build local ≠ CI | Lock não versionado | `--locked` + commit do lock |
| Cache envenenado | `target/` compartilhado entre toolchains | Chave inclui toolchain/target |
| MSRV quebrada | Deps novas exigem Rust maior | Resolver 3/fallback + job MSRV |
| Latest-deps vermelho sempre | Ecossistema mudou | `continue-on-error` + issue automática |
| Publish duplicado | Workflow rodou duas vezes | Tag única + concorrência `concurrency` |
| Job de PR publica | Falta `if: startsWith(github.ref, 'refs/tags/')` | Restrinja o job |
