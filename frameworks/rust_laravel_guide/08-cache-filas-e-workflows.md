# 08 - Cache, filas e workflows

`rust-laravel` (Laravel for Rust) separa cache (`samples/doc-cache.md:28`), filas (`samples/doc-queues.md:60`) e workflows duráveis (`samples/doc-workflows.md:39`). Não há `doc-redis.md` no corpus: afirmações sobre Redis vêm de cache/queues; o restante é `não verificado`.

## Stores de cache

| Store / chave | Fato | Fonte |
|---|---|---|
| `memory` | Por processo, morre com ele; default se `CACHE_STORE` ausente | `samples/doc-cache.md:55` |
| `database` | Tabela compartilhada; default de app novo | `samples/doc-cache.md:56`, `samples/doc-cache.md:61` |
| `redis` / `failover` / `discard` | Redis compartilhado; `database`→`memory`; toda leitura falha | `samples/doc-cache.md:57`, `samples/doc-cache.md:58`, `samples/doc-cache.md:59` |
| `CACHE_PREFIX` | Prefixo em cada chave; default derivado do nome da app | `samples/doc-cache.md:69` |
| Tabelas | `cache`, `cache_locks` via `laravel::cache::tables!()` | `samples/doc-cache.md:74`, `samples/doc-cache.md:78` |
| DB dedicado | `DB_CACHE_CONNECTION`, `DB_CACHE_TABLE`, `DB_CACHE_LOCK_CONNECTION`, `DB_CACHE_LOCK_TABLE` | `samples/doc-cache.md:87` |
| Prune | Expirados removidos ~1×/hora; `cache:prune` imediato | `samples/doc-cache.md:112`, `samples/doc-cache.md:115` |
| Redis | Feature `redis`; valores em `cache`, locks em `default` | `samples/doc-cache.md:125`, `samples/doc-cache.md:131` |
| Failover | Não copia valores; locks nunca fazem failover | `samples/doc-cache.md:139`, `samples/doc-cache.md:151` |
| Store custom | `src/config/cache.rs` + `cache::store("reports")` | `samples/doc-cache.md:164`, `samples/doc-cache.md:184` |

## TTL, leitura e locks

| API | Comportamento | Fonte |
|---|---|---|
| `get`/`has` | `None` se expirado; `pull` remove; `many` preserva ordem | `samples/doc-cache.md:202`, `samples/doc-cache.md:214`, `samples/doc-cache.md:220` |
| `remember` | Miss executa closure e grava pelo TTL; misses concorrentes repetem trabalho | `samples/doc-cache.md:229`, `samples/doc-cache.md:248` |
| `flexible` | 5 min fresh, 10 min grace: stale imediato e refresh em background | `samples/doc-cache.md:253`, `samples/doc-cache.md:261`, `samples/doc-cache.md:267` |
| `put`/`add` | TTL obrigatório; `add` é check+write atômico | `samples/doc-cache.md:274`, `samples/doc-cache.md:288` |
| Serialização | JSON; tipo incompatível: erro em `get`, miss em `remember`/`flexible` | `samples/doc-cache.md:286` |
| `put_many`/`touch`/contadores | TTL compartilhado, renovação sem reescrever, `increment_or_add` | `samples/doc-cache.md:296`, `samples/doc-cache.md:307` |
| `forget`/`flush` | Por key ou store; `cache:clear [store]`; flush ignora prefixo | `samples/doc-cache.md:326`, `samples/doc-cache.md:339`, `samples/doc-cache.md:346` |
| `memo()` | Evita round trips repetidos na mesma requisição | `samples/doc-cache.md:351` |
| `lock` | `acquire`, `get` com release automático, `block(5.seconds())` → `423` | `samples/doc-cache.md:372`, `samples/doc-cache.md:387`, `samples/doc-cache.md:399` |
| Ciclo de vida | `acquire`/`block` exigem `release`; drop/panic não libera; `refresh` renova | `samples/doc-cache.md:436`, `samples/doc-cache.md:492` |
| Cross-process | `owner()` → job → `restore_lock(...).release()`; `force_release` | `samples/doc-cache.md:441`, `samples/doc-cache.md:480`, `samples/doc-cache.md:487` |
| Escopo/logs | `database`/`redis` compartilham; `memory` local; `laravel::cache=debug` sem valores | `samples/doc-cache.md:367`, `samples/doc-cache.md:516` |
| Driver custom | `Store` + locks/rate limit opcionais; registrar em `app.rs` | `samples/doc-cache.md:533`, `samples/doc-cache.md:617` |

## Drivers e configuração de fila

| Driver / variável | Comportamento | Fonte |
|---|---|---|
| `database` | Padrão; jobs em tabela (`QUEUE_CONNECTION`) | `samples/doc-queues.md:84`, `samples/doc-queues.md:98` |
| `redis`, `sqs`, `cloud` | Requerem features `redis`/`sqs`; Cloud usa managed queues | `samples/doc-queues.md:99`, `samples/doc-queues.md:100`, `samples/doc-queues.md:282` |
| `sync`, `discard` | Executa no processo / descarta; `sync` é o default em testes | `samples/doc-queues.md:102`, `samples/doc-queues.md:105` |
| Variáveis | `DB_QUEUE_*`, `REDIS_QUEUE_*`, `DB_QUEUE_FAILED_*` | `samples/doc-queues.md:85`, `samples/doc-queues.md:86`, `samples/doc-queues.md:87` |
| Connection ≠ queue | Connection guarda; queue é lista nomeada; `--queue=high,default` prioriza | `samples/doc-queues.md:69`, `samples/doc-queues.md:71` |
| Tabelas | `queue::tables!()` cria `jobs`, `failed_jobs`, `job_batches`, `job_batch_jobs` | `samples/doc-queues.md:110`, `samples/doc-queues.md:114` |
| Índice / falhas | `jobs` em `["queue","id"]`; `failed_jobs` para todo driver salvo Cloud | `samples/doc-queues.md:140`, `samples/doc-queues.md:184` |
| Redis | DB separado do cache (default 0 vs 1); sem prefixo; `block_for` falha em cluster | `samples/doc-queues.md:201`, `samples/doc-queues.md:206`, `samples/doc-queues.md:214` |
| SQS | Long polling até 20s, delay até 15min, payload até 1 MiB; FIFO usa `on_group` | `samples/doc-queues.md:237`, `samples/doc-queues.md:239`, `samples/doc-queues.md:277`, `samples/doc-queues.md:244` |
| Overflow Cloud | `SQS_OVERFLOW_*` / `CLOUD_QUEUE_OVERFLOW_*` deslocam payload para cache | `samples/doc-queues.md:277`, `samples/doc-queues.md:284` |

## Jobs, retry e lotes

| Item | Regra | Fonte |
|---|---|---|
| Definição | `#[derive(Queueable)]` + `#[job]`, `handle` assíncrono | `samples/doc-queues.md:323`, `samples/doc-queues.md:338` |
| Payload | Dados simples/models (só PK, recarregado); sem conexões abertas | `samples/doc-queues.md:350`, `samples/doc-queues.md:378` |
| Model sumido | Job deletado; `fail_when_missing_models` força falha | `samples/doc-queues.md:403`, `samples/doc-queues.md:410` |
| Compatibilidade | `name` estável, `#[serde(default)]`, `#[serde(alias)]` | `samples/doc-queues.md:424`, `samples/doc-queues.md:430`, `samples/doc-queues.md:435` |
| Dispatch | `on_connection`, `on_queue`, `delay`; `JobId` | `samples/doc-queues.md:471`, `samples/doc-queues.md:482` |
| Transação | Push após commit, descarte no rollback; `dispatch_sync` vê uncommitted | `samples/doc-queues.md:494`, `samples/doc-queues.md:523` |
| Bulk/debounce | `queue::bulk` agrupa; `debounce_for` com estado no cache compartilhado | `samples/doc-queues.md:528`, `samples/doc-queues.md:551`, `samples/doc-queues.md:584` |
| Opções | `tries` default 1; `backoff=[10s,1min]`; `timeout` default 60s | `samples/doc-queues.md:589`, `samples/doc-queues.md:598`, `samples/doc-queues.md:613` |
| Janela/erros | `retry_for` substitui `tries`; `max_errors` conta no cache | `samples/doc-queues.md:614`, `samples/doc-queues.md:615`, `samples/doc-queues.md:638` |
| Timeout | `JobTimedOut` cancela no próximo `.await`; CPU-bound vai a `spawn_blocking` | `samples/doc-queues.md:622` |
| `Attempt` | `number()`, `id()`, `release`, `delete`, `fail` | `samples/doc-queues.md:643`, `samples/doc-queues.md:691` |
| Chains | Próximo job só após sucesso; jobs devem ser idempotentes | `samples/doc-queues.md:853`, `samples/doc-queues.md:900` |
| Batches | Paralelos; `then`, `catch`, `finally`; `allow_failures` evita cancelamento | `samples/doc-queues.md:977`, `samples/doc-queues.md:1016`, `samples/doc-queues.md:1155` |
| Prune/retry | `queue:prune-batches` >24h; `queue:retry-batch`, `queue:retry all` | `samples/doc-queues.md:1172`, `samples/doc-queues.md:1164`, `samples/doc-queues.md:1338` |

## Operação do worker

| Comando / sinal | Efeito | Fonte |
|---|---|---|
| `queue:work` | Processo contínuo; imprime nome, desfecho e duração | `samples/doc-queues.md:1188`, `samples/doc-queues.md:1194` |
| `--concurrency=8` | Jobs simultâneos; melhor para I/O-bound; CPU trava outros jobs | `samples/doc-queues.md:1238`, `samples/doc-queues.md:1241` |
| `--sleep=3` | Poll a cada 3s quando vazio; `block_for` substitui no Redis | `samples/doc-queues.md:1223`, `samples/doc-queues.md:206` |
| `--max-jobs`, `--max-time`, `--stop-when-empty` | Saída controlada; jobs em voo terminam | `samples/doc-queues.md:1224`, `samples/doc-queues.md:1225`, `samples/doc-queues.md:1228` |
| `SIGTERM` | Para de aceitar jobs; aguarda in-flight; supervisor > 2× maior timeout | `samples/doc-queues.md:1258`, `samples/doc-queues.md:1265` |
| Crash | Outro worker recupera em ~1 min; conta como tentativa | `samples/doc-queues.md:1267` |
| Deploy | `queue:restart` via cache compartilhado; worker mantém binário antigo | `samples/doc-queues.md:1279`, `samples/doc-queues.md:1285` |
| `queue:pause`/`queue:continue` | Estado no cache; `--all` cobre todas as conexões e retoma filas pausadas | `samples/doc-queues.md:1290`, `samples/doc-queues.md:1293`, `samples/doc-queues.md:1300`, `samples/doc-queues.md:1303` |
| `queue:failed`/`retry` | Jobs permanentemente falhos em `failed_jobs`; `queue:retry <id>` ou `all` reenvia com nova tentativa | `samples/doc-queues.md:1328`, `samples/doc-queues.md:1331`, `samples/doc-queues.md:1334`, `samples/doc-queues.md:1337` |
| `queue:forget`/`queue:flush` | Remove um ID ou limpa a tabela; `--hours=48` limita a limpeza | `samples/doc-queues.md:1341`, `samples/doc-queues.md:1344`, `samples/doc-queues.md:1345` |
| `queue:clear` | Remove jobs pendentes de uma fila específica | `samples/doc-queues.md:1348`, `samples/doc-queues.md:1351` |
| `sizes()` | `pending`, `delayed`, `reserved`; SQS aproximado | `samples/doc-queues.md:1313`, `samples/doc-queues.md:1323` |
| `JobProcessed` | `duration`, `outcome`; alerta para >30s | `samples/doc-queues.md:1364`, `samples/doc-queues.md:1373` |

## Workflows duráveis

| Aspecto | Fato | Fonte |
|---|---|---|
| Modelo | Async function; cada step executado uma vez e persistido | `samples/doc-workflows.md:39`, `samples/doc-workflows.md:336` |
| Advance | Job na fila existente; replay do início; sleep/wait/backoff não ocupa worker | `samples/doc-workflows.md:71`, `samples/doc-workflows.md:73` |
| Requisitos | Conexão com delays (`database`, `redis`, `sqs`); 5 tabelas via `workflow::tables!()` | `samples/doc-workflows.md:78`, `samples/doc-workflows.md:83`, `samples/doc-workflows.md:87` |
| Stores | `database` default, `memory` em testes; `memory` nunca em produção | `samples/doc-workflows.md:181` |
| Identidade | `#[workflow(name = ...)]`; renomear sem nome órfã runs | `samples/doc-workflows.md:213`, `samples/doc-workflows.md:216` |
| Start | `start()` persiste e enfileira; `on_connection`/`on_queue`/`delay` | `samples/doc-workflows.md:241`, `samples/doc-workflows.md:255` |
| Steps | Nomes únicos; futures não awaitados pelo chamador | `samples/doc-workflows.md:350`, `samples/doc-workflows.md:352` |
| Retry | 3 tentativas, backoffs 10s/1min; `.tries(5)`, `.timeout(30s)` | `samples/doc-workflows.md:364`, `samples/doc-workflows.md:370`, `samples/doc-workflows.md:371` |
| Idempotência | `retry_after` respeita `Retry-After`; `current_step().key()` como chave externa | `samples/doc-workflows.md:377`, `samples/doc-workflows.md:404`, `samples/doc-workflows.md:413` |
| Falha | `fatal` encerra step; compensação em steps normais | `samples/doc-workflows.md:426`, `samples/doc-workflows.md:444` |
| Regras | I/O só em steps; branches em dados gravados; evitar `select!` | `samples/doc-workflows.md:514`, `samples/doc-workflows.md:515`, `samples/doc-workflows.md:517` |
| Paralelismo | `task::try_join!` no worker; fan-out via batch + `resume` | `samples/doc-workflows.md:455`, `samples/doc-workflows.md:491` |
| Sleep/wait | `sleep`, `sleep_until`, `wait_for`, `resume`; `claim` prende token cedo | `samples/doc-workflows.md:535`, `samples/doc-workflows.md:552`, `samples/doc-workflows.md:642` |
| Comandos | `list`, `show`, `retry`, `cancel`, `recover`, `prune` (>24h) | `samples/doc-workflows.md:915`, `samples/doc-workflows.md:917`, `samples/doc-workflows.md:920` |
| Cancelamento em massa | `workflow:cancel` sem IDs filtra por `--status`, `--name`, `--attribute` com `--limit` padrão 50 | `samples/doc-workflows.md:924`, `samples/doc-workflows.md:927` |
| Manutenção | Agendar `workflow:recover` 5/5min e `workflow:prune` diário | `samples/doc-workflows.md:937`, `samples/doc-workflows.md:938` |

## Scheduling e escolha

| Mecanismo | Uso | Fonte |
|---|---|---|
| Cache | Resultado caro e estável; locks coordenam misses | `samples/doc-cache.md:28`, `samples/doc-cache.md:367` |
| Fila | Trabalho longo com retry e sobrevivência a restart | `samples/doc-queues.md:60`, `samples/doc-tasks.md:170` |
| `task::background` | Leve, sem retry; perdido se processo morre | `samples/doc-tasks.md:170` |
| Workflow | Dias, webhooks, sleep e deploy no meio | `samples/doc-workflows.md:37` |
| Scheduler | Cron único chamando `schedule:run` por minuto | `samples/doc-scheduling.md:30`, `samples/doc-scheduling.md:158` |
| Job agendado | Callback longo deve virar job; deploy não interrompe | `samples/doc-scheduling.md:130`, `samples/doc-scheduling.md:140` |
| Tick | Estado por processo em `serve`/`queue:work`, sem cron | `samples/doc-tasks.md:221`, `samples/doc-tasks.md:254` |
| `without_overlapping` | Lock no cache; 24h default; store compartilhado | `samples/doc-scheduling.md:263`, `samples/doc-scheduling.md:269`, `samples/doc-scheduling.md:282` |
| `on_one_runner` | Uma execução por minuto entre servidores | `samples/doc-scheduling.md:305`, `samples/doc-scheduling.md:314` |
| Sub-minute | `schedule:interrupt` no deploy; ticks para trabalho por processo | `samples/doc-scheduling.md:355`, `samples/doc-scheduling.md:362` |

## Modos de falha

| Falha | Mitigação documentada | Fonte |
|---|---|---|
| Cache fora sem failover | `CACHE_STORE=failover` | `samples/doc-cache.md:139` |
| Lock esquecido | `get` libera; `release`/`refresh` para manuais | `samples/doc-cache.md:387`, `samples/doc-cache.md:436` |
| Flush Redis | DB lógico dedicado ao cache | `samples/doc-cache.md:134` |
| Cache `memory` em produção | Usar `database`/`redis` | `samples/doc-cache.md:55`, `samples/doc-cache.md:343` |
| Fila e cache no mesmo Redis DB | Separar databases | `samples/doc-queues.md:201` |
| Job renomeado | `#[job(name = ...)]` | `samples/doc-queues.md:421` |
| Timeout em CPU-bound | `spawn_blocking` | `samples/doc-queues.md:622` |
| Worker morto / deploy | Supervisor + `queue:restart` | `samples/doc-queues.md:1267`, `samples/doc-queues.md:1279` |
| Batch cancelado | `allow_failures` | `samples/doc-queues.md:1155` |
| Workflow sem tabelas / run preso | `workflow::tables!()`, `workflow:recover` | `samples/doc-workflows.md:83`, `samples/doc-workflows.md:930` |
| Step duplicado | `step.key()` como idempotency key | `samples/doc-workflows.md:404` |
| Scheduler duplicado | `on_one_runner` + cache compartilhado | `samples/doc-scheduling.md:305`, `samples/doc-scheduling.md:314` |

## Resumo de Pontos-Chave

- Cache unifica cinco stores; `database` é default de app novo, `failover` tenta `database`→`memory` e nunca move locks (`samples/doc-cache.md:55`, `samples/doc-cache.md:61`, `samples/doc-cache.md:151`).
- `remember` paga o miss, `flexible` entrega stale durante refresh; locks coordenam misses concorrentes (`samples/doc-cache.md:229`, `samples/doc-cache.md:253`, `samples/doc-cache.md:367`).
- Filas usam `database`, `redis`, `sqs`, `cloud`, `sync` ou `discard`; Redis de fila não deve dividir DB com o cache (`samples/doc-queues.md:98`, `samples/doc-queues.md:201`).
- Retry padrão é 1 tentativa; `timeout` default é 60s e cancela só em `.await` (`samples/doc-queues.md:589`, `samples/doc-queues.md:613`, `samples/doc-queues.md:622`).
- Worker com `--concurrency` e `SIGTERM` drena jobs em voo; supervisor precisa de janela > 2× o maior timeout (`samples/doc-queues.md:1238`, `samples/doc-queues.md:1265`).
- Workflows persistem steps em cinco tabelas e avançam por jobs atrasados; exigem store compartilhado, nomes estáveis e steps idempotentes (`samples/doc-workflows.md:83`, `samples/doc-workflows.md:216`, `samples/doc-workflows.md:404`).
- Agende `workflow:recover`/`prune` e `queue:prune-batches`; use `without_overlapping`/`on_one_runner` com cache compartilhado (`samples/doc-workflows.md:937`, `samples/doc-queues.md:1172`, `samples/doc-scheduling.md:269`).
