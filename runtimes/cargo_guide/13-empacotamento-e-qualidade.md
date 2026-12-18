# 13 - Empacotamento e qualidade do artefato

## Regra

O `.crate` é o produto que os usuários recebem, não o seu checkout. Inspecione a lista de arquivos, o tamanho, o README, a licença e o build a partir do tarball extraído. `cargo package` é o ensaio; `cargo publish --dry-run` é o ensaio com as checagens de publicação.

## O que `cargo package` faz

1. Carrega e valida o workspace.
2. Cria o `.crate` comprimido em `target/package/`.
3. Extrai e compila a partir do estado limpo para verificar.
4. Checa se o build script modificou arquivos-fonte.

(`samples/book/src/commands/cargo-package.md:1-30`)

O manifesto é normalizado: `[patch]`, `[replace]` e `[workspace]` são removidos; `Cargo.lock` é sempre incluído (ou gerado); `.cargo_vcs_info.json` registra commit e se a árvore estava suja; symlinks são achatados (`samples/book/src/commands/cargo-package.md:18-32`).

`.cargo_vcs_info.json` é um snapshot best-effort, não prova de proveniência: nada garante que o tarball corresponde ao commit (`samples/book/src/commands/cargo-package.md:48-60`).

## Conteúdo: `include`/`exclude`

```bash
cargo package --list
```

Regras:

- `include` e `exclude` são mutuamente exclusivos; `include` vence.
- Sem nenhum, valem gitignore/arquivos ocultos.
- `target/` e subpacotes sempre ficam de fora.
- `Cargo.toml`, `Cargo.lock` minimizado e `license-file` sempre entram.

(`samples/book/src/reference/manifest.md:367-419`)

Não empacote: `target/`, segredos, `.env`, dados grandes de teste, sites gerados, bancos locais. Empacote: `src/`, README, licença, `build.rs`, assets necessários ao build, migrations se o crate as usa em runtime.

## Tamanho

O crates.io impõe 10 MB ao `.crate` (`samples/book/src/reference/publishing.md:85-90`). Verifique:

```bash
du -h target/package/*.crate
tar -tzf target/package/my-crate-0.1.0.crate | sort
cargo package --list
```

Se passar: remova assets, mova exemplos para `examples/` (se não precisam publicar), use `exclude`, ou publique dados em crate separado.

## Qualidade de identidade

| Item | Verificação |
|---|---|
| Nome e versão | Únicos, SemVer, coerentes com a API |
| Descrição | Uma frase, sem Markdown (`samples/book/src/reference/manifest.md:167-178`) |
| README | Renderiza no crates.io; capa instalção, exemplo mínimo, licença |
| Licença | SPDX válido ou arquivo (`samples/book/src/reference/manifest.md:240-280`) |
| Repository/homepage | URLs corretas e não redundantes (`samples/book/src/reference/manifest.md:214-238`) |
| Keywords/categories | ≤5 cada, slugs válidos (`samples/book/src/reference/manifest.md:282-309`) |
| rust-version | Testada em CI, não aspiracional |
| docs.rs | `[package.metadata.docs.rs]` para `all-features`, targets e cfg |

`[package.metadata]` é ignorado pelo Cargo e serve a ferramentas como o docs.rs (`samples/book/src/reference/manifest.md:483-513`).

## Verificação a partir do tarball

O jeito mais forte de validar é instalar o crate empacotado em um projeto limpo:

```bash
cargo package
mkdir -p /tmp/consumer && cd /tmp/consumer
cargo init --lib
cargo add --path ../target/package/my-crate-0.1.0.crate  # use a extração se o path direto não aceitar
cargo test
```

Alternativa: extraia e rode os testes:

```bash
mkdir -p /tmp/crate-check && tar -xzf target/package/my-crate-0.1.0.crate -C /tmp/crate-check
cd /tmp/crate-check/my-crate-0.1.0 && cargo test --all-features
```

## `--no-verify`

Use só quando:

- o build de verificação é impossível no ambiente (cross target sem toolchain); e
- você já testou o tarball extraído de outra forma.

Ele pula a etapa de compilação do pacote extraído (`samples/book/src/commands/cargo-package.md:50-55`). Não é atalho para “publicar mais rápido”.

## Checks de qualidade externos

| Ferramenta | Uso |
|---|---|
| `cargo fmt --check` | Formatação |
| `cargo clippy --all-targets --all-features -- -D warnings` | Lints |
| `cargo test --all-features` | Testes |
| `cargo doc --no-deps` | Docs |
| `cargo-semver-checks` | Breaking changes de API |
| `cargo-deny` | Licenças, advisories, duplicatas |
| `cargo-audit` | Vulnerabilidades do lock |
| `cargo-public-api` | Diff de API pública |

Nenhuma dessas é Cargo; são integrações.

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Build falha só no `package` | Arquivo necessário fora do include | Ajuste `include`/`exclude` ou mova o arquivo |
| `.crate` enorme | Assets/test data | Exclua ou publique separado |
| README quebrado no crates.io | Links relativos ou imagens ausentes | Use URLs absolutas ou empacote os assets |
| `license-file` ausente | Caminho fora do pacote | Coloque o arquivo na raiz ou ajuste o caminho |
| docs.rs sem features opcionais | Metadata ausente | `[package.metadata.docs.rs] all-features = true` |
| Publicou sem verificar | `--no-verify` indevido | Publique patch; yank se quebrado |
