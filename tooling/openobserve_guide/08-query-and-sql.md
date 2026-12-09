# 08 - Consulta, SQL e busca

A busca pública usa SQL com sintaxe PostgreSQL e funções DataFusion; o tempo é sempre expresso em microssegundos. Diferenciar one-shot, particionado e streaming é uma decisão de custo de scan e de latência, não apenas de conveniência de cliente.

## Dialeto, funções e índices

| Recurso | Regra documentada | Decisão prática | Evidência |
|---|---|---|---|
| Sintaxe | SQL segue PostgreSQL; nomes de campo não começam com `@`, aspas duplas opcionais, strings entre aspas simples e inteiros sem aspas | Usar SQL explícito em produção | docs/reference/api/search/search.md:141-151 |
| Tempo | `start_time` e `end_time` em microssegundos são obrigatórios na prática; sem intervalo a varredura é cara | Sempre enviar janela, mesmo em `size=0` | docs/reference/api/search/search.md:35; docs/reference/api/search/search.md:153 |
| Ordem e paginação | Ordem padrão por `_timestamp`; `from` é offset, `size` é limite; `ORDER BY` sobrescreve a ordem | Usar `ORDER BY` explícito em top-N | docs/reference/api/search/search.md:34 |
| `str_match` | Casa substring exata, case-sensitive; alias `match_field` desde 0.15.0 | Filtro de campo quando a caixa importa | docs/reference/sql-functions/full-text-search.md:28-38 |
| `str_match_ignore_case` | Variante insensível a caixa, alias `match_field_ignore_case` | Normalizar termos do usuário | docs/reference/sql-functions/full-text-search.md:77-87 |
| `match_all` | Busca só campos marcados como Full Text Search; sempre insensível a caixa; índice invertido ligado por `ZO_ENABLE_INVERTED_INDEX` | Configurar `full_text_search_keys` no stream antes de depender dele | docs/reference/sql-functions/full-text-search.md:97-109 |
| Padrões `match_all` | Prefixo `ab*`, sufixo `*ab`, contém `*ab*` e prefixo na última palavra de `key1 key2*` | Usar curingas com índice, não regex ampla | docs/reference/sql-functions/full-text-search.md:120-129 |
| Negação e regex | `NOT match_all`, `NOT str_match`, `re_match`, `re_not_match`, `fuzzy_match`, `fuzzy_match_all` e `match_all_hash` | `fuzzy_match_all` aceita uma palavra minúscula sem curingas | docs/reference/sql-functions/full-text-search.md:11-26; docs/reference/sql-functions/full-text-search.md:247 |
| `_all` | Em Quick Mode com UDS, `_all` combina valores de campos não-UDS; em delete de cache, `_all` designa todos os streams da org | Não confundir campo derivado com seletor de stream | docs/user-guide/data-exploration/logs/quickmode.md:28; docs/reference/api/stream/delete.md:291 |
| UDF em SQL | Toda função VRL salva vira SQL function com o mesmo nome; argumentos e retorno são strings; falha vira string vazia; compila por linha | Filtrar antes de chamar; casting para comparações numéricas | docs/reference/sql-functions/other.md:14-41 |
| Catálogo | Full-text, secondary index, array, string/regex, data/hora, IP, agregação, approx e outras | Built-ins DataFusion como `COUNT`, `date_trunc` e `approx_percentile_cont` também valem | docs/reference/sql-functions/index.md:11-26 |
| Erros | 20001 SQL inválido, 20002 stream ausente, 20003 sem campo FTS, 20004 campo, 20005 função, 20010 timeout, 20012 rate limit | 20004/20005 trazem `hint` e até três `suggestions` | docs/reference/api/search/search.md:299; docs/reference/api/search/search.md:346 |

## Endpoints e modos de execução
| Superfície | Caminho e parâmetros | Quando usar | Evidência |
|---|---|---|---|
| Histórico e views | `POST /api/{org}/_search_history`, `/result_schema` e `GET/POST /savedviews` | Reutilizar consultas e esquemas via API | repo/src/api/http/src/handler/http/router/mod.rs:1479-1494 |
| Busca one-shot | `POST /api/{org}/_search` com `query.sql`, `start_time`, `end_time`, `from`, `size`, `search_type` e `timeout` | Cliente simples; resposta `took`, `hits`, `total`, `scan_size` em MB | docs/reference/api/search/search.md:9; docs/reference/api/search/search.md:95 |
| `output_format` | `agent_options.output_format` aceita `json`, `csv` e `md_table` | CSV reduz ~40% dos tokens; md_table serve conjuntos pequenos | docs/reference/api/search/search.md:104-114 |
| `mode: partition` | `agent_options.mode=partition` executa particionamento com parada antecipada, cache progressivo e cancelamento na desconexão | Para top-N em janela larga sem consumir SSE; não dividir o intervalo no cliente | docs/reference/api/search/search.md:116-139 |
| Streaming | `POST /api/{org}/_search_stream` e `/_values_stream` num único HTTP/2; todas as partições e mini-partição na mesma conexão | Dashboards e clientes que consomem fluxo; modo padrão no produto | repo/src/api/http/src/handler/http/router/mod.rs:1488-1490; docs/user-guide/account-administration/management/streaming-search.md:70-77 |
| Mini-partição | `ZO_SEARCH_MINI_PARTITION_DURATION_SECS`, padrão 60 s, divide apenas a primeira partição | Reduz tempo até primeiro resultado sem alterar acurácia final | docs/user-guide/account-administration/management/streaming-search.md:23-35 |
| Particionamento explícito | `POST /api/{org}/_search_partition`, `_search_multi`, `_search_multi_stream`, `_search_partition_multi` e `_around_multi` | Rotas adicionais para partições e múltiplos streams | repo/src/api/http/src/handler/http/router/mod.rs:1476-1486 |
| Valores | `GET /api/{org}/{stream}/_values?fields=...&start_time=...&end_time=...` com `size`, `keyword`, `filter`, `from`, `type`, `no_count` | Hit por campo com `zo_sql_key`/`zo_sql_num`; `no_count=true` não ordena por contagem | docs/reference/api/search/value.md:8; docs/reference/api/search/value.md:18-25 |
| Around | `GET /api/{org}/{stream}/_around?key={timestamp}&size=10` ou `POST` com o registro no corpo | Contexto de 15 min, metade antes e metade depois do registro | docs/reference/api/search/around.md:8; docs/reference/api/search/around.md:22 |
| PromQL | `/api/{org}/prometheus/api/v1/query`, `/query_range`, `/query_exemplars`, `/metadata`, `/series`, `/labels`, `/label/{name}/values`, `/format_query`, `/parse_tree`; write em `/write` | Mesmo prefixo do remote write; `GET` e `POST` para consultas | repo/src/api/http/src/handler/http/router/mod.rs:1462-1471 |
| Explorador | Explore, Visualize e Favorites; defaults por tipo: counter `sum(rate(...))`, gauge `avg`, histogram `sum by (le)` | Gerar PromQL a partir do cartão antes de escrever painel | docs/user-guide/data-exploration/metrics/explorer.md:8-36 |
| Traces | `GET /api/{org}/{stream}/traces/latest`, `details/{trace_id}/dag`, `session`, `user` e `time_range` | `filter`, `sort_by` com `start_time` ou `duration`, `sort_order`, `from`, `size`, `timeout` | docs/reference/api/traces/trace-search-api.md:12-28; repo/src/api/http/src/handler/http/router/mod.rs:1393-1401 |
| Dashboards | `POST /api/{org}/dashboards/{id}/panels`, com `?hash=` obrigatório | Só v8; conflito de concorrência devolve `409`; a API de dashboard completo está no Swagger | docs/reference/api/dashboard/index.md:9; docs/reference/api/dashboard/index.md:13-21 |
| Federated search | Consulta única sobre clusters de uma supercluster, com metadados sincronizados e dados distribuídos | Enterprise self-hosted, ausente em Open Source e Cloud | docs/user-guide/data-exploration/federated-search/index.md:9-15; docs/user-guide/data-exploration/federated-search/index.md:39 |

## Sources

- https://openobserve.ai/docs/reference/api/search/search/
- https://openobserve.ai/docs/reference/api/search/around/
- https://openobserve.ai/docs/reference/sql-functions/full-text-search/
- https://openobserve.ai/docs/reference/sql-functions/other/
- https://openobserve.ai/docs/user-guide/account-administration/management/streaming-search/
- https://openobserve.ai/docs/user-guide/data-exploration/metrics/explorer/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/api/http/src/handler/http/router/mod.rs
