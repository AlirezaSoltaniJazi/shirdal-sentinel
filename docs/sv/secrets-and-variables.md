# Hemligheter, variabler och testdata

Del av [Sentinels dokumentation på svenska](README.md).

<a id="secrets-and-variables"></a>

## Hemligheter och variabler

Det som skiljer sig från en miljö till nästa hör inte hemma i en kortfil:
appens adress, ett konto, ett lösenord. Ett kort namnger dem, säger vilken
nyckel var och en läses från, och inget mer:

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

I webbappen är det här **Kortinställningar › Hemligheter och variabler**: ett
namn, nyckeln, en brytare **Hemlig**, och var värdet finns på den här datorn
(aldrig själva värdet). Ett nytt namn är en variabel om inte brytaren är på;
den slår på sig själv för ett namn som `password` eller `API_KEY`. Detsamma
gäller en ny variabel under Testdata.

### Ett kort, flera miljöer

Samma kort körs mot vilken miljö som helst. Varje miljö ger samma nycklar
sina egna värden, och en körning läser miljön som används. Den översta raden i
webbappen visar den miljön och byter den; på kommandoraden är det `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Ett värde kan ges på tre ställen. I `.env` och i skalet hör en nyckel med en
miljös prefix bara till den miljön. Prefixet är miljöns namn med versaler,
med `_` för allt som inte är en bokstav eller en siffra, och två `_` efter:
`UAT__` för UAT, `PRE_PROD__` för Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Det första av dessa som har ett värde vinner:

| Ordning | Var | Bra för |
|---|---|---|
| 1 | Skalet: `UAT__SHOP_URL`, sedan `SHOP_URL` | CI, och en körning med ett annat värde |
| 2 | `.env` med prefixet: `UAT__SHOP_URL` | Värden per miljö, sparade i en fil. Git ignorerar filen. |
| 3 | **Testdata › Variabler**, miljön som används: ditt eget värde, sedan det permanenta | Värden som sparas i webbappen |
| 4 | `.env` utan prefix: `SHOP_URL` | Det som är lika i alla miljöer |

Skalet slår alltså filer och webbappen, och ett värde för en miljö slår ett
värde för alla. Varje körning noterar sin miljö: körningens sida och
rapporten i terminalen säger var den kördes.

- Värdet sätts in i ett steg först i det ögonblick steget utförs. Det sparas
  aldrig i kortet, och Claude får det aldrig: ett steg kompileras med
  `{{password}}` i, och varje värde tas bort ur det Claude tillfrågas om.
- Stegtexter, meddelanden, terminalen, händelsefilen och historiken över
  körningar visar `••••••` i dess ställe.
- Ett kort vars hemlighet saknar värde startar inte: körningen misslyckas
  direkt och namnger variabeln.
- En variabel visas som den är. En hemlighet döljs, och det gör också en
  variabel som Testdata märker som hemlig, vad kortet än kallar den.
- `uv run sentinel check` rapporterar ett kort vars datarader fortfarande har
  en kolumn med namnet på en hemlighet eller variabel, och varnar för en som
  inget steg använder.
- Skärmbilder och videor visar det sidan visar. Ett lösenordsfält visar
  punkter; en hemlighet som skrivs i ett vanligt fält kan läsas i dem.

### Variabler per miljö

**Testdata › Variabler** håller värden i webbappen, en uppsättning per miljö.
Välj en miljö i listan eller skriv ett eget namn.

Listan är en inställning. Den börjar med 21 vanliga miljöer: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow och Production. Varje namn är en
egen miljö; ingen står för en annan. Ändra listan till de miljöer ditt projekt
har under **Inställningar › Miljöer**, eller i `pyproject.toml`, som hela
teamet då delar:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

Listan säger bara vad som erbjuds. Miljöer som redan lagts till, och deras
variabler, ändras inte av den.

**Personliga och permanenta variabler.** En variabel är personlig tills du
gör den permanent, på samma sätt som ett kort.

| | Sparad i | I repot | Vem har den |
|---|---|---|---|
| Personlig variabel (standard) | `.sentinel/variables.json` | Nej | Du |
| Permanent variabel | `cards/variables.yaml` | Ja | Alla med projektet |

Slå på **Permanent** för det hela teamet behöver och får se, som adressen till
varje miljö. En hemlighet kan aldrig vara permanent: den skulle stå i en fil
som checkas in. Ditt eget värde med samma namn tar en permanents plats på din
dator, utan att ändra den för någon annan.

**Import och export.** Fliken Variabler importerar en CSV-fil och exporterar
en, så att en uppsättning variabler kan lämnas över till en kollega eller
sparas som utgångspunkt. Kolumnerna är `environment`, `name`, `value`,
`secret` och `permanent`; de två sista kan utelämnas:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

En import lägger till nya miljöer, ersätter en variabel med samma namn och
säger vilka rader den utelämnade och varför. En rad som varken säger yes eller
no under `secret` är en hemlighet bara när dess namn säger det, som
`SHOP_PASSWORD`. En export lämnar hemligheternas värden tomma om du inte ber
om dem; en fil med dem innehåller varje lösenord i klartext. **Exempelfil**
laddar ner en liten fil i det här formatet.

En miljö är standard: körningar läser den. En annan kan anges för en
körning:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Varje variabel har ett namn, ett värde och en brytare **Hemlig**. En
hemlighet sparas krypterad (Fernet: AES med en HMAC), visas aldrig igen och
döljs i körningar. En variabel som inte är en hemlighet, som en adress, visas
som den är.

Personliga variabler sparas i `.sentinel/variables.json`, som Git ignorerar,
så de stannar på din dator. Nyckeln som öppnar hemligheterna hålls i
`~/.sentinel/keys/`, utanför projektet: en kopia av projektmappen tar inte med
den, och utan den måste en hemlighet sparas igen. `SENTINEL_KEY` kan hålla
nyckeln i stället för filen. I CI sätter du miljövariabler med samma namn: de
vinner över det som sparats i webbappen.

## Testdata

Sidan **Testdata** har två flikar. **Variabler** håller värden per miljö: se
”Hemligheter och variabler”. **Påhittad person** hittar på en person för att
fylla i formulär: för- och efternamn, telefonnummer (med och utan landskod),
adress, ort, postnummer, region, e-postadress, födelsedatum, ett UUID och ett
slumptal med en längd du väljer, var och en med en Kopiera-knapp. Namn och
adresser kommer från biblioteket Faker och ser ut som i det valda landet; 35
länder erbjuds, de som Faker har egna adresser och telefonnummer för.
E-postadresser använder `example.com`, en domän reserverad för exempel, om du
inte anger en egen. Telefonnummer följer landets mönster men kontrolleras inte
mot en riktig nummerplan.
