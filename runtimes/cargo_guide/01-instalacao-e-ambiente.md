# 01 - Instalação, toolchain e ambiente

## Regra

Instale Cargo junto com Rust pela toolchain oficial (`rustup`). Não misture o
Cargo do sistema operacional com o Cargo de uma toolchain gerenciada, e trate
`$CARGO_HOME` como cache e configuração pessoal, não como diretório do projeto.

## Instalação

O caminho recomendado é instalar a release estável de Rust via `rustup`; isso
também instala `cargo` (`samples/book/src/getting-started/installation.md:5-6`).
Em Linux e macOS:

```console
curl https://sh.rustup.rs -sSf | sh
```

(`samples/book/src/getting-started/installation.md:10-12`)

Depois, `rustup` também instala os canais `beta` e `nightly`
(`samples/book/src/getting-started/installation.md:24-25`). Compilar Cargo a
partir do fonte é a alternativa documentada, não o caminho padrão
(`samples/book/src/getting-started/installation.md:30-32`).

## Cargo home

O "Cargo home" é cache de download e de fontes. O padrão é `$HOME/.cargo/` e
pode ser mudado com `CARGO_HOME` (`samples/book/src/guide/cargo-home.md:3-7`).
A estrutura interna não é estabilizada
(`samples/book/src/guide/cargo-home.md:9`).

| Caminho | Conteúdo |
|---|---|
| `config.toml` | Configuração global |
| `credentials.toml` | Tokens de registro (segredo) |
| `bin/` | Binários instalados por `cargo install` ou `rustup`; precisa estar no `PATH` (`samples/book/src/guide/cargo-home.md:26-28`) |
| `registry/index/` | Metadados do índice do registro (`samples/book/src/guide/cargo-home.md:44-45`) |
| `registry/cache/` | Arquivos `.crate` baixados (`samples/book/src/guide/cargo-home.md:47-48`) |
| `registry/src/` | Fontes extraídas usadas pelo `rustc` (`samples/book/src/guide/cargo-home.md:50-51`) |
| `git/db/`, `git/checkouts/` | Repositórios git em bare e checkouts por commit (`samples/book/src/guide/cargo-home.md:30-39`) |

Em CI, não cacheie `$CARGO_HOME` inteiro: ele contém a mesma dependência duas
vezes (`registry/cache` e `registry/src`). O conjunto suficiente é `.crates.toml`,
`.crates2.json`, `bin/`, `registry/index/`, `registry/cache/` e `git/db/`
(`samples/book/src/guide/cargo-home.md:54-70`).

## Canais e overrides

| Necessidade | Comando | Observação |
|---|---|---|
| Versão estável | `rustup default stable` | Toolchain padrão |
| Testar beta/nightly | `rustup toolchain install nightly` | Use `cargo +nightly ...` por comando |
| Fixar no projeto | `rustup override set 1.100.1` | Grava o override no diretório |
| Ver o que está ativo | `rustup show active-toolchain` | Confirma binário e canal |
| Atualizar | `rustup update` | Atualiza todos os canais instalados |

`cargo +toolchain` é interpretado pelo rustup quando o primeiro argumento começa
com `+` (`samples/book/src/commands/cargo-new.md:130-136`).

## Variáveis de ambiente que importam

| Variável | Efeito | Fonte |
|---|---|---|
| `CARGO_HOME` | Muda o cache/config global | `samples/book/src/reference/environment-variables.md:7-10` |
| `CARGO_TARGET_DIR` | Muda `target/` | `samples/book/src/reference/environment-variables.md:18-19` |
| `RUSTC` | Compilador alternativo | `samples/book/src/reference/environment-variables.md:21-22` |
| `RUSTC_WRAPPER` | Wrapper de compilação (ex.: `sccache`) | `samples/book/src/reference/environment-variables.md:23-27` |
| `RUSTFLAGS` | Flags para todo `rustc` | `samples/book/src/reference/environment-variables.md:39-42` |
| `CARGO_LOG` | Log de debug do Cargo | `samples/book/src/reference/environment-variables.md:12-14` |
| `CARGO_INCREMENTAL` | Liga/desliga incremental | `samples/book/src/reference/environment-variables.md:47-50` |

`CARGO_*` também configura chaves: `foo.bar` vira `CARGO_FOO_BAR`
(`samples/book/src/reference/config.md:212-226`).

## Verificação

```bash
cargo --version && rustc --version
rustup show active-toolchain
echo "$CARGO_HOME" "${CARGO_HOME:-$HOME/.cargo}"
```

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `cargo` de versão diferente do `rustc` | Dois Cargo no `PATH` | Remova o do sistema ou ajuste o `PATH`; confirme com `which -a cargo` |
| `cargo install` instala em lugar inesperado | `install.root`/`CARGO_INSTALL_ROOT`/`CARGO_HOME` | Veja `cargo install --list` e a precedência em `samples/book/src/commands/cargo-install.md:17-24` |
| CI rebaixa tudo a cada job | Cache do Cargo home inteiro ou nenhum | Cacheie só as pastas recomendadas (`samples/book/src/guide/cargo-home.md:63-70`) |
| `+nightly` ignorado | Cargo não foi instalado pelo rustup | Use a toolchain oficial ou invoque o binário certo |

## Instalar ferramentas

`cargo install` gerencia o conjunto local de binários instalados. Só pacotes com target `[[bin]]` ou `[[example]]` executável podem ser instalados; por padrão só binários vão para `bin/` (`samples/book/src/commands/cargo-install.md:13-18`).

A raiz de instalação, em ordem de precedência, é `--root`, `CARGO_INSTALL_ROOT`, `install.root`, `CARGO_HOME` e `$HOME/.cargo` (`samples/book/src/commands/cargo-install.md:20-26`).

```bash
cargo install --locked cargo-audit
cargo install --path .
cargo install --git https://github.com/owner/tool --tag v1.2.0
cargo install --list
cargo uninstall cargo-audit
```

- `--locked` usa o `Cargo.lock` publicado; sem ele Cargo recalcula dependências e pode pegar versões mais novas (`samples/book/src/commands/cargo-install.md:61-70`).
- `--path` sempre builda, exceto conflito de binário; `--force` força reinstalação (`samples/book/src/commands/cargo-install.md:51-53`).
- `cargo uninstall` remove um pacote instalado; `--bin`/`--example` limitam o alvo (`samples/book/src/commands/cargo-uninstall.md:13-18`).
