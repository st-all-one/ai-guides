# 06 - Validação em runtime

React não valida props de componente em runtime. Não há schema, não há coerção de tipo, não há
verificação de formato — o que existe é um conjunto de avisos de desenvolvimento sobre o que o
**renderer** consegue entender (`key`, atributo desconhecido, HTML inseguro). Validação de verdade
pertence à borda de dados, e o JSX só consome o resultado já tipado.

## O que React realmente verifica

| id | Verificação | Onde | Produção |
|---|---|---|---|
| V01 | `key` ausente em lista | reconciler, dev | não |
| V02 | `key` espalhada em props | `jsxDEV` | não |
| V03 | atributo DOM desconhecido | reconciler DOM, dev | não |
| V04 | `children` + `contentEditable` | dev | não |
| V05 | HTML em `dangerouslySetInnerHTML` | nenhuma (só o aviso do tipo) | não |
| V06 | texto servidor ≠ cliente | `hydrateRoot`, dev | não |

Nenhuma delas valida o **tipo** de uma prop: `<Age value={"42"} />` com `value: number` é erro de
TypeScript ou nada. Os avisos V01–V03 só existem em desenvolvimento e desaparecem em produção — não
são um mecanismo de validação. Por isso a regra: se o dado vem de fora do processo (rede, disco, URL, storage),
ele é `unknown` até um schema provar o contrário.

## Fronteiras e o que validar em cada uma

| Fronteira | Entrada | Ferramenta | Falha |
|---|---|---|---|
| HTTP/loader | JSON, query, headers | schema (Zod/Valibot/ArkType) | `Result` de erro, não throw em render |
| Server Function | argumentos do cliente | schema + autorização | erro tipado para o boundary |
| `localStorage`/`sessionStorage` | string | `JSON.parse` + schema + versão | descartar e recomeçar |
| env | `process.env` | schema no boot | falhar o processo cedo |
| URL params | string | schema por rota | 404/redirect |
| formulário | `FormData` | schema antes de mutar | erro por campo |
| persistência | registro salvo | schema com `version` | migrar ou descartar |

A documentação de Server Functions é explícita: argumentos são “fully client-controlled” e precisam
de validação e autorização antes de qualquer mutação (`docs/reference__rsc__use-server.md:50-54`).

## Schema na borda, tipo no componente

derived: exemplo escrito para este capítulo (não copiado de fonte)
```tsx
// boundary.ts — o único lugar que aceita unknown
import { z } from "zod";

const Note = z.object({
  id: z.string().uuid(),
  title: z.string().min(1).max(200),
  updatedAt: z.coerce.date(),
});
export type Note = z.infer<typeof Note>;

export function parseNotes(input: unknown): { ok: true; value: Note[] } | { ok: false; error: string } {
  const parsed = z.array(Note).safeParse(input);
  return parsed.success ? { ok: true, value: parsed.data } : { ok: false, error: parsed.error.message };
}
```

derived: exemplo escrito para este capítulo (não copiado de fonte)
```tsx
// NoteList.tsx — já tipado, sem validação em render
function NoteList({ notes }: { notes: readonly Note[] }) {
  return (
    <ul>
      {notes.map((n) => (
        <li key={n.id}>
          <strong>{n.title}</strong> <time dateTime={n.updatedAt.toISOString()} />
        </li>
      ))}
    </ul>
  );
}
```

O tipo `Note` nunca é revalidado no componente. Se o dado está em memória como `Note`, o contrato já
foi cumprido na borda.

## Guard e default seguro

Um type guard estreita `unknown` sem schema completo quando o formato é trivial; para o resto, schema.
Prop opcional sempre recebe `default` no destructuring, nunca `undefined` implícito renderizando.

## Teste de schema e limite de tamanho

Schema é contrato: teste com payload válido, inválido e hostil. Antes de `parse`, limite o tamanho da
entrada — um JSON de 50 MB não deve chegar ao validador.

## Falha tipada, não exceção em render

| Padrão | Quando | Como chega ao JSX |
|---|---|---|
| `Result`/union | erro esperado de dados | `switch` no componente |
| Error Boundary | árvore não pode continuar | fallback + root callback |
| `useActionState` | ação de formulário | estado `{error, pending}` |
| throw tipado | invariante violada | boundary captura |

Lançar durante render é legítimo só para invariante que impede a árvore de existir; erro de dados é
estado, não exceção (cap. 09 detalha o roteamento).

## Avisos que você deve deixar visíveis

| Aviso | O que significa | Ação |
|---|---|---|
| atributo desconhecido com sugestão | prop DOM escrita errada | corrigir nome (`classname` → `className`) |
| `contentEditable` + children | React não consegue reconciliar | gerenciar conteúdo manualmente |
| `suppressHydrationWarning` | divergência inevitável | um elemento, um nível, justificado |
| `suppressContentEditableWarning` | editor que controla o DOM | só em biblioteca de editor |

Não silencie com comentário: cada aviso desses indica um defeito reproduzível. O hook de hidratação
mostra o diff servidor/cliente justamente para você eliminar a fonte de não-determinismo
(`docs/reference__react-dom__client__hydrateRoot.md:57-58`).

## Limites

- Validar schema em cada render de cada componente é caro e não previne nada que o typecheck já não
  tenha pego.
- Um `zod.parse` em componente não protege contra dado já tipado errado por cast — o cast é o bug.
- Sanitização de HTML é uma política separada (cap. 11), não um schema.

## Sources

- https://react.dev/learn/passing-props-to-a-component
- https://react.dev/reference/react-dom/components/common
- https://react.dev/reference/react-dom/client/hydrateRoot
- https://react.dev/reference/rsc/use-server
- https://react.dev/reference/react/useActionState
- https://react.dev/learn/typescript
