# 00 - Índice, Corpus e Contrato de Citação

Este dossiê cobre **rust-laravel** (Laravel for Rust, `laravel/rust-framework`), versão `0.3.0`, no commit fixado `62508d22f57fbba9ad9b69531415332611615659` (branch `0.x`, tag `v0.3.0`). Não é o Laravel PHP 13: o guia PHP está em `../laravel13_guide`; nenhuma afirmação daquele projeto foi importada aqui. O repositório descreve o framework como full-stack, com routing, validação, múltiplos backends de sessão/cache, ORM, migrations, filas, tarefas concorrentes, workflows, broadcasting e integração Inertia (`samples/doc-README.md:9,10,11,12,13,14,15,16,17`). O corpus fixado contém 956 arquivos, 780 fontes Rust e 70 páginas de documentação; o workspace fixa `version = "0.3.0"`, `edition = "2024"` e `rust-version = "1.99"` (`samples/doc-Cargo.toml:218,219,220,221`).

O projeto está em **beta**. Antes da versão 1.0 uma release menor pode alterar a API pública e o Cargo a trata como incompatível; patches não exigem mudanças na aplicação (`samples/doc-UPGRADE.md:5`). Toda recomendação deste dossiê deve ser lida com esse caveat de estabilidade.

## Mapa de focos para capítulos

| Foco solicitado | Capítulo | O que responder |
|---|---|---|
| Instalação e fundamentos | [01](01-instalacao-e-fundamentos.md) | Rust 1.99, CLI `laravel new --rust`, stack Inertia/React/TS/Tailwind/Vite Plus, `APP_KEY`, loop `laravel dev`, `/up` |
| Arquitetura e ciclo de vida | [02](02-arquitetura-e-ciclo-de-vida.md) | Axum/Tokio, boot, kernel, routing, handlers, middleware, container, contexto, concorrência |
| Configuração e features | [03](03-configuracao-e-features.md) | `.env`, `src/config`, `Env`, `Section`, feature gates do Cargo e quando ativá-los |
| Segurança | [04](04-seguranca.md) | CSRF, sessões, cookies, criptografia, hashing, autorização, rate limiting, cabeçalhos |
| Erros e logs | [05](05-erros-e-logs.md) | `Result`, renderização de erros, `tracing`, redação, falhas no shutdown |
| Telemetria e observabilidade | [06](06-telemetria-e-observabilidade.md) | spans, OTLP, variáveis `OTEL_*`, correlação, health/up, SLIs |
| Performance e estabilidade | [07](07-performance-e-estabilidade.md) | async, blocking work, limites do servidor, graceful shutdown, orçamentos |
| Cache, filas e workflows | [08](08-cache-filas-e-workflows.md) | stores, jobs, workers, concorrência, workflows, agendamento |
| Banco e modelos | [09](09-banco-e-modelos.md) | drivers, query builder, modelos, relacionamentos, migrations, transações |
| Formulários e validação / UI | [10](10-validacao-e-formularios.md), [11](11-templates-e-ui.md) | `Valid<T>`, erros e old input; MiniJinja, escaping, layouts, nonce CSP |
| Frontend Inertia | [12](12-inertia-e-frontend.md) | Inertia v3, React/TS, Vite Plus, assets, contratos de UI |
| API e autenticação | [13](13-api-e-autenticacao.md) | guards, senhas, login social, CORS, rotas stateless |
| Testes e qualidade | [14](14-testes-e-qualidade.md) | Cargo tests, helpers HTTP/DB, fakes, fmt/clippy/doctests |
| Deploy e operação | [15](15-deploy-e-operacao.md) | build release, supervisão, `SERVER_*`, rollback, health check |
| Migração e antipadrões | [16](16-migracao-e-antipadroes.md) | upgrades 0.x, decisões, checklist de migração |
| Caminho verificado e cobertura | [17](17-caminho-verificado-e-cobertura.md) | sequência verificada de 10 passos e quatro checklists de 20 itens |

## Corpus fixado

| Artefato | Função no dossiê |
|---|---|
| `samples/doc-README.md`, `samples/doc-UPGRADE.md` | Escopo do projeto, repositório de aplicações e política de versões 0.x |
| `samples/doc-Cargo.toml` | Workspace `0.3.0`, edition 2024, rust-version 1.99 e superfície de features |
| `samples/doc-installation.md`, `samples/doc-structure.md` | CLI, dependências locais, dev loop, diretórios gerados |
| `samples/doc-lifecycle.md`, `samples/doc-routing.md`, `samples/doc-container.md`, `samples/doc-middleware.md` | Boot, kernel, roteamento, DI e pipeline HTTP |
| `samples/doc-configuration.md`, `samples/doc-development.md`, `samples/doc-packages.md` | Config tipada, loops de verificação e integração de pacotes |
| Demais `samples/doc-*.md` | Segurança, dados, UI, observabilidade, testes, deploy e tópicos avançados |

Os arquivos em `samples/` são cópias byte a byte do checkout fixado e não devem ser editados. O manifesto `samples/MANIFEST.md`, o `samples/hashes.txt` e o verificador `verify.py` conferem hashes, contagem de linhas, resolve de citações, links entre capítulos, blocos verbatim e densidade de tabelas.

## Contrato de citação

| Regra | Aplicação |
|---|---|
| Formato | Toda afirmação pontual usa `samples/<arquivo>:N` ou `samples/<arquivo>:N-M`, com N 1-based e não em branco no intervalo |
| Resolução | O nome deve existir exatamente em `samples/`; nunca citar caminho do checkout ou do guia PHP |
| Blocos verbatim | A linha imediatamente anterior ao fence deve conter a citação; o corpo deve ser idêntico às linhas não vazias do sample |
| Ausência | O que o corpus não afirma é marcado `não verificado`; comparações com PHP Laravel são marcadas `contraste` |
| Estabilidade | Afirmações de API são qualificadas pelo estado beta e pela janela de mudanças 0.x |

## Convenções de leitura

| Convenção | Significado |
|---|---|
| `samples/...` | Evidência primária copiada do commit fixado |
| `não verificado` | Fora do corpus ou não comprovado nos samples fornecidos |
| `contraste` | Comparação explícita com PHP Laravel, fora do escopo normativo |
| Tabelas | Formato preferencial; prosa aparece apenas para interpretar decisões |

## Resumo de Pontos-Chave

- O alvo é o framework Rust v0.3.0 no commit `62508d22`; PHP Laravel 13 fica fora de escopo (`samples/doc-README.md:5`, `samples/doc-Cargo.toml:218,219,220,221`).
- O estado é beta: minor 0.x pode quebrar API pública; patch não exige mudanças (`samples/doc-UPGRADE.md:5`).
- Os 17 capítulos mapeiam diretamente os focos pedidos, com índice e cobertura em capítulos dedicados.
- Toda evidência é ancorada em `samples/<arquivo>:linha`; o que não está no corpus é `não verificado`.
- `verify.py` checa integridade mecânica, mas não substitui leitura crítica das decisões de arquitetura.
