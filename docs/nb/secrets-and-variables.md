# Hemmeligheter, variabler og testdata

Del av [Sentinel-dokumentasjonen på norsk](README.md).

<a id="secrets-and-variables"></a>

## Hemmeligheter og variabler

Det som er forskjellig fra ett miljø til et annet, hører ikke hjemme i en
kortfil: adressen til appen, en konto, et passord. Et kort nevner dem, sier
hvilken nøkkel hver leses fra, og ikke noe mer:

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

I nettappen er dette **Kortinnstillinger › Hemmeligheter og variabler**: et
navn, nøkkelen, en bryter **Hemmelig**, og hvor verdien finnes på denne
datamaskinen (aldri selve verdien). Et nytt navn er en variabel med mindre
bryteren er på; den slår seg på selv for et navn som `password` eller
`API_KEY`. Det samme gjelder en ny variabel under Testdata.

### Ett kort, flere miljøer

Det samme kortet kjører mot ethvert miljø. Hvert miljø gir de samme nøklene
sine egne verdier, og en kjøring leser miljøet som er i bruk. Den øverste
linjen i nettappen viser det miljøet og bytter det; på kommandolinjen er det
`--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

En verdi kan gis på tre steder. I `.env` og i skallet hører en nøkkel med et
miljøs prefiks bare til det miljøet. Prefikset er miljøets navn med store
bokstaver, med `_` for alt som ikke er en bokstav eller et siffer, og to `_`
etter: `UAT__` for UAT, `PRE_PROD__` for Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Det første av disse som har en verdi, vinner:

| Rekkefølge | Hvor | Godt for |
|---|---|---|
| 1 | Skallet: `UAT__SHOP_URL`, så `SHOP_URL` | CI, og én kjøring med en annen verdi |
| 2 | `.env` med prefikset: `UAT__SHOP_URL` | Verdier per miljø, holdt i en fil. Git overser filen. |
| 3 | **Testdata › Variabler**, miljøet i bruk: din egen verdi, så den permanente | Verdier holdt i nettappen |
| 4 | `.env` uten prefiks: `SHOP_URL` | Det som er likt i alle miljøer |

Skallet slår altså filer og nettappen, og en verdi for ett miljø slår en verdi
for alle. Hver kjøring noterer miljøet sitt: siden til kjøringen og rapporten i
terminalen sier hvor den kjørte.

- Verdien settes inn i et trinn bare i det øyeblikket trinnet utføres. Den
  lagres aldri i kortet, og Claude får den aldri: et trinn kompileres med
  `{{password}}` i seg, og hver verdi tas ut av det Claude blir spurt om.
- Trinntekster, meldinger, terminalen, hendelsesfilen og historikken over
  kjøringer viser `••••••` i stedet.
- Et kort der hemmeligheten ikke har noen verdi, starter ikke: kjøringen
  feiler med en gang og nevner variabelen.
- En variabel vises som den er. En hemmelighet skjules, og det samme gjør en
  variabel som Testdata merker som hemmelig, uansett hva kortet kaller den.
- `uv run sentinel check` rapporterer et kort der dataradene fortsatt har en
  kolonne med navnet til en hemmelighet eller variabel, og advarer om en som
  ingen trinn bruker.
- Skjermbilder og videoer viser det siden viser. Et passordfelt viser prikker;
  en hemmelighet skrevet inn i et vanlig felt kan leses i dem.

### Variabler per miljø

**Testdata › Variabler** holder verdier i nettappen, ett sett per miljø. Velg
et miljø fra listen eller skriv et eget navn.

Listen er en innstilling. Den starter med 21 vanlige miljøer: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow og Production. Hvert navn er et
eget miljø; ingen står for et annet. Endre listen til miljøene prosjektet ditt
har under **Innstillinger › Miljøer**, eller i `pyproject.toml`, som hele
teamet da deler:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

Listen sier bare hva som tilbys. Miljøer som allerede er lagt til, og
variablene deres, endres ikke av den.

**Personlige og permanente variabler.** En variabel er personlig til du gjør
den permanent, på samme måte som et kort.

| | Lagret i | I repoet | Hvem har den |
|---|---|---|---|
| Personlig variabel (standard) | `.sentinel/variables.json` | Nei | Du |
| Permanent variabel | `cards/variables.yaml` | Ja | Alle med prosjektet |

Slå på **Permanent** for det hele teamet trenger og kan se, som adressen til
hvert miljø. En hemmelighet kan aldri være permanent: den ville stått i en fil
som sjekkes inn. Din egen verdi med samme navn tar plassen til en permanent på
din datamaskin, uten å endre den for noen andre.

**Import og eksport.** Fanen Variabler importerer en CSV-fil og eksporterer
en, så et sett variabler kan gis til en kollega eller holdes som
utgangspunkt. Kolonnene er `environment`, `name`, `value`, `secret` og
`permanent`; de to siste kan utelates:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

En import legger til nye miljøer, erstatter en variabel med samme navn, og
sier hvilke rader den utelot og hvorfor. En rad som verken sier yes eller no
under `secret`, er en hemmelighet bare når navnet sier det, som
`SHOP_PASSWORD`. En eksport lar verdiene til hemmeligheter stå tomme med
mindre du ber om dem; en fil med dem inneholder hvert passord i klartekst.
**Eksempelfil** laster ned en liten fil i dette oppsettet.

Ett miljø er standard: kjøringer leser det. Et annet kan nevnes for en
kjøring:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Hver variabel har et navn, en verdi og en bryter **Hemmelig**. En hemmelighet
lagres kryptert (Fernet: AES med en HMAC), vises aldri igjen og skjules i
kjøringer. En variabel som ikke er en hemmelighet, som en adresse, vises som
den er.

Personlige variabler lagres i `.sentinel/variables.json`, som Git overser, så
de blir på datamaskinen din. Nøkkelen som åpner hemmelighetene, holdes i
`~/.sentinel/keys/`, utenfor prosjektet: en kopi av prosjektmappen tar den
ikke med, og uten den må en hemmelighet lagres på nytt. `SENTINEL_KEY` kan
holde nøkkelen i stedet for filen. I CI setter du miljøvariabler med de samme
navnene: de vinner over det som er lagret i nettappen.

## Testdata

Siden **Testdata** har to faner. **Variabler** holder verdier per miljø: se
«Hemmeligheter og variabler». **Oppdiktet person** dikter opp en person for å
fylle ut skjemaer: for- og etternavn, telefonnummer (med og uten landskode),
adresse, by, postnummer, region, e-postadresse, fødselsdato, en UUID og et
tilfeldig tall med en lengde du velger, hver med en Kopier-knapp. Navn og
adresser kommer fra biblioteket Faker og ser ut som i det valgte landet; 35
land tilbys, de Faker har egne adresser og telefonnumre for. E-postadresser
bruker `example.com`, et domene satt av til eksempler, med mindre du gir ditt
eget. Telefonnumre følger landets mønster, men sjekkes ikke mot en ekte
nummerplan.
