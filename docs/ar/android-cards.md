# بطاقات Android

جزء من [توثيق Sentinel بالعربية](README.md).

تختبر بطاقة Android تطبيقًا على هاتف أو جهاز لوحي أو محاكٍ. تُكتب كما تُكتب
بطاقة الويب: الأنواع نفسها من الخطوات، والتحققات نفسها، وخطوات بلغة بسيطة
يترجمها Claude مرة واحدة، ثم تُعاد بلا ذكاء اصطناعي.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

في تطبيق الويب، اختر **Android** في صفحة البطاقات ثم انقر **بطاقة جديدة**.

## ما تحتاج إليه

- **جهاز**: محاكٍ من Device Manager في Android Studio، أو هاتف مفعّل فيه
  تصحيح USB. يجب أن يظهر في قائمة `adb devices`.
- **[Appium](https://appium.io)** مع مشغّل Android الخاص به:
  `npm install -g appium`، ثم `appium driver install uiautomator2`. يحتاج
  Appium إلى Java وإلى Android SDK (`ANDROID_HOME`).

يتحدث Sentinel مع Appium بنفسه ولا يضيف أي حزمة Python لذلك. إن لم يكن Appium
يعمل، يشغّله التشغيل ثم يوقفه بعد انتهائه.
[إعداد Mac لـ Android وiOS](setup-mac.md)
يشرح تثبيت كل ذلك خطوة بخطوة.
يخبرك `uv run sentinel health android` بما هو جاهز منها: انظر
[فحص سلامة المنصات](setup-mac.md#platform-health-check).

**الإعدادات › الهواتف والأجهزة اللوحية والمحاكيات**، أو `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## تطبيق البطاقة

| `app` | ما هو |
|---|---|
| `id` | اسم حزمة التطبيق، مثل `com.example.shop`. يفتح التشغيل هذا التطبيق قبل الخطوة الأولى |
| `file` | ملف `.apk` يُثبَّت أولًا، كمسار من مجلد المشروع. فارغ: التطبيق موجود على الجهاز مسبقًا |
| `clear: true` | تُمسح بيانات التطبيق قبل التشغيل، فيبدأ كما بعد التثبيت |
| `device` | الجهاز الذي يجري عليه التشغيل، برقمه التسلسلي. فارغ: حسب الإعدادات |

## الخطوات في التطبيق

| الخطوة | في التطبيق |
|---|---|
| الانتقال | `open the app` يعيد تشغيل تطبيق البطاقة من البداية. مع رابط (`open shop://records/8`) يفتح التطبيق ذلك الرابط؛ ومع اسم حزمة (`open com.android.settings`) يُجلب ذلك التطبيق إلى الواجهة |
| إجراء | `click` يلمس، `fill` يكتب في حقل (ومع `submit` يضغط Enter)، `clear`، `check` و`uncheck` لمفتاح أو مربع، `select`، `double_click`، `wait`، `wait_until`، وما يلي |
| تحقق | `visible`، `hidden`، `enabled`، `disabled`، `checked`، `unchecked`، `focused`، `text`، `each_text`، `count`، `value` و`attribute`. يقارن `url` القيمة `package/activity`، أي الشاشة التي يعرضها التطبيق |

إجراءات لا يملكها إلا التطبيق، وتُعرض أيضًا كإجراءات جاهزة:

| الخيارات | ما تفعله |
|---|---|
| `verb: press`، `value: back` | يضغط زرًا في الجهاز: `back`، `home`، `enter`، `search`، `tab`، `delete`، `menu`، `recents` والأسهم |
| `verb: swipe`، `value: up` | يسحب إصبعًا نحو `up` أو `down` أو `left` أو `right`. الأعلى يُظهر ما هو أسفل. مع محدِّد، داخل تلك القائمة |
| `verb: long_press` | يُبقي إصبعًا على عنصر |

**التمرير.** لا يحتفظ التطبيق إلا بالجزء الظاهر من قائمة طويلة. الخطوة التي
لا يكون عنصرها على الشاشة تمرّر إلى الأسفل ثم إلى الأعلى مجددًا بحثًا عنه
قبل أن تفشل. أما الخطوة المعلَّمة `optional` وتحقق التخطي فلا يفعلان ذلك.

## المحدِّدات في التطبيق

الاستراتيجيات نفسها كما في الصفحة، تُقرأ مما يقوله Android عن العرض (view):

| الاستراتيجية | ما تجده | مثال |
|---|---|---|
| `test_id` | معرّف العرض، مع حزمته أو بدونها | `{strategy: test_id, value: search_button}` |
| `label` | وصف محتواه، الذي يقرؤه قارئ الشاشة | `{strategy: label, value: Open basket}` |
| `role` | ماهيته (`button`، `textbox`، `text`، `heading`، `switch`، `checkbox`، `radio`، `img`، `combobox`، `slider`، `list`)، مع `name` كنصه | `{strategy: role, value: button, name: Search}` |
| `text` | نصه | `{strategy: text, value: Blue Train}` |
| `placeholder` | تلميح الحقل الفارغ | `{strategy: placeholder, value: Search records}` |
| `xpath` | مسار عبر العروض، أو شروط على خصائصها | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS وalt وtitle تخص صفحات الويب ولا تجد شيئًا في التطبيق. عندما يترجم Claude
خطوة، يُجرَّب معرّف العرض أولًا: يبقى صالحًا عند تغيّر الصياغة. وتُحفظ
المحدِّدات الأخرى بدائلَ كما في الصفحة.

## بطاقة واحدة عبر المنصات

يعمل الطلب على API في أي بطاقة، لذا يمكن لبطاقة Android أن تجهّز بياناتها عبر
API ثم تتحقق من التطبيق بالقيم التي حفظتها خطوة API. ويمكن لخطوة في بطاقة ويب
أن تسمّي `platform: android`، فيفتح التشغيل حينها المتصفح والتطبيق معًا.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## التطبيق التجريبي وبطاقته النموذجية

يأتي Sentinel مع تطبيق Android صغير اسمه Record Shop، كما يأتي الموقع التجريبي
لبطاقات الويب. تثبّته **Example: Record shop app (Android)** على الجهاز المتصل
وتعمل عليه: تسمّيه البطاقة بـ `file: sentinel:record-shop.apk`. الشيفرة المصدرية
وسكربت البناء في `demo_app/android/`.

## حين لا يوجد جهاز

بطاقة Android أو iOS لا تجد Appium أو جهازًا لا تنجح: تنتهي بخطأ يقول ما الذي
ينقص. منصة البطاقة علامة في pytest، لذا يمكن لجهاز بلا أجهزة، مثل معظم أجهزة
CI، أن يستبعد تلك البطاقات:

```bash
uv run pytest cards -m "not android and not ios"
```

## ما لا تفعله بطاقات Android بعد

- فحوص إمكانية الوصول وتحققات الترجمة المحلية وخطوات الاستخراج تعمل في المتصفح
  فقط، ويقول `sentinel check` ذلك.
- البطاقة الحرة تعمل في المتصفح فقط.
- ما بداخل web view في التطبيق لا يُرى إلا بقدر ما يصفه Android.
- لا يشغّل التشغيل محاكيًا إلا إذا سمّته: انظر [الأجهزة](../devices.md).
