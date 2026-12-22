# Zátěžové testy

Součást [dokumentace Sentinelu v češtině](README.md).

Zátěžový test spouští [kartu API](api-cards.md) s mnoha virtuálními uživateli
najednou a měří, jak si server vede: jak rychle odpovídá, jak často selhává a
kolik požadavků za sekundu zvládne. Prahy karty říkají, co je dost dobré,
takže běh projde nebo selže jako každý jiný test, na vašem počítači i v CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## Jak virtuální uživatel prochází kartu

Každý virtuální uživatel je samostatný klient. Projde kroky karty od prvního
do posledního, počká po dobu pauzy mezi průchody a začne znovu, dokud běh
neskončí:

- Má vlastní relaci, takže cookies, které server nastaví, zůstávají u něj.
- Spojení se serverem drží mezi požadavky otevřené, stejně jako prohlížeč nebo
  aplikace, takže čas na připojení potřebuje jen jeho první požadavek. Když
  server spojení zavře, další požadavek otevře nové. Požadavek, který se
  ztratil, protože server spojení zavřel právě při jeho příchodu, se pošle
  ještě jednou, pokud je to bezpečné (`GET`, `HEAD`, `PUT`, `DELETE`,
  `OPTIONS`), a zpráva uvádí, kolik jich bylo; každý jiný se počítá jako
  neúspěšný. Obyčejný běh karty otevírá spojení pro každý požadavek.
- Hodnotu uchovanou pomocí `save` používají další kroky, stejně jako při
  jednom běhu. Každý průchod začíná bez uchovaných hodnot.
- Když kontrola odpovědi selže, označí předchozí požadavek jako neúspěšný.
  Tvrdá kontrola průchod uživatele ukončí, měkká ho nechá pokračovat.
- Řádky dat se rozdělují mezi uživatele, jeden řádek na průchod.

Součástí zátěžového běhu mohou být jen požadavky, kontroly odpovědi a akce
`wait`: neotevře se žádný prohlížeč a nepoužije se žádná AI. Zátěžový běh
pošle mnohem více požadavků než jeden obyčejný běh, takže karta, která mění
data, například zadává objednávky, je změní mnohokrát.

## Nastavení zátěže karty

Část `load:` říká, jak karta běží pod zátěží. I bez ní lze každou kartu API
spustit pod zátěží s obvyklým nastavením a příkaz může kteroukoli z hodnot
změnit.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Nastavení | Co to je | Výchozí |
|---|---|---|
| `shape` | Jak se během běhu mění počet uživatelů: viz tabulka níže | `load` |
| `users` | Kolik virtuálních uživatelů | `10` |
| `duration` | Jak dlouho se počet uživatelů drží: `30s`, `5m`, `1h` nebo `1h30m` | obvyklá délka daného průběhu |
| `ramp_up` | Za jak dlouho se uživatelé spustí, rovnoměrně jeden po druhém | `10s` |
| `ramp_down` | Za jak dlouho se na konci zastaví | `0s` |
| `think` | Pauza mezi průchody jednoho uživatele: `1s`, nebo `1s-3s` pro náhodnou | `0s` |
| `rows` | `turn` rozděluje řádky dat popořadě, `random` vybere pro každý průchod náhodný | `turn` |
| `thresholds` | Meze, které musí celý běh dodržet, aby prošel | žádné |
| `requests` | Prahy pro jediný požadavek, podle jeho řádku tak, jak ho karta zapisuje | žádné |
| `max_errors` | Běh se po tomto počtu neúspěšných požadavků zastaví | nikdy |
| `stages` | Pro průběh `custom`: části běhu, jedna po druhé | žádné |

## Průběhy běhu

| Průběh | Co uživatelé dělají | Na co odpovídá | Obvyklá délka |
|---|---|---|---|
| `smoke` | Jeden uživatel po krátkou dobu | Funguje karta vůbec, než přijde větší běh? Selže při jediné chybě | 30 s |
| `load` | Náběh na počet uživatelů, držení a zase dolů | Zvládá server dobře provoz, který očekává? | 5 min |
| `stress` | Náběh na počet uživatelů, pak 1,5násobek, dvojnásobek a trojnásobek, pak zpět na původní počet | Kde selže a zotaví se potom? | 10 min |
| `spike` | Desetina uživatelů, pak všichni najednou, pak zase desetina | Přežije náhlý nápor? | 5 min |
| `soak` | Uživatelé drženi dlouhou dobu | Zpomaluje se během hodin nebo mu unikají prostředky? | 1 h |
| `breakpoint` | Stále více uživatelů, až do `users`, dokud není porušen práh | Kolik toho vydrží? | 10 min, nebo dokud neselže |
| `custom` | Fáze, které karta vypisuje | Cokoli jiného | podle fází |

Běh typu stress uvádí každou část zvlášť, takže lze porovnat doby v okamžiku
největšího tlaku s dobami po návratu k obvyklému počtu uživatelů. Běh typu
breakpoint se jednou za sekundu podívá na posledních pět sekund a zastaví se
při prvním prahu, který porušily. Uvede, kolik uživatelů v tu chvíli běželo a
kolik požadavků za sekundu server zvládal. Projde, když až do počtu `users`
nic neselže, proto potřebuje práh pro doby nebo chyby: `rps` se při náběhu
nepočítá, protože běh začíná s jedním uživatelem.

Ve vlastním průběhu každá fáze rovnoměrně změní počet uživatelů na svou
hodnotu za svou dobu. Fáze s nulovou délkou na ni přeskočí hned:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Prahy

| Práh | Co měří | Projde, když je hodnota |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Doba odpovědi: `800ms`, `1.5s` nebo pouhé číslo v milisekundách | nejvýše tato |
| `errors` | Podíl neúspěšných požadavků, například `1%` | nejvýše tato |
| `rps` | Požadavky za sekundu za celý běh | nejméně tato |

`p95: 800ms` znamená, že 95 ze 100 odpovědí přišlo do 800 ms. Požadavek
selže, když nepřijde žádná odpověď, když její stav není ten, který krok
očekává, když nešlo uchovat hodnotu nebo když selže kontrola odpovědi.

Bez prahů nemůže běh selhat kvůli rychlosti ani chybám a zpráva to uvádí.
Upozorní na to i `sentinel check`, který ohlásí také práh v části `requests`,
jenž neodpovídá žádnému požadavku karty.

## Příkaz

Přijímá jednu kartu nebo několik, podle id nebo souboru, případně složku:
každou kartu v ní, která má nastavení zátěže. Více karet běží jedna po druhé a
o tom, jak příkaz skončí, rozhoduje nejhorší z nich. Karta ve složce, kterou
nelze přečíst, příkaz zastaví ještě před prvním během, a stejně tak dvě karty
se stejným id, protože by si navzájem přepsaly zprávy. `Ctrl+C` vynechá karty
za tou, která právě běží.

| Volba | Co dělá |
|---|---|
| `--shape` | Použije tento průběh místo toho z karty |
| `--users`, `--duration`, `--ramp-up`, `--think` | Změní pro tento běh jedno z nastavení zátěže karty |
| `--env ENVIRONMENT` | Prostředí z části Testovací data, jehož hodnoty karta čte |
| `--allow-production` | Spustí běh, i když se prostředí jmenuje `Production`, `prod` nebo `live` |
| `--max-users N` | Nejvyšší povolený počet uživatelů najednou, místo hodnoty z nastavení |
| `--export FORMATS` | Zapíše zprávu také jako `html`, `json`, `csv` nebo `junit`: jeden formát, nebo více oddělených čárkami |
| `--export-to FOLDER` | Kam `--export` zapisuje. Bez této volby: `load-report` |
| `--json FILE` | Zapíše zprávu také do tohoto souboru |
| `--compare RUN` | Selže, když je běh horší než dřívější: `baseline`, id uchovaného běhu, soubor JSON se zprávou nebo složka takových souborů |
| `--tolerance SHARE` | O kolik horší smí být při `--compare` p95 a rychlost. Bez této volby: `20%` |
| `--set-baseline` | Pozdější běhy karty se budou porovnávat s tímto, pokud projde |
| `--quiet` | Vynechá řádek vypisovaný za běhu každou sekundu |

Za běhu řádek vypsaný každou sekundu říká, jak daleko běh je, kolik uživatelů
běží, kolik požadavků za sekundu dostává odpověď a jaké je p95 za posledních
pět sekund. `Ctrl+C` běh zastaví a zpráva ukáže, co se do té doby udělalo.

Příkaz skončí s `0`, když běh prošel, s `1`, když selhal, a s `2`, když
nemohl začít, například kvůli kartě, která běží v prohlížeči, nebo tajemství,
které není nastavené.

## Zpráva

Každý běh se uchová jako soubor v `.sentinel/load/` a příkaz vypíše kde.
Zpráva obsahuje:

- výsledek, průběh, nejvyšší počet uživatelů, jak dlouho běh trval a proč
  skončil;
- požadavky, selhání, rychlost a doby za celý běh;
- totéž pro každý požadavek karty;
- každý práh se svou mezí, naměřenou hodnotou a tím, zda byl dodržen;
- chyby podle druhu a požadavku: jak často nastaly, kdy poprvé a jednu zprávu
  od každé, s tajemstvími skrytými jako v každé zprávě;
- každou sekundu běhu: uživatele, požadavky, selhání, p50, p95 a p99;
- každou část běhu, pokud má průběh více částí;
- u běhu typu breakpoint, kde selhal;
- jak vytížený byl počítač, který zátěž posílal.

Všichni uživatelé běží v jednom procesu Pythonu, který v danou chvíli pracuje
na jednom jádru. Když bylo toto jádro po většinu běhu vytížené, zpráva to
uvede: doby pak mohou ukazovat spíše meze počítače, který zátěž posílal, než
meze serveru. Spusťte z něj méně uživatelů nebo přidejte pauzu mezi průchody.
Když počítači došla spojení, takže ho některé požadavky vůbec neopustily, jsou
tyto chyby uvedené zvlášť a zpráva na to upozorní: spusťte méně uživatelů nebo
mu povolte otevřít více souborů najednou (`ulimit -n`).

## Běhy v čase

Stránka **Výkon** webové aplikace vypisuje všechny uchované zátěžové běhy: z
webové aplikace, z příkazu i zprávy přidané tlačítkem **Importovat zprávu**,
například soubor JSON z jobu v CI. Filtrujte je podle karty, průběhu,
prostředí a výsledku. Pro jednu kartu vykreslí, jak se p95, selhání a rychlost
měnily běh od běhu, vždy i s příslušným prahem.

**Uchovávané běhy** v nastavení platí i pro zátěžové běhy: po běhu se starší
zprávy nad tento počet odstraní. Referenční běh zůstane.

## Je to pomalejší než dřív?

Práh říká, co je dost dobré. Chcete-li si všimnout, že se server zpomalil, i
když je stále dost dobrý, porovnejte běh s dřívějším:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

První příkaz nastaví svůj běh jako referenční běh karty, pokud projde. Ve
webové aplikaci udělá totéž **Nastavit jako referenční** na stránce zprávy.
Druhý selže, když je jeho běh horší než referenční:

| Ukazatel | Horší, když |
|---|---|
| p95 celého běhu i každého požadavku | je o více než 20 % delší, a to nejméně o 10 ms |
| Požadavky za sekundu | je jich o více než 20 % méně |
| Selhání | jejich podíl je vyšší o více než 1 procentní bod |
| Nejvyšší počet uživatelů, u dvou běhů `breakpoint` | je o více než 20 % nižší. Nic jiného pak nerozhoduje |

Referenčním během může být i běh `breakpoint`, který narazil na práh. Při
porovnání s jiným takovým během selže jen tehdy, když server zvládl méně
uživatelů než dříve.

`--tolerance 10%` změní oněch 20 %. Ostatní doby se zobrazují vedle těchto
hodnot, ale nerozhodují. Porovnat lze i dva běhy s jiným průběhem, prostředím
nebo počtem uživatelů a zpráva uvede, že se neshodují.

Ve webové aplikaci postaví **Porovnat s** na stránce zprávy vedle sebe
libovolné dva běhy karty, s grafy vykreslenými přes sebe.

Job v CI začíná bez běhů toho předchozího. Uchovejte zprávu z dobrého běhu v
repozitáři a porovnávejte s ní. Když zadáte složku, každá karta se porovná se
souborem pojmenovaným po ní:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Vytvořte ji na stejném druhu počítače, na jakém se bude porovnávat: notebook a
runner v CI neposílají stejnou zátěž.

## Omezení, která drží běh v bezpečí

- Běh odmítne prostředí s názvem `Production`, `prod` nebo `live`, pokud
  `--allow-production` neřekne, že je to záměr: zátěžový test zpomaluje službu
  jejím skutečným uživatelům.
- Běh spustí najednou nejvýše 500 uživatelů. Pro projekt to změníte v
  `pyproject.toml`, pro jeden běh pomocí `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Zpráva jako soubor

`--export` zapíše zprávu, aby ji mohli číst nebo dál zpracovat ostatní. Ve
webové aplikaci dá stejné soubory **Uložit jako** na stránce zprávy.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Formát | Soubory | Co obsahuje |
|---|---|---|
| `html` | `<card>.html` | Jedna stránka s prahy, grafy a tabulkami. Nepotřebuje síť a z prohlížeče ji lze vytisknout do PDF |
| `json` | `<card>.json` | Celá zpráva. `format` se zvýší, když některá její část změní význam |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Hodnoty každého požadavku a běh sekundu po sekundě |
| `junit` | `<card>.junit.xml` | Jeden test za běh a jeden za každý práh, pro CI server, který zobrazuje výsledky testů |

Tajemství jsou v nich skrytá stejně jako v samotné zprávě.

## V CI

Při porušení prahu skončí příkaz s `1`, takže s ním selže i job. Když dostane
složku, spustí jednu po druhé všechny karty v ní, které mají nastavení zátěže:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Pro GitHub Actions zapíše `sentinel ci` workflow, který to dělá:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` se spouští ručně a jednou týdně, ne při každém pushi:
zátěžový běh trvá minuty a zpomaluje server, kterého se ptá. Hodnoty ukáže na
stránce jobu a zprávy uchová jako artefakt. Akce, kterou používá, přijímá
`load: true`, `cards`, `environment` a další volby příkazu v `args`, například
`--users 50 --duration 2m`. Mají-li prahy platit i pro pull requesty, přidejte
do části `on:` ve workflow `pull_request:` a k tomu krátkou `--duration` nebo
`--shape smoke`.

## Ukázková karta

**Example: Record shop API, load test** se jako pět zákazníků najednou po dvacet
sekund přihlašuje, hledá desky a čte účet na ukázkovém webu. Ukázkový web
spustíte pomocí `uv run sentinel demo`, nebo spusťte webovou aplikaci, která
ho poskytuje také. Při obyčejném běhu projde karta své kroky jednou.

## Co zátěžové testy zatím neumí

- Rozdělit uživatele mezi více počítačů: všichni běží na jednom.
