# بطاقات iOS

جزء من [توثيق Sentinel بالعربية](README.md).

تختبر بطاقة iOS تطبيقًا على محاكي iPhone. وتُكتب مثل بطاقة Android، ومثل بطاقة
ويب: الأنواع نفسها من الخطوات والتحققات، وخطوات بكلمات بسيطة يترجمها Claude مرة
واحدة، وإعادات تشغيل بلا ذكاء اصطناعي.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## ما تحتاج إليه

- **جهاز Mac عليه Xcode**، و**محاكيًا يعمل**: شغّل واحدًا من Xcode
  (Open Developer Tool › Simulator)، أو بالأمر `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** مع مشغّل iOS الخاص به:
  `npm install -g appium`، ثم `appium driver install xcuitest`.

يقول `uv run sentinel health ios` أيّ هذه في مكانه: انظر
[فحص سلامة المنصات](setup-mac.md#platform-health-check). وتثبيتها خطوة خطوة:
[تجهيز جهاز Mac لـ Android وiOS](setup-mac.md).

يستعمل التشغيل المحاكي الذي يعمل، أو يشغّل المحاكي الذي يسمّيه (انظر
[الأجهزة](devices.md))، بلا نافذته. ويستغرق التشغيل الأول على محاكٍ بضع دقائق:
يبني Appium التطبيق المساعد الذي يقوده. وتبدأ التشغيلات اللاحقة في ثوانٍ.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## ما يختلف عن Android

| | على iOS |
|---|---|
| `app.id` | معرّف حزمة التطبيق (bundle id) |
| `app.file` | مجلد `.app` مبني للمحاكي، أو `.zip` أو `.ipa` منه |
| `app.clear` | مع `app.file` يُزال التطبيق ويُثبَّت من جديد، على المحاكي وعلى iPhone. ومن دونه يُحذف ما احتفظ به التطبيق: على المحاكي فقط. وما وضعه التطبيق في سلسلة المفاتيح يبقى في الحالتين |
| `app.device` | معرّف محاكٍ |
| المفاتيح (`verb: press`) | `enter` و`home` و`back`. لا مفتاح رجوع في iPhone: يلمس `back` زر الرجوع على الشاشة، ويفشل على شاشة ليس فيها زر كهذا |
| `verb: select` | تدير أيضًا عجلة الاختيار إلى الصف الذي يعرض القيمة، مكتوبةً كما تعرضها العجلة. تشير الخطوة إلى العجلة، مثل `(//XCUIElementTypePickerWheel)[2]` للعجلة الثانية في تاريخ، أو إلى الحقل الذي يفتحها. و`verb: fill` على عجلة تديرها كذلك |
| `verb: type`، `verb: fill` | يذهب النص إلى الحقل الذي يأخذ لوحة المفاتيح عند لمس العنصر. وحين لا يسمّي iOS حقلًا كهذا، كما في رمز يُكتب في خانات، يذهب إلى العنصر الذي وجدته الخطوة |
| `verb: scroll_to`، `value: bottom` | تمرّر الصفحة بسحبات سريعة حتى تتوقف عن الحركة، لدقيقتين على الأكثر |
| التحقق `url` | يقارن `bundle id/title of the screen` |

تقرأ المحددات ما يقوله iOS عن العرض:

| الاستراتيجية | تطابق |
|---|---|
| `test_id` | معرّف إمكانية الوصول للعرض |
| `label` | تسمية إمكانية الوصول الخاصة به، التي ينطقها VoiceOver |
| `role` | ماهيته (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`)، مع `name` نصًّا له |
| `text` | تسميته؛ وفي الحقل، ما فيه |
| `placeholder` | النص التوضيحي لحقل فارغ |
| `xpath` | مسارًا عبر العروض، مثل `//XCUIElementTypeButton[@name='buy']` |

السحب والضغط المطوّل والتمرير إلى عنصر أدنى واستعمال API في البطاقة نفسها كلها
تعمل كما في Android.

## التطبيق التجريبي وبطاقته المثال

تطبيق Record Shop التجريبي موجود لـ iOS أيضًا. تثبّته **Example: Record shop app
(iOS)** على المحاكي الذي يعمل (`file: sentinel:record-shop-ios.zip`) وتشغّل خطوات
مثال Android نفسها. وشيفرته المصدرية وسكربت بنائه في `demo_app/ios/`.

## ما لا تفعله بطاقات iOS بعد

- يمكن اختيار iPhone حقيقي ويوقّع التشغيل لفريقك في Apple (انظر
  [الأجهزة الحقيقية](devices.md#real-devices))، لكن لم يكن في المتناول iPhone
  حقيقي لتجربته: بُنيت بطاقات iOS واختُبرت على محاكيات.
- لا يشغّل التشغيل محاكيًا إلا حين يسمّيه: انظر [الأجهزة](devices.md).
- كما في Android: لا فحوص لإمكانية الوصول، ولا تحققات توطين، ولا خطوات
  استخراج، ولا بطاقات حرة.
