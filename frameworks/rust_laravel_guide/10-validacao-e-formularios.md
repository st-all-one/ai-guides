# 10 - Validação e Formulários

No `rust-laravel` (`Laravel for Rust`), o corpo é decodificado num struct, as regras rodam na ordem escrita e só então `Valid<T>` chega ao handler. A versão é beta: minors pré-1.0 podem quebrar APIs públicas (`samples/doc-installation.md:18`, `samples/doc-Cargo.toml:218,219,220,221`). O que os samples não provam é marcado como não verificado.

| Contrato | Regra verificada | Evidência |
|---|---|---|
| Ordem | Regras rodam na ordem; `bail` interrompe só o próprio campo | `samples/doc-validation.md:84`, `samples/doc-validation.md:249,251,252,253,254` |
| Autorização | Tipo validado exige `anyone`, `authenticated` ou `authorize`; sem isso não compila | `samples/doc-validation.md:86`, `samples/doc-validation.md:532` |
| Tipagem | `String` aceita texto; `u32` só números cabíveis | `samples/doc-validation.md:88` |
| Handler | `Valid<T>` é o último argumento; `ValidRequest<T>` substitui `Request` se ambos são lidos | `samples/doc-validation.md:93`, `samples/doc-validation.md:114,116,117,119,120,122,124,125,126` |

`samples/doc-validation.md:74,75,76,77,78,79,80,81,82`

| Entrada | Primitivo | Semântica | Evidência |
|---|---|---|---|
| Opcional | `Option<T>` | Texto vazio vira `null`; regras comuns pulam `null` só em campos anuláveis | `samples/doc-validation.md:133,135,136,137,138,139,140,141,142,143,145` |
| Ausente vs. vazio | `Sometimes<T>` | `Missing` pula até `required`; `Present` roda as regras; `Sometimes<Option<T>>` aceita vazio | `samples/doc-validation.md:150,152,154,155,157,158,159,160,161,162,163,164,165,167,168,169,170,171,172,174,176` |
| Enum / ID | `Enum` (nomes Serde) / `Newtype` | `one_of` compara o nome Serde; wrapper herda validação do tipo base | `samples/doc-validation.md:181,183,184,186,187,188,189,190,191,193,194,195,196,197,198,199,201,203,205,206,207,209,210,211,212,213,214,215,216` |
| Normalização | `#[transform(lowercase)]` | Roda no bind; old input preserva o texto original | `samples/doc-validation.md:221,223,224,226,228,229,230,231,232,233,234,235,236,237,238,239,240,242,244` |

| Cliente | Resposta | Evidência |
|---|---|---|
| Browser em `web` | Redirect back; erros e input na sessão, lidos por `error()` / `old()` | `samples/doc-validation.md:261,263`, `samples/doc-validation.md:283` |
| Inertia | Mesmo redirect; `errors` prop preenchida e `<Form>` a expõe | `samples/doc-validation.md:264`, `samples/doc-validation.md:287` |
| JSON / `api` | `422` com `message`, `errors`; chaves aninhadas com ponto | `samples/doc-validation.md:265,266,268` |
| Browser sem sessão | Página de erro `422` | `samples/doc-validation.md:266` |
| Handler custom | `request.validate::<T>()`; `Invalid` → fragmento `with_errors`/`with_input` e `422`; `Failed` → error handler | `samples/doc-validation.md:643`, `samples/doc-validation.md:657,659,660,661,663,664,665,666,667,668,669,670,671,672,673,674,675,677,679,680,681,683` |

| Exibição | Primitivo | Uso | Evidência |
|---|---|---|---|
| Primeira mensagem | `error("title")` | Vazio quando não há erro, serve em `if` | `samples/doc-validation.md:317,319,320,322,323,325,326,327` |
| Repopulação | `old("title", "")` | Segundo argumento é o fallback inicial | `samples/doc-validation.md:317,319,320,322,323` |
| Resumo | `errors` map | `{% for field, messages in errors|items %}` | `samples/doc-validation.md:330,332,333,334,335,336,337,338,339,340,341` |
| Handler | `request.old::<String>("title")` | Caminhos com ponto; `None` se tipo diverso | `samples/doc-validation.md:346`, `samples/doc-requests.md:315,317,318,319,320` |
| Exclusões | Senhas, uploads e `dont_flash` | Nunca entram no old input | `samples/doc-validation.md:348` |

`samples/doc-validation.md:322,323,325,326,327`

| Vários forms | Isolamento | Evidência |
|---|---|---|
| `#[validate(form = "login")]` | Inertia usa `errors.login.email` e `errorBag="login"` | `samples/doc-validation.md:353,355,356,358,359,360,361,362,363,364,365,366,368,370,372,373,375,376,377` |
| MiniJinja | `error("email", form="login")`; `form_errors.login` traz o mapa | `samples/doc-validation.md:400,402,403,404,405,406,408,410,411,412,413,414,415,416,417,418,419` |
| `_form` dinâmico | Nome por item (ex.: `reply-7`) sobrepõe o nome do tipo | `samples/doc-validation.md:440` |
| Erros do handler | `invalid!` herda o escopo; `errors.for_form("register")` redireciona | `samples/doc-validation.md:424,426,427,428,430,431,432,433,434,436,437`, `samples/doc-validation.md:777` |

| Hook | Papel | Evidência |
|---|---|---|
| `authorize` | Roda antes da validação; `false` = `403` sem validar; `abort!(403, "...")` dá mensagem própria | `samples/doc-validation.md:510,512,514,515,516,517,518,519,521,522,523,525,526` |
| `rules` | **Adiciona** com `rules.field(...)`, não substitui; `self.kind` escolhe `url(["https"])` ou `alpha_dash()` | `samples/doc-validation.md:486`, `samples/doc-validation.md:611,613,614,615,617,618,619,620,621,622,623,625,626,627,628,630,631,632,633,634,635,636,637` |
| `request.model("product")` | Regra com registro da URL (`max_value(product.stock)`); missing → `404`; modelo buscado uma vez | `samples/doc-validation.md:582,584,585,586,588,590,591,592,593,594,596,597,598,599,601,602,604,605,606,607,609` |
| Policy | `authorize(PostPolicy::update, route("post"))` usa a resposta da policy | `samples/doc-validation.md:564,566,567,569,570,571,572,573,574,575,577` |
| Escopo | Só o struct raiz implementa `ValidatesRequest`; nested/list usam regras próprias | `samples/doc-validation.md:488,490,491,492,493,494,495,496,498,499,500,501,502,503,504,505` |

| Família | Regras | Evidência |
|---|---|---|
| Texto | `min_length`, `max_length`, `one_of`, `confirmed`, `same`, `alpha_dash`, `digits(4)` | `samples/doc-validation.md:925,926,927,928,929,930,931,932,933,934,935,936,937,938,939,940,941,942,943,944,945,946,947,948,950` |
| Números | `min_value`, `max_value`, `between`, `gt/gte/lt/lte` (outro campo), `decimal(2)`, `multiple_of` | `samples/doc-validation.md:955,956,957,958,959,960,961,962,963,964,965,966,968,970,971,972,973,974,975,976,977,978,980,981` |
| Datas | `date`, `datetime`, `date_format("%d/%m/%Y")`, `after/before`, `today_or_after`; `datetime-local` exige `date_format` | `samples/doc-validation.md:1015,1016,1017,1018,1019,1020,1021,1022,1023,1024,1025,1026,1027,1028,1029,1031,1033,1034,1036,1037,1038,1039,1040,1041,1042,1043,1045,1047,1049,1050,1052,1054,1055,1057,1058,1059,1060,1061,1062,1063,1064,1066,1067` |
| Formatos | `email`, `url("https")`, `uuid(7)`, `ulid`, `ip`, `json`, `regex` | `samples/doc-validation.md:1101,1102,1103,1104,1105,1106,1107,1108,1109,1110,1111,1112,1113,1114,1115,1116,1117` |
| Presença | `required` (0 e `false` passam), `filled`, `present`, `missing`, `prohibited`, `accepted`, `declined` | `samples/doc-validation.md:1167,1168,1169,1170,1171,1172,1173,1174,1175,1177` |
| Arquivos | `image` lê conteúdo e rejeita SVG; `mimes`, `extensions`, `max_kilobytes` | `samples/doc-validation.md:1458,1459,1460,1461,1462,1463,1464,1465,1467,1469` |
| Em código | `Rule::required()`, `Rule::one_of([...])`; builders `unique`/`exists` combinam em tupla | `samples/doc-validation.md:914,915,916,917,918`, `samples/doc-validation.md:1350,1352,1353,1354,1355,1356,1357,1358,1359,1360` |

| Estrutura | Declaração | Chave de erro | Evidência |
|---|---|---|---|
| Condicional | `required_if`, `prohibited_if`, `accepted_if`, `present_if`; campos são `Option` | Nomes Rust, checados em compile time | `samples/doc-validation.md:1476,1478,1479,1480,1481,1482,1483,1484,1485,1486,1487,1488,1490,1491,1492,1493,1494,1495,1496,1497,1498,1499,1500,1501,1502,1503,1504,1505,1506,1508,1510,1512,1513,1514,1515,1516,1517,1519,1520,1521,1522,1523,1524,1525,1526,1528,1530,1531,1532,1533,1534,1535,1536,1537,1539,1541,1542,1543,1544,1545,1546,1547,1548,1549` |
| Objeto / mapa | Struct filha `#[laravel::input]`; `allowed_keys`, `required_keys`, `each(...)` | `shipping.city`, `titles.fr` | `samples/doc-validation.md:1560,1562,1564,1565,1566,1567,1568,1569,1571,1572,1573,1574,1575,1576,1577,1578,1579,1580,1581,1583,1585,1587,1589,1590,1592,1593,1594,1595,1596,1597,1598,1600,1602,1603,1605,1606,1607,1608,1609,1610,1611,1613` |
| Lista | `Vec<Struct>`, `each(...)`, `min_items`, `max_items`, `distinct`, `contains` | `items.2.quantity`, `tags.3` | `samples/doc-validation.md:1618,1620,1621,1623,1624,1625,1626,1627,1628,1629,1631,1632,1633,1634,1635,1636,1637,1638,1640,1642,1643,1644,1645,1646,1647,1648,1649,1651` |
| DB / upload | `each(exists(..))` faz uma query por item → `max_items` + `bail`; `Vec<UploadedFile>` + `LimitUploads` | Por item | `samples/doc-validation.md:1200,1202,1203,1205,1206,1207,1208,1209,1210,1211,1212,1213,1214,1216,1218,1220,1222`, `samples/doc-validation.md:1456,1458,1459,1460,1461,1462,1463,1464,1465,1467,1469,1471` |
| Unicidade | `unique(..., ignore = user)`, `ignore = route("team")`, `filter = ...`; vale a collation da coluna | — | `samples/doc-validation.md:1227,1229,1230,1231,1232,1233,1234,1235,1237,1239,1240,1241,1243,1245,1246,1247,1248,1249,1250,1252,1253,1254,1255,1256,1257,1259,1260,1261,1263,1265,1267,1268,1270,1272,1273,1275,1276,1277,1278,1279,1280,1282,1284,1286,1287,1289,1291,1292,1293,1294,1295,1296,1297,1298,1299,1300,1301,1302,1304,1305,1306,1307,1308,1309,1311,1312,1313,1315` |

| Extensão | Forma | Cuidado | Evidência |
|---|---|---|---|
| Mensagens | `label = "email address"`, `.message("...:attribute...")` | Label não altera a chave do erro | `samples/doc-validation.md:1669,1671,1672,1673,1674,1675,1676,1677,1678,1679,1680,1681,1683,1685` |
| Regra própria | `impl ValidationRule`; `field.value`, `field.get`, `field.input`, `field.reject`; `Rule::custom` | `implicit() -> true` para checar vazios | `samples/doc-validation.md:1736,1738,1739,1741,1743,1744,1745,1746,1747,1748,1749,1750,1752,1753,1754,1755,1756,1757,1759,1761,1763,1764,1765,1766,1768,1770,1771,1772,1773,1775,1777,1778,1779,1780,1782,1784,1785,1786,1787,1788,1790,1792,1793,1795,1796,1797,1798,1799,1801,1803,1804,1805,1806,1808` |
| Async | `async fn validate` consulta DB e propaga `?` | Regras baratas primeiro + `bail`; falha de DB vai ao error handler | `samples/doc-validation.md:1813,1815,1816,1818,1820,1822,1823,1824,1825,1826,1827,1828,1829,1831,1832,1833,1834,1836,1837,1838,1840,1841,1842,1844,1845,1846,1847,1848,1849,1851` |
| Após validação | `invalid!(starts_on => "...")`; `InvalidInput::add` com caminhos dotados | Mesmo redirect/`422` das regras | `samples/doc-validation.md:688,690,692,693,694,695,697,699,700,701,702,703,704,705,706,707,708,710,711,712,713,714,715,716,718,719,720,722,724,725,726,728,730,731,732,733,734,735,736,738,740,742,743,745,747,748,750,751,753,754,755,756,757,758,759,761,762,763,765,767,768,769` |

## Caminho verificado: um formulário completo

Os blocos abaixo são verbatim dos samples e formam o menor caminho documentado da docs para criar posts: registrar as rotas, declarar o struct com regras, validar no handler e exibir o formulário React. Cada bloco é seguido da citação das linhas copiadas; nada aqui é código executado neste dossiê.

`samples/doc-validation.md:51`

```rust
For example, say your application lets users write blog posts. In `src/routes/web.rs`, one route shows the form for a new post, and another stores the post once the user submits the form:
```

`samples/doc-validation.md:53,54,55,56,57,58,59,60,61,62`

```rust
use laravel::prelude::*;

use crate::http::handlers::posts;

pub fn routes(route: &mut Router) {
    route.get("/posts/create", posts::create);
    route.post("/posts", posts::store);
}
```

`samples/doc-validation.md:67`

```rust
Next, in the module that holds your post handlers, describe the form's input as a struct. Mark the struct with `#[laravel::input(fills = Post)]`, which derives `Deserialize` and `Validate` for it and lets you save it to a `Post`. Then put each field's rules in a `#[validate(...)]` attribute:
```

`samples/doc-validation.md:69,70,71,72,73,74,75,76,77,78,79,80,81,82`

```rust
use laravel::prelude::*;

use crate::models::Post;

#[laravel::input(fills = Post)]
#[validate(anyone)]
pub struct StorePost {
    #[validate(required, max_length(255), unique(Post::title))]
    title: String,
    #[validate(required)]
    body: String,
}
```

`samples/doc-validation.md:93`

```rust
Now take a `Valid<T>` argument in your `store` handler. It must be the handler's last argument, because it reads the request's body:
```

`samples/doc-validation.md:95,96,97,98,99,100,101,102,103,104,105,106`

```rust
use laravel::model::create;
use laravel::prelude::*;

use crate::models::Post;

pub async fn store(Valid(form): Valid<StorePost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..form }).await?;

    Ok(redirect!(show, post.id))
}
```

`samples/doc-inertia.md:454`

```tsx
For most forms, Inertia's `<Form>` component works like a standard HTML `<form>` while exposing `errors`, `processing`, and other state through a render prop:
```

`samples/doc-inertia.md:456,457,458,459,460,461,462,463,464,465,466,467,468,469,470,471,472,473,474,475,476,477,478,479,480,481,482`

```tsx
import { Form } from "@inertiajs/react";

export default function CreatePost() {
    return (
        <Form action="/posts" method="post">
            {({ errors, processing }) => (
                <>
                    <div>
                        <input type="text" name="title" placeholder="Title" />
                        {errors.title && <p>{errors.title}</p>}
                    </div>

                    <div>
                        <textarea name="body" placeholder="Write your post..." />
                        {errors.body && <p>{errors.body}</p>}
                    </div>

                    <button type="submit" disabled={processing}>
                        {processing ? "Publishing..." : "Publish"}
                    </button>
                </>
            )}
        </Form>
    );
}
```

O exemplo ilustra o contrato, não a acessibilidade: `placeholder` não é rótulo, os erros não são ligados por `aria-describedby`, `aria-invalid` não é sincronizado e o foco não é movido após falha. A tabela de decisão abaixo e `11-templates-e-ui.md` registram essas lacunas; o `<Form>` da docs aceita `errorBag` e `useForm` cobre estado programático (`samples/doc-inertia.md:456`, `samples/doc-inertia.md:484`).

### Decisão: estado do formulário → primitivo → regra moderna

| Estado | Primitivo rust-laravel | Regra moderna exigida | Origem da regra | Veredito |
|---|---|---|---|---|
| Obrigatório vazio | `required` + redirect (`samples/doc-validation.md:1169`, `samples/doc-validation.md:261`) | Required visível + `required` | `modern-web-guidance:forms` | Servidor cobre; label/atributo não verificados no framework |
| Erro junto ao campo | `error`, `old` (`samples/doc-validation.md:322,323,325,326,327`) | `<label for>` ligado ao `id`; mensagem via `aria-describedby` | `modern-web-guidance:forms` | O sample traz `for`/`id` (`samples/doc-validation.md:305,306,307`), mas não `aria-describedby` |
| Estado anunciado | `class="invalid"` condicional (`samples/doc-templates.md:630,631,632,633,634,636,637,638`) | `aria-invalid` sincronizado com `:user-invalid`, limpo ao resolver | `modern-web-guidance:accessible-error-announcement` | **Não implementado**: precisa de ponte JS; não referenciar erro oculto desde o load |
| Erro ao digitar | Só no submit (`samples/doc-validation.md:643`) | `blur`/submit; limpar no `input` | `modern-web-guidance:validate-input-after-interaction` | Timing não verificado; `:invalid` puro é inadequado |
| Foco pós-falha | Fragmento `422` com mensagens (`samples/doc-validation.md:657,659,660,661,663,664,665,666,667,668,669,670,671,672`) | Foco no primeiro inválido ou resumo | `modern-web-guidance:forms` | Sem helper de foco nos samples; resumo existe em `errors|items` |
| Atributos de campo | `attributes(attrs).merge({"aria-label": label}, ...)` (`samples/doc-templates.md:457`) | `autocomplete`, `inputmode`, instruções persistentes; placeholder não é rótulo | `modern-web-guidance:forms` | Passagem de atributos provada; valores semânticos são do autor |
| Botão de envio | `disabled={processing}` (`samples/doc-inertia.md:474`) | Não desabilitar para bloquear validação; desabilitar após submit válido | `modern-web-guidance:forms` | Uso encontrado é pós-submit, portanto compatível |
| Código de 6 dígitos | `Vec<T>` modela listas (`samples/doc-validation.md:1618,1620,1621,1623,1624,1625,1626,1627,1628,1629,1631,1632,1633,1634,1635,1636,1637,1638,1640`) | Um valor não deve virar vários inputs com auto-advance | `modern-web-guidance:forms` | Use `String` + `digits(6)` (`samples/doc-validation.md:945`) e `inputmode` no cliente |
| Forms repetidos / API | `form = "login"`, `_form`, `422`+`errors` (`samples/doc-validation.md:353,355,356,358,359,360,361,362,363,364,365,366,368,370,372,373,375,376,377,378,379,380,381,382,383,384,385,386,388,389,390,391,392,393,394,395,396,398,400,402,403,404,405,406,408,410,411,412,413,414,415,416,417,418,419,420,422,424,426,427,428,430,431,432,433,434,436,437,438,440`, `samples/doc-validation.md:265`) | Transporte e escopo, não comportamento visual | `samples/doc-validation.md:370` | Coberto nativamente |

### Modern Web Guidance

- `forms`: "DO move focus to the first invalid field (or an error summary) when a form submission fails validation"; "do not rely on `placeholder` alone". Critério de auditoria; nenhum comportamento JS creditado ao framework.
- `accessible-error-announcement`: "Native `:user-invalid` does not automatically sync with ARIA attributes." Ponte marcada como não implementada.
- `validate-input-after-interaction`: "Validate on `blur` (if edited) ... reset error states on `input` as soon as the user fixes the value". Sample prova apenas validação no submit.

|---|---|---|
| API | `.assert_status(422).assert_invalid(&["title"]).assert_invalid_messages(&[("title", "required")]).assert_valid(&["body"])` | `samples/doc-validation.md:1861,1862,1863,1864,1865,1866,1867,1868,1869,1870` |
| Redirect | `.from("/posts/create").form([...]).await.assert_redirect_back_with_errors(&["title"])` | `samples/doc-validation.md:1877,1878,1879,1880,1881,1882,1883` |
| Flash | `.assert_session_has_input("body", "Hello, world.")`; senha nunca flashed | `samples/doc-validation.md:1883`, `samples/doc-testing.md:389,391,392,394,395,396,397,398,399,400,401,402,403,404,406` |
| Helpers | `assert_invalid`, `assert_valid`, `assert_invalid_messages`, `assert_invalid_in` em JSON `422` e sessão | `samples/doc-testing.md:510,511,513,515,516,517,518,519,520,521,523,524,525,526,527,529,530,531,532,533` |

| Teste | Asserção | Evidência |
|---|---|---|
| API | `.assert_status(422).assert_invalid(&["title"]).assert_invalid_messages(&[("title", "required")])` | `samples/doc-validation.md:1861,1862,1863,1864,1865,1866,1867,1868,1869` |
| Redirect | `.from("/posts/create").form([...]).await.assert_redirect_back_with_errors(&["title"])` | `samples/doc-validation.md:1877,1878,1879,1880,1881,1882,1883` |
| Flash | `.assert_session_has_input("body", "Hello, world.")`; senha nunca flashed | `samples/doc-validation.md:1883`, `samples/doc-testing.md:406` |

## Resumo de Pontos-Chave

- `Valid<T>` é o limite de confiança: struct tipado, regras em ordem, autorização obrigatória e `fills` restringindo colunas.
- Caminho mínimo documentado: rotas em `src/routes/web.rs`, `#[laravel::input(fills = Post)]`, `Valid<T>` no handler e `<Form>` em `resources/js/pages`; o bloco React da docs não é acessível sem trabalho do autor (`samples/doc-validation.md:53,61`, `samples/doc-validation.md:74,81`, `samples/doc-validation.md:101,105`, `samples/doc-inertia.md:461,481`).
- `Sometimes<T>` distingue ausente de enviado vazio em PATCH/Inertia; `Option<T>` sozinha não resolve.
- Resposta varia por cliente: redirect com flash em `web`/Inertia, `422` JSON em API, página `422` sem sessão.
- `error()`, `old()`, `errors`, `form_errors` e `request.old::<T>()` cobrem exibição; senhas e uploads nunca voltam.
- `authorize`/`rules`, `unique`/`exists` com `ignore`/`filter`, regras async, `invalid!` e `InvalidInput` cobrem lógica de múltiplos campos.
- Testes devem afirmar status, campos inválidos, mensagens e flash.
- Acessibilidade não é automática: foco, `aria-invalid`, `:user-invalid`, `autocomplete` e timing exigem template/cliente explícitos; v0.3.0 é beta.
