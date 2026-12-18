# 10 - Cargo.lock, reprodutibilidade e atualizações

## Regra

`Cargo.toml` declara o universo; `Cargo.lock` registra a escolha exata. Versione o lock em aplicações, workspaces e CI que precisa ser determinístico; em bibliotecas ele não afeta consumidores, mas ainda estabiliza o desenvolvimento. Nunca edite o lock à mão.

## Dois arquivos, dois papéis

- `Cargo.toml` descreve dependências de forma ampla e é escrito por você.
- `Cargo.lock` contém a informação exata e é mantido pelo Cargo; não edite manualmente.

Fonte: `samples/book/src/guide/cargo-toml-vs-cargo-lock.md:1-16`.

O lock garante os mesmos commits e versões em tempos e máquinas diferentes. Isso ajuda `git bisect`, CI sem falhas externas e builds consistentes entre contribuidores (`samples/book/src/guide/cargo-toml-vs-cargo-lock.md:55-80`).

## Versionar ou não

O `cargo new` versiona `Cargo.lock` por padrão, mas a decisão depende do projeto (`samples/book/src/faq.md:105-110`).

| Tipo de projeto | Recomendação | Motivo |
|---|---|---|
| Aplicação, binário, CLI | Versionar | Build reproduzível e auditoria de dependências |
| Workspace de produto | Versionar | Um lock para todos os membros (`samples/book/src/reference/workspaces.md:9-12`) |
| Biblioteca publicada | Opcional | Consumidores ignoram o lock; útil para CI e MSRV (`samples/book/src/faq.md:131-145`) |
| Exemplo didático | Opcional | Menos ruído, menos determinismo |

O lock **não** afeta consumidores de uma biblioteca: só o `Cargo.toml` afeta. `cargo install` escolhe as últimas dependências a menos que receba `--locked` (`samples/book/src/faq.md:131-145`).

## Comandos e contratos

| Comando | Contrato |
|---|---|
| `cargo generate-lockfile` | Cria o lock sem buildar |
| `cargo update` | Atualiza todas as dependências no lock (`samples/book/src/commands/cargo-update.md:1-8`) |
| `cargo update -p serde` | Atualização conservadora: só o pacote pedido |
| `cargo update -p serde --precise 1.0.228` | Fixa uma versão exata |
| `cargo fetch` | Baixa dependências para uso offline |
| `cargo build --locked` | Falha se o lock precisaria mudar (`samples/book/src/commands/cargo.md:216-226`) |
| `cargo build --offline` | Usa só o que está local (`samples/book/src/commands/cargo.md:229-240`) |
| `cargo build --frozen` | `--locked` + `--offline` (`samples/book/src/commands/cargo.md:243-245`) |

`cargo update <spec>` só muda o pacote especificado; transitivas só mudam se forem necessárias para atualizar o alvo (`samples/book/src/commands/cargo-update.md:11-24`).

## Fluxo recomendado

```bash
# desenvolvimento
cargo update -p some-crate --dry-run
cargo update -p some-crate
cargo test --locked

# CI
cargo fetch --locked
cargo build --locked --workspace --all-targets
cargo test --locked --workspace --all-features

# investigar por que uma versão foi escolhida
cargo tree -i some-crate
cargo tree --duplicates
```

Verificação de que o lock está atualizado:

```bash
git diff --exit-code -- Cargo.lock
```

## Onde o lock fica

O lock do workspace fica na raiz (`samples/book/src/reference/workspaces.md:9-12`). O caminho pode ser sobrescrito por `resolver.lockfile-path` (`samples/book/src/reference/config.md:1124-1135`).

## Conflitos de merge

O lock é um arquivo gerado. Resolva conflito regenerando:

```bash
git checkout --theirs Cargo.lock  # ou descarte as duas versões
cargo update -p <crate-containing-conflict>
cargo test --locked
```

A FAQ reconhece o lock como fonte de conflitos e recomenda estratégias de atualização via CI (`samples/book/src/faq.md:140-145`).

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `--locked` falha | Cargo.toml mudou e lock não foi atualizado | Rode `cargo update -p ...` e commite o lock |
| Versão muda entre máquinas | Lock não versionado | Versione ou use `--locked` com lock em artefato |
| `cargo install` pegou versão nova | Sem `--locked` | `cargo install --locked <crate>` |
| Offline falha | Dependência não baixada | `cargo fetch --locked` antes |
| Merge conflict recorrente | Dois ramos atualizaram deps | Regenere o lock em vez de resolver linha a linha |
