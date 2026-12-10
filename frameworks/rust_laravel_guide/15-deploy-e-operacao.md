# 15 - Deploy e operação

Laravel for Rust (`rust-laravel`) gera um binário único, mas a operação inclui ativos, diretórios de runtime, ambiente, supervisão e sinais. Este capítulo usa os samples de instalação, deployment, configuração, `Cargo.toml` e `UPGRADE.md`. Versão fixada: 0.3.0 (`samples/doc-Cargo.toml:219`); beta, com possíveis quebras de API em minors pré-1.0 (`samples/doc-installation.md:18`, `samples/doc-UPGRADE.md:5`); patches não exigem mudanças (`samples/doc-UPGRADE.md:5`).

## 1. Premissas de versão

| Fato | Evidência | Consequência |
|---|---|---|
| Workspace 0.3.0, edition 2024, Rust ≥ 1.99 | `samples/doc-Cargo.toml:219`, `samples/doc-Cargo.toml:220`, `samples/doc-Cargo.toml:221` | Fixar toolchain antes do build |
| Beta: minors podem alterar APIs | `samples/doc-installation.md:18` | Revisar upgrade antes do deploy |
| Cargo trata `0.x` como incompatível | `samples/doc-UPGRADE.md:5` | Ajustar requisição no manifesto |
| Binário contém código e migrações | `samples/doc-deployment.md:24` | Publicar binário mais diretórios |
| `docs/` permanece no crate | `samples/doc-Cargo.toml:14` | Consulta offline versionada |

## 2. Build de produção

Build release demora mais e executa mais rápido; binário em `target/release/` com o nome do projeto (`samples/doc-deployment.md:31`). Prévia local: `npm run build` + `cargo run --release` (`samples/doc-installation.md:146`).

`samples/doc-deployment.md:27,28`
```shell
cargo build --release
npm run build
```

| Item | Documentado | Fonte |
|---|---|---|
| SSR | `npm run build:ssr`, `INERTIA_SSR=true`, `node bootstrap/ssr/app.js` | `samples/doc-deployment.md:33`, `samples/doc-installation.md:150` |
| Cache Cargo compartilhado | `~/.cargo/build/laravel-rust` em novos apps | `samples/doc-development.md:91` |
| Perfis `dev` enxutos | `line-tables-only`, sem símbolos de terceiros | `samples/doc-development.md:110` |
| Hardening/assinatura do binário | não verificado | — |

## 3. Artefatos em runtime

| Caminho | Papel | Fonte |
|---|---|---|
| `public/` | Ativos em `public/build/` | `samples/doc-deployment.md:40` |
| `resources/views/` | Views lidas em runtime | `samples/doc-deployment.md:41`, `samples/doc-views.md:262` |
| `storage/` | Uploads e logs | `samples/doc-deployment.md:42` |
| `bootstrap/ssr/` | Necessário com SSR | `samples/doc-deployment.md:43` |
| `APP_BASE_PATH` | Base se o gestor iniciar de outro diretório | `samples/doc-deployment.md:45`, `samples/doc-configuration.md:257` |

Views não são embutidas: fora do debug são compiladas na primeira renderização e cacheadas até reinício (`samples/doc-views.md:260`). `storage/` local pertence a um servidor e pode ser apagado a cada deploy: usar Object Storage ou S3-compatible em produção (`samples/doc-deployment.md:48`, `samples/doc-filesystem.md:32`).

## 4. Ambiente de produção

| Variável | Valor/efeito | Fonte |
|---|---|---|
| `APP_ENV=production` | Ambiente produtivo; omitida, já é o padrão | `samples/doc-deployment.md:56`, `samples/doc-configuration.md:44` |
| `APP_DEBUG=false` | Impede página com erro, causa, rota e request | `samples/doc-deployment.md:66`, `samples/doc-errors.md:48` |
| `APP_KEY=base64:...` | Chave própria; `key:generate --show` | `samples/doc-deployment.md:63` |
| `APP_URL=https://example.com` | Host aceito e base das URLs | `samples/doc-deployment.md:59`, `samples/doc-middleware.md:322` |
| `DATABASE_URL` | Conexão da aplicação | `samples/doc-deployment.md:60` |
| `FEATURE_STORE=database` | Flags consistentes entre servidores | `samples/doc-feature-flags.md:39` |
| `OTEL_*` | Exportação de traces | `samples/doc-tracing.md:31` |

`samples/doc-deployment.md:56,57,58,59,60`
```ini
APP_ENV=production
APP_DEBUG=false
APP_KEY=base64:...
APP_URL=https://example.com
DATABASE_URL=postgres://app:secret@db.internal/example
```

Variáveis do gestor prevalecem sobre `.env`; `.env` guarda segredos e não entra no VCS (`samples/doc-configuration.md:28`, `samples/doc-configuration.md:30`). Valores inválidos ou obrigatórios ausentes impedem o boot (`samples/doc-configuration.md:120`).

## 5. Servidor e supervisão

O binário roda sem argumentos (`samples/doc-deployment.md:74`) e escuta `127.0.0.1:8000`; em contêiner ou para conexões externas, usar `SERVER_HOST`/`SERVER_PORT` (`samples/doc-deployment.md:77`). Gestor (systemd ou plataforma de contêineres) inicia e reinicia o processo; deploy = trocar binário e reiniciar (`samples/doc-deployment.md:84`).

`samples/doc-deployment.md:74`
```shell
./example-app
```

`samples/doc-deployment.md:80,81`
```ini
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
```

| Processo | Configuração | Fonte |
|---|---|---|
| Worker | `./example-app queue:work` sob supervisor | `samples/doc-deployment.md:156`, `samples/doc-deployment.md:159` |
| Serviço systemd | `Restart=always`, `KillSignal=SIGTERM`, `TimeoutStopSec=150`, `WorkingDirectory=/srv/app` | `samples/doc-queues.md:1255`, `samples/doc-queues.md:1256`, `samples/doc-queues.md:1257`, `samples/doc-queues.md:1258`, `samples/doc-queues.md:1259` |
| Scheduler | Cron por minuto com `schedule:run` | `samples/doc-deployment.md:161`, `samples/doc-deployment.md:164` |
| Sub-minute | `schedule:interrupt` após novo build | `samples/doc-deployment.md:167` |
| Multi-instância | Cache compartilhado e `on_one_runner` | `samples/doc-scheduling.md:305`, `samples/doc-queues.md:1285` |

## 6. Limites `SERVER_*` e proxy reverso

| Variável | Padrão | Ajuste documentado | Fonte |
|---|---|---|---|
| `SERVER_MAX_CONNECTIONS` | 8.192 conexões, incluindo idle e streams | `2048` em memória limitada; `0` desativa | `samples/doc-deployment.md:115`, `samples/doc-deployment.md:123` |
| `SERVER_IDLE_TIMEOUT` | 75 s sem requisição | Acima do idle do proxy; `0` desativa | `samples/doc-deployment.md:125`, `samples/doc-deployment.md:131` |
| `SERVER_BODY_TIMEOUT` | 60 s sem corpo → `408` | `120` para uploads com pausas; `0` desativa | `samples/doc-deployment.md:133`, `samples/doc-deployment.md:137` |
| `SERVER_SHUTDOWN_TIMEOUT` | 20 s no SIGTERM | Menor que o prazo de kill do gestor | `samples/doc-deployment.md:89` |

Limites de middleware: corpo em memória 2 MB, multipart 16 MB, 1.000 campos e 20 arquivos; handler até 30 s (`samples/doc-middleware.md:379`, `samples/doc-middleware.md:403`).

Sem `trust_proxies`, `request.ip()` é o IP do balanceador e URLs saem com `http://`; `"*"` usa o último endereço não-proxy, mas CDN + balanceador exige listar todas as redes (`samples/doc-deployment.md:96`, `samples/doc-middleware.md:312`, `samples/doc-middleware.md:317`).

`samples/doc-deployment.md:99,100,101,102`
```rust
// src/app.rs
.with_middleware(|middleware, _| {
    middleware.trust_proxies(["10.0.0.0/8"]);
})
```

## 7. Health checks e desligamento

`/up` responde `200` após boot e `503` se falhar; roda antes de middleware, aceitando probes por IP (`samples/doc-deployment.md:110`, `samples/doc-routing.md:738`). O caminho é configurável em `src/app.rs` (`samples/doc-installation.md:160`).

`samples/doc-installation.md:163,164,165,166,167,168`
```rust
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .health("/up");
})
```

| Sinal/comportamento | Detalhe | Fonte |
|---|---|---|
| `200`/`503` em `/up` | Boot ok / falha de boot | `samples/doc-routing.md:738` |
| Banco | Não verificado pelo health; usar `booted` com `SELECT 1` | `samples/doc-routing.md:740` |
| Correlação | `X-Request-Id` preservado se vier no request | `samples/doc-logging.md:202` |
| SIGTERM no servidor | Para conexões novas; aguarda requisições | `samples/doc-deployment.md:89` |
| Fim do timeout | Requisição pendente recebe `503` | `samples/doc-deployment.md:89` |
| Event streams/ticks | Fecham imediatamente; `run_on_shutdown` roda uma vez | `samples/doc-deployment.md:91`, `samples/doc-tasks.md:221` |
| SIGTERM no worker | Para de pegar jobs; prazo > 2× maior `timeout` | `samples/doc-queues.md:1265` |

## 8. Migrações, filas e Cloud

`migrate` em produção pede confirmação: usar `--force` antes do tráfego, de uma única máquina (`samples/doc-deployment.md:142`, `samples/doc-deployment.md:148`). Workers carregam o binário com que compilaram, então `queue:restart` é obrigatório a cada deploy (`samples/doc-queues.md:1279`).

| Processo | Comando/efeito | Fonte |
|---|---|---|
| Migração | `./example-app migrate --force` | `samples/doc-deployment.md:145` |
| Worker | `./example-app queue:work` | `samples/doc-deployment.md:156` |
| Reinício de worker | `queue:restart` | `samples/doc-queues.md:1282` |
| Scheduler | Cron a cada minuto | `samples/doc-deployment.md:164` |
| Sub-minute | `schedule:interrupt` | `samples/doc-deployment.md:170` |
| Scheduler local | `laravel schedule:work` (sem cron; chama `schedule:run` a cada minuto) | `samples/doc-scheduling.md:172`, `samples/doc-scheduling.md:175` |
| Listar tarefas | `laravel schedule:list` (cron, próxima execução em UTC; `-v`/`--json`) | `samples/doc-scheduling.md:181`, `samples/doc-scheduling.md:184` |
| Recuperar lock de overlap | `laravel schedule:clear-cache` só após crash | `samples/doc-scheduling.md:296`, `samples/doc-scheduling.md:299` |
| Índice de busca | `laravel search:index` antes de filtrar/ordenar no Meilisearch; `search:delete-index Post` ao renomear índice | `samples/doc-search.md:138`, `samples/doc-search.md:141`, `samples/doc-search.md:146`, `samples/doc-search.md:161`, `samples/doc-search.md:164` |

Cloud faz build, migrações e rollout sem downtime a cada push, com autoscaling, scale-to-zero, previews, bancos/caches gerenciados, filas, storage de objetos, WebSockets, HTTPS, edge, logs e métricas (`samples/doc-deployment.md:176`, `samples/doc-deployment.md:187`). Não é preciso `SERVER_HOST`/`SERVER_PORT`; cada ambiente recebe `APP_KEY` (`samples/doc-deployment.md:189`).

`samples/doc-deployment.md:192,193,194`
```shell
# Build commands
cargo build --release
npm ci && npm run build
```

`samples/doc-deployment.md:196,197`
```shell
# Deploy commands
example-app migrate --force
```

| Responsabilidade | Servidor próprio | Cloud | Fonte |
|---|---|---|---|
| Build | `cargo build --release` + `npm run build` | Build commands | `samples/doc-deployment.md:27`, `samples/doc-deployment.md:193` |
| Migração | Uma máquina, `--force` | Uma vez por deploy | `samples/doc-deployment.md:148`, `samples/doc-deployment.md:189` |
| Workers | systemd/Supervisor | Escala por profundidade da fila | `samples/doc-queues.md:1246`, `samples/doc-queues.md:1272` |
| Scheduler | Cron manual | Toggle **Scheduler** | `samples/doc-deployment.md:204` |
| Logs | Coleta local | Página Logs da Cloud | `samples/doc-deployment.md:202` |
| Filas/WS | Configuração local | `sqs` + `QUEUE_CONNECTION=cloud`, Reverb gerenciado | `samples/doc-deployment.md:200` |

## 9. Runbook operacional

| # | Ação | Aceite | Fonte |
|---|---|---|---|
| 1 | Confirmar Rust ≥ 1.99 e versão 0.3.0 | Toolchain coerente | `samples/doc-Cargo.toml:221`, `samples/doc-installation.md:29` |
| 2 | Revisar `UPGRADE.md` em minors | Quebras aplicadas | `samples/doc-UPGRADE.md:7` |
| 3 | `cargo test`, `fmt`, `clippy`, `npm run check` | Sem falhas | `samples/doc-development.md:65` |
| 4 | Build release, assets e SSR se aplicável | Binário e `public/build/` | `samples/doc-deployment.md:27`, `samples/doc-deployment.md:33` |
| 5 | Publicar binário mais diretórios; ajustar base | Boot no diretório certo | `samples/doc-deployment.md:38`, `samples/doc-deployment.md:45` |
| 6 | Aplicar `APP_ENV`, `APP_DEBUG=false`, chave própria | Boot válido | `samples/doc-deployment.md:56`, `samples/doc-deployment.md:66` |
| 7 | `migrate --force` uma vez | Schema atualizado | `samples/doc-deployment.md:142` |
| 8 | Reiniciar servidor/workers; interromper sub-minute | Código novo em memória | `samples/doc-deployment.md:84`, `samples/doc-deployment.md:159`, `samples/doc-deployment.md:167` |
| 9 | Probe `/up` e URLs via proxy confiável | 200 e HTTPS | `samples/doc-deployment.md:110`, `samples/doc-middleware.md:302` |
| 10 | Observar logs JSON, request ID e spans | Erros/latência visíveis | `samples/doc-logging.md:30`, `samples/doc-logging.md:202`, `samples/doc-tracing.md:22` |
| 11 | Rollback: restaurar binário/config anterior e reiniciar | Versão anterior ativa | Derivado de `samples/doc-deployment.md:84` |
| 12 | Reverter migração incompatível | não verificado | — |

Rollback de schema e retenção de versões anteriores não são descritos nos samples: `não verificado`.

## Resumo de Pontos-Chave

- `rust-laravel` 0.3.0 é beta; minors podem quebrar API e exigir mudança de código (`samples/doc-Cargo.toml:219`, `samples/doc-UPGRADE.md:5`).
- Build release com `cargo build --release` + `npm run build`; SSR adiciona `build:ssr`, `INERTIA_SSR=true` e Node (`samples/doc-deployment.md:27`, `samples/doc-deployment.md:33`).
- Publicar `public/`, `resources/views/`, `storage/`, `bootstrap/ssr/` ao lado do binário (`samples/doc-deployment.md:38`).
- `APP_DEBUG=false` é obrigatório; env do gestor prevalece sobre `.env` (`samples/doc-deployment.md:66`, `samples/doc-configuration.md:28`).
- `SERVER_*` controla conexões, idle, corpo e shutdown; proxy exige `trust_proxies` (`samples/doc-deployment.md:115`, `samples/doc-deployment.md:96`).
- `/up` não checa banco; `X-Request-Id` correlaciona logs e OTel correlaciona spans (`samples/doc-routing.md:740`, `samples/doc-logging.md:202`).
- Runbook cobre build → migração única → restart → health → observação; rollback de schema é `não verificado`.
