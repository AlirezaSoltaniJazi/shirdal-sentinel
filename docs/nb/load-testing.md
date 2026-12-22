# Lasttesting

Del av [Sentinel-dokumentasjonen på norsk](README.md).

En lasttest kjører et [API-kort](api-cards.md) med mange virtuelle brukere
samtidig og måler hvordan serveren klarer seg: hvor raskt den svarer, hvor ofte
den feiler, og hvor mange forespørsler per sekund den tåler. Tersklene i kortet
sier hva som er godt nok, så en kjøring består eller feiler som enhver annen
test, på din egen datamaskin eller i CI.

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

## Slik kjører en virtuell bruker et kort

Hver virtuelle bruker er en egen klient. Den kjører trinnene i kortet fra det
første til det siste, tar en tenkepause og begynner på nytt, helt til kjøringen
er over:

- Den har sin egen økt, så informasjonskapslene serveren setter, blir hos den
  brukeren.
- Den holder forbindelsen til serveren åpen mellom forespørslene, slik en
  nettleser eller en app gjør, så bare den første forespørselen bruker tid på å
  koble til. Når serveren lukker forbindelsen, åpner neste forespørsel en ny.
  En forespørsel som gikk tapt fordi serveren lukket forbindelsen idet den kom
  fram, sendes én gang til når det er trygt (`GET`, `HEAD`, `PUT`, `DELETE`,
  `OPTIONS`), og rapporten sier hvor mange det gjaldt. Alle andre regnes som
  mislykkede. En vanlig kjøring av kortet åpner en ny forbindelse for hver
  forespørsel.
- En verdi som beholdes med `save`, brukes av trinnene etter, som i en enkelt
  kjøring. Hver runde starter uten noe beholdt.
- Når en sjekk av et svar feiler, regnes forespørselen før den som mislykket.
  En hard sjekk avslutter brukerens runde; en myk sjekk lar den fortsette.
- Dataradene fordeles mellom brukerne, én rad per runde.

Bare forespørsler, sjekker av et svar og `wait`-handlinger kan være med i en
lastkjøring: ingen nettleser åpnes og ingen KI brukes. En lastkjøring sender
langt flere forespørsler enn en enkelt kjøring, så et kort som endrer data, for
eksempel ett som legger inn bestillinger, endrer dem mange ganger.

## Lastinnstillingene til et kort

Delen `load:` i et kort sier hvordan det kjøres under last. Også uten den kan
ethvert API-kort kjøres under last, med de vanlige innstillingene, og
kommandoen kan endre hver av dem.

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

| Innstilling | Hva det er | Standard |
|---|---|---|
| `shape` | Hvordan antallet brukere endrer seg under kjøringen: se tabellen nedenfor | `load` |
| `users` | Hvor mange virtuelle brukere | `10` |
| `duration` | Hvor lenge brukerne holdes: `30s`, `5m`, `1h` eller `1h30m` | så lenge som formen vanligvis tar |
| `ramp_up` | Hvor lang tid brukerne bruker på å starte, jevnt etter hverandre | `10s` |
| `ramp_down` | Hvor lang tid de bruker på å stoppe til slutt | `0s` |
| `think` | En pause mellom rundene til én bruker: `1s`, eller `1s-3s` for en tilfeldig | `0s` |
| `rows` | `turn` deler ut dataradene i rekkefølge, `random` velger en tilfeldig for hver runde | `turn` |
| `thresholds` | Hva hele kjøringen må holde seg innenfor for å bestå | ingen |
| `requests` | Terskler for én enkelt forespørsel, angitt med linjen slik kortet skriver den | ingen |
| `max_errors` | Kjøringen stopper etter så mange mislykkede forespørsler | aldri |
| `stages` | For formen `custom`: delene av kjøringen, én etter én | ingen |

## Formene en kjøring kan ha

| Form | Hva brukerne gjør | Hva den svarer på | Vanlig lengde |
|---|---|---|---|
| `smoke` | Én bruker en kort stund | Virker kortet i det hele tatt, før en større kjøring? Én feil er nok til at den ikke består | 30 s |
| `load` | Opp til antallet brukere, hold, og ned igjen | Klarer serveren trafikken den forventer? | 5 min |
| `stress` | Opp til antallet brukere, så 1,5, 2 og 3 ganger så mange, og tilbake til utgangspunktet | Hvor brister den, og henter den seg inn igjen etterpå? | 10 min |
| `spike` | En tidel av brukerne, så alle på én gang, så en tidel igjen | Tåler den en plutselig topp? | 5 min |
| `soak` | Brukerne holdt over lang tid | Blir den tregere, eller lekker den, i løpet av timer? | 1 t |
| `breakpoint` | Flere og flere brukere, opp til `users`, til en terskel brytes | Hvor mye tåler den? | 10 min, eller til den brister |
| `custom` | Fasene som kortet angir | Alt annet | fasenes egen |

En stress-kjøring rapporterer hver del av kjøringen for seg, så tidene da
serveren ble presset hardest, kan sammenlignes med tidene da antallet brukere
var tilbake til det vanlige. En breakpoint-kjøring ser på de siste fem
sekundene, én gang i sekundet, og stopper ved den første terskelen de bryter.
Den rapporterer hvor mange brukere som kjørte da, og hvor mange forespørsler
per sekund serveren tok unna. Den består når ingenting brast opp til `users`,
så den trenger en terskel for tider eller feil: `rps` teller ikke mens antallet
stiger, siden den starter med én bruker.

I en egendefinert kjøring flytter hver fase brukerne jevnt til sitt eget antall
på sin egen tid. En fase uten lengde hopper dit med en gang:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Terskler

| Terskel | Hva den måler | Består når |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Svartiden: `800ms`, `1.5s`, eller bare et tall for millisekunder | høyst dette |
| `errors` | Andelen forespørsler som mislyktes, for eksempel `1%` | høyst dette |
| `rps` | Forespørsler per sekund over hele kjøringen | minst dette |

`p95: 800ms` betyr at 95 av 100 svar kom innen 800 ms. En forespørsel mislykkes
når det ikke kom noe svar, når statusen ikke er den trinnet forventer, når en
verdi ikke kunne beholdes, eller når en sjekk av svaret feilet.

Uten noen terskel kan en kjøring ikke feile på hastighet eller feil, og det
sier rapporten fra om. `sentinel check` advarer også om det, og rapporterer en
terskel under `requests` som ikke svarer til noen forespørsel i kortet.

## Kommandoen

Den tar ett eller flere kort, etter id eller fil, eller en mappe: da kjøres
alle kortene i den som har lastinnstillinger. Flere kort kjører etter
hverandre, og det dårligste resultatet avgjør hvordan kommandoen ender. Et kort
i mappen som ikke kan leses, stopper kommandoen før den første kjøringen. Det
gjør også to kort med samme id, siden rapportene deres ville erstattet
hverandre. `Ctrl+C` hopper over kortene etter det som kjører.

| Valg | Hva det gjør |
|---|---|
| `--shape` | Bruker denne formen i stedet for den i kortet |
| `--users`, `--duration`, `--ramp-up`, `--think` | Endrer én av lastinnstillingene i kortet for denne kjøringen |
| `--env ENVIRONMENT` | Miljøet under Testdata som kortet leser verdiene fra |
| `--allow-production` | Kjører selv om miljøet heter `Production`, `prod` eller `live` |
| `--max-users N` | Det høyeste antallet brukere som er tillatt samtidig, i stedet for innstillingen |
| `--export FORMATS` | Skriver også rapporten som `html`, `json`, `csv` eller `junit`: ett format, eller flere med komma mellom |
| `--export-to FOLDER` | Hvor `--export` skriver. Uten dette: `load-report` |
| `--json FILE` | Skriver også rapporten til denne filen |
| `--compare RUN` | Feiler når kjøringen er dårligere enn en tidligere: `baseline`, id-en til en lagret kjøring, JSON-filen til en rapport, eller en mappe med slike filer |
| `--tolerance SHARE` | Hvor mye dårligere `--compare` lar p95 og raten være. Uten dette: `20%` |
| `--set-baseline` | Sammenligner senere kjøringer av kortet med denne, hvis den består |
| `--quiet` | Utelater linjen som skrives én gang i sekundet under kjøringen |

Under kjøringen viser en linje hvert sekund hvor langt den er kommet, hvor
mange brukere som kjører, hvor mange forespørsler som besvares per sekund, og
p95 for de siste fem sekundene. `Ctrl+C` stopper kjøringen, og rapporten viser
det som ble gjort frem til da.

Kommandoen avslutter med `0` når kjøringen besto, `1` når den feilet, og `2`
når den ikke kunne starte, for eksempel fordi kortet kjører i en nettleser
eller en hemmelighet ikke er satt.

## Rapporten

Hver kjøring lagres som en fil under `.sentinel/load/`, og kommandoen skriver
ut hvor. Den inneholder:

- resultatet, formen, det høyeste antallet brukere, hvor lenge den kjørte, og
  hvorfor den sluttet;
- forespørslene, feilene, raten og tidene for hele kjøringen;
- det samme for hver forespørsel i kortet;
- hver terskel med grensen, hva som ble målt, og om den holdt;
- feilene, etter type og forespørsel, med hvor ofte, når den første kom, og én
  melding av hver, med hemmeligheter skjult som i enhver rapport;
- hvert sekund av kjøringen: brukere, forespørsler, feil, p50, p95 og p99;
- hver del av kjøringen, for en form med flere deler;
- for en breakpoint-kjøring, hvor det brast;
- hvor travel datamaskinen som sendte lasten, var.

Alle brukerne kjører i én Python-prosess, som arbeider på én kjerne om gangen.
Var den kjernen opptatt det meste av kjøringen, sier rapporten fra: tidene kan
da vise grensene til datamaskinen som sendte lasten, og ikke serverens. Kjør
færre brukere fra den, eller legg til en tenkepause. Når den gikk tom for
forbindelser, så noen forespørsler aldri kom ut av den, nevnes de feilene for
seg, og rapporten sier fra: kjør færre brukere, eller la den åpne flere filer
samtidig (`ulimit -n`).

## Kjøringer over tid

Siden **Ytelse** i nettappen viser alle lastkjøringer som er lagret: fra
nettappen, fra kommandoen, og rapporter hentet inn med **Importer en rapport**,
for eksempel JSON-filen fra en CI-jobb. Filtrer dem etter kort, form, miljø og
resultat. For ett kort tegner den hvordan p95, feilene og raten har utviklet
seg fra kjøring til kjøring, hver med sin terskel.

**Kjøringer som beholdes** i innstillingene gjelder også for lastkjøringer:
etter en kjøring fjernes de eldre rapportene ut over det antallet. En referanse
blir værende.

## Er den tregere enn før?

En terskel sier hva som er godt nok. For å oppdage at serveren er blitt tregere
mens den fortsatt er god nok, sammenligner du en kjøring med en tidligere:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

Den første kommandoen gjør kjøringen sin til kortets referanse, hvis den
består. I nettappen gjør **Bruk som referanse** på en rapport det samme. Den
andre feiler når kjøringen er dårligere enn referansen:

| Måltall | Dårligere når |
|---|---|
| p95, for hele kjøringen og for hver forespørsel | den er mer enn 20 % lengre, og minst 10 ms lengre |
| Forespørslene per sekund | det er mer enn 20 % færre |
| Feilene | andelen er mer enn 1 prosentpoeng høyere |
| Det høyeste antallet brukere, for to `breakpoint`-kjøringer | det er mer enn 20 % færre. Da er det bare dette som avgjør |

En `breakpoint`-kjøring som brøt en terskel, kan også være referansen.
Sammenlignet med en annen slik kjøring feiler den bare når serveren tålte færre
brukere enn før.

`--tolerance 10%` endrer de 20 prosentene. De andre tidene vises ved siden av
disse og avgjør ikke noe. To kjøringer med ulik form, ulikt miljø eller ulikt
antall brukere kan også sammenlignes, og rapporten sier at de ikke er like.

I nettappen setter **Sammenlign med** på en rapport to valgfrie kjøringer av et
kort side om side, med diagrammene tegnet oppå hverandre.

En CI-jobb starter uten kjøringene fra den forrige. Ta vare på rapporten fra en
god kjøring i repositoryet, og sammenlign med den. Når du oppgir en mappe,
sammenlignes hvert kort med filen som har samme navn:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Lag den på samme slags datamaskin som den du sammenligner på: en bærbar
datamaskin og en CI-runner sender ikke den samme lasten.

## Grenser som holder en kjøring trygg

- En kjøring avviser et miljø som heter `Production`, `prod` eller `live`, med
  mindre `--allow-production` sier at det er meningen: en lasttest gjør en
  tjeneste tregere for de virkelige brukerne.
- En kjøring starter høyst 500 brukere samtidig. Endre det for prosjektet i
  `pyproject.toml`, eller for én kjøring med `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Rapporten som fil

`--export` skriver rapporten så andre kan lese den eller arbeide videre med
den. I nettappen gir **Lagre som** på siden til en rapport de samme filene.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Format | Filer | Hva som er i det |
|---|---|---|
| `html` | `<card>.html` | Én side med terskler, diagrammer og tabeller. Den trenger ikke nettverk og kan skrives ut til PDF fra en nettleser |
| `json` | `<card>.json` | Hele rapporten. `format` øker når en del av den får en ny betydning |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Tallene for hver forespørsel, og kjøringen sekund for sekund |
| `junit` | `<card>.junit.xml` | Én test for kjøringen og én for hver terskel, for en CI-server som viser testresultater |

Hemmeligheter er skjult i dem slik de er i selve rapporten.

## I CI

Kommandoen avslutter med `1` når en terskel brytes, så jobben feiler med den.
Når du oppgir en mappe, kjører den alle kortene i den som har
lastinnstillinger, ett etter ett:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

For GitHub Actions skriver `sentinel ci` en arbeidsflyt som gjør dette:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` startes for hånd og én gang i uken, ikke ved hver push: en
lastkjøring tar flere minutter og gjør serveren den spør, tregere. Den viser
tallene på jobbens side og beholder rapportene som en artefakt. Handlingen den
bruker, tar `load: true`, `cards`, `environment`, og flere valg til kommandoen
i `args`, for eksempel `--users 50 --duration 2m`. Vil du at pull requester
skal holde tersklene, legger du til `pull_request:` under `on:` i
arbeidsflyten, med en kort `--duration` eller `--shape smoke`.

## Eksempelkort

**Example: Record shop API, load test** logger inn, søker i platene og leser
kontoen som fem kunder samtidig i tjue sekunder, mot demonettstedet. Start
demonettstedet med `uv run sentinel demo`, eller med nettappen, som også
serverer det. I en vanlig kjøring går kortet gjennom trinnene sine én gang.

## Hva lasttester ikke gjør ennå

- Alle brukerne kjører på én datamaskin.
