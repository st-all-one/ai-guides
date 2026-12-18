# 02 - Estrutura do projeto e targets

## Regra

Deixe o layout convencional fazer o trabalho: `src/lib.rs` para a biblioteca,
`src/main.rs` para o binário principal, `src/bin/` para binários extras,
`tests/` para testes de integração, `examples/` para exemplos e `benches/` para
benchmarks. Só declare `[lib]`, `[[bin]]`, `[[test]]`, `[[example]]` ou
`[[bench]]` quando precisar mudar nome, caminho, harness ou features exigidas.

## Layout padrão

O layout abaixo é o documentado em `samples/book/src/guide/project-layout.md:6-34`.

```text
.
├── Cargo.lock
├── Cargo.toml
├── src/
│   ├── lib.rs
│   ├── main.rs
│   └── bin/
│       ├── named-executable.rs
│       └── multi-file-executable/
│           ├── main.rs
│           └── some_module.rs
├── benches/
├── examples/
└── tests/
```

As regras associadas são:

- `Cargo.toml` e `Cargo.lock` ficam na raiz do pacote (`samples/book/src/guide/project-layout.md:36-37`).
- Código-fonte fica em `src/`; o padrão da biblioteca é `src/lib.rs` e o do executável é `src/main.rs` (`samples/book/src/guide/project-layout.md:38-41`).
- Outros executáveis vão em `src/bin/` (`samples/book/src/guide/project-layout.md:41`).
- Benchmarks, exemplos e testes de integração vão em `benches/`, `examples/` e `tests/` (`samples/book/src/guide/project-layout.md:42-44`).
- Quando um target multi-arquivo precisa de módulos, use um subdiretório com `main.rs`; o nome do executável é o nome do diretório (`samples/book/src/guide/project-layout.md:46-49`).

Convenção de nomes: binários, exemplos, benches e testes de integração em
`kebab-case`; módulos internos em `snake_case`
(`samples/book/src/guide/project-layout.md:51`).

## Targets

Um pacote é composto por targets que o Cargo compila em crates
(`samples/book/src/reference/cargo-targets.md:3-8`).

| Target | Descoberta padrão | Observações |
|---|---|---|
| Biblioteca | `src/lib.rs` | Só uma por pacote; nome padrão é o do pacote com `-` → `_` (`samples/book/src/reference/cargo-targets.md:13-19`) |
| Binário | `src/main.rs` e `src/bin/*.rs` | Pode usar a API pública da biblioteca (`samples/book/src/reference/cargo-targets.md:28-41`) |
| Exemplo | `examples/*.rs` | Compilado em `target/debug/examples` (`samples/book/src/reference/cargo-targets.md:55-59`) |
| Teste de integração | `tests/*.rs` | Cada arquivo é uma crate separada (`samples/book/src/reference/cargo-targets.md:111-119`) |
| Benchmark | `benches/*.rs` | Usa `cargo bench` (`samples/book/src/reference/cargo-targets.md:144`) |

Testes unitários ficam dentro da biblioteca/binários e acessam APIs privadas;
testes de integração são um executável separado e só acessam a API pública
(`samples/book/src/reference/cargo-targets.md:86-94`). Cada teste de integração
vira um binário; muitos arquivos pequenos custam compilação. Se isso doer,
agrupe em um único teste com módulos
(`samples/book/src/reference/cargo-targets.md:125-132`).

## `required-features`

Um target pode exigir features. Se alguma não estiver ativa, ele é pulado. Vale
para `[[bin]]`, `[[bench]]`, `[[test]]` e `[[example]]`; não tem efeito em `[lib]`
(`samples/book/src/reference/cargo-targets.md:289-306`).

```toml
[features]
postgres = []
tools = []

[[bin]]
name = "my-pg-tool"
required-features = ["postgres", "tools"]
```

## Binários, exemplos e testes na prática

- `cargo run --bin <nome>` escolhe um binário (`samples/book/src/reference/cargo-targets.md:39-40`).
- `cargo test` compila e roda testes unitários e de integração (`samples/book/src/reference/cargo-targets.md:96-101`).
- `cargo bench` usa o perfil `bench` (`samples/book/src/reference/cargo-targets.md:144`).
- Testes de integração ganham `CARGO_BIN_EXE_<name>` para executar o binário do pacote (`samples/book/src/reference/cargo-targets.md:134-138`).

## Verificação

```bash
cargo metadata --no-deps --format-version 1 | jq '.packages[].targets[] | {name, kind, src_path}'
cargo build --all-targets
cargo test --all-targets
```

Se um target não aparece no `cargo metadata`, o arquivo está fora do diretório
convencional e não foi declarado, ou o nome foi inferido de outro pacote.

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `src/bin/foo/main.rs` não vira `foo` | Estrutura fora do padrão | Use `src/bin/foo/main.rs` com o diretório nomeando o binário |
| Teste de integração não vê item privado | Integração só vê API pública | Mova o teste para dentro da biblioteca ou exponha a API |
| `cargo test` compila demais | Muitos alvos de integração | Agrupe em um teste com módulos |
| Binário some no `--all-targets` | `required-features` não ativas | Ative as features ou repasse `--features` |
