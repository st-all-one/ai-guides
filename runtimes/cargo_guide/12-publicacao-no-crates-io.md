# 12 - Publicação no crates.io

## Regra

Publicar é permanente: a versão nunca é sobrescrita e o código não é apagado. Trate como release imutável: versione, empacote, verifique, publique, tagueie. Use `--dry-run` em toda mudança de manifesto ou de empacotamento.

## Primeira publicação

1. Crie conta no crates.io, verifique e-mail e gere um API token.
2. `cargo login` e cole o token.
3. Preencha a identidade do manifesto (capítulo 03).
4. `cargo package --list` para inspecionar o artefato.
5. `cargo publish --dry-run`.
6. `cargo publish`.

O token fica em `~/.cargo/credentials.toml`; é segredo e deve ser revogado se vazar. `cargo logout` o remove (`samples/book/src/reference/publishing.md:12-40`).

## Antes de publicar

O crates.io exige (ou recomenda) os campos de identidade:

- `license` ou `license-file`;
- `description`;
- `homepage`;
- `repository`;
- `readme`;
- `keywords` e `categories` (recomendados).

(`samples/book/src/reference/publishing.md:42-61`)

Nomes são first-come-first-served (`samples/book/src/reference/publishing.md:44-45`). Não adie a reserva se o nome importa.

## O que `cargo publish` faz

1. Faz checagens, incluindo `package.publish`.
2. Cria o `.crate` seguindo `cargo package`.
3. Faz upload para o registry.
4. Consulta o índice até o pacote aparecer; pode dar timeout sem afetar o upload.

(`samples/book/src/commands/cargo-publish.md:10-30`)

`--dry-run` executa as checagens, o empacotamento e a verificação de build, sem upload (`samples/book/src/commands/cargo-publish.md:32-40`). Use `--no-verify` só quando o build de verificação for inviável e você tiver outra prova; ele pula a etapa mais importante.

## Checklist de release

```bash
# 1. versão e changelog
cargo set-version 1.2.0          # ferramenta externa, opcional
# edite CHANGELOG.md e README se necessário

# 2. lock e testes
cargo test --workspace --all-features --locked

# 3. artefato
cargo package --list
cargo package
ls -lh target/package/*.crate

# 4. ensaio
cargo publish --dry-run --locked

# 5. publicação
cargo publish --locked

# 6. tag do commit publicado
git tag -a v1.2.0 -m "v1.2.0" && git push origin v1.2.0
```

A documentação recomenda changelog e tag Git por versão, e sugere automação com `cargo-release`, `cargo-smart-release` ou `release-plz` (`samples/book/src/reference/publishing.md:132-150`).

## Nova versão de crate existente

Mude `version`, siga SemVer, repita o checklist e publique. O crates.io não permite reutilizar a versão. O lock dos consumidores só muda quando eles rodam `cargo update` (`samples/book/src/reference/publishing.md:132-150`).

## Yank

```bash
cargo yank --version 1.0.1
cargo yank --version 1.0.1 --undo
```

Yank **não apaga**: impede novas dependências naquela versão, mas locks existentes continuam funcionando (`samples/book/src/reference/publishing.md:151-180`). Não use yank para “apagar” segredo vazado; revogue o segredo imediatamente.

## Owners e times

```bash
cargo owner --add github-handle
cargo owner --remove github-handle
cargo owner --add github:org:team
```

Owner nomeado pode publicar, yank e gerenciar owners; owner de time pode publicar e yank, mas não gerenciar owners (`samples/book/src/reference/publishing.md:181-212`). Times exigem `read:org` no OAuth do crates.io (`samples/book/src/reference/publishing.md:213-265`).

## Publicação em workspace

```bash
cargo publish -p crate-leaf --locked
cargo publish -p crate-root --locked
# ou, se o registry e a ordem permitirem:
cargo publish --workspace --locked
```

O `--workspace` publica todos os membros (`samples/book/src/commands/cargo-publish.md:81-120`), mas a ordem de dependências ainda importa. Prefira folha→raiz e aguarde o índice.

## Segurança do token

- Nunca coloque token em `Cargo.toml`, `config.toml` ou CI em texto plano.
- Em CI, use secret do runner ou `CARGO_REGISTRY_TOKEN`.
- Prefira credential provider do SO no desktop (`samples/book/src/reference/registry-authentication.md:15-30`).
- Revogue token vazado imediatamente (`samples/book/src/reference/publishing.md:33-36`).
- `cargo login --token` pode aparecer no histórico do shell; prefira prompt interativo ou variável.

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `crate version already uploaded` | Versão repetida | Suba a versão; não tente sobrescrever |
| `missing description`/`license` | Identidade incompleta | Preencha o manifesto |
| `.crate` grande demais | Dados de teste/assets incluídos | `exclude`/`include`; `cargo package --list` |
| `--dry-run` compila, publish falha | Registry/índice/token | Verifique `--registry`, token e conectividade |
| Consumidor não recebe a versão | Índice ainda propagando | Aguarde e confirme com `cargo search` |
| Build quebrou após publicar | Verificação pulada ou ambiente diferente | Publique uma correção; yank se necessário |
| Token exposto | Commit/CI/log | Revogue, rotacione e limpe o histórico |
