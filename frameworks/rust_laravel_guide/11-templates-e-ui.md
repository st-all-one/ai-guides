# 11 - Templates e UI

As views de `rust-laravel` (`Laravel for Rust`) usam sintaxe Jinja renderizada por MiniJinja: expressões, laços, layouts, macros e helpers próprios. A versão 0.3.0 é beta; minors pré-1.0 podem quebrar APIs (`samples/doc-installation.md:18`). Toda afirmação abaixo é ponto-verificada nos samples; o que não aparece neles é não verificado.

| Fundamento | Regra verificada | Evidência |
|---|---|---|
| Motor | Jinja via MiniJinja; nomes de view = caminho em `resources/views` sem `.html` | `samples/doc-templates.md:40`, `samples/doc-views.md:53` |
| Dados | `view("welcome", data! { name => "Samantha" })`; `data!` aceita variável local ou par `chave => valor` | `samples/doc-templates.md:48`, `samples/doc-views.md:102,104,105,106,108,110,111,113` |
| Escopo | Conflito de nomes: dados diretos de `view(..)` > dados da request > dados globais | `samples/doc-views.md:170` |
| Variáveis ausentes | Referenciar variável não passada falha; `is defined` e `default(..)` são as saídas | `samples/doc-templates.md:81,83,84,85,86,87,88,89,91,93,95,96,97` |
| Fragilidade | Nomes de handler em templates não são checados pelo compilador Rust; renomear quebra a view | `samples/doc-templates.md:581,582` |

`samples/doc-templates.md:48,50,51,52`
```html
<h1>Hello, {{ name }}</h1>

| Superfície | Escape/XSS | Evidência |
|---|---|---|
| `{{ valor }}` | HTML-escaped automaticamente; `<script>` vira texto; `None` não imprime; booleanos viram `true`/`false` (ex.: `aria-expanded`) | `samples/doc-templates.md:65` |
| `{{ html|safe }}` | Confia no markup: XSS se o valor vier do usuário | `samples/doc-templates.md:67,69,70,71,73,74` |
| `with_html("body", Html::raw(..))` | Caminho do handler para HTML confiável; aviso explícito contra entrada não saneada | `samples/doc-views.md:175,177,178,179,181,183,184,186,187,188,190,192,193` |
| Listas/mapas | Representação de depuração; use `join` para texto legível | `samples/doc-templates.md:76` |
| `<script>` / atributo | `js` serializa com segurança; **nunca** `tojson` em atributo entre aspas duplas | `samples/doc-templates.md:102,104,105,107,108,109,110,112,113` |
| `{% raw %}` | Preserva sintaxe `{{ }}` de frameworks cliente | `samples/doc-templates.md:118,120,121,122,123,124` |
| Comentário | `{# .. #}` não aparece no HTML final | `samples/doc-templates.md:129,131,132,133` |

| Estrutura | Primitivo | Uso típico | Evidência |
|---|---|---|---|---|
| Layout | `{% block %}` + `{% extends %}` | `title`, `sidebar`, `content` substituíveis; `super()` preserva o padrão; layouts podem estender layouts | `samples/doc-templates.md:308,310,311,313,314,315,316,317,318,319,320,321,322,323,325,326,327,328,330,332,333,335,337,339,340,341,342,343,344,345,346,348,350,351,352,354,355,356,358` |
| Include | `{% include %}` | Herda variáveis; `with` escopa extras; `ignore missing` evita erro | `samples/doc-templates.md:363,365,366,367,369,371,372,373,374,375,377` |
| Macro | `{% macro %}`, `{% import %}`, `{% call %}` | Botões/cards com argumentos, defaults e `caller()` | `samples/doc-templates.md:382,384,385,387,388,389,391,392,393,394,395,396,397,399,401,402,404,406,407,408,409,411` |
| Atributos | `attributes(attrs).merge(..)` | `class`/`style` mesclados, demais atributos substituídos; `true` gera atributo nu, `false`/`none` omitem | `samples/doc-templates.md:416,418,420,421,423,424,425,426,427,428,429,430,431,432,433,434,436,437,439,440,441,442,443,444,445,446,447,449,450,451,452,453,455` |
| A11y em macro | `.merge({"aria-label": label}, class="icon")` | Necessário porque `aria-label` não é identificador válido | `samples/doc-templates.md:457`, `samples/doc-templates.md:469` |
| Fragmento | `.fragment("results")` / `.fragment_if(..)` | Renderiza só um bloco para swaps parciais | `samples/doc-views.md:221,223,224,225,227,229,230,231,232,233,234,236,237,239,240,241,243,245,246,247,249,251,252,253,255` |
| Restrição da API | `only`, `except`, `has`, `get` em `attributes` | Controle fino do que é repassado ao DOM | `samples/doc-templates.md:459,460,461,462,463` |

| Helper | Saída | Evidência |
|---|---|---|
| `vite("resources/css/app.css")` | Tags de dev server ou build; entrada precisa estar em `input` do `vite.config.ts`; `vite_react_refresh()` vem antes em React | `samples/doc-templates.md:483,485,486,487,488,489,491` |
| `url("/sobre")` | URL absoluta do app | `samples/doc-templates.md:556,558,559` |
| `route("posts::show", post)` | URL nomeada pelo handler; sufixos do caminho bastam; ambíguos falham com erro | `samples/doc-templates.md:562,564,565,566,568,570,571,572,573,574,575,577` |
| `head()` | Título, descrição, canonical etc., customizados por `head::merge` no handler | `samples/doc-templates.md:587,589,590,591,592,593,594,596` |
| `csrf_field()` | `<input type="hidden" name="_token">`; obrigatório em POST do grupo `web` | `samples/doc-templates.md:601,603,604,605,607,608,609`, `samples/doc-csrf.md:50,52,53,54,56` |
| `csrf_token()` | Token cru para `meta` e header `X-CSRF-TOKEN`; token muda no login/logout | `samples/doc-templates.md:611`, `samples/doc-csrf.md:63,65,67,68,69,71,73,74,75,76,77,78` |
| `session("status")` | Valor flash ou `none`; exige sessão (`web`) | `samples/doc-templates.md:648,650,651,652,653,654,656` |
| `vendor_asset("inspire", "inspire.css")` | Asset de pacote | `samples/doc-templates.md:579` |

| Segurança de assets | Mecanismo | Evidência |
|---|---|---|
| CSP nonce | Middleware gera `random(32)`, `view::use_csp_nonce(&nonce)` e repete o nonce no header `Content-Security-Policy` | `samples/doc-templates.md:498,500,501,502,504,505,506,508,510,512,513,514,515,516,517` |
| Cobertura do nonce | `<script>`/`<link>` de `vite` e `vite_react_refresh`, mais páginas de erro embutidas, recebem `nonce` | `samples/doc-templates.md:519` |
| Inline do autor | `<script nonce="{{ csp_nonce() }}">`; no handler/middleware `view::csp_nonce() -> Option<String>` | `samples/doc-templates.md:522,523,524,525,527` |
| SRI | Plugin `vite-plugin-manifest-sri` adiciona hashes ao manifest; tags `vite(..)` passam a ter `integrity` após build | `samples/doc-templates.md:532,534,535,536,538,540,541,543,544,545,546,547,548,549,551` |
| Limite | Em dev, `integrity` é omitido porque os arquivos mudam; SRI não verificado para assets fora de `vite` | `samples/doc-templates.md:551` |

| Expressão / filtro | Forma | Evidência |
|---|---|---|
| Operadores | `+ - * / %`, `//`, `**`, comparação, `and/or/not`, `in`, `~`, ternário, `is`, `|` | `samples/doc-templates.md:163,164,165,166,167,168,169,170,171,172,173` |
| Acesso | `user.name`, `user["first-name"]`, `orders[-1].number`, fatias `items[1:3]` | `samples/doc-templates.md:150,152,153,154,155,156,157,158` |
| Controle | `if/elif/else`, `is defined`, `is none`, `for/else`, `items`, `if` inline, `break`, `continue` | `samples/doc-templates.md:181,183,184,185,186,187,188,189,190,191,193,195,196,198,200,201,202,203,204,206,208,209,210,211,212,213,214,215,216,217,218,219,221,222,224,226,227,228,229,230,231,232,233,234,236,238,239,240,241,242,244,246,247,248,250,251,252` |
| Loop | `loop.index`, `revindex`, `first/last`, `length`, `previtem`, `cycle`, `changed` | `samples/doc-templates.md:257,259,260,261,262,263,264,265,266,267,268` |
| Estado | `set`, bloco `set..endset`, `with`, `namespace` para acumular dentro de laços | `samples/doc-templates.md:273,275,276,277,279,281,282,283,285,287,288,289,290,291,293,295,296,298,299,300,302,303` |
| Filtros comuns | `upper/lower/title`, `trim`, `replace`, `urlencode`, `length`, `join`, `sort`, `map`, `selectattr`, `groupby`, `round`, `default`, `safe`, `escape`, `js`, `tojson`, `pprint` | `samples/doc-templates.md:674,675,676,677,678,679,680,681,682,684,685,686,687,688,689,690,691,692,693,694,695,697,698,699,700,701,703,704,705,706,707,709,711,712,713,714,716,717,718,719,720,721,722,723` |
| Datas | `date(format)` em UTC ou `tz=`, `for_humans`, `compact_for_humans` | `samples/doc-templates.md:703,704,705,706,707,709` |
| Extensão | `with_views` + `views.minijinja(|env| env.add_filter(..).add_function(..))`; `laravel::view::minijinja` reexportado | `samples/doc-templates.md:728,730,731,733,734,735,736,737,738,740,741,742,743,745,746,747,749` |
| Debug | `{{ debug() }}` lista variáveis em escopo; erros em debug mode apontam arquivo/linha | `samples/doc-templates.md:779,781,783,784,785` |
| Whitespace | `{%-`/`-%}` remove espaços laterais | `samples/doc-templates.md:766,768,769,770,771,772,773,774` |

### Decisão: estado do UI → primitivo → regra moderna

| Estado | Primitivo rust-laravel | Regra moderna | Origem da regra | Veredito |
|---|---|---|---|---|
| Texto do usuário na página | `{{ valor }}` com escape automático (`samples/doc-templates.md:65`) | Texto seguro por padrão; escape contextual | `modern-web-guidance:forms` | Coberto pelo engine; HTML confiável só via `safe`/`with_html` |
| HTML rico vindo de Markdown | `Html::raw` + `with_html` (`samples/doc-views.md:175,177,178,179,181,183,184,186`) | Sanitizar antes de marcar como seguro | `samples/doc-templates.md:193` | Aviso de XSS explícito no sample; sanitizador não é fornecido pelo helper |
| Rótulo do campo | Macros `button`/`card` e `attributes(attrs)` (`samples/doc-templates.md:387,388,389,391,392,393,394,395,396,397,399,401,402,404,406,407,408,409,411,413,414,416,418,420,421,423,424,425,426,427,428,429,430,431,432,433,434,436,437,439,440,441,442,443,444,445,446,447,449,450,451,452,453,455`) | `<label for>` ligado ao `id` do controle | `modern-web-guidance:forms` | Atributos arbitrários passam; o sample não gera `<label>` automaticamente |
| Erro junto ao campo | `error("email")`, `class="invalid"` (`samples/doc-templates.md:627,629,630,631,632,633,634,636,637,638`) | `aria-describedby` liga o input à mensagem; erro não deve ser anunciado antes da interação | `modern-web-guidance:accessible-error-announcement` | **Não implementado pelo framework**: mantenha `data-error` + ponte JS; não coloque o id no markup desde o load |
| Estado inválido visual | `class` condicional no template (`samples/doc-templates.md:633`) | `:user-invalid` para estilo; `aria-invalid` sincronizado, não `:invalid` puro | `modern-web-guidance:accessible-error-announcement` | Engine só entrega a classe; CSS/JS são responsabilidade da view |
| Digitação/prematuridade | Renderização server-side; `old`/`error` (`samples/doc-templates.md:625,627,629,630,631,632,633,634,636,637,638,639,641,643`) | Validar no `blur`/submit, limpar no `input` quando resolvido | `modern-web-guidance:validate-input-after-interaction` | Timing não verificado nos samples; não atribuir ao framework |
| Dica de formato | Qualquer markup no template; `attributes(attrs)` aceita `autocomplete`/`inputmode` | Instrução persistente visível; placeholder nunca é rótulo único; `autocomplete` e `inputmode` corretos | `modern-web-guidance:forms` | Suporte de atributo provado, valores semânticos ficam com o autor |
| Foco no erro | Resumo via `errors|items` (`samples/doc-templates.md:643`) | Foco no primeiro inválido ou resumo após submit falho | `modern-web-guidance:forms` | Sem helper de foco documentado |
| Botão de envio | Macro `button` aceita `type="submit"` (`samples/doc-templates.md:387,388,389`) | `type="button"` explícito em botões secundários; desabilitar após submit válido, não para bloquear validação | `modern-web-guidance:forms` | Macro apenas repassa o tipo; estado `processing` é do Inertia (`samples/doc-inertia.md:474`) |
| Dados em `<script>` | Filtro `js` (`samples/doc-templates.md:102,104,105,107,108,109,110`) | Serialização segura dentro de script e atributo cotado | `samples/doc-templates.md:113` | Coberto; `tojson` em aspas duplas é armadilha documentada |
| Scripts externos | `vite` + SRI/CSP nonce (`samples/doc-templates.md:519,521,522,523,524,525,527,529,530,532,534,535,536,538,540,541,543,544,545,546,547,548,549,551`) | Nonce por requisição; integridade do build | `samples/doc-templates.md:498,500,501,502,504,505,506,508,510,512,513,514,515,516,517,519,521,522,523,524,525,527,529,530,532,534,535,536,538,540,541,543,544,545,546,547,548,549,551` | Coberto nativamente com configuração explícita |

### Modern Web Guidance

- `forms`: "DO use visible labels and keep critical format instructions ... do not rely on `placeholder` alone"; "DO explicitly set `type=\"button\"` on secondary or helper buttons". Usado para separar o que o engine entrega do que o template deve escrever.
- `accessible-error-announcement`: "Set `aria-invalid=\"false\"` until `:user-invalid` matches, rather than leaving it unset." Nenhum helper de ARIA foi encontrado nos samples; registrado como lacuna, não como feature.
- `validate-input-after-interaction`: "Avoid premature errors on page load or while the user is typing." Nada nos samples implementa esse temporização; apenas o framework server-side foi verificado.

| Teste | Asserção | Evidência |
|---|---|---|
| HTML renderizado | `assert_see(text)`, `assert_dont_see`, `assert_see_html(markup)` — casa texto cru e escapado | `samples/doc-testing.md:504,505,506,507,508` |
| View e dados | `assert_view_is("users.index")`, `assert_view_has("users.0.name", "Taylor")` | `samples/doc-testing.md:697,698,700,701,702,703,705` |
| Head | `assert_head().title(..).meta("og:title", ..).missing("robots")` | `samples/doc-testing.md:712,714,715,716,717,718,719,720` |
| Inertia | `assert_inertia()` depois inspeciona componente e props | `samples/doc-testing.md:673,675,676,677,678` |
| Rotas em template | Renderizar a view em teste detecta handler renomeado | `samples/doc-templates.md:581,582` |

## Resumo de Pontos-Chave

- MiniJinja escapa `{{ }}` por padrão; `safe`, `with_html`/`Html::raw` e `tojson` em atributo duplo são os pontos de risco XSS documentados.
- Layouts (`extends`/`block`), `include`, macros e `attributes(attrs).merge(..)` formam o sistema de componentes; `aria-label` exige forma de mapa.
- Helpers `vite`, `url`, `route`, `head`, `csrf_field`, `csrf_token`, `session`, `old` e `error` cobrem assets, navegação, metadata, segurança e repopulação.
- CSP nonce por requisição e SRI via `vite-plugin-manifest-sri` são configuráveis; em dev o `integrity` é omitido.
- `data!`, `is defined`, `default`, filtros, `debug()` e whitespace control completam o ciclo de renderização e diagnóstico.
- Testes de HTML, view, head e Inertia dão evidência mecânica; nomes de handler em string precisam desses testes.
- WCAG/foco/ARIA/timing não são automáticos: `modern-web-guidance` entra como coluna de origem das regras e como lacuna explícita em v0.3.0.
