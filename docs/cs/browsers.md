# Prohlížeč, okno a relace

Součást [dokumentace Sentinelu v češtině](README.md).

**Prohlížeč.** Volí se na stránce Nastavení (nebo pomocí
`[tool.sentinel.browser] name`) a karta si může volbu převzít sama
(`session: {browser: edge}`):

| Název | Prohlížeč | Pochází z |
|---|---|---|
| `chrome` (výchozí) | Google Chrome | Nainstalovaný ve vašem počítači |
| `edge` | Microsoft Edge | Nainstalovaný ve vašem počítači |
| `firefox` | Firefox | Vlastní sestavení Playwrightu |
| `webkit` | Jádro Safari, WebKit | Vlastní sestavení Playwrightu; ne samotná aplikace Safari |
| `chromium` | Chromium | Vlastní sestavení Playwrightu |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Verze, které přicházejí po stabilní | Nainstalovaný ve vašem počítači |

Zkompilované kroky nejsou vázány na prohlížeč, takže tatáž karta běží ve všech.
`uv run playwright install webkit firefox chromium` stáhne sestavení
Playwrightu.

**Verze prohlížeče.** Verze prohlížeče je ta nainstalovaná. Chrome a Edge běží
tak, jak jsou v počítači, a jejich kanály Beta, Dev a Canary jsou samostatné
prohlížeče v seznamu výše. Chromium, Firefox a WebKit přicházejí s
Playwrightem, jedna pevná verze na každé vydání Playwrightu (stránka Systém
ukazuje kterou). Chcete-li použít jinou verzi, nasměrujte
`[tool.sentinel.browser] executable_path` na program toho prohlížeče; musí být
ze stejné rodiny jako `name`.

**Zařízení (responzivní režim).** `device` a `landscape`: tři velikosti
stolního počítače a jedna vlastní, 41 telefonů a 6 tabletů, od iPhonu SE po
iPhone 17 Pro Max a od Pixelu 5 po Pixel 10 Pro XL a řady Galaxy S, A, Z a
Tab. Telefony a tablety přebírají velikost obrazovky, user agent, hustotu
pixelů a dotykové ovládání ze seznamu zařízení Playwrightu, jako responzivní
režim Chrome. Firefox použije velikost, user agent a dotyk, ale nedokáže
přepnout stránku na její mobilní rozložení. Stránka potřebuje značku
`<meta name="viewport">`, aby se rozložila na šířku telefonu, jako na skutečném
telefonu. Karta může mít vlastní zařízení (`session: {device: iphone-16}`).

**User agent.** `user_agent` nahrazuje to, za co se prohlížeč webu vydává, pro
projekt nebo pro jednu kartu (`session: {user_agent: "MyBot/1.0"}`).

**Připojení k internetu.** `network`: `strong` (nezpomalené, výchozí),
`medium` (1,6 Mbit/s, zpoždění 150 ms), `weak` (500 kbit/s, zpoždění 400 ms)
nebo `offline`. Offline funguje v každém prohlížeči; zpomalit připojení lze
požádat jen Chrome, Edge a Chromium, a běh v jiném prohlížeči to řekne a
nespustí se. Krok může připojení změnit uprostřed karty (viz
[Akce se samotným prohlížečem](../steps.md#actions-on-the-browser-itself)).

**Okno.** Každá karta volí v nastavení karty **Viditelné okno (headed)**,
výchozí, nebo **Skryté (headless)** (`session: {headless: true}` v souboru).
`--sentinel-headless` a `--sentinel-headed` přebíjejí každou kartu po dobu
jedné relace. Na stroji bez obrazovky, jako je CI, běží karty vždy headless.

**Relace.** Karta ve výchozím stavu běží v **čisté relaci**: jednorázovém
profilu bez cookies. Chcete-li testovat za přihlášením, vytvořte na stránce
Profily **uložený profil** (nebo
`uv run sentinel profile open work --url https://example.com/login`), přihlaste
se ručně, zavřete okno a vyberte profil v nastavení karty. **Úvodní stránka**
profilu se ukládá s ním a otevře se pokaždé, když otevřete prohlížeč profilu.
Název a úvodní stránku lze později změnit na stránce Profily: každý profil je
uložen pod pevným id, takže přejmenování zachová jeho přihlášení i karty, které
ho používají. Přihlášení se uchovávají zvlášť pro každý prohlížeč. Sentinel
uchovává i relační cookies profilu, které prohlížeč při ukončení obvykle
zapomene, takže přihlášení, která žijí jen v nich, vydrží, dokud relaci
neukončí samotný web.
