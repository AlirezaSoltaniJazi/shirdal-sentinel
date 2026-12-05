# کارت‌های API

بخشی از [مستندات Sentinel به فارسی](README.md).

یک کارت API سروری را که پشت برنامه است فرا می‌خواند و پاسخش را بررسی می‌کند.
هیچ مرورگری باز نمی‌شود و هیچ هوش مصنوعی‌ای به کار نمی‌رود: هر مرحله کامل
نوشته شده است، و کارتی با ده درخواست در بسیار کمتر از یک ثانیه اجرا می‌شود.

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

در برنامهٔ وب، در صفحهٔ کارت‌ها **API** را برگزینید و **کارت تازه** را بزنید.
**جزئیات** یک مرحله فرمی برای همهٔ این‌ها دارد، و زیر آن همان گزینه‌ها به‌صورت
YAML. تنظیمات یک کارت API چیزی دربارهٔ مرورگر ندارد: نه پنجره، نه نشست، نه
دستگاه، نه پویش صفحه‌ها. وقتی مرحله‌ای از کارت در مرورگری اجرا شود پدیدار
می‌شوند.

## مرحلهٔ درخواست

متن مرحله می‌تواند روش و نشانی را بگوید: `GET /api/records`. گزینه‌ها بقیه
را می‌گویند، و بر متن برتری دارند.

| گزینه | چیست |
|---|---|
| `method`، `url` | `GET`، `POST`، `PUT`، `PATCH`، `DELETE`، `HEAD` یا `OPTIONS`، و یک نشانی کامل یا مسیری که با `/` آغاز می‌شود |
| `headers` | سرآیندهای درخواست، نام و مقدار |
| `query` | پارامترهای پرس‌وجو: مقدارهایی که پس از `?` به نشانی افزوده می‌شوند، مانند `{genre: Jazz, q: kind of}`. هر مقدار جای مقدار هم‌نامی را می‌گیرد که در نشانی نوشته شده، و فاصله یا حرف ویژه آن‌طور نوشته می‌شود که نشانی نیاز دارد |
| `body` | یک نگاشت یا فهرست به‌صورت JSON فرستاده می‌شود. متن همان‌طور که نوشته شده فرستاده می‌شود |
| `form` | به‌جای بدنه، به‌صورت فرمی پرشده فرستاده می‌شود |
| `status` | وضعیتی که پاسخ باید داشته باشد: `200`، گروهی مانند `2xx`، چندتا (`200, 201`) یا `any`. بی آن، هر وضعیت زیر ۴۰۰ پذیرفته است |
| `save` | مقدارهایی که از پاسخ نگه داشته می‌شوند: یک نام، و جایی که مقدارش هست |
| `redirects: false` | تغییر مسیر خود پاسخ است و دنبال نمی‌شود |

یک نشست به اندازهٔ یک کارت دوام دارد و کوکی‌ها را میان درخواست‌هایش نگه
می‌دارد، همان‌طور که یک مشتری API چنین می‌کرد. اینکه درخواست چقدر برای پاسخش
صبر می‌کند، انتظار صریح مرحله است، یا زمان کارت و پروژه.

مقداری در بدنهٔ JSON که باید عدد باشد و از یک جانگهدار می‌آید، به‌صورت متن
نوشته می‌شود: `body: '{"quantity": {{amount}}}'`. در یک نگاشت،
`quantity: '{{amount}}'` متن `"5"` را می‌فرستد.

## بررسی‌های یک پاسخ

مرحلهٔ بررسی‌ای که یکی از این بررسی‌ها را دارد، به پاسخ درخواستِ پیش از خود نگاه
می‌کند:

| `check` | چه چیزی را مقایسه می‌کند | به‌طور پیش‌فرض مقایسه می‌کند |
|---|---|---|
| `status` | کد وضعیت. `expected` می‌تواند `200`، `2xx` یا `200, 201` باشد | دقیقاً |
| `header` | سرآیندی به نام `name` | دربر دارد |
| `body` | کل بدنه، یا با `name` یک فیلد از بدنهٔ JSON | دربر دارد؛ یک فیلد دقیقاً |
| `schema` | طرح‌وارهٔ یک بدنهٔ JSON، یا با `name` طرح‌وارهٔ یک فیلدش: باید با JSON Schema ِ درون `schema` جور باشد | جور است یا نه |
| `time` | پاسخ چقدر طول کشید، به میلی‌ثانیه | حداکثر |
| `size` | بدنه چند بایت دارد | حداکثر |

`name` جای یک فیلد است: `user.name`، `items[0].id`، `items[-1].id` برای آخرین
مورد، `items.length` برای تعداد موردهای یک فهرست و `title.length` برای تعداد
نویسه‌های یک متن. `match`، `negate`، `skip_rest` و بررسی نرم همان‌طور کار
می‌کنند که برای بررسی روی صفحه. بی `expected`، سرآیند یا فیلد فقط باید وجود
داشته باشد. مقدارها دقیقاً مقایسه می‌شوند، با حروف بزرگ، مگر آنکه مرحله
`ignore_case: true` بگوید.

بررسی طرح‌واره یک [JSON Schema](https://json-schema.org) می‌گیرد. این می‌گوید
کدام فیلدها باید باشند و از چه نوعی، و اجرا هر جایی را که پاسخ فرق دارد نام
می‌برد:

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

## نگه داشتن مقداری برای مرحله‌های بعد

`save` مقدارهای یک پاسخ را زیر یک نام نگه می‌دارد، و هر مرحلهٔ بعدی کارت یکی را
به‌صورت `{{name}}` به کار می‌برد، در یک درخواست، یک بررسی یا مرحله‌ای در مرورگر.

| جا | چه دارد |
|---|---|
| `body.token`، `body.items[0].id` | فیلدی از بدنهٔ JSON |
| `body` | کل بدنه |
| `header.Location` | یک سرآیند |
| `cookie.session` | کوکی‌ای که سرور گذاشت |
| `status`، `time`، `size`، `url` | کد وضعیت، میلی‌ثانیه‌ها، بایت‌های بدنه، نشانی‌ای که پاسخ داد |

درخواستی که مقدارش نیست ناموفق می‌شود، و می‌گوید کدام. هر ردیف داده بی هیچ
مقدار نگه‌داشته‌ای آغاز می‌شود. `sentinel check` مقداری را گزارش می‌کند که پیش
از مرحله‌ای که نگهش می‌دارد به کار رفته باشد.

## آنچه گزارش از یک درخواست نشان می‌دهد

صفحهٔ اجرا هر درخواست را با پاسخش نشان می‌دهد: سرآیندها و بدنه در هر دو سو.
درخواست ناموفق در ترمینال هم چاپ می‌شود. رازها به‌صورت `••••••` نشان داده
می‌شوند:

- رازهای خود کارت، مانند هر جای دیگر؛
- مقدار نگه‌داشته‌ای که نامش می‌گوید راز است، مانند `token` یا `api_key`؛
- سرآیندهای `Authorization`، `Cookie`، `Set-Cookie`، `X-Api-Key` و مانند
  این‌ها؛
- در بدنهٔ JSON، فیلدی که نامش شبیه گذرواژه است، و فیلدی که نامش شبیه توکن،
  کلید یا راز است و مقدارش ۱۶ نویسه یا بیشتر است.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## یک کارت روی API و در مرورگر

درخواست، و بررسی پاسخ آن، در هر کارتی روی API اجرا می‌شوند. پس یک کارت وب
می‌تواند از راه API وارد شود، توکن را به مرورگر بدهد و در صفحه‌ها ادامه دهد، و
بعداً چیزی را از راه API تغییر دهد و بررسی کند که صفحه آن را نشان می‌دهد:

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

این کنش‌ها مقداری را به مرورگر می‌دهند. به هیچ عنصر و هیچ هوش مصنوعی‌ای نیاز
ندارند، و در فهرست کنش‌های آماده هستند:

| گزینه‌ها | چه می‌کند |
|---|---|
| `verb: set_cookie`، `value: session={{token}}` | به سایت کوکی‌ای می‌دهد |
| `verb: set_storage`، `value: token={{token}}` | مدخلی در local storage ِ سایت می‌گذارد |
| `verb: set_session_storage`، `value: token={{token}}` | همین برای session storage آن |
| `verb: set_header`، `value: Authorization=Bearer {{token}}` | از آن پس با هر درخواستی که مرورگر می‌فرستد، به هر سایتی، یک سرآیند می‌فرستد |

کوکی و مدخل storage از آنِ یک سایت‌اند: سایتی که صفحه‌اش باز است، یا پیش از
نخستین صفحه، سایتِ نشانی آغاز کارت. مدخل storage ای که پیش از نخستین صفحه
گذاشته شود، یک بار نوشته می‌شود، وقتی صفحه‌ای از آن سایت نخستین بار باز شود، پس
آنچه برنامه پس از آن با آن می‌کند، مانند پاک کردنش هنگام خروج، می‌ماند.

در یک کارت API، مرحله‌ای در مرورگر پلتفرم وب (`platform: web`) را نام می‌برد، و
اجرا آنگاه مرورگری برایش باز می‌کند. برعکسش به چیزی نیاز ندارد.

## کارت‌های نمونه

شش کارت نمونه روی سایت نمایشی اجرا می‌شوند، که زیر `/api/` پاسخ می‌دهد:
`POST /api/login`، `GET /api/me`، `GET /api/records` و `/api/orders`.

| کارت | چه نشان می‌دهد |
|---|---|
| **Example: Record shop API** | ورود، نگه داشتن توکن، ثبت سفارش و خواندن دوبارهٔ آن |
| **Example: Record shop API, response schema** | بررسی یک بدنه، و یک فیلدش، با یک JSON Schema |
| **Example: Record shop API, response time, size and length** | مدتی که پاسخ طول کشید، اندازه‌اش، سرآیندهایش، موردهای یک فهرست، طول یک متن |
| **Example: Record shop API, query params** | پارامترهای پرس‌وجو در گزینه‌ها، در نشانی، و در هر دو |
| **Example: Record shop API, a data set** | کارتی که برای هر ردیف داده‌اش یک بار اجرا می‌شود: یک سبک، چند صفحهٔ موسیقی، کدام نخست می‌آید |
| **Example: Record shop, API and web** | API و مرورگر در یک کارت |

## یک مجموعه داده

یک کارت API مانند هر کارت دیگری ردیف‌های داده دارد: برای هر ردیف یک بار اجرا
می‌شود، و `{{column}}` جای مقدار ردیف را در نشانی، مقدار پرس‌وجو، بدنه یا مقدار
مورد انتظار می‌گیرد. ردیفی با یک خانهٔ خالی، مرحله‌ای را که آن را به کار می‌برد
کنار می‌گذارد. ردیف‌ها را می‌توان تایپ کرد، چسباند یا از یک فایل CSV وارد کرد.
ببینید [ردیف‌های داده](../cards.md#data-rows-one-card-many-values).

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

## آنچه کارت‌های API هنوز انجام نمی‌دهند

- در یک درخواست نمی‌توان فایل بارگذاری کرد.
- کارت آزاد و ضبط‌کننده فقط در مرورگر کار می‌کنند: کارت API به‌صورت مرحله‌ها
  نوشته می‌شود.
- درخواست تا وقتی پاسخش همان پاسخ دلخواه نشود تکرار نمی‌شود. کنش `wait` میان
  دو درخواست راه دادن زمان به سرور است.
