# Loadtests

Onderdeel van de [documentatie van Sentinel in het Nederlands](README.md).

Een loadtest draait een [API-kaart](api-cards.md) met veel virtuele gebruikers
tegelijk en meet hoe de server zich houdt: hoe snel hij antwoordt, hoe vaak het
misgaat en hoeveel verzoeken per seconde hij aankan. De drempelwaarden van de
kaart zeggen wat goed genoeg is, dus een run slaagt of mislukt zoals elke andere
test, op je computer of in CI.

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

## Hoe een virtuele gebruiker een kaart draait

Elke virtuele gebruiker is een eigen client. Hij doorloopt de stappen van de
kaart van de eerste tot de laatste, pauzeert dan voor de denktijd en begint
opnieuw, tot de run eindigt:

- Hij heeft een eigen sessie, dus de cookies die een server zet, blijven bij die
  gebruiker.
- Hij houdt zijn verbinding met de server open tussen verzoeken, zoals een
  browser of een app dat doet, dus alleen zijn eerste verzoek heeft tijd nodig
  om verbinding te maken. Als de server de verbinding sluit, opent het volgende
  verzoek een nieuwe. Een verzoek dat verloren ging omdat de server de
  verbinding sloot net toen het aankwam, wordt nog één keer verstuurd als dat
  veilig is (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), en het rapport zegt
  hoeveel dat er waren; elk ander telt als mislukt. Een gewone run van de kaart
  opent voor elk verzoek een verbinding.
- Een waarde die met `save` is bewaard, wordt gebruikt door de stappen erna,
  zoals in een enkele run. Elke ronde begint zonder bewaarde waarden.
- Als een controle van een antwoord faalt, telt het verzoek ervoor als mislukt.
  Een harde controle beëindigt de ronde van de gebruiker; bij een zachte gaat
  de ronde door.
- De gegevensrijen worden over de gebruikers verdeeld, één rij per ronde.

Alleen verzoeken, controles van een antwoord en `wait`-acties kunnen deel zijn
van een loadrun: er opent geen browser en er wordt geen AI gebruikt. Een loadrun
verstuurt veel meer verzoeken dan een enkele run, dus een kaart die gegevens
wijzigt, zoals een die bestellingen plaatst, wijzigt ze vele malen.

## De loadtestinstellingen van een kaart

Het deel `load:` van een kaart zegt hoe die onder belasting draait. Ook zonder
dat deel kan elke API-kaart onder belasting draaien met de gebruikelijke
instellingen, en de opdracht kan elk daarvan wijzigen.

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

| Instelling | Wat het is | Standaard |
|---|---|---|
| `shape` | Hoe het aantal gebruikers tijdens de run verandert: zie de tabel hieronder | `load` |
| `users` | Hoeveel virtuele gebruikers | `10` |
| `duration` | Hoelang de gebruikers worden vastgehouden: `30s`, `5m`, `1h` of `1h30m` | zo lang als de vorm gewoonlijk duurt |
| `ramp_up` | Hoelang het starten van de gebruikers duurt, gelijkmatig na elkaar | `10s` |
| `ramp_down` | Hoelang het stoppen aan het eind duurt | `0s` |
| `think` | Een pauze tussen de rondes van één gebruiker: `1s`, of `1s-3s` voor een willekeurige | `0s` |
| `rows` | `turn` deelt de gegevensrijen op volgorde uit, `random` kiest er elke ronde een | `turn` |
| `thresholds` | Waar de hele run binnen moet blijven om te slagen | geen |
| `requests` | Drempelwaarden voor één afzonderlijk verzoek, bij zijn regel zoals de kaart die schrijft | geen |
| `max_errors` | De run stopt na dit aantal mislukte verzoeken | nooit |
| `stages` | Voor de vorm `custom`: de delen van de run, na elkaar | geen |

## Vormen van een run

| Vorm | Wat de gebruikers doen | Welke vraag hij beantwoordt | Gebruikelijke duur |
|---|---|---|---|
| `smoke` | Eén gebruiker, kort | Werkt de kaart überhaupt, vóór een grotere run? Eén fout laat hem mislukken | 30 s |
| `load` | Omhoog naar het aantal gebruikers, vasthouden en weer omlaag | Kan de server het verkeer aan dat hij verwacht? | 5 min |
| `stress` | Omhoog naar het aantal gebruikers, dan 1,5, 2 en 3 keer zoveel, dan terug naar het aantal gebruikers | Waar gaat het mis, en herstelt hij zich daarna? | 10 min |
| `spike` | Een tiende van de gebruikers, dan allemaal tegelijk, dan weer een tiende | Overleeft hij een plotselinge piek? | 5 min |
| `soak` | De gebruikers lange tijd vastgehouden | Wordt hij in de loop van uren trager, of lekt hij? | 1 uur |
| `breakpoint` | Steeds meer gebruikers, tot `users`, totdat een drempelwaarde niet wordt gehaald | Hoeveel kan hij aan? | 10 min, of tot het misgaat |
| `custom` | De fasen die de kaart noemt | Al het andere | die van de fasen |

Een stress-run rapporteert elk deel van de run apart. Zo kun je de tijden onder
de zwaarste belasting vergelijken met de tijden toen hij weer op het gewone
aantal gebruikers zat. Een breakpoint-run kijkt één keer per seconde naar de
laatste vijf seconden en stopt bij de eerste drempelwaarde die daarin niet wordt
gehaald. Hij rapporteert hoeveel gebruikers er toen draaiden en hoeveel
verzoeken per seconde de server aankon. Hij slaagt als er tot `users` niets
misging, en heeft dus een drempelwaarde voor tijden of fouten nodig: `rps` telt
niet mee tijdens het klimmen, omdat hij met één gebruiker begint.

In een aangepaste run brengt elke fase de gebruikers gelijkmatig naar haar eigen
aantal, in haar eigen tijd. Een fase zonder duur springt er meteen naartoe:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Drempelwaarden

| Drempelwaarde | Wat hij meet | Slaagt bij |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | De tijd van een antwoord: `800ms`, `1.5s`, of alleen een aantal milliseconden | hoogstens dit |
| `errors` | Het aandeel verzoeken dat mislukte, zoals `1%` | hoogstens dit |
| `rps` | Verzoeken per seconde over de hele run | minstens dit |

`p95: 800ms` betekent dat 95 van elke 100 antwoorden binnen 800 ms kwamen. Een
verzoek mislukt als er geen antwoord kwam, als de status niet die is die de stap
verwacht, als een waarde niet bewaard kon worden, of als een controle van het
antwoord faalde.

Zonder drempelwaarde kan een run niet mislukken op snelheid of fouten, en het
rapport zegt dat. Ook `sentinel check` waarschuwt ervoor, en meldt een
drempelwaarde onder `requests` die geen verzoek van de kaart noemt.

## De opdracht

De opdracht neemt één kaart of meerdere, op id of bestand, of een map: elke
kaart daarin die loadtestinstellingen heeft. Meerdere draaien na elkaar, en de
slechtste bepaalt hoe de opdracht eindigt. Een kaart in de map die niet gelezen
kan worden, stopt de opdracht vóór de eerste run. Dat doen ook twee kaarten met
hetzelfde id, omdat hun rapporten elkaar zouden vervangen. `Ctrl+C` slaat de
kaarten over na de kaart die draait.

| Optie | Wat het doet |
|---|---|
| `--shape` | Deze vorm gebruiken in plaats van die van de kaart |
| `--users`, `--duration`, `--ramp-up`, `--think` | Een van de loadtestinstellingen van de kaart wijzigen voor deze run |
| `--env ENVIRONMENT` | De omgeving onder Testgegevens waarvan de kaart de waarden leest |
| `--allow-production` | Ook draaien als de omgeving `Production`, `prod` of `live` heet |
| `--max-users N` | Het hoogste aantal gebruikers dat tegelijk mag, in plaats van de instelling |
| `--export FORMATS` | Het rapport ook schrijven als `html`, `json`, `csv` of `junit`: één, of meerdere met komma's |
| `--export-to FOLDER` | Waar `--export` naartoe schrijft. Zonder deze optie: `load-report` |
| `--json FILE` | Het rapport ook naar dit bestand schrijven |
| `--compare RUN` | Mislukken als de run slechter is dan een eerdere: `baseline`, het id van een bewaarde run, het JSON-bestand van een rapport, of een map daarmee |
| `--tolerance SHARE` | Hoeveel slechter de p95 en de snelheid van `--compare` mogen zijn. Zonder deze optie: `20%` |
| `--set-baseline` | De latere runs van de kaart met deze vergelijken, als hij slaagt |
| `--quiet` | De regel weglaten die tijdens het draaien één keer per seconde wordt getoond |

Tijdens het draaien zegt elke seconde een regel hoe ver de run is, hoeveel
gebruikers er draaien, hoeveel verzoeken per seconde worden beantwoord en wat de
p95 van de laatste vijf seconden is. `Ctrl+C` stopt de run, en het rapport toont
wat er tot dan toe is gedaan.

De opdracht eindigt met `0` als de run slaagde, met `1` als hij mislukte en met
`2` als hij niet kon starten, bijvoorbeeld bij een kaart die in een browser
draait of een geheim dat niet is ingesteld.

## Het rapport

Elke run wordt als bestand bewaard onder `.sentinel/load/`, en de opdracht toont
waar. Het bevat:

- het resultaat, de vorm, het hoogste aantal gebruikers, hoelang de run duurde
  en waarom hij eindigde;
- de verzoeken, de fouten, de snelheid en de tijden van de hele run;
- hetzelfde voor elk verzoek van de kaart;
- elke drempelwaarde met de grens, wat er gemeten is en of hij is gehaald;
- de fouten, per soort en verzoek, met hoe vaak, wanneer voor het eerst, en één
  melding van elk, met geheimen verborgen zoals in elk rapport;
- elke seconde van de run: gebruikers, verzoeken, fouten, p50, p95 en p99;
- elk deel van de run, bij een vorm met meerdere delen;
- bij een breakpoint-run, waar het misging;
- hoe druk de computer was die de belasting verstuurde.

De gebruikers draaien allemaal in één Python-proces, dat op één kern tegelijk
werkt. Als die kern het grootste deel van de run bezet was, zegt het rapport dat:
de tijden tonen dan misschien de grenzen van de computer die de belasting
verstuurde, en niet die van de server. Draai er minder gebruikers op, of voeg een
denktijd toe. Als hij geen verbindingen meer over had, zodat sommige verzoeken
hem nooit verlieten, worden die fouten apart genoemd en zegt het rapport dat:
draai minder gebruikers, of laat hem meer bestanden tegelijk openen
(`ulimit -n`).

## Runs in de loop van de tijd

De pagina **Prestaties** van de webapp toont elke loadrun die bewaard is: uit de
webapp, van de opdracht, en rapporten die met **Een rapport importeren** zijn
binnengehaald, zoals het JSON-bestand van een CI-job. Filter ze op kaart, vorm,
omgeving en resultaat. Voor één kaart tekent de pagina hoe de p95, de fouten en
de snelheid van run tot run verliepen, elk met zijn drempelwaarde.

**Te bewaren runs** in de instellingen geldt ook voor loadruns: na een run
worden de oudere rapporten boven dat aantal verwijderd. Een baseline blijft.

## Is het trager dan eerst?

Een drempelwaarde zegt wat goed genoeg is. Om te merken dat de server trager
werd terwijl hij nog goed genoeg is, vergelijk je een run met een eerdere:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

De eerste opdracht maakt zijn run de baseline van de kaart, als die slaagt. In
de webapp doet **Als baseline instellen** op een rapport hetzelfde. De tweede
mislukt als zijn run slechter is dan de baseline:

| Meetwaarde | Slechter als |
|---|---|
| De p95, van de hele run en van elk verzoek | die meer dan 20% langer is, en minstens 10 ms langer |
| De verzoeken per seconde | het er meer dan 20% minder zijn |
| De fouten | hun aandeel meer dan 1 procentpunt hoger is |
| Het hoogste aantal gebruikers, bij twee `breakpoint`-runs | het er meer dan 20% minder zijn. Verder telt dan niets mee |

Een `breakpoint`-run die een drempelwaarde niet haalde, kan ook de baseline
zijn. Vergeleken met een andere zulke run mislukt hij alleen als de server
minder gebruikers aankon dan eerst.

`--tolerance 10%` wijzigt de 20%. De andere tijden worden ernaast getoond en
beslissen niet mee. Twee runs met een andere vorm, omgeving of een ander aantal
gebruikers kunnen ook worden vergeleken, en het rapport zegt dan dat ze niet
gelijksoortig zijn.

In de webapp zet **Vergelijken met** op een rapport twee willekeurige runs van
een kaart naast elkaar, met hun grafieken over elkaar getekend.

Een CI-job begint zonder de runs van de vorige. Bewaar het rapport van een goede
run in de repository en vergelijk daarmee. Met een map wordt elke kaart
vergeleken met het bestand dat naar haar is genoemd:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Maak het op hetzelfde soort computer als waarop je ermee vergelijkt: een laptop
en een CI-runner versturen niet dezelfde belasting.

## Grenzen die een run veilig houden

- Een run weigert een omgeving met de naam `Production`, `prod` of `live`, tenzij
  `--allow-production` zegt dat het de bedoeling is: een loadtest vertraagt een
  dienst voor de echte gebruikers.
- Een run start hoogstens 500 gebruikers tegelijk. Wijzig dat voor het project in
  `pyproject.toml`, of voor één run met `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Het rapport als bestand

`--export` schrijft het rapport zodat anderen het kunnen lezen of ermee kunnen
werken. In de webapp geeft **Opslaan als** op de pagina van een rapport dezelfde
bestanden.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Formaat | Bestanden | Wat erin staat |
|---|---|---|
| `html` | `<card>.html` | Eén pagina met de drempelwaarden, grafieken en tabellen. Ze heeft geen netwerk nodig en is vanuit een browser naar pdf af te drukken |
| `json` | `<card>.json` | Het hele rapport. `format` gaat omhoog als een deel ervan een andere betekenis krijgt |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | De cijfers van elk verzoek, en de run seconde voor seconde |
| `junit` | `<card>.junit.xml` | Een test voor de run en een voor elke drempelwaarde, voor een CI-server die testresultaten toont |

Geheimen zijn erin verborgen, net als in het rapport zelf.

## In CI

De opdracht eindigt met `1` als een drempelwaarde niet wordt gehaald, dus de job
mislukt dan ook. Met een map draait hij elke kaart daarin die
loadtestinstellingen heeft, na elkaar:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Voor GitHub Actions schrijft `sentinel ci` een workflow die dit doet:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` wordt met de hand en één keer per week gestart, niet bij elke
push: een loadrun duurt minuten en vertraagt de server die hij bevraagt. De
workflow toont de cijfers op de pagina van de job en bewaart de rapporten als
artefact. De action die hij gebruikt, accepteert `load: true`, `cards`,
`environment`, en meer opties van de opdracht in `args`, zoals
`--users 50 --duration 2m`. Om ook pull requests aan de drempelwaarden te houden,
voeg je `pull_request:` toe aan de `on:` van de workflow, met een korte
`--duration`, of `--shape smoke`.

## Voorbeeldkaart

**Example: Record shop API, load test** logt in, doorzoekt de platen en leest het
account, als vijf klanten tegelijk, twintig seconden lang, op de demosite. Start
de demosite met `uv run sentinel demo`, of start de webapp, die hem ook
aanbiedt. In een gewone run doorloopt de kaart haar stappen één keer.

## Wat loadtests nog niet kunnen

- Alle gebruikers draaien op één computer.
