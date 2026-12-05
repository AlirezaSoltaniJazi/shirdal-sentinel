# کارت‌های Android

بخشی از [مستندات Sentinel به فارسی](README.md).

یک کارت Android برنامه‌ای را روی گوشی، تبلت یا شبیه‌ساز می‌آزماید. مانند یک
کارت وب نوشته می‌شود: همان نوع مرحله‌ها، همان بررسی‌ها، مرحله‌هایی به زبان ساده
که Claude یک بار کامپایلشان می‌کند، و بی هوش مصنوعی بازپخش می‌شوند.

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

در برنامهٔ وب، در صفحهٔ کارت‌ها **Android** را برگزینید و **کارت تازه** را
بزنید.

## آنچه نیاز دارد

- **یک دستگاه**: شبیه‌سازی از Device Manager ِ Android Studio، یا گوشی‌ای که
  اشکال‌زدایی USB آن روشن است. `adb devices` باید آن را فهرست کند.
- **[Appium](https://appium.io)** با درایور Android آن:
  `npm install -g appium`، سپس `appium driver install uiautomator2`. Appium
  به Java و SDK اندروید (`ANDROID_HOME`) نیاز دارد.

Sentinel خودش با Appium حرف می‌زند و هیچ بستهٔ Python ای برای آن نمی‌افزاید.
وقتی Appium روشن نیست، اجرا آن را راه می‌اندازد و پس از آن دوباره متوقفش
می‌کند.
[آماده کردن Mac برای Android و iOS](setup-mac.md)
نصب همهٔ این‌ها را گام‌به‌گام شرح می‌دهد.
`uv run sentinel health android` می‌گوید کدام‌یک سر جایشان هستند: ببینید
[بررسی سلامت پلتفرم‌ها](setup-mac.md#platform-health-check).

**تنظیمات › گوشی‌ها، تبلت‌ها و شبیه‌سازها**، یا `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## برنامهٔ یک کارت

| `app` | چیست |
|---|---|
| `id` | نام بستهٔ برنامه، مانند `com.example.shop`. اجرا پیش از نخستین مرحله این برنامه را باز می‌کند |
| `file` | فایلی `.apk` که نخست نصب می‌شود، به‌صورت مسیری از پوشهٔ پروژه. خالی: برنامه از پیش روی دستگاه است |
| `clear: true` | داده‌های برنامه پیش از اجرا پاک می‌شوند، تا مانند پس از نصب آغاز شود |
| `device` | دستگاهی که اجرا روی آن انجام می‌شود، با شمارهٔ سریالش. خالی: بنا بر تنظیمات |

## مرحله‌ها در یک برنامه

| مرحله | در یک برنامه |
|---|---|
| رفتن به نشانی | `open the app` برنامهٔ کارت را از نو آغاز می‌کند. با یک پیوند (`open shop://records/8`) برنامه آن پیوند را باز می‌کند؛ با نام یک بسته (`open com.android.settings`) آن برنامه به جلو می‌آید |
| کنش | `click` لمس می‌کند، `fill` در فیلدی تایپ می‌کند (و با `submit` کلید Enter را می‌زند)، `clear`، `check` و `uncheck` برای یک کلید یا جعبه، `select`، `double_click`، `wait`، `wait_until`، و موارد زیر |
| بررسی | `visible`، `hidden`، `enabled`، `disabled`، `checked`، `unchecked`، `focused`، `text`، `each_text`، `count`، `value` و `attribute`. `url` مقدار `package/activity` را مقایسه می‌کند، یعنی صفحه‌ای که برنامه روی آن است |

کنش‌هایی که فقط یک برنامه دارد، که به‌صورت کنش‌های آماده هم پیشنهاد می‌شوند:

| گزینه‌ها | چه می‌کند |
|---|---|
| `verb: press`، `value: back` | کلیدی از دستگاه را می‌زند: `back`، `home`، `enter`، `search`، `tab`، `delete`، `menu`، `recents` و پیکان‌ها |
| `verb: swipe`، `value: up` | انگشتی را به سمت `up`، `down`، `left` یا `right` می‌کشد. بالا آنچه پایین‌تر است را نشان می‌دهد. با یک مکان‌یاب، درون همان فهرست |
| `verb: long_press` | انگشتی را روی عنصری نگه می‌دارد |

**پیمایش.** برنامه فقط بخشی از یک فهرست بلند را که نمایان است نگه می‌دارد.
مرحله‌ای که عنصرش روی صفحه نیست، پیش از ناموفق شدن به پایین و سپس دوباره به
بالا می‌پیماید و آن را می‌جوید. مرحله‌ای که `optional` علامت خورده و بررسی
پرش چنین نمی‌کنند.

## مکان‌یاب‌ها در یک برنامه

همان راهبردهای یک صفحه، که از آنچه Android دربارهٔ یک view می‌گوید خوانده
می‌شوند:

| راهبرد | پیدا می‌کند | نمونه |
|---|---|---|
| `test_id` | id ِ view، با بسته‌اش یا بی آن | `{strategy: test_id, value: search_button}` |
| `label` | توضیح محتوای آن، که صفحه‌خوان می‌خواند | `{strategy: label, value: Open basket}` |
| `role` | چیستی‌اش (`button`، `textbox`، `text`، `heading`، `switch`، `checkbox`، `radio`، `img`، `combobox`، `slider`، `list`)، با `name` به‌عنوان متنش | `{strategy: role, value: button, name: Search}` |
| `text` | متنش | `{strategy: text, value: Blue Train}` |
| `placeholder` | راهنمای یک فیلد خالی | `{strategy: placeholder, value: Search records}` |
| `xpath` | مسیری از میان viewها، یا شرط‌هایی روی ویژگی‌هایشان | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS، alt و title به صفحه‌های وب تعلق دارند و در یک برنامه چیزی پیدا نمی‌کنند.
وقتی Claude مرحله‌ای را کامپایل می‌کند، نخست id ِ یک view امتحان می‌شود: با
تغییر عبارت سر جایش می‌ماند. مکان‌یاب‌های دیگر مانند یک صفحه به‌عنوان
جایگزین نگه داشته می‌شوند.

## یک کارت در چند پلتفرم

درخواست در هر کارتی روی API اجرا می‌شود، پس یک کارت Android می‌تواند داده‌هایش
را از راه API آماده کند و برنامه را با مقدارهایی که مرحلهٔ API نگه داشته بررسی
کند. مرحله‌ای از یک کارت وب می‌تواند `platform: android` را نام ببرد، و اجرا
آنگاه هم مرورگر و هم برنامه را باز می‌کند.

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

## برنامهٔ نمایشی و کارت نمونه‌اش

Sentinel با یک برنامهٔ کوچک Android به نام Record Shop می‌آید، همان‌طور که سایت
نمایشی برای کارت‌های وب. **Example: Record shop app (Android)** آن را روی
دستگاه وصل‌شده نصب می‌کند و روی آن اجرا می‌شود: کارت آن را با
`file: sentinel:record-shop.apk` نام می‌برد. کد منبع و اسکریپت ساختش در
`demo_app/android/` است.

## جایی که دستگاهی نیست

کارت Android یا iOS ای که Appium یا دستگاهی پیدا نکند، موفق نمی‌شود: با خطایی
پایان می‌یابد که می‌گوید چه کم است. پلتفرم یک کارت نشانگری از pytest است، پس
ماشینی بی دستگاه، مانند بیشتر ماشین‌های CI، آن کارت‌ها را کنار می‌گذارد:

```bash
uv run pytest cards -m "not android and not ios"
```

## آنچه کارت‌های Android هنوز انجام نمی‌دهند

- پویش‌های دسترس‌پذیری، بررسی‌های بومی‌سازی و مرحله‌های استخراج فقط در مرورگر
  کار می‌کنند، و `sentinel check` این را می‌گوید.
- یک کارت آزاد فقط در مرورگر کار می‌کند.
- آنچه درون web view ِ یک برنامه است، فقط تا جایی دیده می‌شود که Android آن را
  توصیف می‌کند.
- اجرا فقط وقتی شبیه‌سازی را راه می‌اندازد که نامش را ببرد: ببینید
  [دستگاه‌ها](../devices.md).
