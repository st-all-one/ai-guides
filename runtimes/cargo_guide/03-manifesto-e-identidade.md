# 03 - Manifesto e identidade do pacote

## Regra

A identidade de um pacote é o contrato que o crates.io e os consumidores veem:
`name`, `version`, `description`, `license`, `repository`, `readme`,
`rust-version`, `keywords`, `categories` e `publish`. Preencha todos, mantenha-os
honestos e teste o pacote como ele será publicado, não como ele está no checkout.

## Campos de `[package]`

O manifesto é TOML e o único campo obrigatório para o Cargo é `name`; registries
podem exigir mais (`samples/book/src/reference/manifest.md:59-69`).

| Campo | Regra | Fonte |
|---|---|---|
| `name` | Letras, dígitos, `-` e `_`; não vazio. crates.io: ASCII, sem nomes reservados/Windows, até 64 caracteres | `samples/book/src/reference/manifest.md:74-89` |
| `version` | SemVer com `major.minor.patch`; opcional localmente (default `0.0.0`), obrigatório para publicar | `samples/book/src/reference/manifest.md:93-120` |
| `authors` | Deprecado; não use como fonte de identidade | `samples/book/src/reference/manifest.md:122-130` |
| `edition` | `2024` no `cargo new` atual; ausente significa 2015 | `samples/book/src/reference/manifest.md:139-159` |
| `rust-version` | MSRV declarada; use-a para podar dependências incompatíveis | `samples/book/src/reference/manifest.md:161-165` |
| `description` | Texto simples, não Markdown; crates.io exige | `samples/book/src/reference/manifest.md:167-178` |
| `documentation` | URL de docs; sem ela o crates.io aponta para docs.rs | `samples/book/src/reference/manifest.md:180-193` |
| `readme` | Caminho para o README; autodescoberta de `README.md`, `README.txt` ou `README`; `readme = false` suprime | `samples/book/src/reference/manifest.md:195-212` |
| `homepage` | Só se houver site próprio; não duplique `documentation`/`repository` | `samples/book/src/reference/manifest.md:214-227` |
| `repository` | URL do repositório-fonte | `samples/book/src/reference/manifest.md:229-238` |
| `license`/`license-file` | SPDX 2.3; crates.io exige um dos dois | `samples/book/src/reference/manifest.md:240-280` |
| `keywords` | Máx. 5; ASCII; ≤20 chars; começa alfanumérico; `_`, `-`, `+` | `samples/book/src/reference/manifest.md:282-296` |
| `categories` | Máx. 5; slugs exatos de `crates.io/category_slugs` | `samples/book/src/reference/manifest.md:298-309` |
| `publish` | Lista de registries permitidos, ou `false` | `samples/book/src/reference/manifest.md:460-481` |
| `metadata` | Ignorado pelo Cargo; espaço para ferramentas | `samples/book/src/reference/manifest.md:483-513` |

`version` é obrigatório para publicar
(`samples/book/src/reference/manifest.md:118-120`). `description` e `license`
(ou `license-file`) também são exigidos pelo crates.io
(`samples/book/src/reference/manifest.md:178`, `samples/book/src/reference/manifest.md:277`).

## Exemplo de identidade completa

Este manifesto é uma composição nossa dos campos documentados; valide com
`cargo metadata --no-deps`:

Campos e limites: `samples/book/src/reference/manifest.md:59-69`.
```toml
[package]
name = "acme-widget"
version = "0.4.1"
edition = "2024"
rust-version = "1.85"
description = "A small, fast widget parser for Acme"
documentation = "https://docs.rs/acme-widget"
readme = "README.md"
homepage = "https://acme.example/widget"
repository = "https://github.com/acme/widget"
license = "MIT OR Apache-2.0"
keywords = ["parser", "widget", "no-std"]
categories = ["parser-implementations", "no-std"]
include = ["/src", "/README.md", "/LICENSE-*"]
publish = ["crates-io"]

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

Não invente `homepage` igual a `repository`: a documentação diz explicitamente
para não tornar `homepage` redundante com `documentation` ou `repository`
(`samples/book/src/reference/manifest.md:222-227`).

## Estratégia de nome e versão

- Nome: curto, pronunciável, sem hífen ambíguo, buscável, e coerente com o crate
  raiz. O crates.io é first-come-first-served (`samples/book/src/reference/publishing.md:44-45`).
- Versão: siga SemVer; consumidores consideram compatível enquanto o componente
  mais à esquerda não-zero não mudar (`samples/book/src/reference/manifest.md:110-116`).
- Pré-release: `1.0.0-alpha.11` > `1.0.0-alpha.4`; metadados após `+` são
  informativos (`samples/book/src/reference/manifest.md:100-107`).
- `0.x`: trate cada minor como potencialmente incompatível; reserve `0.0.x`
  para API permanentemente instável (`samples/book/src/reference/resolver.md:588-590`).
- `rust-version`: é promessa de MSRV. Verifique-a em CI; o resolver v3 usa
  `fallback` por padrão em edition 2024 (`samples/book/src/reference/resolver.md:520-530`).

## `include`, `exclude` e `publish`

- `include` e `exclude` são mutuamente exclusivos; `include` vence (`samples/book/src/reference/manifest.md:391-392`).
- Se nenhum for definido, o Cargo usa gitignore/arquivos ocultos e sempre omite
  subpacotes e `target/` (`samples/book/src/reference/manifest.md:384-410`).
- `Cargo.toml`, `Cargo.lock` minimizado e `license-file` sempre entram (`samples/book/src/reference/manifest.md:412-419`).
- `publish = false` é o freio explícito para um crate privado; omitir `version`
  também impede publicar (`samples/book/src/reference/manifest.md:470-478`).
- Com um único registry em `publish`, `cargo publish` o usa sem `--registry` (`samples/book/src/reference/manifest.md:480-481`).

## Verificação

```bash
cargo metadata --no-deps --format-version 1 | jq '.packages[0] | {name, version, license, repository, rust_version}'
cargo package --list
cargo publish --dry-run
```

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `cargo publish` reclama de `description`/`license` | Campo ausente | Preencha `description` e `license`/`license-file` |
| Pacote com 20 MB | Artefatos ou dados de teste no `.crate` | `cargo package --list`; use `exclude`/`include` |
| docs.rs mostra página errada | `documentation` aponta para outro lugar | Remova o campo ou corrija a URL |
| Consumidor não acha a versão | `publish` restringe a registry | Ajuste `publish` ou use `--registry` |
| `homepage` e `repository` iguais | Identidade redundante | Remova `homepage` |
