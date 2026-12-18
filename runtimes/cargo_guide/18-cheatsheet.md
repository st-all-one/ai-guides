# 18 - Cheatsheet

## Comandos essenciais

```bash
# criar
cargo new app --bin
cargo new lib --lib
cargo init

# dependências
cargo add serde --features derive
cargo add tokio --dev
cargo add my-crate --path ../my-crate
cargo remove serde
cargo update
cargo update -p serde --precise 1.0.228
cargo tree -i serde
cargo tree --duplicates
cargo tree -e features

# build/test
cargo build
cargo build --release
cargo build --profile release-lto
cargo build --timings
cargo check --workspace --all-targets
cargo test --workspace --all-features
cargo bench
cargo doc --no-deps --open

# lock/offline
cargo generate-lockfile
cargo fetch --locked
cargo build --locked
cargo build --frozen

# inspecionar
cargo metadata --format-version 1
cargo info serde
cargo pkgid
cargo locate-project

# qualidade
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo report future-incompatibilities --id 1
cargo fix --edition

# publicar
cargo package --list
cargo package
cargo publish --dry-run --locked
cargo publish --locked
cargo yank --version 1.0.1
cargo yank --version 1.0.1 --undo
cargo owner --add github-handle
cargo owner --add github:org:team

# registry
cargo login
cargo logout
cargo login --registry=my-registry
cargo publish --registry=my-registry
cargo vendor
```

## Template de manifesto de biblioteca

Chaves de config (`samples/book/src/reference/config.md:410-1530`):
```toml
[package]
name = "my-crate"
version = "0.1.0"
edition = "2024"
rust-version = "1.85"
description = "One sentence about the crate"
documentation = "https://docs.rs/my-crate"
readme = "README.md"
repository = "https://github.com/acme/my-crate"
license = "MIT OR Apache-2.0"
keywords = ["parser", "no-std"]
categories = ["parser-implementations", "no-std"]
include = ["/src", "/README.md", "/LICENSE-*"]
publish = ["crates-io"]

[dependencies]
serde = { version = "1", default-features = false, features = ["derive"] }

[dev-dependencies]
insta = "1"

[features]
default = ["std"]
std = []

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }

[package.metadata.docs.rs]
all-features = true
rustdoc-args = ["--cfg", "docsrs"]
```

## Campos do `[package]`

| Campo | Obrigatório | Dica |
|---|---|---|
| `name` | Cargo | Único no crates.io, ≤64 chars |
| `version` | registry | SemVer |
| `edition` | recomendado | `2024` |
| `rust-version` | recomendado | MSRV real |
| `description` | crates.io | Texto simples |
| `license`/`license-file` | crates.io | SPDX |
| `readme` | recomendado | Autodetectado |
| `repository` | recomendado | URL do fonte |
| `homepage`/`documentation` | opcional | Não duplique |
| `keywords`/`categories` | opcional | ≤5 cada |
| `include`/`exclude` | opcional | `package --list` |
| `publish` | opcional | `false` ou lista |
| `metadata` | opcional | Ferramentas externas |

## Config `.cargo/config.toml`

```toml
[build]
jobs = 8
incremental = true

[net]
retry = 3
git-fetch-with-cli = true

[http]
timeout = 30
# proxy = "http://proxy:3128"
# cainfo = "/etc/ssl/certs/ca.pem"

[target.x86_64-unknown-linux-gnu]
linker = "clang"
rustflags = ["-C", "link-arg=-fuse-ld=mold"]

[alias]
b = "build"
t = "test"
rr = "run --release"

[env]
RUST_BACKTRACE = "1"

[registry]
global-credential-providers = ["cargo:token", "cargo:libsecret"]
```

Precedência: `--config` > `CARGO_*` > `.cargo/config.toml` mais próximo > ancestrais > `$CARGO_HOME/config.toml` (`samples/book/src/reference/config.md:7-32`, `:212-256`).

## Perfis

Defaults de perfil (`samples/book/src/reference/profiles.md:261-330`):
```toml
[profile.dev]
debug = "line-tables-only"

[profile.dev.package."*"]
opt-level = 2
debug = false

[profile.release]
lto = "thin"
codegen-units = 1
strip = "symbols"

[profile.release-lto]
inherits = "release"
lto = "fat"
```

## Variáveis de ambiente

| Variável | Uso |
|---|---|
| `CARGO_HOME` | Cache/config global |
| `CARGO_TARGET_DIR` | Diretório de build |
| `CARGO_REGISTRY_TOKEN` | Token crates.io |
| `CARGO_REGISTRIES_<NAME>_TOKEN` | Token de registry |
| `CARGO_NET_OFFLINE` | Offline |
| `CARGO_INCREMENTAL` | 0/1 |
| `CARGO_LOG` | Log interno |
| `CARGO_BUILD_JOBS` | Paralelismo |
| `RUSTC_WRAPPER` | Ex.: `sccache` |
| `RUSTFLAGS` | Flags de compilação |

## Checklist de publicação

```text
[ ] version bumped + CHANGELOG
[ ] README and license present
[ ] description/keywords/categories filled
[ ] rust-version tested
[ ] Cargo.lock committed
[ ] cargo test --workspace --all-features --locked
[ ] cargo package --list reviewed (no secrets/assets)
[ ] .crate size < 10MB
[ ] cargo publish --dry-run --locked
[ ] cargo publish --locked
[ ] git tag vX.Y.Z pushed
[ ] release notes + owners check
```

## Diagnóstico rápido

```bash
cargo -v build                 # comando real
cargo -vv build                # build scripts
CARGO_LOG=debug cargo build    # log interno
cargo build --timings          # perfil de tempo
cargo tree -i <crate>          # por que veio
cargo tree --duplicates        # builds repetidos
cargo metadata --format-version 1 | jq .workspace_root
cargo config get <key>         # valor efetivo
```

## Arquivos

| Arquivo | Papel |
|---|---|
| `Cargo.toml` | Manifesto do pacote/workspace |
| `Cargo.lock` | Resolução exata |
| `.cargo/config.toml` | Configuração por diretório |
| `$CARGO_HOME/config.toml` | Configuração global |
| `$CARGO_HOME/credentials.toml` | Token (segredo) |
| `target/` | Artefatos |
| `target/package/` | `.crate` gerado |
| `target/cargo-timings/` | Relatório de tempo |
