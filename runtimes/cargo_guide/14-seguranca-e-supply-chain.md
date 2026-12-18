# 14 - Segurança e supply chain

## Regra

Trate `Cargo.toml`, `Cargo.lock`, `.cargo/config.toml`, build scripts e tokens como superfície de ataque. O modelo do Cargo ajuda (checksums, lock, registry autenticado), mas não substitui revisão de dependências, permissões mínimas e auditoria contínua.

## Fronteiras de confiança

| Superfície | Risco | Controle |
|---|---|---|
| Dependência de registry | Pacote comprometido ou typosquat | Lock, `cargo audit`/`deny`, revisão de diffs |
| Dependência git | Commit mutável | Pin `rev`, revise o código |
| Dependência path | Código local sem revisão | Code review normal |
| Build script | Executa código arbitrário no build | Revise, prefira crates conhecidos, sandbox no CI |
| Proc macro | Executa no build | Mesma regra do build script |
| `[patch]`/`[replace]` | Troca silenciosa de fonte | Revise e remova antes de release |
| Token de registry | Publicação maliciosa | Escopo mínimo, secret do CI, provider do SO |
| Config do projeto | `rustflags`, linker, source replacement | Revise como código |
| `cargo install` | Executa código de terceiros | `--locked`, versão fixa |

Build scripts rodam com os privilégios do usuário/CI (`samples/book/src/reference/build-scripts.md:40-70`). Não existe sandbox automático do Cargo para eles.

## Tokens e credenciais

- Token é segredo; vazou, revogue (`samples/book/src/reference/publishing.md:33-36`).
- Prefira credential provider do SO (`samples/book/src/reference/registry-authentication.md:15-30`).
- Em CI, use secret do runner, nunca `config.toml` versionado.
- `cargo login --token` pode ficar no histórico do shell; prefira prompt interativo.
- `cargo logout` remove o token local (`samples/book/src/reference/publishing.md:38-40`).
- Token de time pode publicar, mas não gerenciar owners; prefira time a conta pessoal para continuidade (`samples/book/src/reference/publishing.md:181-212`).

## Lockfile e resolução

- Versione `Cargo.lock` para aplicações e workspaces (`samples/book/src/faq.md:105-145`).
- Em CI, use `--locked`; em jobs offline, `--frozen` (`samples/book/src/commands/cargo.md:216-245`).
- Revise mudanças de lock em PRs: uma nova versão transitiva pode mudar código executado.
- Versões yanked não são escolhidas para novos locks, mas locks existentes continuam válidos (`samples/book/src/reference/resolver.md:436-445`).
- `cargo update` é uma mudança de dependências, não um comando de manutenção neutro.

## Fontes e checksums

- O índice do registry e o `.crate` têm checksums; o lock registra a versão exata.
- `.cargo-checksum.json` de vendor protege contra modificação acidental, **não** contra alteração maliciosa (`samples/book/src/reference/source-replacement.md:145-151`).
- Source replacement deve espelhar o mesmo conteúdo; não use para patch (`samples/book/src/reference/source-replacement.md:1-35`).
- Prefira sparse HTTPS para o crates.io (`samples/book/src/reference/config.md:1196-1206`).
- Configure CA corporativa via `http.cainfo` se necessário (`samples/book/src/reference/config.md:836-850`).
- Não desligue verificação de revogação/TLS sem justificativa.

## Auditoria de dependências

Ferramentas externas recomendadas:

```bash
cargo tree --duplicates
cargo tree -e features
cargo audit                 # RustSec advisories
cargo deny check            # licenças, advisories, bans, sources
cargo vet                   # revisão de dependências
cargo semver-checks         # breaking changes
```

Nenhuma é Cargo; são integrações. O mínimo sem plugins:

```bash
cargo tree --duplicates
cargo tree -i <suspect>
cargo metadata --format-version 1 | jq '.packages[] | {name, version, license, repository}'
git diff -- Cargo.lock
```

## Publicação segura

- `cargo publish --dry-run --locked` antes de publicar.
- Tagueie o commit que foi publicado.
- Não publique de árvore suja com `--allow-dirty` sem intenção.
- Verifique `cargo package --list` para segredos e assets.
- Prefira CI com tag protegida e token de curta duração.
- Yank não apaga código: se um segredo vazou, rotacione (`samples/book/src/reference/publishing.md:151-180`).

## Configuração de credenciais

O trecho abaixo vem de `samples/book/src/reference/registry-authentication.md:15-30`:

```toml
[registry]
global-credential-providers = [
  "cargo:token",
  "cargo:libsecret",
  "cargo:macos-keychain",
  "cargo:wincred",
]
```

Providers no fim da lista têm precedência (`samples/book/src/reference/config.md:1261-1263`).

## Hardening de CI

| Prática | Por quê |
|---|---|
| `permissions: contents: read` | Menos poder no `GITHUB_TOKEN` |
| Token do crates.io só no job de publish | Reduz exposição |
| Job de publish restrito a tag | Evita release acidental |
| `--locked` em build/test | Resolve exatamente o lock |
| Cache sem `credentials.toml` | Não persiste segredo |
| Dependabot/Renovate com revisão | Atualização visível |
| Artefato `.crate` retido | Prova do que foi publicado |
| `cargo deny` no PR | Licença/advisory bloqueiam cedo |

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Publicação de versão errada | Token amplo + comando manual | Restrinja CI a tags e revise o pacote |
| Advisory aparece no lock | Dependência transitiva | `cargo update -p` ou patch; reavalie |
| Duplicata de crate | Features/ranges divergentes | `cargo tree --duplicates` |
| Build mysterioso | Build script de dependência | `cargo build -vv`, revise o script |
| Vendor modificado | Alguém editou `vendor/` | Regenere com `cargo vendor` |
| `--locked` quebra após merge | Lock não regenerado | Rode `cargo update -w` local e commite |
