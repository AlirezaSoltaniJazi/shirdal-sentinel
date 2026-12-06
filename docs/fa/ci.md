# اجرای کارت‌ها در CI

بخشی از [مستندات Sentinel به فارسی](README.md).

`sentinel ci` گردش‌کارهای GitHub Actions را که کارت‌های یک پروژه را اجرا می‌کنند، یکی برای هر پلتفرم، می‌نویسد در `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| گردش‌کار | اجرا روی | چه می‌کند |
|---|---|---|
| `sentinel-web.yml` | Linux | کارت‌های وب در یک مرورگر، یک job برای هر مرورگر فهرستش |
| `sentinel-api.yml` | Linux | کارت‌های API، بدون مرورگر |
| `sentinel-android.yml` | Linux با KVM | کارت‌های Android روی یک شبیه‌ساز، یک job برای هر نسخهٔ Android فهرستش |
| `sentinel-ios.yml` | macOS | کارت‌های iOS روی یک شبیه‌ساز: جدیدترین iPhone، مگر آنکه یکی نام برده شود |

گردش‌کاری که از قبل هست همان‌طور که هست می‌ماند. این گردش‌کارها یک شروع‌اند: زمان اجرا، مرورگرها و نسخه‌های Android را هر طور خواستید تغییر دهید.

## اکشن

هر گردش‌کار از اکشن مخزن Sentinel استفاده می‌کند، در همان نسخه‌ای که آن را نوشته است. اکشن، Sentinel و آنچه پلتفرم لازم دارد را نصب می‌کند: مرورگر، یا Appium و درایورش. روی macOS یک شبیه‌ساز هم روشن می‌کند. سپس کارت‌های آن پلتفرم را اجرا می‌کند:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| ورودی | پیش‌فرض | چیست |
|---|---|---|
| `platform` | `web` | کارت‌هایی که اجرا می‌شوند، بر اساس پلتفرمشان: `web`, `api`, `android`, `ios` یا `all` |
| `cards` | `cards` | فایل‌ها یا پوشه‌های کارت |
| `browser` | `chromium` | مرورگر کارت‌های وب |
| `simulator` | جدیدترین iPhone | شبیه‌ساز کارت‌های iOS، با نام یا شناسه |
| `markers` | هیچ | فقط کارت‌هایی با این برچسب‌ها، مانند `smoke and not slow` |
| `environment` | محیط پیش‌فرض | محیطی که کارت‌ها متغیرهایش را می‌خوانند |
| `args` | هیچ | آرگومان‌های بیشتر برای pytest، مانند `--sentinel-keep video` |
| `sentinel` | مال پروژه | Sentinel از کجا می‌آید: نسخهٔ فایل `uv.lock` پروژه، وگرنه نسخهٔ خود اکشن؛ یا یک نیازمندی مانند `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` فقط نصب می‌کند، برای کارت‌هایی که در گامی بعدی اجرا می‌شوند |

کارت‌های Android درون گام شبیه‌ساز اجرا می‌شوند. برای همین گردش‌کار Android اکشن را با `run: "false"` فرا می‌خواند و سپس pytest را اجرا می‌کند در
`reactivecircus/android-emulator-runner`.

## رازها

رازی که کارت‌ها می‌خوانند به‌صورت یک متغیر محیطی با همان نام به job می‌رسد. آن را در مخزن زیر **Settings**، **Secrets and variables**، **Actions** اضافه کنید و به گام بدهید:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

دربارهٔ نام‌ها و محیط‌ها: [رازها، متغیرها و دادهٔ آزمون](secrets-and-variables.md). وقتی اجرایی شکست بخورد، گردش‌کار
`.sentinel/runs` را با تصویرهای صفحه و گزارش‌هایش، به‌عنوان یک artifact از job نگه می‌دارد.
