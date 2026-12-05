# Tajemství, proměnné a testovací data

Součást [dokumentace Sentinelu v češtině](README.md).

<a id="secrets-and-variables"></a>

## Tajemství a proměnné

Co se liší od jednoho prostředí k druhému, nepatří do souboru karty: adresa
aplikace, účet, heslo. Karta je pojmenuje, řekne, z kterého klíče se každé
čte, a nic víc:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

Ve webové aplikaci je to **Nastavení karty › Tajemství a proměnné**: název,
klíč, přepínač **Tajné** a místo, kde je hodnota na tomto počítači (nikdy
hodnota samotná). Nový název je proměnná, pokud přepínač není zapnutý; ten se
sám zapne u názvu jako `password` nebo `API_KEY`. Totéž platí pro novou
proměnnou v Testovacích datech.

### Jedna karta, více prostředí

Stejná karta běží proti jakémukoli prostředí. Každé prostředí dává stejným
klíčům vlastní hodnoty a běh čte prostředí, které se právě používá. Horní
lišta webové aplikace toto prostředí ukazuje a přepíná; na příkazové řádce
je to `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Hodnotu lze zadat na třech místech. V `.env` a v shellu patří klíč s
předponou prostředí jen tomuto prostředí. Předpona je název prostředí
velkými písmeny, s `_` za vše, co není písmeno ani číslice, a dvěma `_` za
ním: `UAT__` pro UAT, `PRE_PROD__` pro Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Vyhrává první z nich, které má hodnotu:

| Pořadí | Kde | Vhodné pro |
|---|---|---|
| 1 | Shell: `UAT__SHOP_URL`, pak `SHOP_URL` | CI a jeden běh s jinou hodnotou |
| 2 | `.env` s předponou: `UAT__SHOP_URL` | Hodnoty pro každé prostředí, uložené v souboru. Git soubor ignoruje. |
| 3 | **Testovací data › Proměnné**, používané prostředí: vaše vlastní hodnota, pak trvalá | Hodnoty uložené ve webové aplikaci |
| 4 | `.env` bez předpony: `SHOP_URL` | Co je stejné v každém prostředí |

Shell tedy vyhrává nad soubory a webovou aplikací a hodnota pro jedno
prostředí vyhrává nad hodnotou pro všechna. Každý běh si zaznamená své
prostředí: stránka běhu a zpráva v terminálu říkají, kde běžel.

- Hodnota se do kroku vloží až ve chvíli, kdy se krok provádí. Nikdy se
  neukládá do karty a Claude ji nikdy nedostane: krok se zkompiluje s
  `{{password}}` uvnitř a každá hodnota se odstraní z toho, na co se Claude
  ptá.
- Texty kroků, zprávy, terminál, soubor událostí a historie běhů na jejím
  místě ukazují `••••••`.
- Karta, jejíž tajemství nemá hodnotu, nezačne: běh hned selže a uvede
  proměnnou.
- Proměnná se ukazuje tak, jak je. Tajemství je skryté, a stejně tak
  proměnná, kterou Testovací data označí jako tajnou, ať ji karta nazývá
  jakkoli.
- `uv run sentinel check` hlásí kartu, jejíž řádky dat stále mají sloupec s
  názvem tajemství nebo proměnné, a varuje před takovým, které žádný krok
  nepoužívá.
- Snímky obrazovky a videa ukazují, co ukazuje stránka. Pole pro heslo
  ukazuje tečky; tajemství napsané do obyčejného pole se v nich dá přečíst.

### Proměnné pro každé prostředí

**Testovací data › Proměnné** drží hodnoty ve webové aplikaci, jednu sadu
pro každé prostředí. Vyberte prostředí ze seznamu nebo napište vlastní
název.

Seznam je nastavení. Začíná 21 běžnými prostředími: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow a Production. Každý název je
samostatné prostředí; žádný nezastupuje jiný. Změňte seznam na prostředí
svého projektu v **Nastavení › Prostředí**, nebo v `pyproject.toml`, které
pak sdílí celý tým:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

Seznam říká jen, co se nabízí. Prostředí, která už byla přidána, a jejich
proměnné jím změněny nejsou.

**Osobní a trvalé proměnné.** Proměnná je osobní, dokud ji neuděláte
trvalou, stejně jako kartu.

| | Uložena v | V repozitáři | Kdo ji má |
|---|---|---|---|
| Osobní proměnná (výchozí) | `.sentinel/variables.json` | Ne | Vy |
| Trvalá proměnná | `cards/variables.yaml` | Ano | Všichni s projektem |

Zapněte **Trvalá** pro to, co celý tým potřebuje a smí vidět, například
adresu každého prostředí. Tajemství nikdy nemůže být trvalé: stálo by v
souboru, který jde do repozitáře. Vaše vlastní hodnota se stejným názvem na
vašem počítači nahradí trvalou, aniž by ji změnila pro kohokoli jiného.

**Import a export.** Karta Proměnné importuje soubor CSV a jeden exportuje,
takže sadu proměnných lze předat kolegovi nebo uchovat jako výchozí bod.
Sloupce jsou `environment`, `name`, `value`, `secret` a `permanent`; poslední
dva lze vynechat:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Import přidá nová prostředí, nahradí proměnnou se stejným názvem a řekne,
které řádky vynechal a proč. Řádek, který pod `secret` neříká ani yes, ani
no, je tajemstvím jen tehdy, když to říká jeho název, jako
`SHOP_PASSWORD`. Export nechá hodnoty tajemství prázdné, pokud o ně
nepožádáte; soubor s nimi obsahuje každé heslo jako prostý text.
**Ukázkový soubor** stáhne malý soubor v tomto uspořádání.

Jedno prostředí je výchozí: běhy čtou to. Jiné lze pro běh uvést:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Každá proměnná má název, hodnotu a přepínač **Tajné**. Tajemství se ukládá
zašifrované (Fernet: AES s HMAC), už se nikdy neukáže a v bězích je skryté.
Proměnná, která není tajemstvím, například adresa, se ukazuje tak, jak je.

Osobní proměnné se ukládají do `.sentinel/variables.json`, které Git
ignoruje, takže zůstávají na vašem počítači. Klíč, který tajemství otevírá,
je uložen v `~/.sentinel/keys/`, mimo projekt: kopie složky projektu ho s
sebou nenese, a bez něj se tajemství musí uložit znovu. `SENTINEL_KEY` může
obsahovat klíč místo souboru. V CI nastavte proměnné prostředí se stejnými
názvy: vyhrávají nad tím, co je uloženo ve webové aplikaci.

## Testovací data

Stránka **Testovací data** má dvě karty. **Proměnné** drží hodnoty pro každé
prostředí: viz „Tajemství a proměnné“. **Smyšlená osoba** vymyslí osobu pro
vyplňování formulářů: jméno a příjmení, telefonní číslo (s předvolbou země i
bez ní), adresu, město, PSČ, kraj, e-mailovou adresu, datum narození, UUID a
náhodné číslo zvolené délky, každé s tlačítkem Kopírovat. Jména a adresy
pocházejí z knihovny Faker a vypadají jako v zvolené zemi; nabízí se 35 zemí,
ty, pro které má Faker vlastní adresy a telefonní čísla. E-mailové adresy
používají `example.com`, doménu vyhrazenou pro příklady, pokud nezadáte
vlastní. Telefonní čísla odpovídají vzoru země, ale nekontrolují se proti
skutečnému číslovacímu plánu.
