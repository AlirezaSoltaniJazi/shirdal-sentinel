# بطاقات API

جزء من [توثيق Sentinel بالعربية](README.md).

تستدعي بطاقة API الخادم الذي يقف خلف التطبيق وتتحقق من رده. لا يُفتح أي متصفح
ولا يُستخدم أي ذكاء اصطناعي: كل خطوة مكتوبة كاملة، وبطاقة من عشرة طلبات تعمل في
أقل من ثانية بكثير.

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

في تطبيق الويب، اختر **API** في صفحة البطاقات ثم انقر **بطاقة جديدة**. في
**التفاصيل** الخاصة بالخطوة نموذج لكل هذا، وتحته الخيارات نفسها بصيغة YAML.
إعدادات بطاقة API لا تحوي شيئًا عن المتصفح: لا نافذة ولا جلسة ولا جهاز ولا فحص
للصفحات. تظهر حين تعمل خطوة من البطاقة في متصفح.

## خطوة الطلب

يمكن لنص الخطوة أن يقول الطريقة والعنوان: `GET /api/records`. وتقول الخيارات
الباقي، وتتقدم على النص.

| الخيار | ما هو |
|---|---|
| `method`، `url` | `GET` أو `POST` أو `PUT` أو `PATCH` أو `DELETE` أو `HEAD` أو `OPTIONS`، وعنوان كامل أو مسار يبدأ بـ `/` |
| `headers` | ترويسات الطلب، الاسم والقيمة |
| `query` | معاملات الاستعلام: قيم تُضاف إلى العنوان بعد `?`، مثل `{genre: Jazz, q: kind of}`. تحل كل قيمة محل القيمة ذات الاسم نفسه المكتوبة في العنوان، وتُكتب المسافة أو الحرف الخاص كما يحتاج العنوان |
| `body` | الخريطة أو القائمة تُرسل بصيغة JSON. والنص يُرسل كما هو مكتوب |
| `form` | يُرسل كنموذج مملوء بدل المتن |
| `status` | الحالة التي يجب أن يحملها الرد: `200`، أو فئة مثل `2xx`، أو عدة (`200, 201`) أو `any`. بدونه تُقبل أي حالة دون ٤٠٠ |
| `save` | قيم تُحفظ من الرد: اسم، والمكان الذي توجد فيه قيمته |
| `redirects: false` | إعادة التوجيه هي الرد نفسه ولا تُتّبع |

تدوم الجلسة طوال البطاقة وتحتفظ بملفات تعريف الارتباط بين طلباتها، كما يفعل عميل
API. أما مدة انتظار الطلب لرده فهي الانتظار الصريح للخطوة، أو وقت البطاقة
والمشروع.

القيمة في متن JSON التي يجب أن تكون رقمًا وتأتي من عنصر نائب تُكتب نصًا:
`body: '{"quantity": {{amount}}}'`. أما في خريطة، فإن
`quantity: '{{amount}}'` يرسل النص `"5"`.

## التحقق من الرد

خطوة التحقق التي تحمل أحد هذه التحققات تنظر إلى رد الطلب الذي قبلها:

| `check` | ما الذي تقارنه | تقارن افتراضيًا |
|---|---|---|
| `status` | رمز الحالة. يمكن أن يكون `expected` هو `200` أو `2xx` أو `200, 201` | تمامًا |
| `header` | الترويسة المسماة `name` | تحتوي |
| `body` | المتن كله، أو مع `name` حقلًا من متن JSON | تحتوي؛ الحقل تمامًا |
| `schema` | مخطط متن JSON، أو مع `name` مخطط أحد حقوله: يجب أن يطابق JSON Schema الموجود في `schema` | يطابق أو لا |
| `time` | المدة التي استغرقها الرد، بالمللي ثانية | حدًا أقصى |
| `size` | عدد بايتات المتن | حدًا أقصى |

`name` هو مكان الحقل: `user.name`، `items[0].id`، `items[-1].id` للعنصر الأخير،
`items.length` لعدد عناصر القائمة و`title.length` لعدد أحرف النص. تعمل `match`
و`negate` و`skip_rest` والتحقق المرن كما تعمل في التحقق على الصفحة. بدون
`expected` يكفي أن توجد الترويسة أو الحقل. تُقارن القيم تمامًا، مع حالة الأحرف،
ما لم تقل الخطوة `ignore_case: true`.

يأخذ تحقق المخطط [JSON Schema](https://json-schema.org). يقول أي الحقول يجب أن
توجد ومن أي نوع، ويسمّي التشغيل كل موضع يختلف فيه الرد:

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

## حفظ قيمة لخطوات لاحقة

يحفظ `save` قيمًا من الرد تحت اسم، وتستخدمها أي خطوة لاحقة في البطاقة بصيغة
`{{name}}`، في طلب أو تحقق أو خطوة في المتصفح.

| المكان | ما يحويه |
|---|---|
| `body.token`، `body.items[0].id` | حقل من متن JSON |
| `body` | المتن كله |
| `header.Location` | ترويسة |
| `cookie.session` | ملف تعريف ارتباط وضعه الخادم |
| `status`، `time`، `size`، `url` | رمز الحالة، المللي ثانية، بايتات المتن، العنوان الذي أجاب |

الطلب الذي تغيب قيمته يفشل، ويقول أيها. يبدأ كل صف بيانات بلا أي قيمة محفوظة.
ويُبلغ `sentinel check` عن قيمة استُخدمت قبل الخطوة التي تحفظها.

## ما يعرضه التقرير عن الطلب

تعرض صفحة التشغيل كل طلب مع رده: الترويسات والمتن في الاتجاهين. ويُطبع الطلب
الفاشل في الطرفية أيضًا. تُعرض الأسرار بصيغة `••••••`:

- أسرار البطاقة نفسها، كما في كل مكان آخر؛
- القيمة المحفوظة التي يقول اسمها إنها سرية، مثل `token` أو `api_key`؛
- الترويسات `Authorization` و`Cookie` و`Set-Cookie` و`X-Api-Key` وما شابهها؛
- في متن JSON، الحقل الذي يشبه اسمه كلمة مرور، والحقل الذي يشبه اسمه رمزًا أو
  مفتاحًا أو سرًا وقيمته ١٦ حرفًا أو أكثر.

<a id="one-card-on-the-api-and-in-the-browser"></a>

## بطاقة واحدة على API وفي المتصفح

الطلب، والتحقق من رده، يعملان على API في أي بطاقة. لذا يمكن لبطاقة ويب أن تسجل
الدخول عبر API، وتعطي الرمز للمتصفح وتكمل في الصفحات، ثم لاحقًا تغيّر شيئًا عبر
API وتتحقق أن الصفحة تُظهره:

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

هذه الإجراءات تعطي المتصفح قيمة. لا تحتاج إلى أي عنصر ولا أي ذكاء اصطناعي، وهي
في قائمة الإجراءات الجاهزة:

| الخيارات | ما تفعله |
|---|---|
| `verb: set_cookie`، `value: session={{token}}` | يعطي الموقع ملف تعريف ارتباط |
| `verb: set_storage`، `value: token={{token}}` | يضع مدخلًا في local storage للموقع |
| `verb: set_session_storage`، `value: token={{token}}` | الشيء نفسه لـ session storage |
| `verb: set_header`، `value: Authorization=Bearer {{token}}` | يرسل ترويسة مع كل طلب يرسله المتصفح من الآن، إلى أي موقع |

ملف تعريف الارتباط ومدخل storage يخصّان موقعًا واحدًا: الموقع الذي صفحته
مفتوحة، أو قبل الصفحة الأولى، موقع عنوان بداية البطاقة. مدخل storage الموضوع
قبل الصفحة الأولى يُكتب مرة واحدة، حين تُفتح صفحة من ذلك الموقع أول مرة، فيبقى
ما يفعله التطبيق به بعد ذلك، مثل حذفه عند تسجيل الخروج.

في بطاقة API، تسمّي الخطوة في المتصفح منصة الويب (`platform: web`)، فيفتح
التشغيل حينها متصفحًا لها. والعكس لا يحتاج إلى شيء.

## البطاقات النموذجية

ست بطاقات نموذجية تعمل على الموقع التجريبي، الذي يجيب تحت `/api/`:
`POST /api/login` و`GET /api/me` و`GET /api/records` و`/api/orders`.

| البطاقة | ما تُظهره |
|---|---|
| **Example: Record shop API** | تسجيل الدخول، وحفظ الرمز، وتقديم طلب وقراءته مجددًا |
| **Example: Record shop API, response schema** | التحقق من متن، ومن أحد حقوله، بـ JSON Schema |
| **Example: Record shop API, response time, size and length** | المدة التي استغرقها الرد، وحجمه، وترويساته، وعناصر قائمة، وطول نص |
| **Example: Record shop API, query params** | معاملات الاستعلام في الخيارات، وفي العنوان، وفي كليهما |
| **Example: Record shop API, a data set** | بطاقة تعمل مرة لكل صف بيانات: نوع موسيقي، وعدة أسطوانات، وأيها يأتي أولًا |
| **Example: Record shop, API and web** | API والمتصفح في بطاقة واحدة |

## مجموعة بيانات

لبطاقة API صفوف بيانات كأي بطاقة أخرى: تعمل مرة لكل صف، ويحل `{{column}}` محل
قيمة الصف في العنوان أو قيمة الاستعلام أو المتن أو القيمة المتوقعة. الصف الذي
فيه خانة فارغة يتخطى الخطوة التي تستخدمها. يمكن كتابة الصفوف أو لصقها أو
استيرادها من ملف CSV. انظر
[صفوف البيانات](../cards.md#data-rows-one-card-many-values).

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

## ما لا تفعله بطاقات API بعد

- لا يمكن رفع ملف في طلب.
- البطاقة الحرة والمسجِّل يعملان في المتصفح فقط: تُكتب بطاقة API خطواتٍ.
- لا يُعاد الطلب حتى يصبح رده الرد المطلوب. الإجراء `wait` بين طلبين هو طريقة
  إعطاء الخادم وقتًا.
