# 11 - Registries, fontes e credenciais

## Regra

Use o protocolo sparse para o crates.io, guarde tokens em credential providers (nunca em `config.toml` versionado), e diferencie três coisas que costumam ser confundidas:

- **registry**: índice + API de onde crates vêm e para onde você publica;
- **source replacement**: espelho ou vendor de um registry existente;
- **patch**: substituição de uma dependência específica.

## Registries

Um registry contém um índice pesquisável e pode oferecer API web para publicação (`samples/book/src/reference/registries.md:1-6`).

### Registry alternativo

Registry alternativo (`samples/book/src/reference/registries.md:18-35`):
```toml
# .cargo/config.toml
[registries]
my-registry = { index = "sparse+https://registry.example.com/index/" }
```

```toml
# Cargo.toml
[dependencies]
other-crate = { version = "1.0", registry = "my-registry" }
```

O índice pode ser git ou sparse, com prefixo `sparse+` (`samples/book/src/reference/registries.md:18-35`). Também aceita env var:

```bash
export CARGO_REGISTRIES_MY_REGISTRY_INDEX="sparse+https://registry.example.com/index/"
```

(`samples/book/src/reference/registries.md:47-53`)

### Publicar em registry alternativo

```bash
cargo login --registry=my-registry
cargo publish --registry=my-registry
```

O token pode vir de `--token` ou `CARGO_REGISTRIES_MY_REGISTRY_TOKEN` (`samples/book/src/reference/registries.md:58-73`). `registry.default` muda o padrão (`samples/book/src/reference/registries.md:75-82`); `package.publish` restringe os registries permitidos (`samples/book/src/reference/registries.md:84-96`).

### Protocolo

| Protocolo | URL | Comportamento |
|---|---|---|
| `sparse` | `sparse+https://...` | Baixa só metadados necessários via HTTPS |
| `git` | URL sem `sparse+` | Clona o índice inteiro |

(`samples/book/src/reference/registries.md:107-120`)

O crates.io suporta ambos; `registries.crates-io.protocol` controla, com default `"sparse"` (`samples/book/src/reference/config.md:1196-1206`). Sparse costuma ser bem mais rápido para resolver dependências novas.

## Credenciais

Tokens ficam em `$CARGO_HOME/credentials.toml` (`samples/book/src/reference/config.md:377-400`). O arquivo tem tabelas por registry:

```toml
[registry]
token = "..."

[registries.my-registry]
token = "..."
```

Variáveis equivalentes: `CARGO_REGISTRY_TOKEN` e `CARGO_REGISTRIES_<NAME>_TOKEN` (`samples/book/src/reference/config.md:397-405`).

### Credential providers

O default é `["cargo:token"]` (`samples/book/src/reference/config.md:1256-1263`). O provider `cargo:token` lê o arquivo e as variáveis `*_TOKEN`; se ele não estiver listado, essas variáveis não funcionam (`samples/book/src/reference/registry-authentication.md:35-42`).

Configuração recomendada:

```toml
# ~/.cargo/config.toml
[registry]
global-credential-providers = [
  "cargo:token",
  "cargo:libsecret",
  "cargo:macos-keychain",
  "cargo:wincred",
]
```

(`samples/book/src/reference/registry-authentication.md:15-30`)

Providers embutidos:

| Provider | Armazenamento |
|---|---|
| `cargo:token` | Texto plano em `credentials.toml` |
| `cargo:wincred` | Windows Credential Manager |
| `cargo:macos-keychain` | macOS Keychain |
| `cargo:libsecret` | GNOME Keyring/KDE Wallet/KeePassXC |
| `cargo:token-from-stdout <cmd>` | Token impresso por um subprocesso |

(`samples/book/src/reference/registry-authentication.md:35-80`)

Providers no fim da lista têm precedência (`samples/book/src/reference/config.md:1261-1263`). Para plugins, use `cargo-credential-*` e `[credential-alias]` quando o caminho tiver espaços (`samples/book/src/reference/registry-authentication.md:82-99`).

## Source replacement e vendor

Source replacement troca uma fonte por outra **com o mesmo conteúdo**. Não serve para patch nem para registry privado (`samples/book/src/reference/source-replacement.md:1-35`).

```bash
cargo vendor
```

O comando imprime a configuração necessária; adicione-a ao `.cargo/config.toml` (`samples/book/src/commands/cargo-vendor.md:1-20`):

```toml
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
```

(`samples/book/src/reference/source-replacement.md:44-69`)

Cada crate vendorizado tem `.cargo-checksum.json`, que protege contra modificação acidental, **não** contra alteração maliciosa (`samples/book/src/reference/source-replacement.md:145-151`).

## crates.io x dependências externas

O crates.io não aceita pacotes que dependem de código publicado fora dele (`samples/book/src/reference/specifying-dependencies.md:203-204`). Exceção: dev-dependencies (`samples/book/src/reference/specifying-dependencies.md:385-388`).

Consequência: se você usa registry privado, path ou git em dependência normal, o crate publicado precisa de `version` no crates.io ou deve ir para o mesmo registry privado.

## Verificação

```bash
cargo config get registries.crates-io.protocol
cargo login --registry=my-registry --token "$MY_TOKEN"  # cuidado: histórico do shell
cargo publish --dry-run --registry=my-registry
cargo logout --registry=my-registry
```

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `registry index not found` | `[registries.<name>]` ausente ou typo | Confira nome em config |
| Token ignorado | `cargo:token` fora dos providers | Inclua `cargo:token` |
| Token em texto plano | Provider ausente | Configure `libsecret`/Keychain/Wincred |
| Publicação no crates.io rejeitada | Dependência de fora do crates.io | Adicione `version` ou publique no mesmo registry |
| Vendor desatualizado | `cargo vendor` não rodou após mudança | Regenere e commite `vendor/` |
| Sparse não usado | `protocol = "git"` explícito | Remova ou mude para `"sparse"` |
