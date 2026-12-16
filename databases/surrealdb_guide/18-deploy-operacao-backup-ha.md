# 18 - Deploy, operação, backup, HA

Este capítulo cobre onde o SurrealDB roda, como configurá-lo, como fazer backup e restaurar, e o que cada topologia realmente sobrevive. A regra que atravessa tudo: o mesmo SurrealQL, APIs e SDKs funcionam em embedded, single-node, cluster e instância gerenciada, então a escolha de deployment muda a operação, não o código da aplicação (samples/doc-operate-self-hosted-deployment-models.mdx:9).

Versão fixada: SurrealDB 4.0.2. Recursos marcados 4.1 nos docs aparecem como `[não verificado]`.

## Quatro modelos de deployment

| Modelo | Storage engine(s) | Escala | HA | Indicado para |
| --- | --- | --- | --- | --- |
| Managed (Start single-node → Scale multi-node) | Gerenciado pela SurrealDB | Vertical e horizontal (por plano) | HA gerenciado no Scale | Produção sem operar infraestrutura |
| Single node | SurrealKV | Vertical | Backups de filesystem | Desenvolvimento e produção single-node |
| Multi-node | Distributed storage; SurrealDS se self-hosted | Horizontal | Alta (réplica entre nós e zonas) | Produção em larga escala |
| Embedded | SurrealMX (`memory`), SurrealKV (disco e browser) | Limitada à aplicação | Limitada à aplicação | Edge, offline, browser, baixa latência |

(samples/doc-operate-self-hosted-deployment-models.mdx:32-37)

Regra de escolha: servidor em uma máquina que persiste após restart → SurrealKV (`surrealkv://path`); servidor descartável → SurrealMX (`memory`, default); cluster que sobrevive à perda de nó ou zona → armazenamento distribuído com SurrealDS (Enterprise); vários processos no mesmo banco em disco → rode um servidor, não engines embedded (samples/doc-operate-self-hosted-deployment-models.mdx:17-26).

### Um processo por datastore

Um datastore em disco pode estar aberto em **um** processo por vez: um segundo processo no mesmo caminho falha com erro de lock (samples/doc-operate-self-hosted-deployment-models.mdx:275). Para compartilhar dados entre processos, conecte cada um ao servidor.

### Storage engines na versão fixada

| Engine | 4.x | 3.x |
| --- | --- | --- |
| SurrealKV (`surrealkv://`) | Único engine em disco; formato estável desde 1.0 | Beta, menos memória residente que RocksDB |
| RocksDB (`rocksdb://`) | Removido; caminho aceito como spelling depreciado e convertido | Recomendado em disco |
| SurrealMX (`memory`) | In-memory; sem queries versionadas desde 3.3.0 | Igual |
| IndexedDB (`indxdb://`, browser) | Removido; convertido | Browser engine |

(samples/doc-operate-self-hosted-deployment-models.mdx:28,116-118,125,261)

SurrealKV é LSM-backed, feito junto com o banco, com superfície de configuração pequena e o mesmo engine rodando no browser sobre OPFS (samples/doc-operate-self-hosted-deployment-models.mdx:116).

### Migrando de RocksDB para SurrealKV

Na 4.0 não existe RocksDB: ao subir com o diretório antigo, SurrealKV converte no primeiro open, sem export/import (samples/doc-operate-self-hosted-deployment-models.mdx:136).

```bash
surreal db start --user root --pass secret surrealkv://path/to/database
```

(samples/doc-operate-self-hosted-deployment-models.mdx:138-140)

| Procedimento | Regra |
| --- | --- |
| Backup antes | Pare o servidor e copie o diretório; a conversão é **one-way** (samples/doc-operate-self-hosted-deployment-models.mdx:136,145) |
| Rollback | Não existe: `_rocksdb_backup/` não é ponto de rollback e RocksDB não abre o diretório convertido (samples/doc-operate-self-hosted-deployment-models.mdx:145) |
| Lock | Nenhum processo RocksDB pode ter o diretório aberto (samples/doc-operate-self-hosted-deployment-models.mdx:149) |
| Espaço | Precisa de ~2× o tamanho atual (samples/doc-operate-self-hosted-deployment-models.mdx:150) |
| Interrupção | Segura: reabrir conclui ou reverte se não chegou ao passo final (samples/doc-operate-self-hosted-deployment-models.mdx:151) |
| Probes | `/health` e `/ready` não respondem até a conversão terminar; dê tempo à liveness probe (samples/doc-operate-self-hosted-deployment-models.mdx:152) |
| Versões | Banco com versioning mantém versões; suba com `versioned=true` para continuar respondendo `VERSION` (samples/doc-operate-self-hosted-deployment-models.mdx:142) |

O `skv migrate` permite converter antes de subir (`cargo install surrealkv-cli`), escrevendo um diretório novo e mantendo o original intacto (samples/doc-operate-self-hosted-deployment-models.mdx:167-171).

## Configuração e precedência

A maior parte do comportamento do servidor é fixada no start; `surreal db start` é o ponto de entrada principal para bind, storage, auth, TLS, logging e toggles (samples/doc-operate-self-hosted-configuration.mdx:9).

| Fonte | Notas |
| --- | --- |
| Flags de CLI | Fonte primária (samples/doc-operate-self-hosted-configuration.mdx:9) |
| Variáveis de ambiente | Equivalente para containers, systemd e secret managers (samples/doc-operate-self-hosted-configuration.mdx:13) |
| Path da CLI | Setting no path de storage vence a mesma setting por env var (samples/doc-reference-cli-db-commands-start.mdx:304) |
| Parâmetro de banco | `LET` na conexão vence `DEFINE PARAM` para aquela conexão (samples/doc-learn-querying-concepts-and-guides-parameters-in-queries.mdx:179) |

Precedência de storage, resumida: **path > variável de ambiente > default do engine**; o servidor loga os valores do SurrealKV no startup (`Setting block cache capacity: ...`), então o log prova qual venceu (samples/doc-reference-cli-db-commands-start.mdx:304).

Recomendação: escolha uma fonte coerente de verdade (arquivo, env ou flags) para que a configuração não divirja silenciosamente entre hosts (samples/doc-operate-self-hosted-configuration.mdx:13).

```ini title="/etc/surrealdb/surrealdb.env"
SURREAL_USER=root
SURREAL_PASS=secret
SURREAL_BIND=127.0.0.1:8000
SURREAL_PATH=surrealkv:///var/lib/surrealdb/data
```

(samples/doc-operate-self-hosted-configuration.mdx:45-48)

O unit systemd lê esse arquivo via `EnvironmentFile`, mantendo a senha fora do unit e da lista de processos; use `chmod 600` e garanta que o usuário do serviço possua o diretório de dados (samples/doc-operate-self-hosted-configuration.mdx:41-50). `surreal db start` não tem daemon mode: deixe systemd ou o orquestrador gerenciar; em container, `docker run -d` faz o mesmo (samples/doc-operate-self-hosted-configuration.mdx:15).

### Docker

Exemplo (samples/doc-index-running-docker-index.mdx:26-29):

```bash
docker run --rm --pull always -p 8000:8000 --user $(id -u) \
  -v $(pwd)/mydata:/mydata surrealdb/surrealdb:latest start surrealkv:/mydata/mydatabase.db
```

(samples/doc-index-running-docker-index.mdx:26-29)

- A imagem roda como usuário não-root `nonroot` (UID 65532); um bind mount de diretório do host criado por root gera `IO error: Permission denied` - passe `--user $(id -u)` ou `chown 65532` (samples/doc-index-running-docker-index.mdx:50-52).
- Caminho de uma barra (`surrealkv:/mydata/...`) é absoluto; caminho relativo resolve a partir de `/` no container, onde não há escrita (samples/doc-index-running-docker-index.mdx:50).
- Tags: `latest` é a versão estável corrente; `v4`, `v4.0` fixam linha; `latest-dev` inclui shell e package manager para desenvolvimento local (samples/doc-index-running-docker-index.mdx:19-22).
- Porta `8000` publicada; o servidor não tem página web própria - cheque `http://localhost:8000/health`, que devolve `200` com corpo vazio (samples/doc-index-running-docker-index.mdx:73).

TLS: forneça certificados por flags ou env vars; renove antes de expirar e fixe CAs confiáveis (samples/doc-operate-self-hosted-configuration.mdx:95).

## Backup e restore (self-hosted)

Backup lógico via `surreal db export`, que gera SurrealQL versionável e difável, e restore via `surreal db import` contra uma instância em execução (samples/doc-operate-self-hosted-backups-and-recovery.mdx:7,15).

```bash
surreal db export \
  --endpoint https://<endpoint> \
  --user root --pass <password> \
  --ns main --db main \
  ./api-production.surql
```

(samples/doc-operate-instances-import-and-export.mdx:26-34)

Use endpoint `https://`: export/import rodam sobre HTTP e falham em `wss://` (samples/doc-operate-instances-import-and-export.mdx:34).

### O que um dump NÃO restaura

| Item | Comportamento |
| --- | --- |
| Access signing keys | Gravadas como `'[REDACTED]'`; desde 3.3.1 o import falha nomeando o access e continua o resto; redefina com a chave real (samples/doc-operate-self-hosted-backups-and-recovery.mdx:31) |
| Histórico de registros | Ausente, mesmo em datastore que mantém versões; `--versions` falha desde 3.3.1 (samples/doc-operate-self-hosted-backups-and-recovery.mdx:36) |
| `COMMENT`/`CHANGEFEED`/`STRICT` do database | Import precisa ser feito como usuário de namespace/root (samples/doc-operate-self-hosted-backups-and-recovery.mdx:44) |

> [!WARNING]
> Antes da 3.3.1, o import criava accesses com a chave literal `[REDACTED]`, conhecida publicamente. Restaurou-se um dump nessa versão? Redefina os accesses com chaves novas (samples/doc-operate-self-hosted-backups-and-recovery.mdx:33).

Tamanho: exports agrupam registros em `INSERT` de no máximo ~20.000 key writes por statement, para que cada um importe em transação de tamanho limitado (samples/doc-operate-self-hosted-backups-and-recovery.mdx:41). Import via HTTP aceita até 4 GiB por request (1 MiB em `/sql`, 4 MiB em `/rpc`), então arquivos maiores precisam ser divididos (samples/doc-operate-instances-import-and-export.mdx:58). Desde 4.1 os grupos são dimensionados pelas chaves reais dos registros e respeitam `SURREAL_TRANSACTION_MAX_WRITE_KEYS` - `[não verificado]` na 4.0.2 (samples/doc-operate-self-hosted-backups-and-recovery.mdx:41).

### Import é parcialmente transacional

O import é aplicado statement a statement, cada um commitando em separado: falha no meio deixa os anteriores aplicados (samples/doc-operate-instances-import-and-export.mdx:66). Por isso: importe em namespace/database novo, valide e só então troque a aplicação; em caso de erro, descarte o alvo e recomece de um estado vazio (samples/doc-operate-instances-import-and-export.mdx:70).

### Limites de PITR

Point-in-time recovery **não** é implícito em um export: cada arquivo reflete um instante. Para estreitar a janela de recuperação: exportar mais frequentemente, manter réplicas ou usar storage com journal upstream (samples/doc-operate-self-hosted-backups-and-recovery.mdx:25). Documente qual artefato (hora do export, snapshot ID, lag da réplica) corresponde a cada objetivo de recuperação (samples/doc-operate-self-hosted-backups-and-recovery.mdx:25).

Snapshot direto de arquivos SurrealKV só é válido com o datastore fechado - uma cópia durante escrita pode perder writes em memória (samples/doc-operate-self-hosted-backups-and-recovery.mdx:56). Strategy recomendada: exports agendados + snapshots de storage/volume, porque exports são portáveis e snapshots rápidos mas dependentes de layout e compatibilidade binária (samples/doc-operate-self-hosted-backups-and-recovery.mdx:23).

## HA, quórum e o que cada topologia sobrevive

### Single node (Start / self-hosted SurrealKV)

Um único nó com disco dedicado; não há failover dentro da instância, e backups são o mecanismo de recuperação (samples/doc-operate-instances-architecture.mdx:17,23). Planeje: restore ensaiado, retry/reconnect nos clientes, e uma janela de recuperação aceita no SLA (samples/doc-operate-instances-high-availability.mdx:17-21).

### Multi-node (Scale / SurrealDS)

Cluster com três nós ou mais, cada um em uma zona de disponibilidade diferente, com disco próprio para o commit log e os dados em object storage (samples/doc-operate-instances-architecture.mdx:27).

O caminho de escrita:
1. Um nó, o **sequencer**, ordena toda escrita.
2. Ele copia para um nó em outra zona, o **acker**.
3. O commit só é reconhecido após ambos gravarem em disco - toda escrita confirmada existe em duas zonas (samples/doc-operate-instances-architecture.mdx:31).
4. Os dados vão ao object storage depois, fora do commit path (samples/doc-operate-instances-architecture.mdx:31).

| Propriedade | Consequência |
| --- | --- |
| Perda de nó | Sobrevive; sequencer/acker é assumido por outro nó com pausa breve nas escritas (samples/doc-operate-instances-architecture.mdx:35) |
| Mínimo | Três nós: dois papéis + um que permite perder um nó mantendo duas cópias (samples/doc-operate-instances-architecture.mdx:36) |
| Quórum crítico | Perda simultânea de sequencer **e** acker: escritas param até um voltar, independente do número de nós (samples/doc-operate-instances-high-availability.mdx:33) |
| Leitura | Escala adicionando nós |
| Escrita | Cresce com o tamanho do nó, não com o número de nós (samples/doc-operate-instances-architecture.mdx:37) |
| Contagem de nós | Qualquer número ≥ 3, par ou ímpar, sobrevive à perda de um nó (samples/doc-operate-instances-scaling.mdx:81) |
| Backup | Ainda necessário: replicação não protege de `DELETE` errado ou migração ruim (samples/doc-operate-instances-high-availability.mdx:35) |

Comparação Start × Scale: perder um nó sem failover manual (Scale: sim; Start: não), ficar acessível durante upgrade (Scale: rolling; Start: reconnect), escalar throughput de query horizontalmente (só Scale) (samples/doc-operate-instances-high-availability.mdx:37-45).

Em self-hosted, SurrealDS é o engine distribuído do Enterprise: cada nó mantém commit log local e todos compartilham um bucket de object store; uma escrita é reconhecida quando está em disco em duas zonas, e o object store não está nesse caminho (samples/doc-index-running-multi-node.mdx:15-23). O Kubernetes operator provisiona um grupo a partir de um recurso `SurrealDS`, e também é possível rodar em máquinas próprias (samples/doc-index-running-multi-node.mdx:25-27).

## Escala

- Single node: só vertical; escolha um tipo maior (samples/doc-operate-self-hosted-deployment-models.mdx:87).
- Scale: vertical (nó maior) e horizontal (mais nós); storage cresce independentemente do número de nós (samples/doc-operate-self-hosted-deployment-models.mdx:196; samples/doc-operate-instances-scaling.mdx:78).
- Storage só aumenta, nunca diminui, e o aumento é permitido a cada seis horas - over-provisionar é decisão irreversível (samples/doc-operate-instances-scaling.mdx:24).
- Start → Scale **não** é upgrade in-place: deploy a nova instância e restaure backup ou importe export (samples/doc-operate-instances-scaling.mdx:74).
- Sinais para escalar: CPU no limite, pressão de memória, storage tendendo ao limite (disco cheio para escritas), saturação de conexões, objetivos de latência violados (samples/doc-operate-instances-scaling.mdx:30-34). Descarte antes causas de query (índice ausente, full scan): resize esconde o problema (samples/doc-operate-instances-scaling.mdx:38).
- Após scale-out, verifique lag de replicação e balanceamento por nó (samples/doc-operate-instances-scaling.mdx:83).

## Upgrade e rollback

Self-hosted: `surreal upgrade db` para o servidor, com release notes para breaking changes entre minor versions (samples/doc-operate-upgrading-index.mdx:9). Entre majors (1.x→2.x, 2.x→3.x, 3.x→4.0) consulte as páginas dedicadas (samples/doc-operate-upgrading-index.mdx:21).

Instâncias (Cloud): só upgrades são oferecidos; não há downgrade no fluxo, porque dados em disco escritos por versão nova não são lidos por versão antiga (samples/doc-operate-instances-versions-and-upgrades.mdx:20). Em tipos pagos é tirado um snapshot antes da mudança, que é o caminho de volta - restaurar gera **nova** instância em versão compatível (samples/doc-operate-instances-versions-and-upgrades.mdx:22).

| Plano | Durante o upgrade |
| --- | --- |
| Start | Nó único reinicia: janela curta de falha de conexão |
| Scale | Rolling node a node: cluster acessível, capacidade de query cai |

(samples/doc-operate-instances-versions-and-upgrades.mdx:27-30)

Checklist de upgrade: ler release notes do alvo e de todas as versões intermediárias; testar em não-produção com as mesmas versões de SDK; confirmar snapshot recente (ou export lógico para cópia fora da plataforma); aplicar e rodar smoke tests (samples/doc-operate-instances-versions-and-upgrades.mdx:34-40). SDK e servidor são lançados independentemente, então verifique ambos (samples/doc-operate-instances-versions-and-upgrades.mdx:38).

## O que é só Enterprise ou só Cloud

| Capacidade | Community | Enterprise | Cloud |
| --- | --- | --- | --- |
| Single-node SurrealKV | sim | sim | Start |
| Cluster com armazenamento distribuído | não (self-hosted) | sim, SurrealDS | Scale |
| Object-storage backing | - | SurrealDS | Scale (em rollout) (samples/doc-operate-self-hosted-deployment-models.mdx:186) |
| Backups gerenciados/restore | export/import manual | export/import manual | snapshots automáticos (samples/doc-operate-instances-backups.mdx:9-11) |
| Replicação cross-region, sharding automático, read replicas | - | - | roadmap (samples/doc-operate-instances-architecture.mdx:41) |
| Rolling upgrade orquestrado | manual | manual | Scale (samples/doc-operate-instances-versions-and-upgrades.mdx:30) |

## Backups gerenciados (Cloud)

Snapshots diários por padrão; frequência configurável só em Scale. Retenção em tiers Daily/Weekly/Monthly, com um snapshot pertencendo a todos os tiers do seu dia (UTC) e só sendo apagado quando nenhum o mantém (samples/doc-operate-instances-backups.mdx:29-31). Restaurar gera **nova** instância, na mesma região, com storage ≥ o da origem e versão compatível (samples/doc-operate-instances-backups.mdx:70-72).

O que não cobre: não são portáveis (não dá para baixar), não são DR cross-region, e não substituem testar restore (samples/doc-operate-instances-backups.mdx:76-78). Tome um snapshot on-demand antes de upgrade major, migração de schema ou delete em massa (`surreal cloud instance backup`) (samples/doc-operate-instances-backups.mdx:51).

## Resumo de Pontos-Chave

- Mesmo SurrealQL em embedded, single-node, cluster e gerenciado; o modelo muda operação, não código (samples/doc-operate-self-hosted-deployment-models.mdx:9).
- Um datastore em disco abre em um processo por vez; para compartilhar, rode um servidor (samples/doc-operate-self-hosted-deployment-models.mdx:275).
- SurrealKV é o único engine em disco na 4.0; RocksDB migra automaticamente mas a conversão é one-way, então copie o diretório antes (samples/doc-operate-self-hosted-deployment-models.mdx:136,145).
- Precedência de storage: path da CLI > env var > default; uma fonte coerente de configuração evita divergência silenciosa (samples/doc-reference-cli-db-commands-start.mdx:304; samples/doc-operate-self-hosted-configuration.mdx:13).
- Backup lógico (`export`/`import`) é portável mas não restaura access keys nem histórico de versões, e o import não é atômico (samples/doc-operate-self-hosted-backups-and-recovery.mdx:31,36; samples/doc-operate-instances-import-and-export.mdx:66).
- Não há PITR implícito: cada export é um instante; estreite a janela exportando mais ou usando journal/replica upstream (samples/doc-operate-self-hosted-backups-and-recovery.mdx:25).
- HA multi-node sobrevive à perda de um nó (mínimo três, qualquer contagem ≥ 3), mas não à perda simultânea de sequencer e acker; replicação não substitui backup (samples/doc-operate-instances-high-availability.mdx:33,35).
- Upgrades em instâncias só avançam; o rollback é restaurar o snapshot pré-upgrade em nova instância, e Scale faz rolling upgrade sem outage (samples/doc-operate-instances-versions-and-upgrades.mdx:20,22,30).
