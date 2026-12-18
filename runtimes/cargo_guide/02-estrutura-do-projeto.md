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

## Fluxo diário

| Ação | Comando | Nota |
|---|---|---|
| Criar pacote | `cargo new app` / `cargo init` | `new` cria diretório; `init` usa o atual (`samples/book/src/commands/cargo-new.md:13-19`) |
| Biblioteca | `cargo new lib --lib` | Sem `--lib`, o default é binário (`samples/book/src/commands/cargo-new.md:27-35`) |
| Edição | `cargo new app --edition 2024` | Default atual é 2024 (`samples/book/src/commands/cargo-new.md:38-41`) |
| VCS | `cargo new app --vcs none` | Default `git`, ou `none` dentro de repo (`samples/book/src/commands/cargo-new.md:49-54`) |
| Compilar | `cargo build` | Cria artefatos no perfil `dev` |
| Checar rápido | `cargo check` | Sem codegen, ideal no loop de edição (`samples/book/src/guide/build-performance.md:12-24`) |
| Todos os targets | `cargo build --all-targets` | Lib, bins, tests, examples, benches (`samples/book/src/commands/cargo-build.md:149-155`) |
| Release | `cargo build --release` / `--profile <name>` | `--release` equivale a `--profile release` (`samples/book/src/commands/cargo-build.md:208-214`) |
| Rodar | `cargo run --bin app -- args` | Args depois de `--` vão para o programa (`samples/book/src/commands/cargo-run.md:341-350`) |
| Rodar exemplo | `cargo run --example exname -- --opt` | `--example` seleciona o alvo (`samples/book/src/commands/cargo-run.md:49-60`) |
| Testar | `cargo test` | Unitários, integração e doc tests |
| Testar tudo | `cargo test --all-targets` | Equivale a `--lib --bins --tests --benches --examples` (`samples/book/src/commands/cargo-test.md:257-258`) |
| Só doc tests | `cargo test --doc` | (`samples/book/src/commands/cargo-test.md:266-273`) |
| Compilar testes | `cargo test --no-run` | Não executa (`samples/book/src/commands/cargo-test.md:85-99`) |
| Sem parar no primeiro | `cargo test --no-fail-fast` | (`samples/book/src/commands/cargo-test.md:556-560`) |
| Bench | `cargo bench` | Usa o perfil `bench` (`samples/book/src/reference/profiles.md:319-330`) |
| Docs | `cargo doc --no-deps --open` | Saída em `target/doc` (`samples/book/src/commands/cargo-doc.md:10-33`) |
| Limpar docs | `cargo clean --doc` | Só o diretório de documentação (`samples/book/src/commands/cargo-clean.md:50-52`) |

Testes unitários ficam na biblioteca/binários e veem APIs privadas; integração é uma crate separada por arquivo e só vê a API pública (`samples/book/src/reference/cargo-targets.md:86-94`). Doc tests são executados pelo rustdoc e têm modelo próprio (`samples/book/src/reference/cargo-targets.md:103-106`).
