# 14 - IA Agent Memory

SurrealDB Agent Memory é uma camada de memória e conhecimento para agentes de IA, executada como
tier de aplicação na frente do SurrealDB: documentos, turnos, entidades, atributos, relações,
embeddings e traces vivem em um único banco multi-modelo e cada escrita é uma transação ACID
(`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:9`). A escolha evita
costurar à mão um banco relacional, um índice vetorial e um graph store, com dual writes, jobs de
sincronização e divergência entre eles (`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:11`).

Este capítulo cobre o produto Agent Memory; o capítulo 12 cobre vetores no SurrealDB e o 13 cobre
RAG/hybrid search no banco. O snapshot de docs anuncia 4.1.0
(`samples/doc-llms.txt:17`); este guia fixa o binário 4.0.2. A Agent Memory é um produto/API
separado, então o comportamento abaixo vem da documentação do produto, não do parser SurrealQL.

## O que é e o que não é

| É | Não é |
|---|---|
| Camada durável de memória e conhecimento atrás do agente (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:28`) | Gerenciador de context window: o agente decide o que entra no prompt (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:28`) |
| Substrato com grafo, vetores, documentos e registros estruturados em um banco ACID (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:9`) | Banco vetorial: o vetor é um sinal entre vários, entregue a um ranker fundido (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:25`) |
| Memória estruturada, com proveniência e validade (`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:26`) | Blob de histórico de chat: turnos viram entidades, atributos e relações tipadas (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:26`) |
| `POST /chat` como composição conveniente sobre ingest e leitura (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:29`) | Runtime de agente: não faz orquestração de modelo, tool calling ou planning (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:29`) |
| Traces como nós do grafo que realimentam ranking e consolidação (`samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:17`) | SaaS de observabilidade (`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:36`) |

O ponto prático: use Agent Memory quando o problema é **lembrar de forma auditável**, não quando o
problema é só guardar embeddings ou reenviar o transcript.

## Isolamento: Context é o limite duro

Um **Context** é a unidade fundamental de isolamento: cada um mapeia para o próprio par
`(namespace, database)` do SurrealDB e guarda documentos, turnos, entidades, traces e
configuração; nada cruza a fronteira de Context
(`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:18`). Os caminhos HTTP do
usuário final começam em `/api/v1/{context_id}/…`
(`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:51`).

Dentro de um Context, **scope** são tags nos registros que particionam os dados (org, user,
projeto, tenant, tempo) (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:12`).
Scope não é permissão: scope diz a que pasta o fato pertence; grants dizem quem pode ler ou
escrever naquele caminho (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:14`).

| Prefira… | Quando… |
|---|---|
| **Scopes** | Mesmo produto, mesma “voz”, modelos e config compartilhados; você só precisa de pastas (`org/user/project`) ou lentes temporárias (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:34`) |
| **Novo Context** | Produtos, ambientes (staging vs prod) ou personas diferentes que não devem compartilhar perfil (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:35`) |
| **Novo Context** | A memória ficou poluída e esquecer caminhos individuais é pior que recomeçar (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:36`) |
| **Novo Context** | Você precisa de eval/demo limpo com sementes reproduzíveis (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:37`) |

Regra curta: **scope particiona dados; Context particiona mundos**
(`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:41`).

### ScopeSets no wire

Scope selectors usam DNF: uma OR de cláusulas conjuntivas
(`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:76`).

| Intenção | Valor de `scopes` / `lens` |
|---|---|
| Marcar ou ler em um caminho | `[["org/acme/user/alice"]]` ou a string simples (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:80`) |
| Co-ownership entre dois donos (OR) | `[["org/acme/user/alice"], ["org/acme/user/bob"]]` (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:81`) |
| Exigir dois caminhos juntos (AND) | `[["org/acme", "org/acme/team/eng"]]` (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:82`) |

Escritas usam `scopes` (o alias legado `scope` ainda é aceito); leituras usam `lens`, que filtra
por envolvimento dentro do grant e nunca amplia acesso
(`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:84`,
`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:85`).

> ⚠️ Um grant no pai não cobre os filhos por si só. `memory:read=org/acme` com
> `memory:write=org/acme/team/eng` escreve registros que o mesmo principal não consegue ler de
> volta, e a leitura retorna vazio em vez de erro
> (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:172`).

## Duas correntes, um grafo

A Agent Memory tem oito pilares e seis categorias experienciais. Os dois primeiros pilares são as
duas correntes de conhecimento: **authoritative** (manuais, políticas, catálogo, repositório;
`source.kind = "document"`) e **experiential** (o que pessoas e agentes disseram;
`source.kind = "turn"`) (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:15`,
`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:16`).

| Pilar | Papel |
|---|---|
| Authoritative | Verdade organizacional vetada (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:15`) |
| Experiential | O que foi dito em conversa (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:16`) |
| Reconciliation | Divergência vira incerteza explícita, não last-write-wins (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:17`) |
| Elaboration | Conecta fatos armazenados separadamente (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:18`) |
| Reflection | Insights sintetizados das perguntas (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:19`) |
| Consolidation | Observações repetidas viram crenças estáveis (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:20`) |
| Calibration | Confiança da fonte e do reconciliador; abaixo do piso, incerteza (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:21`) |
| Collective | Memória compartilhada quando vários agentes corroboram, com proveniência separada (`samples/doc-agent-memory-learn-architecture-eight-pillars-and-categories.mdx:22`) |

As duas correntes caem no **mesmo** grafo `entity`/`relation`; autoridade é uma política de
reconciliação, não uma segunda cópia em outro silo
(`samples/doc-agent-memory-learn-mental-model-two-layer-architecture.mdx:11`,
`samples/doc-agent-memory-learn-mental-model-two-layer-architecture.mdx:13`). Quando a conversa
discorda de um documento curado, o reconciliador registra incerteza e metadados de supersessão em
vez de sobrescrever a verdade curada (`samples/doc-agent-memory-learn-mental-model-two-layer-architecture.mdx:19`).

### Seis categorias experienciais

| Categoria | Guarda | Vida típica |
|---|---|---|
| Episodic | Transcript verbatim, sessões e turnos em ordem (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:28`) | Curta-média (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:98`) |
| Identity | Fatos estáveis sobre o principal (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:36`) | Longa (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:99`) |
| Knowledge | Fatos aprendidos/compartilhados (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:40`) | Média (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:100`) |
| Context | Estado de trabalho atual (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:44`) | Curta: expira 7 dias após ser aprendido (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:101`) |
| Instructions | Diretivas de comportamento, aplicadas na montagem do prompt (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:48`) | Até ser esquecida; mudança vira nova instrução (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:102`) |
| Uncertainty | Lacunas explícitas: conflito, extração fraca, pergunta aberta (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:52`) | Até resolver ou ser superseded (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:103`) |

Cada atributo extraído carrega `memory_category`; um perfil deve filtrar por ela em vez de tratar
tudo igual (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:56`). `identity` e
`knowledge` servem ao que deve continuar verdadeiro; `context` serve ao agora e engana num resumo
durável (`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:58`,
`samples/doc-agent-memory-learn-mental-model-memory-categories.mdx:59`).

## Três relógios e o ciclo de vida

A Agent Memory não trata “delete record” como forma primária de aposentar uma crença: memórias são
superseded ou aged, e três relógios respondem a perguntas diferentes
(`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:9`).

| Relógio | O que é | Responde |
|---|---|---|
| System time | Histórico MVCC do SurrealDB: cada escrita mantém uma versão (`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:26`) | “O que o banco continha no instante T?” |
| Known time | Quando a Agent Memory registrou a crença pela primeira vez; `asOf` caminha pelas cadeias de supersessão (`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:27`) | “Quando nós passamos a acreditar nisso?” |
| Valid time | Quando o fato valeu no mundo, via `valid_from`/`valid_until` (`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:28`) | “Quando isso era verdade?” |

Na prática você ganha time travel do banco, queries `asOf` no nível da crença, cadeias de
supersessão com `valid_until`, envelhecimento em vez de deleção e `forget` como verbo de primeira
classe (`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:38`,
`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:39`,
`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:40`,
`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:41`,
`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:42`).

### Supersessão, decay e forget são mecanismos distintos

| Pergunta | Mecanismo | Efeito |
|---|---|---|
| “Isto substituiu aquilo.” | Supersession (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:15`) | O antigo fica na história com intervalo de validade; o novo é a resposta corrente |
| “Isto deixou de ser relevante.” | Decay (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:16`) | Reduz importância, sem apagar |
| “Isto não deve existir para o agente.” | Forget, soft por padrão (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:17`) | Expira da recuperação corrente; `purge` apaga de verdade |

O decay roda uma vez por dia: `context` multiplica por 0.95, `knowledge` por 0.995 e `identity` não
decai (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:39`,
`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:43`,
`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:44`,
`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:45`). Ele muda só a
importância e nunca encerra um fato
(`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:47`).

Fatos `context` expiram 7 dias após o known time (`created_at`), checados de hora em hora; a
expiração seta `valid_until`, então o fato sai da recuperação corrente mas fica na história
(`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:55`). O relógio conta do
momento conhecido, não da escrita: um backfill com `observed_at` antigo grava `context` que
expira na próxima checagem
(`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:65`).

## Recuperação: RRF, modos e tiers

Há quatro modos para passagens de documento (`/documents/query`: `hybrid`, `vector`, `bm25`,
`hybrid_graph`) e quatro para o caminho unificado (`/query`, que também ranqueia fatos
experienciais: `hybrid`, `vector`, `bm25`, `graph`)
(`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:9`).

| Modo | Forte em | Fraco em |
|---|---|---|
| `vector` | Paráfrase e similaridade semântica (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:29`) | Strings exatas, códigos, nomes próprios, termos raros (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:29`) |
| `bm25` | Termos exatos, identificadores, frases técnicas (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:37`) | Sinônimos e paráfrase (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:37`) |
| `hybrid` | RRF de vetor + BM25; default e normalmente melhor que cada um isolado (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:53`) | Ainda sem sinal estrutural de grafo |
| `hybrid_graph` | Hybrid + rerank por densidade de grafo (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:57`) | Latência proporcional à profundidade do grafo (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:68`) |

O RRF é `score(d) = Σ 1 / (k + rank_i(d))`, com `k` default 60; cada termo é ponderado por
`vectorWeight` no vetor e `1 - vectorWeight` no BM25
(`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:44`,
`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:47`).

**`k` é o tamanho da resposta, não a largura da busca.** `k` default 10, máximo 50; o pool interno
de candidatos é dimensionado separadamente (default 256) e não cresce ao aumentar `k`
(`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:13`,
`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:15`). Escalation dobra o pool em vez de
repetir a mesma passada (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:15`).

### Quatro tiers de leitura

| Tier | O que faz | Custo |
|---|---|---|
| 2 - Response reuse | Checado primeiro; casa resposta anterior no mesmo Context, para callers que veem os mesmos registros, com invalidação por entidade citada (`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:50`) | Sem geração nova no hit |
| 1 - Structured seed reads | Perguntas tipadas no grafo por chave, sem embedding nem LLM; nunca responde sozinho, só semeia o tier 3 (`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:51`) | Mínimo de tokens |
| 3 - Hybrid retrieval and synthesis | Fusão sobre pool limitado (default 256) + sementes do tier 1; síntese com LLM no `/chat` (`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:52`) | Moderado |
| 4 - Escalated | Quando o tier 3 é fino (< `k/2` hits), o topo fica abaixo do piso de confiança 0.40 sem vetor ≥ 0.80, ou o classificador pede contexto completo: HyDE, pool dobrado e rerank (`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:53`) | Máximo |

Os tiers cascateiam e cada um grava metadados de `retrieval_trace` dizendo qual rodou e por quê
(`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:55`).

### Cinco dimensões de coerência

A recuperação funde semântica (embeddings), lexical (BM25 e spans), relacional (grafo), tempo
(`valid_from`/`valid_until`, `asOf`) e espaço (geometria opcional)
(`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:17`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:18`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:19`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:20`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:21`). Sinais
típicos do ranker incluem vetor, BM25, hops no grafo, pontes de keyword via RAKE, embeddings de
seção, links de documento, Personalized PageRank e features derivadas de traces
(`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:31`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:32`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:33`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:34`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:35`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:36`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:37`,
`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:38`).

## Sessões, turnos e chat

Há dois padrões de integração: a Agent Memory dirige o loop (`chat()`) ou o caller dirige
(`remember()` + `sessions.context()`) (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:17`,
`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:18`). Os dois podem coexistir na mesma
sessão (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:20`).

No `chat()`, a Agent Memory:

1. Carrega os últimos **10** turnos da sessão, limitados a **8k caracteres** do conteúdo mais
   recente (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:30`).
2. Recupera contexto pelos tiers, sem repetir turnos que já estão na janela
   (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:31`).
3. Chama o modelo default da implantação ou o `model` por chamada
   (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:32`).
4. Persiste os dois turnos: o do usuário com extração completa, o do assistente só como turno;
   a resposta do modelo não vira passagem recuperável
   (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:33`).
5. Retorna `reply`, o diff de memória e `citations` quando o modelo cita fontes com marcadores
   `[S1]` (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:34`).

Com janela de transcript não vazia, o tier 2 é ignorado, porque o cache é indexado por embedding
da query e escopo, não por sessão
(`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:36`). O endpoint é
`POST /api/v1/{context_id}/chat`; o campo é `message`, não `content`
(`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:43`,
`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:52`).

Um turno é uma mensagem única e é gravado por `/facts`, com `session_id` e `role`
(`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:9`,
`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:13`). `role` default é `user`; sem
`session_id` uma sessão nova é criada
(`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:26`). A extração é síncrona de propósito:
o caller usa o diff retornado sem polling
(`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:28`).

| Role | Uso |
|---|---|
| `user` | Mensagens do humano; extração mais ativa (`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:34`) |
| `assistant` | Respostas do LLM; preserva contexto e compromissos (`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:35`) |
| `system` | Prompt/instruções; extrai diretivas e restrições (`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:36`) |
| `tool` | Resultados de ferramentas; conteúdo factual atribuído à fonte tool (`samples/doc-agent-memory-learn-sessions-adding-turns.mdx:37`) |

## Operações: judge, reflect, forget, profiles

### Ingest judge

O judge é um LLM que checa conteúdo antes de armazenar e recusa ou sinaliza o que um Context não
deve guardar, como cartão, credencial ou prompt injection
(`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:9`). Vereditos: `pass`, `warn`,
`fail` (422 com reason codes, auditado), `deny` (422 com mensagem fixa, nada é logado/auditado/
contado/armazenado) (`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:31`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:32`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:33`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:34`). O judge roda no gate de entrada
e no gate de linhas (`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:40`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:50`).

Defaults relevantes: `judge.enabled=false`, `on_error=fail`, `on_warn=write`,
`record_pass=true`, `retention_days=30`, `retain_inputs=false`
(`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:60`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:63`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:64`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:65`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:66`,
`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:67`). Uma config ilegível recusa a
escrita em vez de pular o judge, qualquer que seja `on_error`
(`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:70`).

### Reflect

`reflect()` raciocina sobre memórias recuperadas e devolve uma síntese com evidências; com
`persist=True`, grava os insights como novos atributos experienciais
(`samples/doc-agent-memory-learn-operations-reflect.mdx:9`,
`samples/doc-agent-memory-learn-operations-reflect.mdx:11`). Ele sempre envolve uma chamada de LLM,
então é mais caro que retrieval
(`samples/doc-agent-memory-learn-operations-reflect.mdx:22`). A persistência exige
`memory:write` e grava dentro da região de escrita do caller, nunca fora
(`samples/doc-agent-memory-learn-operations-reflect.mdx:119`,
`samples/doc-agent-memory-learn-operations-reflect.mdx:121`).

| | Retrieval (`memory.query`) | Reflection (`memory.reflect`) |
|---|---|---|
| Operação | Encontra atributos existentes | Raciocina sobre atributos e produz novos insights (`samples/doc-agent-memory-learn-operations-reflect.mdx:155`) |
| LLM | Só query understanding e tier escalated | Sempre (`samples/doc-agent-memory-learn-operations-reflect.mdx:156`) |
| Saída | Lista ranqueada de fatos | Texto de insight + evidência (`samples/doc-agent-memory-learn-operations-reflect.mdx:157`) |
| Persistir | N/A, é read-only | Opcional (`samples/doc-agent-memory-learn-operations-reflect.mdx:158`) |
| Custo | Baixo-médio | Alto (`samples/doc-agent-memory-learn-operations-reflect.mdx:159`) |

### Forget

Todas as operações de forget exigem o grant `memory:forget`; chaves só de read/write não podem
esquecer (`samples/doc-agent-memory-learn-operations-forget.mdx:11`). O forget semântico descreve
em linguagem natural o que remover, encontra entidades e chunks próximos e os **expira**
(`samples/doc-agent-memory-learn-operations-forget.mdx:15`). Memória expirada:

- Não aparece em `/query`, `/profile`, `/state` ou contexto de chat
  (`samples/doc-agent-memory-learn-operations-forget.mdx:17`).
- Não volta por leitura point-in-time; um query ancorado antes do forget ainda a exclui
  (`samples/doc-agent-memory-learn-operations-forget.mdx:18`).
- Permanece no storage para auditoria
  (`samples/doc-agent-memory-learn-operations-forget.mdx:19`).

`dryRun: true` pontua e conta sem gravar
(`samples/doc-agent-memory-learn-operations-forget.mdx:40`). `purge: true` remove
permanentemente entidades, histórico de fatos, relações e chunks ligados
(`samples/doc-agent-memory-learn-operations-forget.mdx:90`).

| Objetivo | Operação | Apaga do storage? |
|---|---|---|
| Pré-visualizar | `POST /forget` com `dryRun: true` (`samples/doc-agent-memory-learn-operations-forget.mdx:157`) | Não |
| Parar de mencionar | `POST /forget` default ou `DELETE /entities/...` (`samples/doc-agent-memory-learn-operations-forget.mdx:158`) | Não: expira, auditável |
| Erasure de tópicos | `POST /forget` com `purge: true` (`samples/doc-agent-memory-learn-operations-forget.mdx:159`) | Sim |
| Apagar subtree de usuário/time | `POST /scopes/forget` (`samples/doc-agent-memory-learn-operations-forget.mdx:160`) | Sim |

### Profiles

Um profile é uma visão computada sob demanda sobre o store, agregando atributos, preferências e
instruções ativas de uma entidade para injeção direta no system prompt
(`samples/doc-agent-memory-learn-operations-profiles.mdx:9`). Não é um store separado: é montado
das mesmas tabelas de atributos, instruções e conhecimento usadas pelas demais operações, sem lag
de sincronização
(`samples/doc-agent-memory-learn-operations-profiles.mdx:11`).

| Seção | Origem | Volatilidade |
|---|---|---|
| `selfFacts` | Atributos da self entity do caller, qualquer categoria (`samples/doc-agent-memory-learn-operations-profiles.mdx:29`) | Segue a categoria |
| `static` | Identity de outras entidades (`samples/doc-agent-memory-learn-operations-profiles.mdx:30`) | Baixa, sem decay |
| `dynamic` | Context de outras entidades (`samples/doc-agent-memory-learn-operations-profiles.mdx:31`) | Alta, 0.95/dia |
| `preferences` | Knowledge de outras entidades (`samples/doc-agent-memory-learn-operations-profiles.mdx:32`) | Média, 0.995/dia |
| `instructions` | Tabela de instruções (`active = true`) (`samples/doc-agent-memory-learn-operations-profiles.mdx:33`) | Varia |

## Segurança, auditoria e limites

- **Em trânsito:** termine TLS no proxy/load balancer; **em repouso:** configure criptografia no backend SurrealDB e no bucket de objetos; a Agent Memory herda o que esses backends oferecem (`samples/doc-agent-memory-learn-architecture-surface-security-and-models.mdx:47`).
- **Auditoria no grafo:** escritas emitem `decision_trace`, leituras `retrieval_trace`, `/chat` e `/reflect` `response_trace`; juntos registram quem pediu o quê, em qual escopo, com qual chave, e o que foi considerado/retornado (`samples/doc-agent-memory-learn-architecture-surface-security-and-models.mdx:48`).
- **Eventos operacionais** cobrem leituras, operações destrutivas, mudanças de escopo, jobs e tentativas de autorização negadas (`samples/doc-agent-memory-learn-architecture-surface-security-and-models.mdx:49`).
- **Prompt injection** é mitigado no ingest, com scanning em uploads e turnos em lote e sanitização antes de interpolar em prompts de extração/chat/consolidação; a síntese ainda depende do modelo e do system prompt (`samples/doc-agent-memory-learn-architecture-surface-security-and-models.mdx:50`, `samples/doc-agent-memory-learn-architecture-surface-security-and-models.mdx:51`).
- **Limites de lista:** página default 100, máximo 500; `k` default 10 e máximo 50; upload default 4 GiB (`samples/doc-agent-memory-reference-configuration.mdx:164`, `samples/doc-agent-memory-reference-configuration.mdx:165`, `samples/doc-agent-memory-reference-configuration.mdx:166`, `samples/doc-agent-memory-reference-configuration.mdx:167`, `samples/doc-agent-memory-reference-configuration.mdx:168`).

Erros usam códigos HTTP padrão com corpo `{ "message": ... }`
(`samples/doc-agent-memory-reference-errors.mdx:9`, `samples/doc-agent-memory-reference-errors.mdx:13`).
`503` inclui `Retry-After`; espere o maior entre seu backoff e o valor anunciado
(`samples/doc-agent-memory-reference-errors.mdx:161`, `samples/doc-agent-memory-reference-errors.mdx:168`).

## MCP: sete ferramentas

A Agent Memory serve MCP (Streamable HTTP) em `/mcp`, no mesmo host/porta da REST API
(`samples/doc-agent-memory-integrations-mcp-server-install.mdx:9`). A autenticação é
`Authorization: Bearer`, a mesma da REST, e cada chave é presa a um Context
(`samples/doc-agent-memory-integrations-mcp-server-install.mdx:11`).

| Ferramenta | Equivalente REST | Verbo exigido |
|---|---|---|
| `remember` | `POST /api/v1/{ctx}/facts` (`samples/doc-agent-memory-reference-mcp-tools.mdx:69`) | `memory:write` (`samples/doc-agent-memory-reference-mcp-tools.mdx:51`) |
| `recall` | `POST /api/v1/{ctx}/query` (`samples/doc-agent-memory-reference-mcp-tools.mdx:92`) | `memory:read` (`samples/doc-agent-memory-reference-mcp-tools.mdx:77`) |
| `context` | `POST /api/v1/{ctx}/context` (`samples/doc-agent-memory-reference-mcp-tools.mdx:113`) | `memory:read` (`samples/doc-agent-memory-reference-mcp-tools.mdx:100`) |
| `reflect` | `POST /api/v1/{ctx}/reflect` (`samples/doc-agent-memory-reference-mcp-tools.mdx:133`) | `memory:read`; persist também exige write (`samples/doc-agent-memory-reference-mcp-tools.mdx:121`) |
| `forget` | `POST /api/v1/{ctx}/forget` (`samples/doc-agent-memory-reference-mcp-tools.mdx:153`) | `memory:forget` (`samples/doc-agent-memory-reference-mcp-tools.mdx:141`) |
| `upload` | `POST /api/v1/{ctx}/documents` (`samples/doc-agent-memory-reference-mcp-tools.mdx:189`) | `memory:write` (`samples/doc-agent-memory-reference-mcp-tools.mdx:161`) |
| `inspect` | inspeção de records/traces | ver a referência (`samples/doc-agent-memory-integrations-mcp-server-tools-reference.mdx:9`) |

Nomes antigos como `memory_store` e `knowledge_search` foram aposentados
(`samples/doc-agent-memory-integrations-mcp-server-tools-reference.mdx:12`). Argumentos e saídas
MCP usam `snake_case`, enquanto a REST usa `camelCase`
(`samples/doc-agent-memory-integrations-mcp-server-tools-reference.mdx:15`).

Configuração manual mínima (`samples/doc-agent-memory-integrations-mcp-server-install.mdx:30-40`):

```json
{
  "mcpServers": {
    "agent-memory": {
      "url": "https://<your-context-host>/mcp",
      "headers": { "Authorization": "Bearer <your-api-key>" }
    }
  }
}
```

## Tuning e custo

- O cache de resposta vem ligado (`response_cache.enabled=true`), com similaridade mínima 0.92 e janela de frescor de 3600s (`samples/doc-agent-memory-reference-configuration.mdx:126`, `samples/doc-agent-memory-reference-configuration.mdx:127`, `samples/doc-agent-memory-reference-configuration.mdx:128`).
- `models.extraction` é aplicado no worker de documentos; a extração de turnos em `/facts` usa o default da implantação (`samples/doc-agent-memory-reference-configuration.mdx:54`).
- `models.synthesis` é armazenado mas ainda não aplicado: `/chat` e `/reflect` usam o default, e `/chat` aceita `model` por chamada (`samples/doc-agent-memory-reference-configuration.mdx:56`).
- O embedding é fixo na implantação: `gemini-embedding-2` no Cloud, 3072 dimensões; outro valor não é aceito (`samples/doc-agent-memory-reference-configuration.mdx:59`, `samples/doc-agent-memory-reference-configuration.mdx:70`).
- O reconciliador tem piso de confiança 0.7 para auto-supersessão; abaixo disso grava incerteza (`samples/doc-agent-memory-reference-configuration.mdx:114`).

## Tabela de decisão

| Necessidade | Escolha | Por quê |
|---|---|---|
| Guardar chunks e buscar por similaridade | Tabela vetorial própria + índice HNSW (cap. 12) | Menor superfície; você controla schema e filtros |
| Relações e recomendação multi-hop | Grafo nativo no SurrealDB (cap. 05) | Edge records e traversal sem segundo store |
| Misturar documento, grafo e vetor em uma query | SurrealDB direto (cap. 13) | Um engine, uma transação |
| Memória de agente com sessões, fatos, validade e proveniência | Agent Memory | Modelo pronto de duas correntes, reconciliação e traces |
| Assistente de código via MCP | MCP da Agent Memory ou do banco (cap. 15) | Tools padronizadas para o cliente |
| Só reenviar o histórico ao modelo | Nenhum dos acima | Context window é o problema do agente, não da memória durável |

## Modos de falha

| Sintoma | Causa provável | Correção |
|---|---|---|
| Fato antigo continua vencendo | Categoria errada ou supersessão não ocorreu | Ver `memory_category`, histórico e `valid_until` (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:15`) |
| Backfill some após 7 dias | Escrito como `context` com known time antigo | Escrever como `knowledge`/`identity` (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:65`) |
| Leitura do próprio write volta vazia | Grant de leitura no pai, write no filho | Usar `org/acme/*` (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:172`) |
| Resposta cita a própria saída do modelo | O assistente não é extraído como passagem | Não tratar turno de assistant como evidência documental (`samples/doc-agent-memory-learn-sessions-chat-sessions.mdx:33`) |
| Custo alto em perguntas simples | Tier 4 escalou ou `k` grande | Olhar `retrieval_trace`; ajustar piso/pool (`samples/doc-agent-memory-learn-architecture-coherence-retrieval-and-tiers.mdx:53`) |
| Judge bloqueia escrita legítima | Addendum ou `on_error=fail` | Revisar julgamento e override/replay (`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:110`) |
| Forget não apaga de verdade | Default é soft expire | Usar `purge: true` (`samples/doc-agent-memory-learn-operations-forget.mdx:77`) |

## Resumo de Pontos-Chave

- Agent Memory é uma camada de memória/conhecimento em frente ao SurrealDB, não um banco vetorial nem um runtime de agente (`samples/doc-agent-memory-index-welcome-what-is-surrealdb-agent-memory.mdx:9`, `samples/doc-agent-memory-learn-architecture-principles-and-goals.mdx:29`).
- Context é o limite duro de isolamento; scope particiona dados dentro dele (`samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:18`, `samples/doc-agent-memory-learn-mental-model-contexts-and-scope.mdx:12`).
- Authoritative e experiential caem no mesmo grafo; divergência vira incerteza reconciliada (`samples/doc-agent-memory-learn-mental-model-two-layer-architecture.mdx:11`, `samples/doc-agent-memory-learn-mental-model-two-layer-architecture.mdx:19`).
- Três relógios: system, known e valid (`samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:26`, `samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:27`, `samples/doc-agent-memory-learn-architecture-tri-temporal-model.mdx:28`).
- Supersessão, decay e forget são mecanismos separados (`samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:15`, `samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:16`, `samples/doc-agent-memory-learn-mental-model-memory-lifecycle.mdx:17`).
- Hybrid é o default prático; `k` limita a resposta, não o pool interno (`samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:53`, `samples/doc-agent-memory-learn-retrieve-hybrid-search.mdx:13`).
- O judge protege o ingest, mas seu default é desligado (`samples/doc-agent-memory-learn-operations-ingest-judge.mdx:60`).
- Forget default é aposentadoria auditável; `purge` é o apagamento real (`samples/doc-agent-memory-learn-operations-forget.mdx:77`).
- MCP expõe sete tools com Bearer auth e as mesmas regras de grant (`samples/doc-agent-memory-integrations-mcp-server-tools-reference.mdx:9`).
