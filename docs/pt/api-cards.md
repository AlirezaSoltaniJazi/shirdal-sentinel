# Cartões de API

Faz parte da [documentação do Sentinel em português](README.md).

Um cartão de API chama o servidor por trás do app e verifica o que ele
responde. Nenhum navegador abre e nenhuma IA é usada: cada passo é escrito por
inteiro, e um cartão de dez requisições roda em bem menos de um segundo.

```yaml
name: Orders
platform: api
start_url: https://shop.example        # a path in a step is added to this
secrets: {password: SHOP_PASSWORD}
variables: {email: SHOP_EMAIL}
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: assert
  text: the answer names the account
  options: {check: body, name: user.name, expected: Ada Lovelace}
- type: request
  text: POST /api/orders
  options:
    headers: {Authorization: 'Bearer {{token}}'}
    body: {record_id: 2, quantity: 1}
    status: 201
    save: {order: body.id}
- type: request
  text: GET /api/orders/{{order}}
  options:
    headers: {Authorization: 'Bearer {{token}}'}
- type: assert
  text: it is the order that was placed
  options: {check: body, name: record, expected: The Black Box}
```

No app web, escolha **API** na página Cartões e pressione **Novo cartão**. Os
**Detalhes** de um passo têm um formulário para tudo isso, e as mesmas opções
em YAML embaixo. As configurações de um cartão de API não têm nada sobre um
navegador: nem janela, sessão, dispositivo ou varreduras de páginas. Elas
aparecem quando um passo do cartão roda num navegador.

## Um passo de requisição

O texto do passo pode dizer o método e o endereço: `GET /api/records`. As
opções dizem o resto, e valem mais que o texto.

| Opção | O que é |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` ou `OPTIONS`, e um endereço inteiro ou um caminho que começa com `/` |
| `headers` | Cabeçalhos da requisição, nome e valor |
| `query` | Parâmetros de consulta: valores adicionados ao endereço depois de `?`, como `{genre: Jazz, q: kind of}`. Um valor toma o lugar de um com o mesmo nome escrito no endereço, e um espaço ou um acento é escrito como um endereço precisa |
| `body` | Um mapa ou uma lista é enviado como JSON. Um texto é enviado como está escrito |
| `form` | Enviado como um formulário preenchido, no lugar de um corpo |
| `status` | O status que a resposta precisa ter: `200`, um grupo como `2xx`, vários (`200, 201`) ou `any`. Sem ele, todo status abaixo de 400 passa |
| `save` | Valores guardados da resposta: um nome, e o lugar onde está o seu valor |
| `redirects: false` | Um redirecionamento é a resposta, e não é seguido |

Uma sessão dura um cartão e guarda os cookies entre as suas requisições, como
faria um cliente da API. Quanto tempo uma requisição espera pela resposta é a
espera explícita do passo, ou o tempo do cartão e do projeto.

Um valor num corpo JSON que precisa ser um número, e vem de um marcador, é
escrito como texto: `body: '{"quantity": {{amount}}}'`. Num mapa,
`quantity: '{{amount}}'` envia o texto `"5"`.

## Verificações de uma resposta

Um passo de verificação com uma destas verificações olha a resposta da
requisição anterior:

| `check` | O que compara | Compara por padrão |
|---|---|---|
| `status` | O código de status. `expected` pode ser `200`, `2xx` ou `200, 201` | exatamente |
| `header` | O cabeçalho chamado `name` | contém |
| `body` | O corpo inteiro, ou com `name` um campo de um corpo JSON | contém; um campo exatamente |
| `schema` | O schema de um corpo JSON, ou com `name` de um campo dele: precisa caber no JSON Schema em `schema` | cabe ou não |
| `time` | Quanto tempo a resposta levou, em milissegundos | no máximo |
| `size` | Quantos bytes o corpo tem | no máximo |

`name` é o lugar de um campo: `user.name`, `items[0].id`, `items[-1].id` para
o último item, `items.length` para o número de itens de uma lista e
`title.length` para o número de caracteres de um texto. `match`, `negate`,
`skip_rest` e uma verificação branda funcionam como numa verificação de
página. Sem `expected`, um cabeçalho ou um campo só precisa estar lá. Os
valores são comparados exatamente, maiúsculas incluídas, a menos que o passo
diga `ignore_case: true`.

Uma verificação de schema recebe um [JSON Schema](https://json-schema.org).
Ele diz quais campos precisam estar lá e de que tipo, e uma execução nomeia
cada lugar onde a resposta difere:

```yaml
- type: assert
  text: every record has the shape of a record
  options:
    check: schema
    name: records            # leave out for the whole body
    schema:
      type: array
      items:
        type: object
        required: [id, title, in_stock]
        properties:
          id: {type: integer, minimum: 1}
          title: {type: string, minLength: 1}
          in_stock: {type: boolean}
```

```
Expected body records fits the schema, but got: [2].in_stock: 'yes' is not
of type 'boolean'; [4]: 'title' is a required property
```

## Guardar um valor para os passos seguintes

`save` guarda valores de uma resposta sob um nome, e cada passo seguinte do
cartão usa um como `{{name}}`, numa requisição, numa verificação ou num passo
no navegador.

| Lugar | O que contém |
|---|---|
| `body.token`, `body.items[0].id` | Um campo de um corpo JSON |
| `body` | O corpo inteiro |
| `header.Location` | Um cabeçalho |
| `cookie.session` | Um cookie que o servidor definiu |
| `status`, `time`, `size`, `url` | O código de status, os milissegundos, os bytes do corpo, o endereço que respondeu |

Uma requisição cujo valor não está lá falha, e diz qual. Cada linha de dados
começa sem nada guardado. `sentinel check` relata um valor usado antes do
passo que o guarda.

## O que um relatório mostra de uma requisição

A página da execução mostra cada requisição com a sua resposta: cabeçalhos e
corpo dos dois lados. Uma requisição que falhou também é impressa no terminal.
Os segredos são mostrados como `••••••`:

- os próprios segredos do cartão, como em todo lugar;
- um valor guardado cujo nome diz que é um segredo, como `token` ou
  `api_key`;
- os cabeçalhos `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` e
  parecidos;
- num corpo JSON, um campo com nome de senha, e um campo com nome de token,
  chave ou segredo cujo valor tem 16 caracteres ou mais.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## Um cartão na API e no navegador

Uma requisição, e uma verificação da sua resposta, rodam na API em qualquer
cartão. Então um cartão web pode entrar pela API, passar o token ao navegador
e seguir nas páginas, e mais tarde mudar algo pela API e verificar que a
página mostra isso:

```yaml
name: Token, then the page
start_url: https://shop.example
steps:
- type: request
  text: POST /api/login
  options:
    body: {email: '{{email}}', password: '{{password}}'}
    save: {token: body.token}
- type: action
  text: hand the token to the browser
  options: {verb: set_storage, value: 'shop_token={{token}}'}
- type: navigate
  text: open /account
- type: assert
  text: the page knows who is signed in
```

Estas ações passam um valor ao navegador. Não precisam de elemento nem de IA,
e estão na lista de ações prontas:

| Opções | O que faz |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Dá um cookie ao site |
| `verb: set_storage`, `value: token={{token}}` | Coloca uma entrada no local storage do site |
| `verb: set_session_storage`, `value: token={{token}}` | O mesmo para o seu session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Envia um cabeçalho com cada requisição que o navegador faz dali em diante, para todos os sites |

Um cookie e uma entrada de storage pertencem a um site: aquele cuja página
está aberta, ou antes da primeira página, o da URL inicial do cartão. Uma
entrada de storage definida antes da primeira página é escrita uma vez, quando
uma página desse site abre pela primeira vez, então o que o app faz com ela
depois, como removê-la ao sair, se mantém.

Num cartão de API, um passo no navegador nomeia a plataforma web
(`platform: web`), e a execução então abre um navegador para ele. O caminho
inverso não precisa de nada.

## Cartões de exemplo

Seis cartões de exemplo rodam contra o site de demonstração, que responde em
`/api/`: `POST /api/login`, `GET /api/me`, `GET /api/records` e
`/api/orders`.

| Cartão | O que mostra |
|---|---|
| **Example: Record shop API** | Entrar, guardar o token, fazer um pedido e lê-lo de volta |
| **Example: Record shop API, response schema** | Verificar um corpo, e um campo dele, contra um JSON Schema |
| **Example: Record shop API, response time, size and length** | O tempo que uma resposta levou, o seu tamanho, os seus cabeçalhos, os itens de uma lista, o comprimento de um texto |
| **Example: Record shop API, query params** | Parâmetros de consulta nas opções, no endereço, e nos dois |
| **Example: Record shop API, a data set** | Um cartão executado uma vez por linha dos seus dados: um gênero, quantos discos, qual vem primeiro |
| **Example: Record shop, API and web** | A API e o navegador num só cartão |

## Um conjunto de dados

Um cartão de API tem linhas de dados como qualquer outro cartão: roda uma vez
para cada linha, com `{{column}}` no lugar do valor da linha num endereço, num
valor de consulta, num corpo ou num valor esperado. Uma linha com uma célula
vazia deixa de fora o passo que a usa. As linhas podem ser digitadas, coladas
ou importadas de um arquivo CSV. Veja
[Linhas de dados](../cards.md#data-rows-one-card-many-values).

```yaml
data:
- {genre: Jazz, records: '3', first: The Black Box}
- {genre: Polka, records: '0', first: ''}
steps:
- type: request
  text: GET /api/records for {{genre}}
  options: {url: /api/records, query: {genre: '{{genre}}'}}
- type: assert
  text: there are {{records}} of them
  options: {check: body, name: count, expected: '{{records}}'}
- type: assert
  text: the first is {{first}}
  options: {check: body, name: 'records[0].title', expected: '{{first}}'}
```

## O que os cartões de API ainda não fazem

- Não é possível enviar arquivos numa requisição.
- Um cartão livre e o gravador só funcionam num navegador: um cartão de API é
  escrito como passos.
- Uma requisição não é repetida até que a resposta seja a desejada. Uma ação
  `wait` entre duas requisições é o jeito de dar tempo a um servidor.
