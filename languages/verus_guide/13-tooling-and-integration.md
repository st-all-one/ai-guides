# 13 — Ferramental, integração e base de confiança

## Fluxo de projeto

```bash
cargo verus new --lib minha_lib     # cria estrutura pronta (vstd, metadata, lints)
cargo verus verify                 # verifica (incremental)
cargo verus focus                  # itera só nos crates raiz
cargo verus build                  # verifica + compila artefatos
verusfmt src/lib.rs                # formata (projeto verusfmt)
verusfmt --check src/              # CI
```

`Cargo.toml` de um crate verificado:

```toml
[package.metadata.verus]
verify = true

[lints.rust]
unexpected_cfgs = { level = "warn", check-cfg = ['cfg(verus_only)'] }
```

Argumentos depois de `--` vão para o `verus`:

```bash
cargo verus verify -p minha_lib -- --rlimit 60 --expand-errors
cargo verus verify --fwd-verus-args-to roots -- --rlimit 60
```

Em workspace, cada crate opta por verificação separadamente. Crates sem
`verify = true` compilam normalmente e não passam pelo prover.

## Ghost erasure e `verus_only`

Código ghost é apagado ao compilar. Consequência: `use` de itens ghost quebra a
compilação normal:

```rust
use vstd::prelude::*;

verus! {
pub mod ghost_mod {
    pub closed spec fn ghost_fn() -> bool { true }
}

pub mod test_mod {
    #[cfg(verus_only)]
    use crate::ghost_mod::ghost_fn;  // só existe durante a verificação

    pub fn exec_fn() -> u64 { 1 }
}
}
```

`verus_only` também serve para atributos só de verificação:

```rust
#![cfg_attr(verus_only, verifier::loop_isolation(false))]
```

**Aviso de soundness**: use `verus_only` apenas para `use` e configuração de atributos.
Compilação condicional de *código* (`#[cfg(verus_only)] return 0; #[cfg(not(...))] return 42;`)
faz o Verus provar uma coisa e o executável fazer outra.

## Documentação com rustdoc (`verusdoc`)

O `vstd` e crates Verus são documentados com rustdoc normalmente; itens de spec
aparecem com assinaturas e doc comments. O comando oficial `verusdoc` (no repo do
Verus) gera documentação navegável para código Verus. Doc comments (`///`) em
`spec fn`/`proof fn`/`exec fn` são a fonte primária: documente as pós-condições e as
premissas de segurança.

## IDE e feedback

- Extensão VS Code oficial: erros inline, ao rodar `verus`.
- `verus-analyzer`: servidor de linguagem (em desenvolvimento).
- `rust-analyzer` funciona para a maior parte da sintaxe Rust, mas não entende as
  extensões `verus!`; espere falsos positivos dentro de specs.
- `verusfmt` para estilo consistente.

## CI mínimo

```yaml
- run: cargo verus verify --workspace --locked
- run: verusfmt --check src/
- run: cargo build --workspace
```

Boas práticas:

- Rode `--no-cheating` no CI para impedir `assume`/`admit`/`external_body` fora de
  código marcado como trusted.
- Fixe a versão do Verus (release semanal ou commit), como se fixa uma toolchain.
- Guarde `--time`/`--output-json` para detectar regressões de performance.
- Nunca aceite um CI verde com `--no-verify`/`--verify-function` escondendo erros.

## Interação com código não verificado

Você quase nunca verifica o sistema inteiro. A fronteira precisa ser explícita.

### Chamar código não verificado de código verificado

```rust
#[verifier::external_body]
fn read_input() -> (s: String)
    ensures s@.len() <= 4096,
{
    std::io::read_to_string(std::io::stdin()).unwrap()
}
```

`external_body` processa a assinatura/spec e **ignora o corpo**: o Verus assume a
pós-condição. É a forma mais direta de criar uma fronteira de confiança.

Para funções existentes de bibliotecas:

```rust
pub assume_specification<T>[std::mem::swap::<T>](a: &mut T, b: &mut T)
    ensures
        *a == *old(b),
        *b == *old(a);
```

`assume_specification` associa uma spec a uma função já existente (o corpo continua não verificado). O `vstd` já traz specs para boa parte da stdlib; não duplique (o Verus rejeita spec duplicada).

Tipos externos:

```rust
#[verifier::external_type_specification]
struct ExSomeStruct(SomeStruct);
```

Torna o tipo visível ao Verus com seus campos/variantes.

Traits externos: `#[verifier::external_trait_specification]` e
`#[verifier::external_trait_extension(...)]` (ver `10-references-traits-invariants.md`).
Cuidado: a spec vale para **todas** as implementações atuais e futuras, inclusive de código não verificado; o padrão `obeys_*` do `vstd` mitiga isso.

### Chamar código verificado de código não verificado

O código não verificado não passa pelo Verus, então o ônus é do desenvolvedor:

- satisfazer todos os `requires` da função chamada;
- garantir que implementações de traits usadas satisfaçam as specs;
- não violar invariantes de tipo nem permissões tracked.

Defensive programming: API pública chamável de fora deve evitar `requires`. Transforme
`requires P, ensures Q` em `ensures P ==> Q` quando possível, ou faça uma função
wrapper que checa a condição em runtime antes de chamar a versão verificada.

`verus -V check-api-safety` (experimental) tenta impor isso sistematicamente.

Requisito especial de `Drop`: o Verus assume `fn drop(&mut self) opens_invariants none no_unwind`.
Implementações verificadas de `Drop` precisam cumprir; para as não verificadas, é
responsabilidade do usuário. Em particular, não instancie parâmetros genéricos com tipos
cujo destrutor pode dar panic.

## TCB e `--no-cheating`

Assunções entram por: `assume`, axiomas (`external_body`, `axiom fn`), specs axiomáticas
(`external_fn_specification`, `assume_specification`), `#[verifier::external]`, e
`#[verifier::assume_*]`.

O modo `--no-cheating` rejeita tudo isso fora de código explicitamente trusted:

```rust
// environment.rs
#![verus::trusted]
```

```rust
#[verus::trusted]
mod environment;

#[verus::trusted]
mod trusted_model {
    // assume permitido aqui
}

#[verus::untrusted]
mod verified_part { /* assume proibido */ }
```

Regras:

- `#[verus::trusted]` aplica-se a arquivo, módulo ou item e é herdado por filhos;
- `#[verus::untrusted]` reverte para um filho (e seus descendentes);
- trusted code é **transitivamente fechado** no crate: tudo referenciado por ele precisa ser trusted (ou vir de `vstd`/crates externos);
- `#[verus::trusted(spec)]` confia só na assinatura/spec da função; o corpo continua checado sem assunções.

Um projeto maduro tem uma pasta pequena e auditável de modelos confiáveis (ex.: `mod trusted;`) e todo o resto verificado com `--no-cheating`.

## O que um verde realmente significa

Se o Verus não reporta erros em código opt-in:

1. memory safety e ausência de UB;
2. ausência de pânico (módulo esgotamento de recursos);
3. correção em relação à especificação.

Isso depende de: a invocação não ter flags que pulam checagens; as assunções serem
corretas; `vstd` corresponder à stdlib fixada; código verificado chamado de fora ter
seus contratos honrados; e a corretude do Verus/Z3/rustc.

Não é garantido: performance, ausência de OOM, terminação do código exec, e robustez
contra UB de código não verificado.

## Publicando código verificado

Ao publicar um crate com Verus no crates.io:

- declare a versão do Verus/toolchain compatível e as dependências `vstd`;
- inclua as anotações no README (como verificar, quais funções são verificadas, quais
  assunções existem);
- rode `--no-cheating` antes de publicar;
- pense no consumidor que não tem Verus: código anotado deve continuar compilando com
  `cargo build` normal (é para isso que `verus_only` e a sintaxe por atributos existem).

## Checklist de integração

- [ ] `[package.metadata.verus] verify = true` nos crates verificados
- [ ] `use vstd::prelude::*;` nos roots
- [ ] `unexpected_cfgs` configurado
- [ ] CI: `cargo verus verify`, `verusfmt --check`, build normal
- [ ] CI: `--no-cheating` e versão do Verus fixada
- [ ] Fronteiras não verificadas documentadas (`external_body`, `assume_specification`)
- [ ] APIs públicas pensadas para chamada de código não verificado
- [ ] `Drop` e unwinding considerados
- [ ] Assunções confinadas em módulos `#[verus::trusted]`
