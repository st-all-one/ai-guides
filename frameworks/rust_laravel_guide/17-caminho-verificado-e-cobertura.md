# 17 - Caminho verificado e cobertura

Este capítulo fecha o dossiê: primeiro, um caminho operacional de 10 etapas em que cada passo aponta para uma linha real dos samples de `rust-laravel` v0.3.0; depois, quatro listas de 20 itens sobre performance, segurança, formulários/UI/UX e uso efetivo. `documented` significa que o sample citado afirma o item; `unverified` significa que a documentação fixada não o cobre. O framework é beta (`samples/doc-installation.md:17,18`), por isso itens ausentes não são inferidos.

## 1. Caminho operacional verificado

| Etapa | Ação | O que fazer | Evidência |
|---|---|---|---|
| 1 | Instalar CLI e criar app | `curl -fsSL https://laravel.com/install.sh | sh` e `laravel new example-app`, escolhendo Rust/`--rust` | `samples/doc-installation.md:45` |
| 2 | Rodar em desenvolvimento | `laravel dev` sobe aplicação, queue worker e Vite Plus; `http://127.0.0.1:8000` | `samples/doc-installation.md:120` |
| 3 | Configurar feature gates | `FEATURE_STORE=database` mantém valores de flags consistentes entre servidores | `samples/doc-feature-flags.md:39` |
| 4 | Criar route/handler/view/form | `route.post("/posts", posts::store)` e `inertia::render("Users/Show", props! { user })` | `samples/doc-validation.md:60` |
| 5 | Validar entrada tipada | `#[laravel::input(fills = Post)]` com `#[validate(...)]` e argumento `Valid<T>` | `samples/doc-validation.md:67` |
| 6 | Rodar verificações e build local | `cargo test`, `cargo clippy --all-targets`, `npm run check` | `samples/doc-development.md:64` |
| 7 | Deploy e health check | `cargo build --release`, `npm run build`; `/up` responde `200` após boot | `samples/doc-deployment.md:27` |
| 8 | Supervisionar workers | `queue:work` sob systemd/Supervisor; `Restart=always` e `KillSignal=SIGTERM` | `samples/doc-queues.md:1246` |
| 9 | Observar logs e traces | `LOG_CHANNEL=stderr`, `LOG_FORMAT=json`; OTLP com `OTEL_SERVICE_NAME` | `samples/doc-logging.md:30` |
| 10 | Atualizar com UPGRADE.md | Alterar versão no `Cargo.toml` e aplicar a seção da minor; minors pré-1.0 podem quebrar API | `samples/doc-UPGRADE.md:5` |

Etapa 7 complementar: migrations `--force` antes do tráfego (`samples/doc-deployment.md:142`), health route em `src/app.rs` (`samples/doc-installation.md:160`). Etapa 9 complementar: request IDs no header `X-Request-Id` (`samples/doc-logging.md:202`).

## 2. Cobertura: performance

| N | Item | documented | Evidência |
|---|---|---|---|
| 1 | Build release roda mais rápido que desenvolvimento | documented | `samples/doc-deployment.md:31` |
| 2 | Base Axum/Tokio com requisições assíncronas | documented | `samples/doc-installation.md:22` |
| 3 | Streaming de resultados com `each` evita carregar tudo em memória | documented | `samples/doc-database.md:637` |
| 4 | Conexões de leitura em réplicas via `DB_READ_HOSTS` | documented | `samples/doc-database.md:969` |
| 5 | `SERVER_MAX_CONNECTIONS` limita conexões concorrentes | documented | `samples/doc-deployment.md:115` |
| 6 | `SERVER_IDLE_TIMEOUT` fecha conexões ociosas | documented | `samples/doc-deployment.md:125` |
| 7 | `SERVER_BODY_TIMEOUT` evita cliente lento segurando conexão | documented | `samples/doc-deployment.md:133` |
| 8 | `LimitBody`/`LimitUploads` por rota, grupo ou global | documented | `samples/doc-middleware.md:374` |
| 9 | `Timeout` estende limite de handler para 2 minutos | documented | `samples/doc-middleware.md:403` |
| 10 | `cache::flexible` serve stale enquanto revalida | documented | `samples/doc-cache.md:253` |
| 11 | `cache::memo()` evita idas repetidas ao store no mesmo request | documented | `samples/doc-cache.md:351` |
| 12 | Locks atômicos coordenam trabalho em database/redis | documented | `samples/doc-cache.md:367` |
| 13 | `inertia::defer` adia props caros | documented | `samples/doc-inertia.md:243` |
| 14 | `inertia::optional` + `<WhenVisible>` carrega ao rolar | documented | `samples/doc-inertia.md:302` |
| 15 | Prefetch de `<Link>` após 75 ms de hover | documented | `samples/doc-inertia.md:429` |
| 16 | Shared data deve ser enxuta: toda resposta Inertia a carrega | documented | `samples/doc-inertia.md:365` |
| 17 | Polling com `usePoll` sem WebSockets | documented | `samples/doc-inertia.md:644` |
| 18 | `on_one_runner` evita duplicação entre servidores | documented | `samples/doc-scheduling.md:305` |
| 19 | `without_overlapping` evita execução concorrente da mesma task | documented | `samples/doc-scheduling.md:263` |
| 20 | Amostragem de traces com `OTEL_TRACES_SAMPLER` | documented | `samples/doc-tracing.md:70` |

## 3. Cobertura: segurança

| N | Item | documented | Evidência |
|---|---|---|---|
| 1 | `APP_DEBUG=false` impede vazamento de erro, causa e request | documented | `samples/doc-deployment.md:66` |
| 2 | `.env` contém segredos e não deve ser versionado | documented | `samples/doc-configuration.md:30` |
| 3 | Variáveis do servidor prevalecem sobre `.env` | documented | `samples/doc-configuration.md:28` |
| 4 | Variável obrigatória ausente impede o boot | documented | `samples/doc-configuration.md:120` |
| 5 | `trust_proxies` impede IP e HTTPS forjados por proxy | documented | `samples/doc-middleware.md:302` |
| 6 | Hosts aceitos em produção limitados a `APP_URL` e subdomínios | documented | `samples/doc-middleware.md:322` |
| 7 | `SecurityHeaders` adiciona `X-Frame-Options` e `nosniff` | documented | `samples/doc-middleware.md:335` |
| 8 | CSRF com `_token` em formulários web | documented | `samples/doc-csrf.md:50` |
| 9 | Tokens CSRF para clientes JS/Inertia via `X-CSRF-TOKEN` | documented | `samples/doc-templates.md:611` |
| 10 | Bcrypt com custo `BCRYPT_ROUNDS`, padrão 12 | documented | `samples/doc-hashing.md:21` |
| 11 | `password` rule aplica complexidade padrão | documented | `samples/doc-validation.md:1365` |
| 12 | Políticas tipadas com `#[policy]` e `user.authorize(...)` | documented | `samples/doc-authorization.md:25` |
| 13 | Toda entrada validada deve declarar quem pode enviá-la | documented | `samples/doc-validation.md:86` |
| 14 | Arquivos enviados validados como `UploadedFile` | documented | `samples/doc-validation.md:1430` |
| 15 | Nunca construir `File` diretamente de input não confiável | documented | `samples/doc-responses.md:402` |
| 16 | Colunas `Encrypted<T>` cifram dados em repouso | documented | `samples/doc-encryption.md:226` |
| 17 | Rotação de `APP_KEY` com `APP_PREVIOUS_KEYS` | documented | `samples/doc-encryption.md:221` |
| 18 | Rate limiting com `Throttle` e cache compartilhado | documented | `samples/doc-rate-limiting.md:26` |
| 19 | Throttle por minuto/segundo/hora/dia ou janela customizada | documented | `samples/doc-rate-limiting.md:43` |
| 20 | `SESSION_DRIVER=database` compartilha sessões entre servidores | documented | `samples/doc-session.md:26` |

## 4. Cobertura: formulários e UI/UX

| N | Item | documented | Evidência |
|---|---|---|---|
| 1 | Rotas GET de formulário e POST de storage | documented | `samples/doc-validation.md:51` |
| 2 | `#[laravel::input(fills = Post)]` com regras por campo | documented | `samples/doc-validation.md:67` |
| 3 | `Valid<T>` deve ser último argumento do handler | documented | `samples/doc-validation.md:93` |
| 4 | Falha de validação em web redireciona com erros | documented | `samples/doc-validation.md:283` |
| 5 | `error(..)` e `old(..)` em views reexibem erro e entrada | documented | `samples/doc-templates.md:627` |
| 6 | `invalid!` devolve erro de campo não capturado por regra | documented | `samples/doc-inertia.md:564` |
| 7 | `csrf_field()` gera input oculto `_token` | documented | `samples/doc-templates.md:601` |
| 8 | Method spoofing com `_method` para PUT/PATCH/DELETE | documented | `samples/doc-templates.md:613` |
| 9 | Formulário Inertia com `errors` e `processing` | documented | `samples/doc-inertia.md:454` |
| 10 | `inertia::flash` mostra confirmação sem reaparecer no back | documented | `samples/doc-inertia.md:575` |
| 11 | `inertia::render` com nome do componente e props | documented | `samples/doc-inertia.md:170` |
| 12 | Componentes em `resources/js/pages` | documented | `samples/doc-inertia.md:182` |
| 13 | `vite` aponta para dev server ou build de produção | documented | `samples/doc-templates.md:483` |
| 14 | `head` renderiza título, descrição e canonical | documented | `samples/doc-templates.md:587` |
| 15 | Expressões `{{ ... }}` escapadas automaticamente | documented | `samples/doc-templates.md:65` |
| 16 | Layouts e macros de componentes em MiniJinja | documented | `samples/doc-templates.md:306` |
| 17 | View route e Inertia route direta no roteador | documented | `samples/doc-routing.md:170` |
| 18 | Testes de páginas Inertia e de views | documented | `samples/doc-testing.md:671` |
| 19 | Página de erro Inertia por `HandleInertiaRequests::error_page` | documented | `samples/doc-inertia.md:795` |
| 20 | História criptografada protege páginas após logout | documented | `samples/doc-inertia.md:911` |

## 5. Cobertura: uso efetivo

| N | Item | documented | Evidência |
|---|---|---|---|
| 1 | `laravel dev` integra servidor, worker e Vite | documented | `samples/doc-installation.md:120` |
| 2 | `laravel --version` resolve conflitos de PATH do CLI | documented | `samples/doc-installation.md:61` |
| 3 | `npm run check` cobre lint, formatação e tipos do frontend | documented | `samples/doc-installation.md:138` |
| 4 | `cargo test`, `fmt`, `clippy` e `npm run check` antes de PR | documented | `samples/doc-development.md:62` |
| 5 | `cargo clean --workspace` preserva cache compartilhado | documented | `samples/doc-development.md:123` |
| 6 | `laravel route:list` lista rotas | documented | `samples/doc-installation.md:130` |
| 7 | Configurações tipadas em `src/config/`; erro de digitação é erro de compilação | documented | `samples/doc-configuration.md:19` |
| 8 | `#[env(..)]` com `required`, `default`, `seconds`, `separator` | documented | `samples/doc-configuration.md:196` |
| 9 | `Section<T>` injetado em handlers | documented | `samples/doc-configuration.md:205` |
| 10 | `laravel migrate` cria o banco se não existir | documented | `samples/doc-installation.md:106` |
| 11 | SQLite/MySQL trocados por feature flag no `Cargo.toml` | documented | `samples/doc-installation.md:108` |
| 12 | `migrate --force` no deploy e uma única máquina | documented | `samples/doc-deployment.md:142` |
| 13 | `queue:work`, `queue:restart` e `queue:pause` na operação | documented | `samples/doc-queues.md:1279` |
| 14 | Flags por usuário/equipe/convidade com escopo persistido | documented | `samples/doc-feature-flags.md:180` |
| 15 | `feature:purge` remove valores armazenados | documented | `samples/doc-feature-flags.md:469` |
| 16 | Logs estruturados com `tracing::info!` e campos nomeados | documented | `samples/doc-logging.md:141` |
| 17 | Request span com ID, método, path e rota | documented | `samples/doc-logging.md:191` |
| 18 | Traces exportados via OTLP e spans próprios com `#[tracing::instrument]` | documented | `samples/doc-tracing.md:22` |
| 19 | Documentação versionada no crate e script `docs-path.mjs` | documented | `samples/doc-development.md:182` |
| 20 | Rollback de schema após migração incompatível | unverified | não verificado |

Limites do recorte: não há samples para política de retenção de binários antigos, janela de rollback de migrations, SLA de health check, orçamento de latência por rota nem testes de acessibilidade automatizados; esses pontos seguem `unverified`/`não verificado`.

## Resumo de Pontos-Chave

- O caminho verificado vai de `laravel new`/`laravel dev` a build release, health `/up`, supervisão de workers,/logs/OTel e upgrade via `UPGRADE.md` (`samples/doc-installation.md:45`, `samples/doc-UPGRADE.md:5`).
- Cada uma das 80 linhas de cobertura é `documented` com citação resolvível, exceto rollback de schema (`unverified`).
- Performance cobre streaming, limites `SERVER_*`, cache flexible/memo, locks e amostragem OTel.
- Segurança cobre debug, `.env`, proxy/hosts, headers, CSRF, hashing, políticas, validação, criptografia e sessões compartilhadas.
- Formulários/UI cobrem validação tipada, erros antigos, method spoofing, Inertia, Vite, escaping e páginas de erro.
- Uso efetivo cobre CLI, checks, config tipada, migrações, filas, flags, logs/traces e documentação versionada.
- `rust-laravel` 0.3.0 é beta: lacunas detectadas permanecem marcadas como `não verificado`, sem inferência.
