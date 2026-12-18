# 04 - Dependências, requisitos de versão e resolução

## Regra

Declare o menor requisito de versão que realmente funciona, prefira o operador
caret implícito, e nunca publique um crate com dependência de registry, git ou
path sem uma versão de fallback no crates.io. O `Cargo.lock` escolhe a versão
exata; o `Cargo.toml` define o universo permitido.

## Sintaxe de requisito

O valor padrão `"1.2.3"` é um requisito caret: `>=1.2.3, <2.0.0`. A regra é o
componente mais à esquerda não-zero
(`samples/book/src/reference/specifying-dependencies.md:30-49`).

| Forma | Intervalo | Quando usar |
|---|---|---|
| `1.2.3` ou `^1.2.3` | `>=1.2.3, <2.0.0` | Padrão para bibliotecas |
| `0.2.3` | `>=0.2.3, <0.3.0` | Pré-1.0: minor é a fronteira |
| `~1.2.3` | `>=1.2.3, <1.3.0` | Só patches dentro do minor |
| `1.*` | `>=1.0.0, <2.0.0` | Raramente; crates.io rejeita `*` puro |
| `>=1.2, <1.5` | Interseção explícita | Quando o range real não é caret |
| `=1.2.3` | Exatamente 1.2.3 | Crates acoplados (ex.: lib + proc-macro) |

Referências: caret `samples/book/src/reference/specifying-dependencies.md:51-63`,
tilde `:65-78`, wildcard `:80-93`, comparação `:95-107`, múltiplos requisitos
`:109-115`. Pré-releases só entram quando pedidas explicitamente
(`samples/book/src/reference/specifying-dependencies.md:117-119`).

## Fontes de dependência

| Fonte | Declaração | Regra de publicação |
|---|---|---|
| crates.io | `time = "0.1.12"` | Padrão (`samples/book/src/reference/specifying-dependencies.md:11-28`) |
| Outro registry | `{ version = "1.0", registry = "my-registry" }` | crates.io não aceita dependência publicada fora dele (`samples/book/src/reference/specifying-dependencies.md:190-204`) |
| Git | `{ git = "https://...", rev = "..." }` | Adicione `version` para publicar; crates.io rejeita só-git (`samples/book/src/reference/specifying-dependencies.md:208-216`, `:369-388`) |
| Path | `{ path = "hello_utils", version = "0.1.0" }` | Só-path não publica; path + version usa o registry ao publicar (`samples/book/src/reference/specifying-dependencies.md:369-383`) |
| Múltiplas localizações | `{ path = "...", version = "1.0" }` | Local usa path; publicado usa registry (`samples/book/src/reference/specifying-dependencies.md:390-409`) |

O `version` sempre implica disponibilidade no registry, mesmo com `git`/`path`;
Cargo confere a versão do checkout local contra ela
(`samples/book/src/reference/specifying-dependencies.md:280-298`).

## Tipos de dependência

- `[dependencies]`: biblioteca e binários.
- `[dev-dependencies]`: testes, exemplos e benchmarks; não propagam
  (`samples/book/src/reference/specifying-dependencies.md:494-509`).
- `[build-dependencies]`: `build.rs`
  (`samples/book/src/reference/specifying-dependencies.md:526-535`).
- `[target.'cfg(...)'.dependencies]`: por plataforma
  (`samples/book/src/reference/specifying-dependencies.md:419-441`).

Dev-dependencies publicadas só entram no `.crate` se tiverem `version`
(`samples/book/src/reference/specifying-dependencies.md:520-524`).

## Resolver

| Versão | Default de | Diferença principal |
|---|---|---|
| `"1"` | Edition 2015 | Unifica features em todos os contextos |
| `"2"` | Edition 2021 | Separa build-deps/proc-macros, target não compilado e dev-deps |
| `"3"` | Edition 2024 | Muda `resolver.incompatible-rust-versions` de `allow` para `fallback` |

Referência: `samples/book/src/reference/resolver.md:520-530`. O resolver é global
ao workspace; o valor em dependências é ignorado
(`samples/book/src/reference/resolver.md:531-540`). Em workspace virtual,
declare no `[workspace]` (`samples/book/src/reference/resolver.md:542-547`).

Recomendações oficiais (`samples/book/src/reference/resolver.md:553-590`):

1. Siga SemVer ao mudar a versão do seu pacote.
2. Use caret com os três componentes (`"1.2.3"`) para a maioria das dependências.
3. Evite `*` e requisitos excessivamente largos (`>=2.0.0`) ou estreitos (`~1.3`).
4. Suba o requisito quando passar a usar API nova da dependência.
5. Use `=` só para pacotes fortemente acoplados.

## Comandos

```bash
cargo add serde --features derive
cargo add tokio --dev
cargo add my-crate --path ../my-crate
cargo remove serde
cargo add regex --git https://github.com/rust-lang/regex.git --rev 9f9f693
cargo tree -i serde
cargo tree -e features
cargo tree --duplicates
cargo update -p serde --precise 1.0.228
cargo metadata --format-version 1 | jq '.resolve.nodes[] | select(.id|contains("serde"))'
```

`cargo add` escolhe fonte existente, membro do workspace ou última release
(`samples/book/src/commands/cargo-add.md:10-22`). `cargo update <spec>` é uma
atualização conservadora: só o pacote pedido muda, salvo se ele não puder subir
sem atualizar transitivas (`samples/book/src/commands/cargo-update.md:11-24`).

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| `failed to select a version` | Range estreito demais ou conflito de `links` | `cargo tree -i`, alargue o requisito, atualize a duplicata |
| Duas versões da mesma crate | Dependências com ranges incompatíveis | `cargo tree --duplicates`; unifique ou aceite o custo |
| Funciona local, falha no publish | Path/git sem `version` | Adicione `version` e publique a dependência antes |
| `cargo update` quebrou o build | Requisito largo demais | Fixe `Cargo.lock` em CI com `--locked`; ajuste o requisito |
| MSRV violada | Resolver escolheu dependência mais nova | `rust-version` + resolver 3/fallback; verifique em CI |

## Renomear dependências

Renomear é possível com `package` (`samples/book/src/reference/specifying-dependencies.md:574-598`):

```toml
[dependencies]
foo = "0.1"
bar = { git = "https://github.com/example/project.git", package = "foo" }
baz = { version = "0.1", registry = "custom", package = "foo" }
```

No código as crates aparecem como `foo`, `bar` e `baz`, embora todas sejam o pacote `foo`. O nome da feature segue o nome da dependência, não o do pacote (`samples/book/src/reference/specifying-dependencies.md:614-630`).
