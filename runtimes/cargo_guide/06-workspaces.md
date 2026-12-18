# 06 - Workspaces

## Regra

Use um workspace quando vários pacotes compartilham um lockfile, um `target/`,
perfis e versionamento de dependências. O workspace não compartilha versões de
pacote automaticamente: `workspace.package` só fornece valores para herança
explícita.

## Por que

Um workspace é uma coleção de pacotes gerenciados juntos. Os membros
compartilham:

- comandos como `cargo check --workspace`;
- um único `Cargo.lock` na raiz;
- um diretório de saída `target/` na raiz;
- metadados comuns via `workspace.package`;
- `[patch]`, `[replace]` e `[profile.*]` apenas do manifesto raiz.

Fonte: `samples/book/src/reference/workspaces.md:1-15`.

## Root package vs virtual workspace

Manifesto de workspace (`samples/book/src/reference/workspaces.md:33-58`):
```toml
# raiz com pacote
[workspace]
[package]
name = "app"
version = "0.1.0"
```

```toml
# raiz virtual: só workspace
[workspace]
members = ["crates/*"]
resolver = "3"
```

No workspace virtual não há `package.edition` para inferir o resolver, então
declare `resolver` explicitamente
(`samples/book/src/reference/workspaces.md:59-88`). No workspace com root
package, o pacote raiz é o default quando não se passa `-p`; no virtual, todos os
membros são o default (`samples/book/src/reference/workspaces.md:132-145`).

## Membros

```toml
[workspace]
members = ["member1", "path/to/member2", "crates/*"]
exclude = ["crates/foo", "path/to/other"]
```

- Path dependencies dentro do diretório do workspace viram membros
  automaticamente (`samples/book/src/reference/workspaces.md:90-108`).
- `members` aceita globs (`samples/book/src/reference/workspaces.md:110-114`).
- `exclude` remove caminhos que o glob traria
  (`samples/book/src/reference/workspaces.md:117-123`).
- A recomendação oficial é manter membros em um diretório plano como `crates/`
  e usar `members = ["crates/*"]`
  (`samples/book/src/reference/workspaces.md:112-114`).

## Herança

```toml
[workspace.package]
version = "1.2.3"
edition = "2024"
license = "MIT OR Apache-2.0"
repository = "https://github.com/acme/widget"

[workspace.dependencies]
serde = { version = "1.0.228", features = ["derive"] }
```

Membro:

```toml
[package]
name = "widget-core"
version.workspace = true
edition.workspace = true
license.workspace = true

[dependencies]
serde.workspace = true
```

- `workspace.package` aceita `authors`, `categories`, `description`,
  `documentation`, `edition`, `exclude`, `homepage`, `include`, `keywords`,
  `license`, `license-file`, `publish`, `readme`, `repository`, `rust-version` e
  `version` (`samples/book/src/reference/workspaces.md:151-198`).
- `license-file` e `readme` são relativos à raiz do workspace; `include`/`exclude`
  são relativos ao pacote (`samples/book/src/reference/workspaces.md:188-190`).
- `workspace.dependencies` não pode declarar dependência opcional; features são
  aditivas (`samples/book/src/reference/workspaces.md:198-226`).
- `workspace.lints` centraliza níveis de lint por membro
  (`samples/book/src/reference/workspaces.md:246-274`).

## Perfis e patch

`[profile.*]`, `[patch]` e `[replace]` só valem no root manifest; um membro que
os declare tem a seção ignorada
(`samples/book/src/reference/workspaces.md:9-15`). Isso é intencional: um perfil
por workspace evita surpresas de build.

## Seleção de pacotes

| Comando | Efeito |
|---|---|
| `cargo build` no root | `default-members`, ou root package |
| `cargo build -p foo` | Um membro |
| `cargo build --workspace` | Todos |
| `cargo test -p foo --features foo/x` | Feature de membro específico |

`default-members` define o que roda no root sem flags
(`samples/book/src/reference/workspaces.md:132-145`).

## Publicação em workspace

1. Resolva e trave o workspace: `cargo update --workspace`.
2. Empacote cada membro: `cargo package -p <crate> --list`.
3. Dry-run na ordem de dependência: `cargo publish -p <crate> --dry-run`.
4. Publique de folha para raiz; espere o índice antes do próximo.
5. Use `--workspace` só quando o registry aceitar publicações interdependentes
   e a ordem puder ser resolvida; em caso de dúvida, publique um por vez.

`cargo publish -p` aceita package selection e `--workspace` publica todos os
membros (`samples/book/src/commands/cargo-publish.md:81-120`).

## Verificação

```bash
cargo metadata --no-deps --format-version 1 | jq '{workspace_root, workspace_members}'
cargo tree -p widget-core
cargo check --workspace --all-targets
cargo test --workspace --all-features
```

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Perfil do membro ignorado | Perfis só valem no root | Mova `[profile.*]` para a raiz |
| Versões divergentes entre membros | Cada membro fixou sem herdar | Use `workspace.dependencies` |
| `cargo publish` falha no segundo crate | Ordem ou índice ainda não atualizado | Publique folha→raiz e aguarde o índice |
| `default-members` não respeitado | Você passou `--workspace`/`-p` | Flags explícitas vencem |
| Config local de membro ignorada | Cargo não lê `.cargo/config.toml` de membros quando invocado no root | Rode do diretório do membro ou use `--config` (`samples/book/src/reference/config.md:34-40`) |
