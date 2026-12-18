# 01 — Instalação, toolchain e primeiros passos

## Releases e plataformas

Verus distribui binários pré-compilados para plataformas de primeira linha
(MacOS arm/x86, Windows x86_64, Ubuntu 24.04 x86_64). Em outras distribuições
(Fedora, por exemplo) o binário geralmente funciona, mas pode ser necessário
compilar do fonte.

Dois canais:

- **Weekly point releases** (recomendado): builds semanais, em
  `https://github.com/verus-lang/verus/releases/latest`.
- **Rolling release**: acompanha o último commit de `main`, marcado como
  "pre-release".

```bash
# baixe e descompacte o zip da sua plataforma
unzip verus-0.2025.06.24.77d5bbe-x86-macos.zip
mv verus-x86-macos verus
cd verus
```

No macOS, remova a quarentena do Gatekeeper com o script incluso:

```bash
bash macos_allow_gatekeeper.sh
```

## Toolchain Rust

Verus depende de uma toolchain Rust **exata** (o fork do rustc é construído contra ela).
A versão fica em `rust-toolchain.toml` no repositório (`1.100.1` no commit deste guia, com
`rustc`, `rust-std`, `cargo`, `rustfmt`, `rustc-dev`, `llvm-tools`).

Ao rodar `./verus` pela primeira vez, ele reclama o que falta e imprime o comando exato:

```bash
rustup install 1.100.1-x86_64-unknown-linux-gnu
```

Repita `./verus` até não haver mais erros de toolchain. **Nunca** troque a toolchain
global para a do Verus: prefira deixar o `rust-toolchain.toml` do projeto fixá-la, ou
instale-a como toolchain adicional (`rustup install <versão>`).

## Z3 e Singular

- **Z3**: releases oficiais já trazem o Z3 (`4.16.0` na época deste guia). Ao compilar
  do fonte, `source/tools/get-z3.sh` baixa a versão correta e o `.cargo/config` ajusta
  `VERUS_Z3_PATH`.
- **Singular** (opcional): necessário apenas para o prover mode `integer_ring`
  (`proof fn ... by(integer_ring)`). Instale via gerenciador de pacotes e configure o
  caminho conforme a página "Installing and configuring Singular" do guia oficial.

## CLI `verus`

O binário `verus` é o ponto de entrada:

```bash
# verifica (não compila)
/path/to/verus getting_started.rs

# verifica e compila o executável
/path/to/verus getting_started.rs --compile
```

Saída de sucesso:

```
note: verifying root module

verification results:: 1 verified, 0 errors
```

Saída típica de falha:

```
error: assertion failed
  --> getting_started.rs:19:12
   |
19 |     assert(forall|i: int, j: int| min(i, j) == min(i, i));
   |            ^^^^^^ assertion failed

error: aborting due to previous error

verification results:: 0 verified, 1 errors
```

Flags que importam no dia a dia (lista completa em `verus --help`):

| Flag | Efeito |
|---|---|
| `--compile` | Compila depois de verificar |
| `--crate-type lib` | Verifica como biblioteca (para dependências) |
| `--verify-root` | Verifica só o módulo raiz |
| `--verify-module M` / `--verify-only-module M` | Restringe a módulos (com/sem descendentes) |
| `--verify-function F` | Verifica uma única função (substring ou `*glob*`) |
| `--no-verify` | Não verifica (só type checking) — **nunca** confie num resultado verde com isso |
| `--rlimit N` | Limite de recursos SMT (aprox. segundos; default ~10 ≈ 2 s) |
| `--expand-errors` | Tenta minimizar/expandir o predicado que falhou |
| `--multiple-errors N` | Quantos erros reportar por função |
| `--time` / `--time-expanded` | Mede tempo (por função / com detalhamento) |
| `--output-json` | Saída legível por máquina |
| `--profile` / `--profile-all` | Profiler de quantificadores quando há timeout / sempre |
| `--triggers` | Mostra triggers escolhidos automaticamente |
| `--log smt` / `--log-dir DIR` | Loga consultas para `.verus-log` |
| `--smt-option K=V` | Passa opções ao Z3 (ex.: `smt.random_seed=7`) |
| `--no-cheating` | Proíbe `assume`, `admit`, `external_body`, `assume_specification` fora de código trusted |
| `--num-threads N` | Paralelismo de verificação (default: CPUs disponíveis) |
| `-V check-api-safety` | Checa a API pública para uso a partir de código não verificado |
| `--record` | Empacota fontes + argumentos + saída num zip para reportar bugs |

O `verus` também aceita opções de compilação do cargo/rustc ao compilar; na prática,
prefira `cargo verus` para projetos multi-crate.

## `cargo verus`: o fluxo recomendado para projetos

O binário `cargo-verus` vem no release do Verus e integra verificação ao Cargo.

```bash
cargo verus new --bin my_project     # projeto binário
cargo verus new --lib my_library     # biblioteca
```

Para adaptar um projeto existente:

```bash
cargo add vstd
```

Em cada `lib.rs`/`main.rs` que deve ser verificado:

```rust
use vstd::prelude::*;
```

E no `Cargo.toml` do crate:

```toml
[package.metadata.verus]
verify = true

[lints.rust]
unexpected_cfgs = { level = "warn", check-cfg = ['cfg(verus_only)'] }
```

Em workspace, declare o lint no `Cargo.toml` raiz (`[workspace.lints.rust]`) e referencie
`workspace = true` em cada membro. O `verus_only` existe porque o código ghost é apagado
na compilação: imports de itens ghost precisam de `#[cfg(verus_only)]` (ver
`13-tooling-and-integration.md`).

Subcomandos:

```bash
cargo verus verify              # verifica todos os crates com verify = true (e dependências)
cargo verus verify -p my_crate   # só my_crate e dependências
cargo verus focus              # verifica só os crates raiz, pulando re-verificar dependências
cargo verus build              # verifica e compila artefatos nativos
cargo verus build --release
```

`focus` guarda artefatos em `target/verus-partial` para não contaminar o cache do
`verify`. Argumentos são divididos por `--`:

```bash
cargo verus verify -p my_crate --release -- --rlimit 60 --expand-errors
#                 └────── para o cargo ──────┘ └──── para cada invocação verus ────┘
```

Verificação incremental: `cargo-verus` grava arquivos `.vir` ao lado dos `.rlib` em
`target`; o fingerprinting do Cargo re-verifica só crates que mudaram. `cargo clean`
remove tudo.

## IDE

- **VS Code**: instale a extensão oficial do Verus (`vsce`); ela chama o `verus` e mostra
  erros inline. Há também `verus-analyzer`, um servidor de linguagem em desenvolvimento.
- **Formatador**: `verusfmt` (projeto separado) formata código Verus; use em CI com
  `verusfmt --check`.

## Compilando do fonte

Para desenvolver o próprio Verus ou usar um commit específico:

```bash
git clone https://github.com/verus-lang/verus.git
cd verus
rustup toolchain install        # instala a toolchain do rust-toolchain.toml
cd source
./tools/get-z3.sh              # baixa o Z3
cargo make build               # requer cargo-make (cargo install cargo-make)
```

O build produz `source/target-verus/release/verus`. O `vargo` antigo foi depreciado;
use o fluxo Cargo (`cargo make ...`, definido em `source/Makefile.toml`). Dependências
de build podem exigir `rustc-dev`/`llvm-tools` (já listados no `rust-toolchain.toml`).

## Checklist do ambiente

- [ ] `verus --version` funciona
- [ ] `rustup toolchain list` mostra a toolchain fixada pelo projeto
- [ ] `verus arquivo.rs` verifica um exemplo trivial
- [ ] `verus arquivo.rs --compile` gera e executa o binário
- [ ] `cargo verus --help` funciona
- [ ] `z3` está disponível (release) ou `VERUS_Z3_PATH` aponta para o binário
- [ ] `Singular` instalado se você pretende usar `integer_ring`
- [ ] `verusfmt` e a extensão da IDE instalados
