# 15 - Observabilidade, logs e diagnóstico

## Regra

Aumente o sinal antes de aumentar o ruído: `-v` mostra o comando, `-vv` mostra build scripts, `CARGO_LOG` filtra módulos internos, `--timings` mostra onde o tempo foi, e `cargo metadata`/`cargo tree` respondem perguntas estruturais sem rebuild.

## Níveis de saída

| Flag/var | Efeito | Fonte |
|---|---|---|
| `-q`/`--quiet` | Só erros e dados | `samples/book/src/commands/cargo.md:190-195` |
| `-v`/`--verbose` | Mostra comandos e mais contexto | `samples/book/src/commands/cargo.md:181-187` |
| `-vv` | Saída de build scripts e mais detalhe | `samples/book/src/commands/cargo.md:181-187` |
| `--color auto\|always\|never` | Força cor | `samples/book/src/commands/cargo.md:198-208` |
| `CARGO_LOG` | Filtro do `tracing` (ex.: `debug`, `cargo::core::compiler=trace`) | `samples/book/src/reference/environment-variables.md:7-14` |
| `CARGO_TERM_PROGRESS_WHEN` | Barra de progresso | `samples/book/src/reference/config.md:1506-1516` |

`CARGO_LOG` pode expor caminhos, comandos e URLs; não o use com token no ambiente em logs públicos.

## Tempo de build

```bash
cargo build --timings
```

Gera `target/cargo-timings/cargo-timing.html` e uma cópia com timestamp (`samples/book/src/reference/timings.md:1-13`). O relatório mostra:

- unidades compiladas, concorrência máxima e tempo total;
- duração por unidade e o caminho crítico;
- tempo de codegen e build scripts;
- concorrência ativa/inativa/esperando CPU.

Leia o gráfico antes de mudar flags (`samples/book/src/reference/timings.md:13-55`).

## Estrutura sem rebuild

| Pergunta | Comando |
|---|---|
| Quais pacotes e targets existem? | `cargo metadata --format-version 1` |
| Quem puxa esta crate? | `cargo tree -i <crate>` |
| Quais features estão ativas? | `cargo tree -e features` |
| Há versões duplicadas? | `cargo tree --duplicates` |
| Qual é o pacote atual? | `cargo pkgid` |
| Onde está o manifesto? | `cargo locate-project --message-format plain` |
| O que o crates.io tem? | `cargo info <crate>` |
| O que veio na última release? | `cargo search <crate>` |

`cargo metadata` é JSON para ferramentas; use `--format-version 1`
(`samples/book/src/commands/cargo-metadata.md:1-12`). `cargo tree -e features -i foo`
mostra como features fluem para um pacote (`samples/book/src/reference/features.md:327-345`).

## Logs de build script

A saída de `build.rs` fica em `target/<profile>/build/<pkg>/output`
(`samples/book/src/reference/build-scripts.md:101-125`). Para ver ao vivo:

```bash
cargo build -vv 2>&1 | sed -n '/build script/,+40p'
find target -path '*/build/*/output' -maxdepth 5 | head
```

## Debug de rede

```toml
[http]
debug = true
# timeout = 30
```

`http.debug` liga debug HTTP do libcurl (`samples/book/src/reference/config.md:805-817`). Use com cautela: headers podem conter informação sensível.

## Future incompatibilities e fix

```bash
cargo report future-incompatibilities --id 1
cargo fix --edition
cargo fix --edition-idioms
```

O relatório lista dependências com avisos de incompatibilidade futura. `cargo fix` aplica sugestões do rustc; revise o diff antes de commitar.

## Mensagens legíveis por máquina

```bash
cargo build --message-format=json 2>/dev/null | jq 'select(.reason=="compiler-artifact") | {target: .target.name, profile: .profile.test}'
cargo metadata --format-version 1 | jq '.packages | length'
```

Use `--message-format=json` em automação; o stderr continua humano.

## Diagnóstico de performance de runtime

- `cargo build --release --timings` separa build de runtime.
- `cargo bench -- --save-baseline before` (criterion externo) para medir.
- `perf record -- cargo run --release` para profiler externo.
- `RUST_BACKTRACE=1` para backtrace de panic.

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Log `CARGO_LOG` vazio | Filtro inválido | `CARGO_LOG=debug cargo build 2>&1 \| head` |
| Não vê build script | Script não rodou | `cargo clean -p <crate>` e `-vv` |
| `metadata` muda sem aviso | Formato versionado | Sempre passe `--format-version 1` |
| Timings incompleto | Build incremental | `cargo clean` e rode de novo |
| Cor atrapalha parse | `auto` em pipe | `--color never` |
| Debug HTTP expõe token | `http.debug` em CI | Desligue e rotacione se necessário |

## Migração de edição

```bash
cargo fix --edition --all-features
# edite edition = "2024" no Cargo.toml
cargo test --workspace --all-features
cargo fix --edition-idioms
cargo fmt --all
cargo clippy --workspace --all-targets --all-features -- -D warnings
```

O procedimento documentado é: rodar `cargo fix --edition` (considere `--all-features` e `--target` para código condicional), mudar `edition` no manifesto, testar e rodar `cargo fix` de novo para warnings restantes (`samples/book/src/commands/cargo-fix.md:40-59`). `--edition` não altera o `Cargo.toml`; a edição é manual (`samples/book/src/commands/cargo-fix.md:77-80`). `--edition-idioms` aplica sugestões de idioma da edição atual (`samples/book/src/commands/cargo-fix.md:84-86`).
