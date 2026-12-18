# 09 - Build scripts e variáveis de ambiente

## Regra

`build.rs` é código executado antes do pacote compilar. Ele só deve escrever em `OUT_DIR`, só deve falhar com exit code
não-zero em erro real, e deve declarar `rerun-if-*` para não forçar rebuild a cada mudança. Trate o build script como uma
fronteira de confiança: ele roda com os privilégios do desenvolvedor/CI.

## Ciclo de vida

1. Cargo compila `build.rs`.
2. Cargo executa o script no diretório raiz do pacote.
3. O script imprime instruções `cargo::...` em stdout.
4. Cargo compila o pacote com os argumentos gerados.
5. Se o script sai diferente de zero, o build para e a saída aparece no terminal.

Fonte: `samples/book/src/reference/build-scripts.md:40-70`.

## Exemplo mínimo

```rust
// build.rs
fn main() {
    println!("cargo::rerun-if-changed=src/hello.c");
    cc::Build::new().file("src/hello.c").compile("hello");
}
```

(`samples/book/src/reference/build-scripts.md:10-18`)

O manifesto pode mudar o nome ou desligar o script:

```toml
[package]
build = "custom_build.rs"   # ou false
```

(`samples/book/src/reference/manifest.md:331-346`)

## Entradas

- Variáveis de ambiente definidas pelo Cargo (`CARGO_MANIFEST_DIR`, `OUT_DIR`, `TARGET`, `HOST`, `CARGO_CFG_*`,
  `CARGO_FEATURE_*`, `CARGO_MAKEFLAGS`, etc.) (`samples/book/src/reference/environment-variables.md:332-456`).
- Diretório atual = raiz do pacote (`samples/book/src/reference/build-scripts.md:60-70`).

Atenção ao cross-compile: `cfg!(target_os)` e `#[cfg]` no build script enxergam o **host**; para o alvo, leia
`CARGO_CFG_*` (`samples/book/src/reference/build-scripts.md:70-82`).

## Saídas

| Diretiva | Uso |
|---|---|
| `cargo::rustc-link-lib=LIB` | Linka biblioteca (`samples/book/src/reference/build-scripts.md:217-240`) |
| `cargo::rustc-link-search=[KIND=]PATH` | Caminho de busca (`samples/book/src/reference/build-scripts.md:241-258`) |
| `cargo::rustc-cfg=KEY[="VALUE"]` | Define cfg (`samples/book/src/reference/build-scripts.md:266-290`) |
| `cargo::rustc-check-cfg=...` | Declara cfg válido para `unexpected_cfgs` (`samples/book/src/reference/build-scripts.md:291-324`) |
| `cargo::rustc-env=VAR=VALUE` | Variável para a compilação do pacote (`samples/book/src/reference/build-scripts.md:325-344`) |
| `cargo::rustc-flags=FLAGS` | Flags restritas a `-l`/`-L` (`samples/book/src/reference/build-scripts.md:259-265`) |
| `cargo::error=MESSAGE` | Erro estruturado (`samples/book/src/reference/build-scripts.md:345-357`) |
| `cargo::warning=MESSAGE` | Aviso estruturado (`samples/book/src/reference/build-scripts.md:358-366`) |

Outras linhas em stdout são ignoradas; stderr e stdout ficam em `target/<profile>/build/<pkg>/output`
(`samples/book/src/reference/build-scripts.md:101-125`).

`OUT_DIR` não é limpo entre builds. O script não pode assumir diretório vazio e deve limpar o que precisa
(`samples/book/src/reference/build-scripts.md:83-99`).

## Rerun

Sem nenhuma diretiva, Cargo reroda o script se qualquer arquivo do pacote mudar. Com `rerun-if-*`, só os valores
declarados contam (`samples/book/src/reference/build-scripts.md:389-403`).

- `cargo::rerun-if-changed=PATH`: mtime de arquivo ou varredura de diretório
  (`samples/book/src/reference/build-scripts.md:404-422`).
- `cargo::rerun-if-env-changed=NAME`: variável de ambiente global, não as definidas pelo Cargo para o script
  (`samples/book/src/reference/build-scripts.md:423-440`).
- `env!`/`option_env!` detectam mudanças automaticamente desde 1.46
  (`samples/book/src/reference/build-scripts.md:436-441`).

## `links`

```toml
[package]
links = "foo"
```

Declara que o pacote linka a biblioteca nativa `foo`. Exige build script e no máximo um pacote por valor de `links` no
grafo (`samples/book/src/reference/build-scripts.md:441-470`). É o mecanismo para passar metadata entre build scripts e
evitar duas versões conflitantes da mesma biblioteca nativa.

## Jobserver

Build scripts que compilam C/C++ devem respeitar `CARGO_MAKEFLAGS`; o `cc` crate faz isso. Sem isso, um `make -j`
dentro do script ignora o limite de jobs do Cargo (`samples/book/src/reference/build-scripts.md:546-564`).

## Variáveis úteis

| Variável | Significado |
|---|---|
| `OUT_DIR` | Diretório de saída do script |
| `TARGET` | Triple do alvo |
| `HOST` | Triple do host |
| `CARGO_CFG_*` | cfg do alvo |
| `CARGO_FEATURE_*` | Features ativas |
| `CARGO_MANIFEST_DIR` | Raiz do pacote |
| `CARGO_MANIFEST_LINKS` | Valor de `links` |
| `CARGO_MAKEFLAGS` | Jobserver |

## Verificação

```bash
cargo build -vv 2>&1 | sed -n '/build script/,+20p'
ls target/debug/build/*/output
cargo clean -p my-crate && cargo build -vv
```

`-vv` mostra a saída do build script quando ele realmente roda
(`samples/book/src/reference/build-scripts.md:101-125`).

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Rebuild a cada mudança | Sem `rerun-if-*` | Declare os arquivos/env reais |
| Script não reroda após env mudar | `rerun-if-env-changed` ausente | Declare a variável |
| Cross-compile linka host | Usou `cfg!` no script | Leia `CARGO_CFG_*` |
| Arquivo sumiu entre builds | Script escreveu fora de `OUT_DIR` | Escreva só em `OUT_DIR` |
| Link duplicado | Dois pacotes com mesmo `links` | Unifique a versão da dependência nativa |
| Build paralelo estoura CPU | `make` sem jobserver | Use `cc` ou propague `CARGO_MAKEFLAGS` |
| Erro silencioso | `panic!` em vez de `cargo::error` | Use `cargo::error=` e exit não-zero |
