# کارت‌های iOS

بخشی از [مستندات Sentinel به فارسی](README.md).

یک کارت iOS برنامه‌ای را روی شبیه‌ساز iPhone می‌آزماید. مانند یک کارت Android
نوشته می‌شود، و مانند یک کارت وب: همان نوع مرحله‌ها و بررسی‌ها، مرحله‌هایی با
واژه‌های ساده که Claude یک بار کامپایلشان می‌کند، و بازپخش‌هایی بی هوش مصنوعی.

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

## آنچه لازم دارد

- **یک مک با Xcode**، و **یک شبیه‌ساز روشن**: یکی را از Xcode
  (Open Developer Tool › Simulator) یا با `xcrun simctl boot "iPhone 17"` روشن
  کنید.
- **[Appium](https://appium.io)** با درایور iOS آن:
  `npm install -g appium`، سپس `appium driver install xcuitest`.

`uv run sentinel health ios` می‌گوید کدام‌یک از این‌ها سر جایشان هستند:
[بررسی سلامت پلتفرم‌ها](setup-mac.md#platform-health-check) را ببینید. نصب
گام‌به‌گام آن‌ها: [آماده‌کردن مک برای Android و iOS](setup-mac.md).

یک اجرا از شبیه‌ساز روشن استفاده می‌کند، یا آنی را که نامش را می‌برد روشن می‌کند
([دستگاه‌ها](devices.md) را ببینید)، بی پنجره‌اش. نخستین اجرا روی یک شبیه‌ساز
چند دقیقه طول می‌کشد: Appium برنامهٔ کمکی‌ای را که آن را می‌راند می‌سازد. اجراهای
بعدی در چند ثانیه آغاز می‌شوند.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## تفاوت‌ها با Android

| | روی iOS |
|---|---|
| `app.id` | شناسهٔ bundle برنامه |
| `app.file` | یک پوشهٔ `.app` ساخته‌شده برای شبیه‌ساز، یا یک `.zip` یا `.ipa` از آن |
| `app.clear` | با `app.file` برنامه حذف و دوباره نصب می‌شود، روی شبیه‌ساز و روی iPhone. بدون آن، آنچه برنامه نگه داشته پاک می‌شود: فقط روی شبیه‌ساز. آنچه برنامه در keychain گذاشته در هر دو حالت می‌ماند |
| `app.device` | شناسهٔ یک شبیه‌ساز |
| کلیدها (`verb: press`) | `enter`، `home` و `back`. iPhone کلید بازگشت ندارد: `back` دکمهٔ بازگشت روی صفحه را لمس می‌کند، و روی صفحه‌ای که چنین دکمه‌ای ندارد شکست می‌خورد |
| `verb: select` | چرخ انتخاب را هم به ردیفی می‌چرخاند که مقدار را نشان می‌دهد؛ مقدار همان‌طور نوشته می‌شود که چرخ نشانش می‌دهد. مرحله به چرخ اشاره می‌کند، مثل `(//XCUIElementTypePickerWheel)[2]` برای چرخ دوم یک تاریخ، یا به فیلدی که آن را باز می‌کند. `verb: fill` روی چرخ هم آن را می‌چرخاند |
| `verb: type`، `verb: fill` | متن به فیلدی می‌رود که با لمس عنصر صفحه‌کلید را می‌گیرد. وقتی iOS چنین فیلدی را نام نمی‌برد، مثل کدی که در خانه‌ها تایپ می‌شود، متن به عنصری می‌رود که مرحله پیدا کرده است |
| `verb: scroll_to`، `value: bottom` | صفحه را با کشیدن‌های تند می‌پیماید تا دیگر حرکت نکند، حداکثر دو دقیقه |
| بررسی `url` | `bundle id/title of the screen` را مقایسه می‌کند |

مکان‌یاب‌ها آنچه را iOS دربارهٔ یک نما می‌گوید می‌خوانند:

| راهبرد | با چه جور است |
|---|---|
| `test_id` | شناسهٔ دسترس‌پذیری نما |
| `label` | برچسب دسترس‌پذیری‌اش، که VoiceOver می‌گوید |
| `role` | اینکه چیست (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`)، با `name` به‌عنوان متنش |
| `text` | برچسبش؛ برای یک فیلد، آنچه درونش است |
| `placeholder` | متن راهنمای یک فیلد خالی |
| `xpath` | مسیری از میان نماها، مانند `//XCUIElementTypeButton[@name='buy']` |

کشیدن انگشت، فشار طولانی، پیمایش تا عنصری پایین‌تر، و استفاده از API در همان کارت
مانند Android کار می‌کنند.

## برنامهٔ نمایشی و کارت نمونه‌اش

برنامهٔ نمایشی Record Shop برای iOS هم هست. **Example: Record shop app (iOS)** آن
را روی شبیه‌ساز روشن نصب می‌کند (`file: sentinel:record-shop-ios.zip`) و همان
مرحله‌های نمونهٔ Android را اجرا می‌کند. کد منبع و اسکریپت ساختش در
`demo_app/ios/` است.

## آنچه کارت‌های iOS هنوز نمی‌کنند

- می‌توان یک iPhone واقعی برگزید و یک اجرا برای تیم Apple شما امضا می‌کند
  ([دستگاه‌های واقعی](devices.md#real-devices) را ببینید)، اما هیچ iPhone
  واقعی‌ای در دسترس نبود تا آزموده شود: کارت‌های iOS روی شبیه‌سازها ساخته و آزموده
  شدند.
- یک اجرا شبیه‌ساز را فقط وقتی روشن می‌کند که نامش را ببرد:
  [دستگاه‌ها](devices.md) را ببینید.
- مانند Android: بدون اسکن دسترس‌پذیری، بررسی بومی‌سازی، مرحلهٔ استخراج و کارت
  آزاد.
