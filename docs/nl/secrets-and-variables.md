# Geheimen, variabelen en testgegevens

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

<a id="secrets-and-variables"></a>

## Geheimen en variabelen

Wat van de ene omgeving tot de andere verschilt, hoort niet in een
kaartbestand: het adres van de app, een account, een wachtwoord. Een kaart
noemt ze, zegt uit welke sleutel elk wordt gelezen, en verder niets:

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

In de webapp is dit **Kaartinstellingen › Geheimen en variabelen**: een naam,
de sleutel, een schakelaar **Geheim**, en waar de waarde op deze computer te
vinden is (nooit de waarde zelf). Een nieuwe naam is een variabele, tenzij de
schakelaar aan staat; die gaat vanzelf aan bij een naam als `password` of
`API_KEY`. Hetzelfde geldt voor een nieuwe variabele onder Testgegevens.

### Eén kaart, meerdere omgevingen

Dezelfde kaart draait tegen elke omgeving. Elke omgeving geeft dezelfde
sleutels haar eigen waarden, en een run leest de omgeving die in gebruik is.
De bovenste balk van de webapp toont die omgeving en wisselt haar; op de
opdrachtregel is het `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Een waarde kan op drie plekken worden opgegeven. In `.env` en in de shell
hoort een sleutel met het voorvoegsel van een omgeving alleen bij die
omgeving. Het voorvoegsel is de naam van de omgeving in hoofdletters, met `_`
voor alles wat geen letter of cijfer is, en twee `_` erachter: `UAT__` voor
UAT, `PRE_PROD__` voor Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

De eerste hiervan die een waarde heeft, wint:

| Volgorde | Waar | Goed voor |
|---|---|---|
| 1 | De shell: `UAT__SHOP_URL`, dan `SHOP_URL` | CI, en één run met een andere waarde |
| 2 | `.env` met het voorvoegsel: `UAT__SHOP_URL` | Waarden per omgeving, in een bestand bewaard. Git negeert het bestand. |
| 3 | **Testgegevens › Variabelen**, de omgeving in gebruik: je eigen waarde, dan de permanente | Waarden die in de webapp staan |
| 4 | `.env` zonder voorvoegsel: `SHOP_URL` | Wat in elke omgeving hetzelfde is |

De shell wint dus van bestanden en de webapp, en een waarde voor één omgeving
wint van een waarde voor alle. Elke run legt zijn omgeving vast: de pagina van
de run en het rapport in de terminal zeggen waar hij draaide.

- De waarde wordt pas in een stap gezet op het moment dat de stap wordt
  uitgevoerd. Ze wordt nooit in de kaart opgeslagen, en Claude krijgt haar
  nooit: een stap wordt gecompileerd met `{{password}}` erin, en elke waarde
  wordt weggehaald uit wat aan Claude wordt gevraagd.
- Staptekst, meldingen, de terminal, het gebeurtenissenbestand en de
  geschiedenis van runs tonen `••••••` op haar plek.
- Een kaart waarvan het geheim geen waarde heeft, start niet: de run mislukt
  meteen en noemt de variabele.
- Een variabele wordt getoond zoals ze is. Een geheim wordt verborgen, net als
  een variabele die Testgegevens als geheim markeert, hoe de kaart haar ook
  noemt.
- `uv run sentinel check` meldt een kaart waarvan de datarijen nog een kolom
  hebben met de naam van een geheim of variabele, en waarschuwt voor een die
  geen stap gebruikt.
- Schermafbeeldingen en video's tonen wat de pagina toont. Een wachtwoordveld
  toont puntjes; een geheim dat in een gewoon veld wordt getypt, is erin te
  lezen.

### Variabelen per omgeving

**Testgegevens › Variabelen** bewaart waarden in de webapp, één set per
omgeving. Kies een omgeving uit de lijst of typ een eigen naam.

De lijst is een instelling. Ze begint met 21 gangbare omgevingen:
Development, Integration, QA, Regression, Staging, UAT, Acceptance,
Validation, Pre-prod, Release Candidate, Training, Demo, Sandbox, Performance,
Chaos, Security, Beta, Canary, Blue / Green, Mirror / Shadow en Production.
Elke naam is een eigen omgeving; geen enkele staat voor een andere. Verander
de lijst in de omgevingen van je project onder
**Instellingen › Omgevingen**, of in `pyproject.toml`, dat het hele team dan
deelt:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

De lijst zegt alleen wat wordt aangeboden. Omgevingen die al zijn toegevoegd,
en hun variabelen, worden er niet door veranderd.

**Persoonlijke en permanente variabelen.** Een variabele is persoonlijk tot je
haar permanent maakt, net als een kaart.

| | Opgeslagen in | In de repository | Wie heeft haar |
|---|---|---|---|
| Persoonlijke variabele (standaard) | `.sentinel/variables.json` | Nee | Jij |
| Permanente variabele | `cards/variables.yaml` | Ja | Iedereen met het project |

Zet **Permanent** aan voor wat het hele team nodig heeft en mag zien, zoals
het adres van elke omgeving. Een geheim kan nooit permanent zijn: het zou in
een bestand staan dat in de repository komt. Je eigen waarde met dezelfde naam
neemt op jouw computer de plaats in van een permanente, zonder die voor
iemand anders te veranderen.

**Importeren en exporteren.** Het tabblad Variabelen importeert een
CSV-bestand en exporteert er een, zodat een set variabelen aan een collega
kan worden gegeven of als startpunt kan worden bewaard. De kolommen zijn
`environment`, `name`, `value`, `secret` en `permanent`; de laatste twee mogen
ontbreken:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Een import voegt nieuwe omgevingen toe, vervangt een variabele met dezelfde
naam, en zegt welke rijen hij heeft weggelaten en waarom. Een rij die onder
`secret` yes noch no zegt, is alleen een geheim als haar naam dat zegt, zoals
`SHOP_PASSWORD`. Een export laat de waarden van geheimen leeg, tenzij je erom
vraagt; een bestand met die waarden bevat elk wachtwoord als platte tekst.
**Voorbeeldbestand** downloadt een klein bestand in deze opmaak.

Eén omgeving is de standaard: runs lezen die. Een andere kan voor een run
worden genoemd:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Elke variabele heeft een naam, een waarde en een schakelaar **Geheim**. Een
geheim wordt versleuteld opgeslagen (Fernet: AES met een HMAC), wordt nooit
meer getoond en is in runs verborgen. Een variabele die geen geheim is, zoals
een adres, wordt getoond zoals ze is.

Persoonlijke variabelen worden opgeslagen in `.sentinel/variables.json`, dat
Git negeert, dus ze blijven op je computer. De sleutel die de geheimen opent,
staat in `~/.sentinel/keys/`, buiten het project: een kopie van de projectmap
neemt hem niet mee, en zonder hem moet een geheim opnieuw worden opgeslagen.
`SENTINEL_KEY` kan de sleutel bevatten in plaats van het bestand. Zet in CI
omgevingsvariabelen met dezelfde namen: die winnen van wat in de webapp is
opgeslagen.

## Testgegevens

De pagina **Testgegevens** heeft twee tabbladen. **Variabelen** bewaart
waarden per omgeving: zie „Geheimen en variabelen". **Verzonnen persoon**
verzint een persoon om formulieren in te vullen: voor- en achternaam,
telefoonnummer (met en zonder landcode), adres, stad, postcode, regio,
e-mailadres, geboortedatum, een UUID en een willekeurig getal van een lengte
die je kiest, elk met een knop Kopiëren. Namen en adressen komen uit de
bibliotheek Faker en zien eruit zoals in het gekozen land; er worden 35 landen
aangeboden, die waarvoor Faker eigen adressen en telefoonnummers heeft.
E-mailadressen gebruiken `example.com`, een domein dat voor voorbeelden is
gereserveerd, tenzij je een eigen opgeeft. Telefoonnummers volgen het patroon
van het land, maar worden niet tegen een echt nummerplan gecontroleerd.
