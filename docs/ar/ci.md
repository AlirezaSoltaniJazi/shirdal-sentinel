# تشغيل البطاقات في CI

جزء من [توثيق Sentinel بالعربية](README.md).

`sentinel ci` يكتب مسارات عمل GitHub Actions التي تشغّل بطاقات المشروع، واحدًا لكل منصة، في `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| مسار العمل | يعمل على | ما يفعله |
|---|---|---|
| `sentinel-web.yml` | Linux | بطاقات الويب في متصفح، مهمة لكل متصفح في قائمته |
| `sentinel-api.yml` | Linux | بطاقات API، بلا متصفح |
| `sentinel-android.yml` | Linux مع KVM | بطاقات Android على محاكٍ، مهمة لكل إصدار Android في قائمته |
| `sentinel-ios.yml` | macOS | بطاقات iOS على محاكٍ: أحدث iPhone، ما لم يُسمَّ غيره |

مسار العمل الموجود مسبقًا يُترك كما هو. مسارات العمل هذه بداية: غيّر كما تشاء متى تعمل، والمتصفحات، وإصدارات Android.

## الإجراء

يستخدم كل مسار عمل الإجراء الموجود في مستودع Sentinel، بالإصدار الذي كتبه. يثبّت الإجراء Sentinel وما تحتاجه المنصة: المتصفح، أو Appium ومشغّله. وعلى macOS يشغّل محاكيًا أيضًا. ثم يشغّل بطاقات تلك المنصة:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| المُدخل | الافتراضي | ما هو |
|---|---|---|
| `platform` | `web` | البطاقات التي تُشغَّل، حسب منصتها: `web`, `api`, `android`, `ios` أو `all` |
| `cards` | `cards` | ملفات البطاقات أو مجلداتها |
| `browser` | `chromium` | متصفح بطاقات الويب |
| `simulator` | أحدث iPhone | محاكي بطاقات iOS، باسمه أو معرّفه |
| `markers` | لا شيء | البطاقات ذات هذه الوسوم فقط، مثل `smoke and not slow` |
| `environment` | البيئة الافتراضية | البيئة التي تقرأ البطاقات متغيراتها |
| `args` | لا شيء | المزيد لـ pytest، مثل `--sentinel-keep video` |
| `sentinel` | ما في المشروع | من أين يأتي Sentinel: الإصدار في ملف `uv.lock` الخاص بالمشروع، وإلا فإصدار الإجراء نفسه؛ أو متطلب مثل `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` يثبّت فقط، للبطاقات التي تعمل في خطوة لاحقة |

تعمل بطاقات Android داخل خطوة المحاكي. لذلك يستدعي مسار عمل Android الإجراء مع `run: "false"`، ثم يشغّل pytest في
`reactivecircus/android-emulator-runner`.

## الأسرار

السر الذي تقرؤه البطاقات يصل إلى المهمة كمتغير بيئة بالاسم نفسه. أضفه في المستودع تحت **Settings** و**Secrets and variables** و**Actions**، ثم مرّره إلى الخطوة:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

المزيد عن الأسماء والبيئات: [الأسرار والمتغيرات وبيانات الاختبار](secrets-and-variables.md). عندما يفشل تشغيل، يحتفظ مسار العمل بـ
`.sentinel/runs` مع لقطات الشاشة والسجلات، كأثر (artifact) للمهمة.
