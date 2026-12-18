# 05 - Features, dependências opcionais e cfg

## Regra

Features devem ser **aditivas**: habilitar uma nunca pode desabilitar
funcionalidade nem quebrar outra combinação. Use `dep:` para esconder detalhes
internos, `default` com parcimônia, e trate features mutuamente exclusivas como
último recurso com `compile_error!`.

## Semântica

- `[features]` mapeia nomes para listas de outras features ou dependências
  opcionais (`samples/book/src/reference/features.md:23-31`).
- O código testa com `#[cfg(feature = "...")]`; Cargo passa `--cfg feature=...`
  (`samples/book/src/reference/features.md:33-50`).
- `default = ["..."]` é ativada por padrão; `--no-default-features` desliga
  (`samples/book/src/reference/features.md:78-90`).
- `default-features = false` na dependência pede para não ativá-las, mas outro
  consumidor pode reativá-las por unificação
  (`samples/book/src/reference/features.md:185-196`).

## Dependências opcionais

```toml
[dependencies]
gif = { version = "0.11.1", optional = true }

[features]
gif = ["dep:gif"]
```

Uma dependência opcional cria implicitamente uma feature de mesmo nome
(`samples/book/src/reference/features.md:115-138`). Usar `dep:gif` em qualquer
feature desabilita essa feature implícita
(`samples/book/src/reference/features.md:140-149`).

```toml
[dependencies]
ravif = { version = "0.6.3", optional = true }
rgb = { version = "0.8.25", optional = true }

[features]
avif = ["dep:ravif", "dep:rgb"]
```

Assim `avif` agrupa duas dependências sem expor `ravif` e `rgb` como features
públicas (`samples/book/src/reference/features.md:151-166`).

## Features de dependências

| Sintaxe | Efeito |
|---|---|
| `serde = { version = "1", features = ["derive"] }` | Ativa `derive` da dependência (`samples/book/src/reference/features.md:174-183`) |
| `parallel = ["jpeg-decoder/rayon"]` | Ativa a feature e a dependência opcional |
| `serde = ["dep:serde", "rgb?/serde"]` | `?` só ativa a feature se `rgb` já estiver ativa (`samples/book/src/reference/features.md:210-234`) |

## Unificação

Features são por pacote, mas quando uma dependência aparece em vários lugares
Cargo usa a **união** das features pedidas
(`samples/book/src/reference/features.md:255-285`). Consequências:

- Features precisam ser aditivas
  (`samples/book/src/reference/features.md:285-300`).
- Combinações mutuamente exclusivas exigem coordenação global; prefira separar
  em pacotes, escolher precedência ou usar opção de runtime
  (`samples/book/src/reference/features.md:300-327`).
- O resolver v2 evita unificar build-deps/proc-macros, targets não compilados e
  dev-deps fora de testes/exemplos
  (`samples/book/src/reference/features.md:362-393`).
- O custo do v2 é compilar a mesma crate mais de uma vez; encontre com
  `cargo tree --duplicates` (`samples/book/src/reference/features.md:379-393`).

Inspecione o grafo resolvido com `cargo tree -e features`, `cargo tree -f "{p} {f}"`
ou `cargo tree -e features -i foo`
(`samples/book/src/reference/features.md:327-345`).

## Resolver v2 na linha de comando

Com `resolver = "2"`, `--features` pode atingir qualquer pacote selecionado por
`-p`/`--workspace`, e `--no-default-features` desliga o default de todos os
membros. Com v1, só o pacote do diretório atual
(`samples/book/src/reference/features.md:397-423`).

## Estratégia

1. Comece com `default = ["std"]` para uma crate `no_std`.
2. Não crie feature `no_std`; crie `std` que **adiciona** capacidade.
3. Agrupe dependências internas com `dep:`.
4. Use `?/feature` em vez de ativar dependências opcionais sem intenção.
5. Teste `--no-default-features`, `--all-features` e combinações relevantes.
6. Nunca remova item de `default` sem tratar como breaking change.

## Verificação

```bash
cargo check --no-default-features
cargo check --all-features
cargo tree -e features -i serde
cargo hack check --feature-powerset --depth 2   # ferramenta externa
```

## Falhas comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Código não compila com `--all-features` | Features não aditivas | Separe em pacotes ou adicione `compile_error!` claro |
| Dependência opcional não ativa | Feature implícita desabilitada por `dep:` | Ative a feature que contém `dep:name` |
| `default-features = false` ignorado | Unificação com outro consumidor | `cargo tree -e features -i <crate>` |
| Build lento com resolver 2 | Mesma crate compilada com features diferentes | `cargo tree --duplicates`; alinhe features |
| `--no-default-features` não afeta workspace | Resolver v1 | Use v2/v3 (`samples/book/src/reference/features.md:421-423`) |
