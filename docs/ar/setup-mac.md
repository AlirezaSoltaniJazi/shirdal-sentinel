# تجهيز Mac لـ Android وiOS

جزء من [توثيق Sentinel بالعربية](README.md).

## تجهيز Mac لـ Android وiOS

بطاقات الويب وAPI لا تحتاج إلا إلى Sentinel ومتصفح. بطاقات Android وiOS تقود
جهازًا عبر [Appium](https://appium.io)، الذي يحتاج إلى الأدوات أدناه. ثبّتها
مرة واحدة. تستخدم الأوامر [Homebrew](https://brew.sh): ثبّته أولًا إن لم يكن
`brew` موجودًا.

بعد كل خطوة، يقول **فحص سلامة المنصات** في صفحة النظام، أو
`uv run sentinel health`، ما هو جاهز وما لا يزال ناقصًا.

### لكليهما: Node.js وAppium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

عملية التشغيل تبدأ Appium بنفسها، وتوقفه بعد ذلك، فلا شيء يلزم إبقاؤه
يعمل.

### Android

1. **Android Studio**، الذي يأتي بـ Android SDK و`adb` والمحاكي:

   ```bash
   brew install --cask android-studio
   ```

   افتحه مرة ودع معالج الإعداد فيه ينتهي: يضع SDK في
   `~/Library/Android/sdk`.
2. **أدوات SDK.** في Android Studio: Settings، Languages & Frameworks،
   Android SDK، SDK Tools. حدّد **Android SDK Build-Tools**،
   **Android SDK Platform-Tools** و**Android Emulator**، ثم طبّق.
3. **تحديد مكان SDK.** يبحث Appium عنه تحت `ANDROID_HOME`. أضف هذه الأسطر إلى
   `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   السطر الثاني لك أنت: به يعمل `adb devices` في الطرفية.
4. **Java.** يحتاج Appium إلى Java تحت `JAVA_HOME`. يأتي Android Studio بواحدة؛
   ويجدها فحص السلامة ويعطي السطر `export JAVA_HOME=...` لنسخه إلى `~/.zshrc`.
   من دون Java الخاصة بـ Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **مشغّل Android في Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **جهاز.** محاكٍ: Android Studio، Device Manager، علامة الزائد. صورة نظام
   بلا Play Store («Google APIs») تتيح لـ Sentinel قراءة بيانات أي تطبيق وشبكته.
   أو هاتف: فعّل تصحيح أخطاء USB في خيارات المطوّر فيه ثم صِله.

### iOS

تطبيقات iOS لا تُختبر إلا على Mac: Xcode لا يعمل في أي مكان آخر.

1. **Xcode**، من App Store. افتحه مرة، ثم دعه ينتهي من الطرفية:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **بيئة تشغيل لمحاكي iOS:** Xcode، Settings، Components، أو

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **مشغّل iOS في Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **جهاز.** تأتي بيئة التشغيل بمحاكيات: شغّل واحدًا في صفحة الأجهزة. أول عملية
   تشغيل على محاكٍ تستغرق بضع دقائق، بينما يبني Appium التطبيق المساعد الذي
   يقوده. ويحتاج iPhone الحقيقي أيضًا إلى فريق مطوّري Apple الخاص بك: انظر
   [الأجهزة الحقيقية](devices.md#real-devices).

### للسجلات

| لـ | التثبيت |
|---|---|
| سجل شبكة الجهاز | `brew install mitmproxy`، أو `uv add "shirdal-sentinel[network]"` بجوار Sentinel |
| سجل iPhone حقيقي | `brew install libimobiledevice` |

سجل جهاز Android وسجل المحاكي، وفيديو شاشة الجهاز، وسجل الشبكة ووحدة التحكم في
المتصفح لا تحتاج إلى شيء آخر.

### التحقق

شغّل Sentinel من طرفية جديدة، ليرى الأسطر المضافة إلى `~/.zshrc`، وانظر في فحص
السلامة:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

ينبغي أن تقول كل منصة **جاهز**. ثم شغّل جهازًا في صفحة الأجهزة وشغّل
**Example: Record shop app (Android)** أو **(iOS)**: فهي تثبّت التطبيق التجريبي
الذي يأتي مع Sentinel وتعمل عليه.

<a id="platform-health-check"></a>

## فحص سلامة المنصات

هل كل ما تحتاجه المنصة مثبَّت؟ تجيب صفحة **النظام** عن ذلك لكل منصة، وكذلك
`sentinel health`. كل بند يقول إن كان جاهزًا، وما إصداره، وكيف يُصلَح، مع الأمر
المطلوب نسخه حين يتولى أمرٌ ذلك. الفحص ينظر فقط: لا يثبّت شيئًا ولا يغيّر
شيئًا.

| المنصة | ما يُبحث عنه |
|---|---|
| Web | المتصفح الذي تستخدمه عمليات التشغيل، وفق الإعدادات، والمتصفحات الأخرى التي قد تطلبها البطاقة: Chrome وEdge، وChromium وFirefox وWebKit من Playwright. مسجّل الفيديو، المطلوب حين تسجّل عمليات التشغيل فيديو |
| Android | Android SDK وهل يشير إليه `ANDROID_HOME`، و`adb`، وbuild tools الخاصة بـ SDK، وبرنامج المحاكي، وجهاز للتشغيل عليه (محاكٍ أو هاتف)، وJava، وNode.js، وAppium ومشغّله `uiautomator2` |
| iOS | Xcode (كاملًا، مع إتمام أول تشغيل له)، وبيئة تشغيل لمحاكي iOS، وجهاز للتشغيل عليه (محاكٍ أو iPhone)، وNode.js، وAppium ومشغّله `xcuitest` |
| إضافات | mitmproxy لسجل الشبكة، و`idevicesyslog` لسجل iPhone حقيقي |

المنصة إما **جاهز**، أو لديها **أمور تحتاج إلى إصلاح**، أو **غير مُعَدّ**:
أساسها (Android SDK، Xcode) غير موجود أصلًا، وهذا ليس عيبًا لمن يختبر منصة
واحدة فقط. البند الموسوم بأنه اختياري لا يعطّل المنصة.

ينظر الفحص من المكان الذي يعمل فيه Sentinel، فيرى ما تراه عملية التشغيل.
الأداة التي لا تعرفها إلا طرفية ما (يضيف ملف بدء تلك الطرفية مجلدها إلى
`PATH`) تكون ناقصة حين يُشغَّل Sentinel من مكان آخر. وأمران آخران يجدهما
ويسهل أن يفوتا: SDK يجده Sentinel في مكانه المعتاد بينما `ANDROID_HOME` غير
مضبوط، وهو ما يحتاج إليه Appium؛ و`JAVA_HOME` يشير إلى مجلد بلا Java.

حين يعمل Appium على حاسوب آخر (`appium_url`)، يُتحقق فقط من أنه يستجيب: لا
يمكن قراءة مشغّلاته من هنا.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

ينتهي الأمر بـ 1 حين يحتاج شيء إلى إصلاح. والمنصة التي لم تُعَدّ قط لا تُحسب إلا
حين تُسمّى: على حاسوب بلا Android SDK ينتهي `sentinel health android` بـ 1 ولا
ينتهي `sentinel health` بذلك.

يعمل الفحص على macOS وLinux وWindows، وما يقوله لتثبيت شيء يناسب النظام
الذي يعمل عليه. على Linux يبحث أيضًا عن KVM الذي يحتاج إليه محاكي Android.
جُرِّب باليد على Mac فقط: أما Linux وWindows فتقوم مقامهما اختبارات.
