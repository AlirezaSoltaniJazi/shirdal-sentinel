# API cards

Part of the [Sentinel documentation](../README.md#documentation).

An API card calls the server behind the app and checks what it answers. No
browser opens and no AI is used: every step is written out, and a card of ten
requests runs in well under a second.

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

In the web app, pick **API** on the Cards page and press **New card**. A step's
**Details** has a form for all of this, and the same options as YAML under it.
An API card's settings have nothing about a browser: no window, session,
device, or scans of pages. They appear when a step of the card runs in one.

## A request step

The step's text can say the method and the address: `GET /api/records`. The
options say the rest, and win over the text.

| Option | What it is |
|---|---|
| `method`, `url` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` or `OPTIONS`, and a whole address or a path starting with `/` |
| `headers` | Headers of the request, name and value |
| `query` | Query params: values added to the address after `?`, such as `{genre: Jazz, q: kind of}`. A value takes the place of one of the same name written in the address, and a space or an accent is written the way an address needs it |
| `body` | A mapping or a list is sent as JSON. A text is sent as it is written |
| `form` | Sent as a filled-in form, in place of a body |
| `status` | The status the answer must have: `200`, a group such as `2xx`, several (`200, 201`) or `any`. Without it, every status below 400 passes |
| `save` | Values kept from the answer: a name, and the place its value is at |
| `redirects: false` | A redirect is the answer, and is not followed |

A session lasts for one card and keeps cookies between its requests, as a
client of the API would. How long a request waits for its answer is the step's
explicit wait, or the card's and the project's time.

A value in a JSON body that must be a number, and comes from a placeholder, is
written as text: `body: '{"quantity": {{amount}}}'`. In a mapping,
`quantity: '{{amount}}'` sends the text `"5"`.

## Checks on an answer

An assert step with one of these checks looks at the answer of the request
before it:

| `check` | What it compares | Compares by default |
|---|---|---|
| `status` | The status code. `expected` can be `200`, `2xx` or `200, 201` | exactly |
| `header` | The header called `name` | contains |
| `body` | The whole body, or with `name` one field of a JSON body | contains; a field exactly |
| `schema` | The schema of a JSON body, or with `name` of one field of it: it must fit the JSON Schema in `schema` | fits or not |
| `time` | How long the answer took, in milliseconds | at most |
| `size` | How many bytes the body has | at most |

`name` is the place of a field: `user.name`, `items[0].id`, `items[-1].id` for
the last item, `items.length` for the number of items of a list and
`title.length` for the number of characters of a text. `match`, `negate`,
`skip_rest` and a soft check work as they do for a check on a page. Without
`expected`, a header or a field only has to be there. Values are compared
exactly, capital letters included, unless the step says `ignore_case: true`.

A schema check takes a [JSON Schema](https://json-schema.org). It says
which fields must be there and of what kind, and a run names every place
where the answer differs:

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

## Keeping a value for the steps that follow

`save` keeps values of an answer under a name, and every later step of the
card uses one as `{{name}}`, in a request, a check or a step in the browser.

| Place | What it holds |
|---|---|
| `body.token`, `body.items[0].id` | A field of a JSON body |
| `body` | The whole body |
| `header.Location` | A header |
| `cookie.session` | A cookie the server set |
| `status`, `time`, `size`, `url` | The status code, the milliseconds, the bytes of the body, the address that answered |

A request whose value is not there fails, and says which. Each data row starts
with nothing kept. `sentinel check` reports a value that is used before the
step that keeps it.

## What a report shows of a request

The run page shows every request with its answer: headers and body on both
sides. A failed request is printed in the terminal too. Secrets are shown as
`••••••`:

- the card's own secrets, as everywhere;
- a kept value whose name says it is a secret, such as `token` or `api_key`;
- the headers `Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key` and the like;
- in a JSON body, a field named like a password, and a field named like a
  token, key or secret whose value is 16 characters or more.

## One card on the API and in the browser

A request, and a check on its answer, run on the API in any card. So a web
card can sign in through the API, hand the token to the browser and go on in
the pages, and later change something through the API and check that the page
shows it:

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

These actions hand a value to the browser. They need no element and no AI,
and are in the list of ready-made actions:

| Options | What it does |
|---|---|
| `verb: set_cookie`, `value: session={{token}}` | Gives the site a cookie |
| `verb: set_storage`, `value: token={{token}}` | Puts an entry into the site's local storage |
| `verb: set_session_storage`, `value: token={{token}}` | The same for its session storage |
| `verb: set_header`, `value: Authorization=Bearer {{token}}` | Sends a header with every request the browser makes from then on, to every site |

A cookie and a storage entry belong to a site: the one whose page is open, or
before the first page the one of the card's start URL. A storage entry set
before the first page is written once, when a page of that site first opens,
so what the app does with it afterwards, such as removing it at sign-out,
stays.

In an API card, a step in the browser names the web platform
(`platform: web`), and the run then opens a browser for it. The other way
round needs nothing.

## Example cards

Six example cards run against the demo site, which answers under `/api/`:
`POST /api/login`, `GET /api/me`, `GET /api/records`, and `/api/orders`.

| Card | What it shows |
|---|---|
| **Example: Record shop API** | Signing in, keeping the token, placing an order and reading it back |
| **Example: Record shop API, response schema** | Checking a body, and one field of it, against a JSON Schema |
| **Example: Record shop API, response time, size and length** | The time an answer took, its size, its headers, the items of a list, the length of a text |
| **Example: Record shop API, query params** | Query params in the options, in the address, and both |
| **Example: Record shop API, a data set** | One card run once per row of its data: a genre, how many records, which comes first |
| **Example: Record shop, API and web** | The API and the browser in one card |

## A data set

An API card has data rows like any other card: it runs once for every row,
with `{{column}}` standing for the row's value in an address, a query value, a
body or an expected value. A row with an empty cell leaves out the step that
uses it. Rows can be typed, pasted or imported from a CSV file. See
[Data rows](cards.md#data-rows-one-card-many-values).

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

## What API cards do not do yet

- Files cannot be uploaded in a request.
- A free card and the recorder work in a browser only: an API card is written
  as steps.
- A request is not repeated until its answer is the wanted one. A `wait`
  action between two requests is the way to give a server time.
