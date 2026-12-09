# آماده کردن Mac برای Android و iOS

بخشی از [مستندات Sentinel به فارسی](README.md).

## آماده کردن Mac برای Android و iOS

کارت‌های وب و API فقط به Sentinel و یک مرورگر نیاز دارند. کارت‌های Android و
iOS دستگاهی را از راه [Appium](https://appium.io) می‌رانند، که به ابزارهای
زیر نیاز دارد. یک بار نصبشان کنید. فرمان‌ها از [Homebrew](https://brew.sh)
استفاده می‌کنند: اگر `brew` نیست، نخست آن را نصب کنید.

پس از هر گام، **بررسی سلامت پلتفرم‌ها** در صفحهٔ سیستم، یا
`uv run sentinel health`، می‌گوید چه چیزی سر جایش است و چه چیزی هنوز کم است.

### برای هر دو: Node.js و Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

هر اجرا خودش Appium را راه می‌اندازد، و پس از آن متوقفش می‌کند، پس چیزی نیست
که روشن نگه دارید.

### Android

1. **Android Studio**، که SDK اندروید، `adb` و شبیه‌ساز را می‌آورد:

   ```bash
   brew install --cask android-studio
   ```

   یک بار بازش کنید و بگذارید دستیار راه‌اندازی‌اش تمام شود: SDK را در
   `~/Library/Android/sdk` می‌گذارد.
2. **ابزارهای SDK.** در Android Studio: Settings، Languages & Frameworks،
   Android SDK، SDK Tools. **Android SDK Build-Tools**،
   **Android SDK Platform-Tools** و **Android Emulator** را تیک بزنید، و اعمال
   کنید.
3. **گفتن اینکه SDK کجاست.** Appium آن را زیر `ANDROID_HOME` می‌جوید. این
   سطرها را به `~/.zshrc` بیفزایید:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   سطر دوم برای خود شماست: با آن، `adb devices` در ترمینال کار می‌کند.
4. **Java.** Appium به یک Java زیر `JAVA_HOME` نیاز دارد. Android Studio یکی
   می‌آورد؛ بررسی سلامت آن را پیدا می‌کند و سطر `export JAVA_HOME=...` را برای
   رونوشت در `~/.zshrc` می‌دهد. بدون Java ِ Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **درایور Android ِ Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **یک دستگاه.** یک شبیه‌ساز: Android Studio، Device Manager، علامت
   به‌علاوه. تصویر سیستمی بدون Play Store («Google APIs») به Sentinel اجازه
   می‌دهد داده‌ها و شبکهٔ هر برنامه‌ای را بخواند. یا یک گوشی: اشکال‌زدایی USB را
   در گزینه‌های توسعه‌دهندهٔ آن روشن کنید و وصلش کنید.

### iOS

برنامه‌های iOS فقط روی Mac آزموده می‌شوند: Xcode جای دیگری اجرا نمی‌شود.

1. **Xcode**، از App Store. یک بار بازش کنید، سپس بگذارید از ترمینال کارش را
   تمام کند:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **یک runtime شبیه‌ساز iOS:** Xcode، Settings، Components، یا

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **درایور iOS ِ Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **یک دستگاه.** runtime شبیه‌سازهایی می‌آورد: یکی را در صفحهٔ دستگاه‌ها
   راه بیندازید. نخستین اجرا روی شبیه‌ساز چند دقیقه طول می‌کشد، تا Appium
   برنامهٔ کمکی‌ای را که آن را می‌راند بسازد. یک iPhone واقعی به تیم توسعه‌دهندهٔ
   Apple ِ شما هم نیاز دارد: ببینید
   [دستگاه‌های واقعی](devices.md#real-devices).

### برای لاگ‌ها

| برای | نصب |
|---|---|
| لاگ شبکهٔ یک دستگاه | `brew install mitmproxy`، یا `uv add "shirdal-sentinel[network]"` کنار Sentinel |
| لاگ یک iPhone واقعی | `brew install libimobiledevice` |

لاگ یک دستگاه Android و یک شبیه‌ساز، ویدیوی صفحهٔ دستگاه، و لاگ شبکه و کنسول
یک مرورگر به چیز دیگری نیاز ندارند.

### بررسی

Sentinel را از ترمینالی تازه راه بیندازید، تا سطرهای افزوده‌شده به
`~/.zshrc` را ببیند، و به بررسی سلامت نگاه کنید:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

هر پلتفرم باید **آماده** بگوید. سپس دستگاهی را در صفحهٔ دستگاه‌ها راه بیندازید
و **Example: Record shop app (Android)** یا **(iOS)** را اجرا کنید: برنامهٔ
نمایشی‌ای را که همراه Sentinel است نصب می‌کند و روی آن اجرا می‌شود.

<a id="platform-health-check"></a>

## بررسی سلامت پلتفرم‌ها

آیا هر چه یک پلتفرم نیاز دارد نصب شده است؟ صفحهٔ **سیستم** برای هر پلتفرم به
این پاسخ می‌دهد، و `sentinel health` هم. هر مورد می‌گوید سر جایش هست یا نه،
چه نسخه‌ای است و چگونه درستش کنید، همراه با فرمانی برای رونوشت وقتی فرمانی
کار را انجام می‌دهد. این بررسی فقط نگاه می‌کند: چیزی نصب نمی‌کند و چیزی را
تغییر نمی‌دهد.

| پلتفرم | آنچه جست‌وجو می‌شود |
|---|---|
| Web | مرورگری که اجراها به کار می‌برند، بنا بر تنظیمات، و دیگر مرورگرهایی که یک کارت می‌تواند بخواهد: Chrome، Edge، و Chromium، Firefox و WebKit ِ Playwright. ضبط‌کنندهٔ ویدیو، که وقتی اجراها ویدیو ضبط می‌کنند لازم است |
| Android | SDK اندروید و اینکه `ANDROID_HOME` به آن اشاره می‌کند یا نه، `adb`، build tools ِ SDK، برنامهٔ شبیه‌ساز، دستگاهی برای اجرا (شبیه‌ساز یا گوشی)، Java، Node.js، Appium و درایور `uiautomator2` آن |
| iOS | Xcode (کامل، با نخستین راه‌اندازی انجام‌شده)، یک runtime شبیه‌ساز iOS، دستگاهی برای اجرا (شبیه‌ساز یا iPhone)، Node.js، Appium و درایور `xcuitest` آن |
| موارد افزوده | mitmproxy برای لاگ شبکه، و `idevicesyslog` برای لاگ یک iPhone واقعی |

یک پلتفرم یا **آماده** است، یا **مواردی برای درست کردن** دارد، یا **راه‌اندازی
نشده** است: پایه‌اش (SDK اندروید، Xcode) اصلاً نیست، که برای کسی که فقط یک
پلتفرم را می‌آزماید ایراد نیست. موردی که اختیاری علامت خورده، پلتفرم را عقب
نگه نمی‌دارد.

این بررسی از جایی نگاه می‌کند که Sentinel اجرا می‌شود، پس همان را می‌بیند که
یک اجرا می‌بیند. ابزاری که فقط یک ترمینال می‌شناسد (پوشه‌اش را فایل
راه‌اندازی آن ترمینال به `PATH` می‌افزاید) وقتی Sentinel از جای دیگری راه
افتاده باشد، کم است. دو چیز دیگر که پیدا می‌کند و به‌آسانی از چشم می‌افتند:
SDK ای که Sentinel در جای همیشگی‌اش پیدا می‌کند در حالی که `ANDROID_HOME`
تنظیم نشده، که Appium به آن نیاز دارد؛ و `JAVA_HOME` ای که به پوشه‌ای بی Java
اشاره می‌کند.

وقتی Appium روی رایانهٔ دیگری اجرا می‌شود (`appium_url`)، فقط بررسی می‌شود که
پاسخ می‌دهد یا نه: درایورهایش از اینجا خواندنی نیستند.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

فرمان وقتی چیزی باید درست شود با 1 پایان می‌یابد. پلتفرمی که هرگز راه‌اندازی
نشده، فقط وقتی نامش برده شود به شمار می‌آید: روی رایانه‌ای بی SDK اندروید،
`sentinel health android` با 1 پایان می‌یابد و `sentinel health` نه.

این بررسی روی macOS، Linux و Windows کار می‌کند، و آنچه برای نصب هر چیز
می‌گوید با سیستمی که رویش اجرا می‌شود جور است. روی Linux به دنبال KVM هم
می‌گردد، که شبیه‌ساز Android به آن نیاز دارد. با دست فقط روی Mac آزموده شده:
برای Linux و Windows آزمون‌هایی جای آن سیستم‌ها می‌نشینند.
