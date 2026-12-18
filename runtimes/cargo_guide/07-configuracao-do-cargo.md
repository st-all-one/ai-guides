# 07 - Configuração do Cargo

## Regra

Configure o comportamento por escopo:

- `Cargo.toml`: o que o pacote **é** e exige.
- `.cargo/config.toml` do projeto: o que o time precisa para buildar igual.
- `$CARGO_HOME/config.toml`: preferências pessoais da máquina.
- `CARGO_*` e `--config`: override de sessão/CI.

Nunca coloque token em `config.toml` versionado.

## Descoberta e precedência

Cargo procura `.cargo/config.toml` no diretório atual e em todos os ancestrais, e por último em `$CARGO_HOME/config.toml`
(`samples/book/src/reference/config.md:7-22`).

Ordem de aplicação, do menor para o maior peso:

1. `$CARGO_HOME/config.toml`
2. `.cargo/config.toml` de ancestrais, do mais alto ao mais próximo
3. `.cargo/config.toml` mais próximo do diretório de invocação
4. variáveis `CARGO_*`
5. `--config KEY=VALUE` ou `--config path.toml`, da esquerda para a direita

Valores escalares substituem; arrays são concatenados com o de maior precedência
depois (`samples/book/src/reference/config.md:28-32`). Variáveis de ambiente vencem
arquivos TOML (`samples/book/src/reference/config.md:222-226`); `--config` vence
variáveis (`samples/book/src/reference/config.md:248-256`).

Quando invocado da raiz de um workspace, Cargo **não** lê configs dentro dos membros
(`samples/book/src/reference/config.md:34-40`). Rode no diretório do membro ou passe
`--config`.

Se existirem `.cargo/config` e `.cargo/config.toml`, o arquivo **sem** extensão vence
(`samples/book/src/reference/config.md:42-45`).

## Formato e chaves comuns

```toml
# ~/.cargo/config.toml
[build]
jobs = 8
incremental = true
# target-dir = "/var/cache/cargo-target"

[net]
retry = 3
git-fetch-with-cli = true
# offline = true

[http]
timeout = 30
# proxy = "http://proxy.internal:3128"
# cainfo = "/etc/ssl/certs/corporate.pem"

[target.x86_64-unknown-linux-gnu]
linker = "clang"
rustflags = ["-C", "link-arg=-fuse-ld=mold"]

[alias]
b = "build"
t = "test"
rr = "run --release"

[env]
RUST_BACKTRACE = "1"
```

| Chave | Efeito | Fonte |
|---|---|---|
| `build.jobs` | Paralelismo; default = CPUs | `samples/book/src/reference/config.md:479-490` |
| `build.target-dir` | Onde ficam artefatos | `samples/book/src/reference/config.md:547-558` |
| `build.build-dir` | Artefatos intermediários | `samples/book/src/reference/config.md:559-576` |
| `build.rustflags` | Flags a todo `rustc` | `samples/book/src/reference/config.md:577-613` |
| `build.incremental` | Liga/desliga incremental | `samples/book/src/reference/config.md:639-652` |
| `build.warnings` | `warn`/`deny` para lints locais | `samples/book/src/reference/config.md:462-478` |
| `net.retry` | Tentativas de rede | `samples/book/src/reference/config.md:928-934` |
| `net.git-fetch-with-cli` | Usa `git` em vez de libgit2 | `samples/book/src/reference/config.md:935-948` |
| `net.offline` | Proíbe rede | `samples/book/src/reference/config.md:949-959` |
| `http.proxy`, `http.timeout`, `http.cainfo` | Proxy, timeout, CA | `samples/book/src/reference/config.md:818-850` |
| `target.<triple>.linker` | Linker por target | `samples/book/src/reference/config.md:1371-1378` |
| `target.<triple>.runner` | Executa binários de outro target | `samples/book/src/reference/config.md:1385-1401` |
| `alias` | Atalhos de comando | `samples/book/src/reference/config.md:426-457` |
| `env` | Variáveis para processos filhos | `samples/book/src/reference/config.md:727-750` |
| `term.*` | Cor, verbosidade, progresso | `samples/book/src/reference/config.md:1454-1530` |

`[env]` só define a variável se ela ainda não existir; use `{ value = "...", force = true }`
para sobrescrever (`samples/book/src/reference/config.md:727-750`).

## Config do projeto

```toml
# .cargo/config.toml versionado
[registries.my-registry]
index = "sparse+https://registry.example.com/index/"

[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"

[target.'cfg(target_os = "linux")']
rustflags = ["-C", "link-arg=-fuse-ld=mold"]
```

Isso combina registro alternativo (`samples/book/src/reference/registries.md:18-35`)
com substituição de fonte (`samples/book/src/reference/source-replacement.md:44-69`).

## Includes e caminhos

Configs podem incluir outros arquivos com `include`; caminhos são relativos ao arquivo que inclui,
e só `.toml` é aceito (`samples/book/src/reference/config.md:274-325`).

Caminhos em config são relativos ao **diretório pai** de `.cargo/`, não ao arquivo:
`.cargo/config.toml` com `directory = "vendor"` resolve para `<projeto>/vendor`
(`samples/book/src/reference/config.md:326-362`).

## Verificação

```bash
cargo config get net.offline
cargo --config net.offline=true fetch --offline
CARGO_BUILD_JOBS=2 cargo build -v
cargo build -v 2>&1 | head -1
```

`cargo config get <key>` existe no Cargo 1.100.1 local e imprime o valor efetivo após a precedência.

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Config do membro ignorada | Invocação pela raiz do workspace | Rode no membro ou `--config` |
| `RUSTFLAGS` inesperado | Três fontes: env, config, target | `cargo -v` mostra a linha; remova a duplicata |
| Proxy não aplicado | Variável shell vs `http.proxy` | Defina em config ou `CARGO_HTTP_PROXY` |
| Offline ainda acessa rede | Comando com `--offline` ausente e `net.offline` não setado | `CARGO_NET_OFFLINE=true` |
| Token commitado | `credentials.toml` no repo | Revogue, remova do histórico, use provider |
