# 99 - Exemplo completo: workspace publicável

Exemplo de um workspace de produto com uma biblioteca publicada, um CLI privado,
configuração compartilhada e release por tag. Os manifestos abaixo foram
validados com `cargo metadata --no-deps` no Cargo 1.100.1.

## Árvore

```text
acme-widget/
├── Cargo.toml
├── Cargo.lock
├── README.md
├── LICENSE-MIT
├── LICENSE-APACHE
├── .cargo/
│   └── config.toml
├── crates/
│   ├── widget-core/
│   │   ├── Cargo.toml
│   │   ├── LICENSE-APACHE
│   │   ├── LICENSE-MIT
│   │   └── src/lib.rs
│   └── widget-cli/
│       ├── Cargo.toml
│       └── src/main.rs
└── .github/workflows/release.yml
```

## Raiz do workspace

```toml
[workspace]
members = ["crates/*"]
resolver = "3"

[workspace.package]
version = "0.4.1"
edition = "2024"
rust-version = "1.85"
license = "MIT OR Apache-2.0"
repository = "https://github.com/acme/widget"
homepage = "https://acme.example/widget"
keywords = ["parser", "widget"]
categories = ["parser-implementations"]
readme = "README.md"

[workspace.dependencies]
serde = { version = "1", default-features = false, features = ["derive"] }
thiserror = "2"

[workspace.lints.rust]
unsafe_code = "forbid"

[workspace.lints.clippy]
pedantic = { level = "warn", priority = -1 }
```

Por que:

- um lock e um `target/` para todos os membros (`samples/book/src/reference/workspaces.md:1-15`);
- `resolver = "3"` explícito em workspace virtual (`samples/book/src/reference/workspaces.md:59-88`);
- versões de dependência centralizadas (`samples/book/src/reference/workspaces.md:198-245`);
- lints herdáveis (`samples/book/src/reference/workspaces.md:246-274`).

## Biblioteca publicada

`crates/widget-core/Cargo.toml`:

Campos de identidade (`samples/book/src/reference/manifest.md:59-310`):
```toml
[package]
name = "acme-widget"
version.workspace = true
edition.workspace = true
rust-version.workspace = true
license.workspace = true
repository.workspace = true
homepage.workspace = true
keywords.workspace = true
categories.workspace = true
readme.workspace = true
description = "A small, fast widget parser for Acme"
documentation = "https://docs.rs/acme-widget"
publish = ["crates-io"]
include = ["/src", "/LICENSE-MIT", "/LICENSE-APACHE"]

[dependencies]
serde.workspace = true
thiserror.workspace = true

[features]
default = ["std"]
std = []

[lints]
workspace = true
```

`crates/widget-core/src/lib.rs`:

Target de biblioteca (`samples/book/src/reference/cargo-targets.md:13-19`):
```rust
#![cfg_attr(not(feature = "std"), no_std)]

/// Parses a widget expression.
pub fn parse(input: &str) -> &str {
    input
}
```

## CLI privado

`crates/widget-cli/Cargo.toml`:

Targets e required-features (`samples/book/src/reference/cargo-targets.md:28-53`, `:289-306`):
```toml
[package]
name = "acme-widget-cli"
version.workspace = true
edition.workspace = true
rust-version.workspace = true
license.workspace = true
repository.workspace = true
description = "CLI for acme-widget"
publish = false

[[bin]]
name = "acme-widget"
path = "src/main.rs"
required-features = ["cli"]

[dependencies]
acme-widget = { path = "../widget-core", version = "0.4.1" }

[features]
cli = []
```

`crates/widget-cli/src/main.rs`:

Target de binário (`samples/book/src/reference/cargo-targets.md:28-41`):
```rust
fn main() {
    println!("{}", acme_widget::parse("hello"));
}
```

O `path` + `version` permite build local e publish coerente (capítulo 04). O CLI
não é publicado (`publish = false`).

## Configuração do repositório

`.cargo/config.toml`:

Config de projeto (`samples/book/src/reference/config.md:410-1530`):
```toml
[build]
jobs = 8
incremental = true

[net]
retry = 3
git-fetch-with-cli = true

[registries.crates-io]
protocol = "sparse"

[alias]
b = "build"
t = "test"
p = "publish --dry-run --locked"
```

Isso é configuração de projeto, não segredo. Token fica no credential provider
(capítulo 11).

## Release por tag

`.github/workflows/release.yml`:

CI (`samples/book/src/guide/continuous-integration.md:5-25`):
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
      - run: cargo package -p acme-widget --list
      - run: cargo publish -p acme-widget --locked
        env:
          CARGO_REGISTRY_TOKEN: ${{ secrets.CARGO_REGISTRY_TOKEN }}
```

O token só existe no job de tag; o pacote é testado e listado antes do upload.

## Fluxo de desenvolvimento

```bash
cargo b --workspace
cargo t --workspace --all-features
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo package -p acme-widget --list
cargo p
```

## Fluxo de release

```bash
# 1. atualize versão em [workspace.package] e CHANGELOG
cargo update -w
cargo test --workspace --all-features --locked
cargo package -p acme-widget
cargo publish -p acme-widget --dry-run --locked

# 2. commit, tag e push (dispara o workflow)
git add -A && git commit -m "release: acme-widget 0.4.1"
git tag -a v0.4.1 -m "acme-widget 0.4.1"
git push origin main v0.4.1

# 3. se o publish falhar depois do upload, aguarde o índice; não republique a mesma versão
```

## O que este exemplo prova

- identidade completa e herdada sem duplicação;
- biblioteca publicável e CLI privado no mesmo workspace;
- config compartilhada sem segredo;
- release restrito a tag e `--locked`;
- comandos de verificação antes de cada passo.
