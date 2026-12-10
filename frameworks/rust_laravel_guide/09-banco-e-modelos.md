# 09 - Banco e Modelos

`rust-laravel` expõe três níveis de acesso ao banco: SQL cru via `db::query!`, Query Builder via `db::table`, e modelos tipados via `#[model]`. Todos compartilham as mesmas conexões nomeadas, réplicas de leitura e transações (`samples/doc-database.md:37`, `samples/doc-queries.md:34`, `samples/doc-models.md:47`). O corpus cobre PostgreSQL, MySQL, MariaDB e SQLite; MariaDB usa `mariadb://` porque a sintaxe SQL difere da de MySQL (`samples/doc-database.md:51`).

## Drivers e conexões

| Decisão | Configuração auditada | Fonte |
|---|---|---|
| Feature por driver | `database-postgres`, `database-mysql` (MySQL e MariaDB), `database-sqlite`; sem feature, `laravel::db` não existe | `samples/doc-database.md:63,64,65,66,67` |
| Padrão do projeto gerado | `DB_CONNECTION=postgres`, `DATABASE_URL=postgres://postgres@127.0.0.1/laravel` em `src/config/database.rs` | `samples/doc-database.md:46,47,48,49` |
| Esquema da URL | `postgres://`, `mysql://`, `mariadb://`, `sqlite:` selecionam o driver | `samples/doc-database.md:51` |
| SQLite local | `DB_CONNECTION=sqlite`, `DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc`; `mode=rwc` cria o arquivo se o diretório existe | `samples/doc-database.md:76,77,78,79` |
| SQLite afinado | `journal_mode=wal`, `synchronous=normal`, `busy_timeout` na URL | `samples/doc-database.md:85,86,87` |
| Conexão adicional | `Database::from_env(env)` + `add_connection("reporting", ConnectionConfig::new(url).max_connections(20))` | `samples/doc-database.md:102,103,104,105,106` |
| Pool e tempo limite | 10 conexões por padrão; `DB_MAX_CONNECTIONS`, `acquire_timeout(5.seconds())`, `idle_timeout`, `max_lifetime`; espera de aquisição: 30 s | `samples/doc-database.md:114,115,116` |
| Preguiça | Pools abrem no primeiro query; conexões dinâmicas via `DatabaseManager::add_connection`/`connect` não abrem na registragem; `remove_connection` fecha o pool | `samples/doc-database.md:120`, `samples/doc-database.md:951,952,953,954,955` |
| Precisão temporal | Microsegundos por padrão; `DB_TIME_PRECISION` de 0 a 6; valor truncado antes do envio, não arredondado pelo banco | `samples/doc-database.md:137,138,139,140,141,142` |
| Sessão por conexão física | `initialize("SET search_path TO app, public")`; URL com `sslmode=require`, `ssl-mode=REQUIRED`, `journal_mode=wal` | `samples/doc-database.md:154,155,156` |
| PgBouncer | `statement_cache_capacity=0` na URL ou em `PostgresOptions` usa statements sem nome | `samples/doc-database.md:173` |


## Escolher a camada de acesso

| Necessidade | Use | Contrato verificado | Fonte |
|---|---|---|---|
| SQL complexo, DDL, backfill legível | `db::query!` | Capturas `{var}` são parâmetros ligados; não valida colunas em tempo de compilação | `samples/doc-database.md:184,185,186,187,188` |
| Listas, filtros dinâmicos, agregados portáteis | `db::table("t")` | Query é valor Rust: guardável, clonável, nada executa antes de `.await`; SQL gerado por driver | `samples/doc-queries.md:52,53,54,55,56,57,58` |
| Regras de domínio, colunas e relações tipadas | `#[model]` | Colunas como `Post::votes` checam tipo em compilação; `create!`/`update!` gerenciam timestamps | `samples/doc-models.md:62,63,64,65,66,67,68,69,70,71,72,73,74`, `samples/doc-models.md:1238,1239,1240` |
| Só algumas colunas em struct customizado | `db::table` + `FromRow` | Modelos sempre selecionam todas as colunas e não expõem `select`/`add_select` | `samples/doc-models.md:488,489,490` |

| Operação | Query Builder | Modelo | Fonte |
|---|---|---|---|
| Um registro | `first::<T>()`, `find::<T>(id)`, `sole::<T>()` (404 se zero, 500 se vários) | `find`, `find_or_fail`, `first_or_fail` (404 automático) | `samples/doc-queries.md:81,82,83,84,85,86,87,88,89`, `samples/doc-models.md:413,414,415` |
| Escalar / coluna | `value::<T>(column)`, `pluck::<T>(column)` | `pluck(Post::title)`, `value(Post::title)` inferem o tipo | `samples/doc-queries.md:93,94`, `samples/doc-models.md:480,481,482,483,484` |
| Agregados | `count() -> u64`, `avg() -> Option<f64>`, `min/max/sum -> Option<T>` | Mesmos métodos com colunas tipadas | `samples/doc-queries.md:142,143,144,145`, `samples/doc-models.md:559,560,561,562,563` |
| Inserção | `insert(values!{..})`, `insert_get_id`, `insert_or_ignore`, `insert_using` | `create!`, `Post::create()`, `first_or_create`, `upsert` | `samples/doc-queries.md:745,746,747,748,749,750,751,752`, `samples/doc-models.md:893,894,895` |
| Atualização | `update(values!{..})`, `increment`, `update_or_insert` | `update!`, `+=`/`-=` atômicos, `update!` em query para bulk | `samples/doc-queries.md:866,867,868,869,870,871,872,873`, `samples/doc-models.md:1309,1310,1311,1312`, `samples/doc-models.md:1346,1347,1348,1349,1350,1351,1352` |
| Remoção | `delete()`, `truncate()` (sem filtros) | `post.delete()` consome o valor; `destroy` carrega modelos para hooks/eventos | `samples/doc-queries.md:884,885`, `samples/doc-models.md:1424,1425,1426` |

## Tipagem, mapeamento e erros

| Mecanismo | Regra | Fonte |
|---|---|---|
| `db::FromRow` | Campos casam por nome; `#[db(rename = "..")]`; coluna ausente ou NULL em campo não-`Option` falha | `samples/doc-database.md:346,347,348,349,350,351,352` |
| JSON | `#[db(json)]` decodifica em `Deserialize`; em modelos, `db::Json` + `table.json(..)`/`jsonb(..)` | `samples/doc-database.md:361,362,363,364`, `samples/doc-models.md:254,255,256,257,258,259,260` |
| `Newtype` e `Decode` | Wrapper de um campo liga/decodifica como o valor; `Decode` customizado para conversões como IANA timezone | `samples/doc-database.md:374,375,376,377,378,379,380,381,382,383` |
| Retornos de escrita | `insert_returning_id`, `insert/update/delete_returning(_all)_as`; PostgreSQL/SQLite têm `RETURNING` em INSERT/UPDATE/DELETE; MariaDB em INSERT/DELETE; MySQL não tem | `samples/doc-database.md:457,458,459,460,461,462,463,464,465,466` |
| Conversão跨-driver | `Decimal` para dinheiro, `Timestamp`/`Date`, `Uuid`/`Ulid`, `IpAddr`, `Vector`; coluna `.nullable()` ⇒ campo `Option<T>` | `samples/doc-schema.md:163,164,165,166,167,168,169,170,171,172,173,174,175,176,177,178,179` |
| Erros | `laravel::Error` com driver, conexão, SQL e call site; valores ligados omitted; classificadores `is_unique_violation`, `is_foreign_key_violation`, `is_check_violation`, `is_lost_connection` | `samples/doc-database.md:705,706,707,708,709,710,711,712,713,714` |
| Diagnóstico | `db::listen` em `booted` recebe `QueryInfo` (inclusive commits/savepoints); `bindings.value` vazio por padrão; `to_sql()` inspeciona sem executar | `samples/doc-database.md:1071,1072,1073,1074,1075,1076,1077,1078,1079,1080,1081,1082`, `samples/doc-queries.md:973,974` |

## Condições, writes e Streaming

| Construto | Uso correto | Armadilha | Fonte |
|---|---|---|---|
| `filter` | `eq/ne`, `lt/le/gt/ge`, `like`, `starts_with/ends_with/contains`, `is_in`, `is_null`, `between` | `col("x").ne(2)` exclui NULL; usar `is_distinct_from` | `samples/doc-queries.md:222,223,224,225,226,227,228,229,230,231` |
| Combinar | `&` = AND, `|` = OR, `!` = NOT; múltiplos `filter` são AND isolados | `db::any` vazio não casa nada; `db::all` vazio casa tudo | `samples/doc-queries.md:309,310,311,312,313,314,315,316` |
| Condicionais | `when(bool, ..)`, `when_some(Option, ..)`, `Builder` reutilizável | `filter` aceita `None`, útil em formulários opcionais | `samples/doc-queries.md:617,618,619,620` |
| Upsert | `upsert(rows, ["chave"], ["colunas"])`; `db::excluded(col)` calcula a partir do valor entrante | PostgreSQL/SQLite exigem índice único; MySQL/MariaDB usam todas as chaves primárias/únicas | `samples/doc-queries.md:813,814,815,816,817,818,819,820,821,822,823,824` |
| Bulk | Limite de parâmetros: 65.535 (PostgreSQL/MySQL), 32.766 (SQLite); `emails.chunks(1_000)` | `insert_or_ignore` pode suprimir erros não-unicidade no MySQL | `samples/doc-queries.md:745,746,747,748,749,750,751,752` |
| Streaming | `chunk_by_id`/`lazy_by_id` paginam por chave e permitem alterar linhas lidas; `cursor` mantém conexão; `each` mantém pool | `chunk(size)` usa offset: exige `order_by` e não tolera mudanças no conjunto | `samples/doc-queries.md:168,169,170,171,172,173`, `samples/doc-database.md:647,648,649` |
| Bloqueio otimista | `lock_for_update`/`shared_lock` dentro de transação, sempre no writer; `skip_locked`, `no_wait` | SQLite não tem lock de linha: usar `transaction_with_attempts` | `samples/doc-queries.md:959,960,961,962,963,964,965,966` |

## Transações e consistência

| Situação | Comportamento | Fonte |
|---|---|---|
| `db::transaction(async |tx| { .. })` | Commit em `Ok`, rollback em erro; queries na mesma conexão participam, mesmo sem passar `tx` | `samples/doc-database.md:755,756,757,758,759,760,761,762` |
| Aninhamento | `db::transaction` dentro de outra cria savepoint; falha interna não aborta a externa | `samples/doc-database.md:765,766,767` |
| Deadlock | `transaction_with_attempts(n, ..)` repete apenas deadlocks/timeouts de lock; closure precisa ser `Clone` | `samples/doc-database.md:797,798,799,800` |
| Efeitos após commit | `db::after_commit` descarta em rollback e espera o commit mais externo; falha retorna `AfterCommitError` | `samples/doc-database.md:817,818,819,820` |
| Restrições | `task::spawn` dentro da transação falha; `each` falha em MySQL/SQLite; MySQL faz commit implícito em DDL | `samples/doc-database.md:769,770,771,772` |
| Controle manual | `db::begin()`, `transaction.begin()` (savepoint), `rollback()`, `commit()`; drop sem commit faz rollback | `samples/doc-database.md:849,850,851` |
| Réplicas | `select`/`scalar`/cursors leem réplica; writes, `returning` e transação usam writer; `DB_WRITE_URL`, `DB_READ_HOSTS`, `Endpoint::hosts` | `samples/doc-database.md:1000,1001,1002,1003,1004,1005` |
| Sticky reads | Após escrita, leituras da mesma unidade de trabalho vão ao writer; `DB_STICKY=false` desliga; `use_write_connection()` força uma query | `samples/doc-database.md:1036,1037,1038,1039,1040,1041` |

A visão `contraste` com PHP Laravel 13 fica no capítulo [16-migracao-e-antipadroes.md](16-migracao-e-antipadroes.md); aqui vale o comportamento do Rust: `PreventStaleDatabaseReads` no grupo `web` mantém leituras no writer por 2 s (ou duração configurável) após escrita na mesma sessão (`samples/doc-database.md:1036,1037,1038,1039,1040,1041`).

## Schema e migrações

| Ação | API / comando | Nota de segurança | Fonte |
|---|---|---|---|
| Gerar | `laravel make:migration create_posts_table`; `--create=posts`, `--table=posts` | Nome com timestamp UTC ordena execução | `samples/doc-migrations.md:34,35,36` |
| Estrutura | `migrate(tx: &mut Transaction<'_>)` com `tx.schema().create/alter` | Transação cobre migração e entrada na tabela `migrations` | `samples/doc-migrations.md:51,52,53,54,55,56,57,58` |
| Tabelas de framework | `laravel::cache::tables!()`, `queue::tables!()`, `session::table!()`, `feature::table!()`, `workflow::tables!()` | Cada macro define `migrate` e roda em transação | `samples/doc-migrations.md:82,83,84,85,86,87,88` |
| Executar | `laravel migrate`; `migrate:status`; `migrate --database reporting` | Falha para; migrações anteriores ficam aplicadas; sem lock distribuído | `samples/doc-migrations.md:171,172,173`, `samples/doc-migrations.md:189,190,191,192,193,194,195,196`, `samples/doc-migrations.md:224,225,226`, `samples/doc-migrations.md:233,234,235` |
| Rebuild | `laravel migrate:fresh`, `migrate:fresh --seed`, `--seeder=posts` | Dropa todas as tabelas; nunca em banco compartilhado | `samples/doc-migrations.md:207,208,209` |
| Produção | `./app migrate --force` | Confirmação quando `APP_ENV=production` ou unset; executar de um único servidor | `samples/doc-migrations.md:233,234,235` |
| Registro | `laravel::db::migrations!(fn migrations = "database/migrations")` + `with_migrations(migrations())`; `build.rs` com `rerun-if-changed` | Sem subdiretórios; novos arquivos exigem o `rerun-if-changed` | `samples/doc-migrations.md:253,254,255,256,257,258` |
| Squash | `laravel schema:dump [--prune]`, `migrate:fresh --schema-path=...` | Requer cliente CLI do banco; commitar `database/schema` | `samples/doc-migrations.md:324,325,326,327,328,329` |
| Colunas / índices | `id`, `string`, `decimal`, `timestamp`, `jsonb`, `vector`, `morphs`; `.nullable()`, `.default`, `.change()`, `.online()`, `.instant()` | `.change()` substitui a definição inteira; `.online()` exige migração sem transação no PostgreSQL | `samples/doc-schema.md:133,134,135,136,137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152,153,154,155,156,157,158,159`, `samples/doc-schema.md:272,273,274,275,276,277,278`, `samples/doc-schema.md:481,482,483,484,485,486,487,488` |
| Chaves estrangeiras | `foreign_id("user_id").constrained().cascade_on_delete()`, `null_on_delete`, `drop_constrained_foreign_id` | Renomear tabela não renomeia índices/FKs existentes | `samples/doc-schema.md:374,375,376,377,378,379,380,381`, `samples/doc-schema.md:104,105,106,107,108` |

Migrações são *forward-only*: não há `down` nem rollback command; após execução em ambiente compartilhado, nunca editar ou renomear o arquivo — escrever nova migração (`samples/doc-migrations.md:101,102,103,104,105,106,107,108`). Em MySQL/MariaDB, DDL faz commit implícito, então uma migração falha pode deixar statements anteriores aplicados: uma alteração de tabela por arquivo (`samples/doc-migrations.md:70`). Migrações não transacionais devem ser idempotentes (`DROP INDEX CONCURRENTLY IF EXISTS`) porque falha parcial reaplica o arquivo do início (`samples/doc-migrations.md:128,129,130,131,132`).


## Relacionamentos

| Relação | Declaração | Regra | Fonte |
|---|---|---|---|
| `HasMany` / `HasOne` | `#[has_many] posts: HasMany<Post>` | FK padrão `user_id`; `HasOne<Option<Profile>>` quando pode não existir | `samples/doc-model-relationships.md:105,106,107,108,109,110,111` |
| `BelongsTo` | `#[belongs_to] user: BelongsTo<User>` | `BelongsTo<Option<User>>` para FK anulável; `foreign_key`/`owner_key` para nomes não padrão | `samples/doc-model-relationships.md:148,149,150,151,152,153` |
| `BelongsToMany` | `#[belongs_to_many] tags: BelongsToMany<Tag>` | Tabela `post_tag`, índice único no par de FKs; `attach`, `detach`, `sync` | `samples/doc-model-relationships.md:218,219,220,221,222,223,224,225`, `samples/doc-model-relationships.md:960,961,962,963,964` |
| Join row tipado | `#[join_row(table = "role_user")] Membership` | Colunas extras lidas em `join`; `joined!` em writes; `load()` para reler após insert | `samples/doc-model-relationships.md:1046,1047,1048,1049,1050,1051,1052,1053`, `samples/doc-model-relationships.md:1231,1232,1233,1234,1235` |
| Polimórfica | `#[morph]` enum + `#[morph_to]`, `#[morph_many]` | `MorphType` só decodifica variantes listadas; modelos precisam mesma chave e morph names distintos | `samples/doc-model-relationships.md:1364,1365,1366,1367,1368,1369,1370,1371,1372,1373` |
| Filtrar por relação | `has`, `has_where`, `doesnt_have`, `doesnt_have_where` | Usar `exists()` da trait `Relation` em condições | `samples/doc-model-relationships.md:516,517,518,519,520`, `samples/doc-search.md:311,312,313,314,315,316` |
| Eager loading | `.with(Post::user)`, tuplas, `.with(User::posts.with(..))` | Uma query extra por relação; `limit` inside eager load é por pai — sempre com `order_by` | `samples/doc-model-relationships.md:661,662,663,664,665,666,667,668,669,670,671,672,673,674,675,676` |
| Agregados de relação | `with_count`, `with_sum`, `with_max`, `with_min`, `with_avg` | Evita carregar filhos só para contar | `samples/doc-model-relationships.md:698,699,700,701,702,703,704` |

Gravações relacionadas usam `create!(post.comments() { .. })`, `create_many`, `attach`/`sync` e `#[laravel::input(fills = Post)]` para limitar colunas escritas pelo cliente (`samples/doc-model-relationships.md:929,930,931,932,933,934,935,936,937,938,939`, `samples/doc-models.md:954,955,956,957,958,959,960,961,962,963`). `#[model]` deriva `Clone`, `Debug` e `Serialize`; use `#[serde(skip)]` para ocultar colunas sensíveis em JSON/Inertia (`samples/doc-models.md:104`, `samples/doc-models.md:1469,1470,1471,1472,1473`). Hooks `#[model(hooks)]` e eventos `Created`/`Updated` rodam em writes de modelo; `quietly()`/`delete_quietly()` suprimem eventos (`samples/doc-models.md:1537,1538,1539,1540,1541,1542,1543`, `samples/doc-models.md:1629,1630,1631,1632,1633`).

## Paginação, busca e populacao de dados

| Tema | Escolha | Fonte |
|---|---|---|
| `paginate(15)` | Inclui `total`, `last_page`, `links`; executa segunda query de contagem; exige `order_by` | `samples/doc-pagination.md:32,33,34,35,36` |
| `simple_paginate(15)` | Só previous/next, sem contagem; `SimplePaginator` omite `total`/`links` no JSON | `samples/doc-pagination.md:70,71,72,73,74,75`, `samples/doc-pagination.md:365,366` |
| `cursor_paginate(15)` | Evita `OFFSET` em páginas profundas; colunas ordenadas não-nulas e únicas; só previous/next | `samples/doc-pagination.md:130,131,132,133,134,135,136` |
| URLs e JSON | `with_query_string()`, `appends(&filters)`, `with_path(..)`; `Json<Paginator<T>>` serializa `data` + metadados | `samples/doc-pagination.md:209,210,211,212,213,214,215,216`, `samples/doc-pagination.md:316,317,318,319,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338` |
| Busca full-text SQL | `db::search(["title","body"], termos)` com índice `table.full_text([..])`; PostgreSQL `websearch/phrase/language`, MySQL/MariaDB `boolean/expanded`, `relevance()` | `samples/doc-queries.md:499,500,501,502,503,504,505,506`, `samples/doc-schema.md:329,330,331,332,333,334,335,336` |
| Busca em modelos | Feature `search`, `#[model(searchable)]`, marcas `#[search]`, `prefix`, `full_text`, `filterable`, `sortable`, `weight`; chave primária sempre indexada | `samples/doc-search.md:40,41,42,43,44,45,46,47,48,49,50,51,52`, `samples/doc-search.md:201,202,203,204,205,206,207,208` |
| Motores | `database` (padrão), `meilisearch`, `typesense`, `turbopuffer`, `discard`; `SEARCH_PREFIX`, `SEARCH_QUEUE` | `samples/doc-search.md:114,115,116,117,118,119,120` |
| Sync de índice | Após commit de `create!/update!/delete`; `SEARCH_QUEUE=true` usa fila com debounce e lock; bulk write exige `search::sync`; `search:import`/`search:flush` | `samples/doc-search.md:800,801,802,803,804,805,806,807,808`, `samples/doc-search.md:850,851,852,853,854,855` |
| Semântica | `embedding(dimensions = N)`, `embed_with`, `semantic()` (cutoff 0.4 no motor `database`), `hybrid()`, `min_similarity` | `samples/doc-search.md:601,602,603,604,605,606,607,608,609`, `samples/doc-search.md:672,673,674,675,676,677,678` |

Factories e seeders fecham o ciclo: `#[factory(User)]` gera `User::factory()`, `definition` usa `Faker` e devolve `create!(..)`; estados reutilizáveis vêm depois de `definition`, e `count(n)` deve vir antes de métodos customizados (`samples/doc-factories.md:68,69,70,71,72,73,74,75,76`, `samples/doc-factories.md:188,189,190,191,192,193`). `insert()` faz batched INSERT sem hooks/eventos; `#[seeder]`, `db:seed` e `migrate:fresh --seed` populam dados, com `without_events` para silenciar efeitos colaterais e `upsert`/`first_or_create` para idempotência (`samples/doc-factories.md:471,472,473,474,475,476,477`, `samples/doc-seeding.md:200,201,202,203,204,205,206`, `samples/doc-seeding.md:224,225,226,227,228,229,230`). Em testes, `refresh_database` dá uma cópia isolada por teste e rollback automático; IDs auto-incrementais não resetam, então afirmar contra chaves retornadas (`samples/doc-testing.md:753,754,755,756,757,758,759`).

## Resumo de Pontos-Chave

- Habilite apenas um driver: `database-postgres`/`database-sqlite`/`database-mysql`; pools são lazy, nomeados e configurados por `ConnectionConfig` (`samples/doc-database.md:63,64,65,66,67`, `samples/doc-database.md:114,115,116`).
- Use `db::query!` com capturas ligadas para SQL cru; Query Builder para consultas dinâmicas; modelos para regras tipadas com `create!`/`update!` (`samples/doc-database.md:184,185,186,187,188`, `samples/doc-queries.md:52,53,54,55,56,57,58`, `samples/doc-models.md:62,63,64,65,66,67,68,69,70,71,72,73,74`).
- Transações cobrem todas as queries da conexão; `transaction_with_attempts` para deadlocks, `after_commit` para efeitos duráveis apenas após commit (`samples/doc-database.md:755,756,757,758,759,760,761,762,763`, `samples/doc-database.md:817,818,819,820`).
- Migrações são *forward-only* e registradas por filename; MySQL/MariaDB com DDL podem deixar mudanças parciais — uma alteração por arquivo (`samples/doc-migrations.md:101,102,103,104,105,106,107,108`, `samples/doc-migrations.md:70`).
- Eager loading evita N+1; `limit` em relação é por pai; índices `full_text` e marcas `#[search]` são pré-requisitos da busca (`samples/doc-model-relationships.md:661,662,663,664,665,666,667,668,669,670,671,672,673,674,675,676`, `samples/doc-search.md:255,256,257,258,259,260`).
- `cursor_paginate` para feeds e tabelas grandes; `paginate` quando a UI exige páginas numeradas (`samples/doc-pagination.md:130,131,132,133,134,135,136`).
- Beta v0.3.0: mudanças de API entre minors 0.x; ver [16-migracao-e-antipadroes.md](16-migracao-e-antipadroes.md) antes de atualizar (`samples/doc-UPGRADE.md:3`).
