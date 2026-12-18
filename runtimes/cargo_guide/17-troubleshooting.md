# 17 - Troubleshooting

## Método

1. Reproduza com o comando mais estreito possível.
2. Rode com `-v` e depois `-vv`.
3. Descubra a camada: manifesto, resolução, configuração, rede, build ou registry.
4. Use `cargo metadata`, `cargo tree` ou `cargo config get` antes de editar.
5. Só então mude uma coisa e verifique com `--locked`.

## Manifesto e estrutura

| Sintoma | Causa provável | Correção |
|---|---|---|
| `expected table, found string` | TOML inválido ou chave no nível errado | `cargo metadata --no-deps`; valide o TOML |
| `no targets specified in the manifest` | Sem `src/lib.rs`/`src/main.rs` nem `[[bin]]` | Crie o target ou declare `path` |
| `multiple packages with the same name` | Dois membros com mesmo `name` | Renomeie um pacote |
| `failed to load manifest for workspace member` | `members` aponta para diretório sem manifesto | Corrija `members`/`exclude` |
| `resolver` ignorado | Declarado em membro, não no root | Mova para `[workspace]` |
| Perfil não aplicado | `[profile]` em membro | Mova para o root (`samples/book/src/reference/profiles.md:21-23`) |

## Dependências e features

| Sintoma | Causa provável | Correção |
|---|---|---|
| `failed to select a version` | Range estreito, yanked ou conflito | `cargo tree -i <crate>`, alargue o requisito |
| Duas versões da mesma crate | Ranges incompatíveis | `cargo tree --duplicates`; unifique |
| Feature não ativa | `dep:` escondeu a implícita | Ative a feature que contém `dep:name` |
| `--no-default-features` não fez efeito | Resolver v1 ou unificação | Resolver 2/3; `cargo tree -e features` |
| `links` conflict | Duas versões de lib nativa | Unifique a dependência que declara `links` |
| MSRV quebrada | Dependência nova | `rust-version`, resolver 3, job MSRV |

## Lockfile

| Sintoma | Causa | Correção |
|---|---|---|
| `--locked` falha | Manifesto mudou sem atualizar lock | `cargo update -p <crate>` e commite |
| `--frozen` falha | Falta dep no cache local | `cargo fetch --locked` antes |
| Lock muda sozinho | Comando sem `--locked` | Sempre `--locked` em CI |
| Conflito de merge | Dois ramos atualizaram | Regenere o lock, não edite à mão |

## Configuração

| Sintoma | Causa | Correção |
|---|---|---|
| Config do membro ignorada | Invocação no root do workspace | Rode no membro ou `--config` (`samples/book/src/reference/config.md:34-40`) |
| `RUSTFLAGS` duplicado | Env + config + target | `cargo -v`; remova uma fonte |
| Offline ainda acessa rede | `net.offline` não aplicado | `--offline` ou `CARGO_NET_OFFLINE=true` |
| Proxy ignorado | Variável shell vs config | `http.proxy` ou `CARGO_HTTP_PROXY` |
| `.cargo/config` vence `.toml` | Compatibilidade | Remova o arquivo sem extensão |
| Target errado | `build.target` ou `--target` | `cargo config get build.target` |

## Registries e credenciais

| Sintoma | Causa | Correção |
|---|---|---|
| `registry index not found` | Nome não configurado | `[registries.<name>] index = ...` |
| `401`/`403` no publish | Token inválido/expirado | `cargo login`, `cargo logout` |
| `*_TOKEN` ignorado | `cargo:token` fora dos providers | Inclua `cargo:token` |
| Token em texto plano | Sem provider do SO | Configure `libsecret`/Keychain/Wincred |
| crates.io rejeita dependência | Registry privado/git/path | Publique no crates.io ou use o mesmo registry |
| Sparse não usado | `protocol = "git"` | Mude para `"sparse"` |

## Publicação

| Sintoma | Causa | Correção |
|---|---|---|
| `crate version already uploaded` | Versão repetida | Suba a versão |
| `missing description`/`license` | Identidade incompleta | Preencha o manifesto |
| `.crate` > 10 MB | Assets/dados no pacote | `cargo package --list`, `exclude` |
| `--dry-run` passa, publish falha | Token/registry/rede | `--registry`, `--token`, conectividade |
| `working directory is dirty` | Mudanças não commitadas | Commite ou use `--allow-dirty` conscientemente |
| Índice não mostra a versão | Propagação | Aguarde e confirme com `cargo search` |
| Build quebrou após publicar | Verificação insuficiente | Publique correção; yank se necessário |

## Build e linker

| Sintoma | Causa | Correção |
|---|---|---|
| `linker not found` | Toolchain de C/linker ausente | Instale `cc`, `lld`, `mold`; configure `target.<triple>.linker` |
| Erro de C lib | `build.rs` não achou a lib | `rustc-link-search`, `pkg-config`, veja `-vv` |
| Cross compila para o host | `cfg!` no build script | Use `CARGO_CFG_*` |
| Build script sempre reroda | Sem `rerun-if-*` | Declare arquivos/env |
| `OUT_DIR` sujo | Cargo não limpa entre builds | O script deve limpar o que precisa |
| Build paralelo estoura CPU | `make -j` sem jobserver | Use `cc` ou propague `CARGO_MAKEFLAGS` |
| Disco cheio | `target/` acumulado | `cargo clean`, `target-dir` compartilhado |

## Performance

| Sintoma | Causa | Correção |
|---|---|---|
| `dev` lento | Dependências sem otimização | `[profile.dev.package."*"] opt-level = 2` |
| Link domina | Linker lento | mold/lld/wild |
| Rebuild constante | `rerun-if` ausente ou feature instável | `--timings`, `cargo tree -e features` |
| Release enorme | Sem `strip` | `strip = "symbols"` |
| Bench instável | Perfil debug | `cargo bench`/`--release` |

## Rede

| Sintoma | Causa | Correção |
|---|---|---|
| Timeout no índice | Proxy/firewall | `http.proxy`, `http.cainfo`, `CARGO_HTTP_TIMEOUT` |
| Git lento | libgit2 | `net.git-fetch-with-cli = true` |
| Offline falha | Cache incompleto | `cargo fetch --locked` com rede |
| TLS corporativo | CA não confiada | `http.cainfo` apontando o bundle |

## Escalada

Se nada acima resolver:

```bash
cargo --version && rustc --version && uname -a
cargo metadata --format-version 1 >/tmp/meta.json
cargo tree -e features -i <crate>
CARGO_LOG=cargo::core::compiler=trace cargo build 2>/tmp/cargo.log
```

Anexe versão, `Cargo.toml` mínimo, log e passos de reprodução.
