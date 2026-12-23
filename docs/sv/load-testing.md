# Belastningstester

Del av [Sentinels dokumentation på svenska](README.md).

Ett belastningstest kör ett [API-kort](api-cards.md) med många virtuella
användare samtidigt och mäter hur servern klarar det: hur snabbt den svarar, hur
ofta det misslyckas och hur många begäranden per sekund den hinner med. Kortets
tröskelvärden säger vad som är bra nog, så en körning godkänns eller misslyckas
som vilket annat test som helst, på din dator eller i CI.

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

## Hur en virtuell användare kör ett kort

Varje virtuell användare är en egen klient. Den kör kortets steg från det första
till det sista, pausar sedan under betänketiden och börjar om, tills körningen
slutar:

- Den har en egen session, så de cookies som en server sätter stannar hos den
  användaren.
- Den håller sin anslutning till servern öppen mellan begäranden, som en
  webbläsare eller en app gör, så bara dess första begäran tar tiden det tar att
  ansluta. När servern stänger anslutningen öppnar nästa begäran en ny. En
  begäran som gick förlorad för att servern stängde anslutningen just när den
  kom fram skickas en gång till när det är säkert (`GET`, `HEAD`, `PUT`,
  `DELETE`, `OPTIONS`), och rapporten säger hur många de var; alla andra räknas
  som misslyckade. En vanlig körning av kortet öppnar en anslutning för varje
  begäran.
- Ett värde som sparats med `save` används av stegen efter, som i en enskild
  körning. Varje varv börjar utan sparade värden.
- När en kontroll av ett svar misslyckas räknas begäran före den som misslyckad.
  En hård kontroll avslutar användarens varv; med en mjuk fortsätter det.
- Dataraderna delas upp mellan användarna, en rad per varv.

Bara begäranden, kontroller av ett svar och `wait`-åtgärder kan ingå i en
belastningskörning: ingen webbläsare öppnas och ingen AI används. En
belastningskörning skickar långt fler begäranden än en enskild körning, så ett
kort som ändrar data, till exempel ett som lägger beställningar, ändrar dem
många gånger.

## Ett korts belastningsinställningar

Kortets del `load:` säger hur det körs under belastning. Även utan den kan varje
API-kort köras under belastning med de vanliga inställningarna, och kommandot
kan ändra var och en av dem.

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

| Inställning | Vad det är | Standard |
|---|---|---|
| `shape` | Hur antalet användare ändras under körningen: se tabellen nedan | `load` |
| `users` | Hur många virtuella användare | `10` |
| `duration` | Hur länge användarna hålls kvar: `30s`, `5m`, `1h` eller `1h30m` | så länge som formen brukar ta |
| `ramp_up` | Hur lång tid det tar att starta användarna, jämnt en efter en | `10s` |
| `ramp_down` | Hur lång tid det tar att avsluta dem i slutet | `0s` |
| `think` | En paus mellan en användares varv: `1s`, eller `1s-3s` för en slumpmässig | `0s` |
| `rows` | `turn` delar ut dataraderna i ordning, `random` väljer en för varje varv | `turn` |
| `thresholds` | Vad hela körningen måste hålla sig inom för att godkännas | inga |
| `requests` | Tröskelvärden för en enskild begäran, efter dess rad så som kortet skriver den | inga |
| `max_errors` | Körningen stoppas efter så här många misslyckade begäranden | aldrig |
| `stages` | För formen `custom`: körningens delar, en efter en | inga |

## En körnings former

| Form | Vad användarna gör | Vilken fråga den besvarar | Vanlig längd |
|---|---|---|---|
| `smoke` | En användare under en kort stund | Fungerar kortet över huvud taget, före en större körning? Ett enda fel gör den misslyckad | 30 s |
| `load` | Upp till antalet användare, håll, och ner igen | Klarar servern den trafik den förväntar sig? | 5 min |
| `stress` | Upp till antalet användare, sedan 1,5, 2 och 3 gånger så många, sedan tillbaka till antalet användare | Var brister den, och återhämtar den sig efteråt? | 10 min |
| `spike` | En tiondel av användarna, sedan alla på en gång, sedan en tiondel igen | Överlever den en plötslig topp? | 5 min |
| `soak` | Användarna hålls kvar under lång tid | Blir den långsammare eller läcker den under timmarnas gång? | 1 h |
| `breakpoint` | Fler och fler användare, upp till `users`, tills ett tröskelvärde inte hålls | Hur mycket klarar den? | 10 min, eller tills något brister |
| `custom` | Faserna som kortet räknar upp | Allt annat | fasernas egen |

En stress-körning rapporterar varje del av körningen för sig. Då går det att
jämföra tiderna när servern pressades hårdast med tiderna när den var tillbaka
på det vanliga antalet användare. En breakpoint-körning tittar en gång i
sekunden på de senaste fem sekunderna, och stoppas vid det första tröskelvärdet
som de inte håller. Den rapporterar hur många användare som kördes då och hur
många begäranden per sekund servern hann med. Den godkänns när inget brast upp
till `users`, så den behöver ett tröskelvärde för tider eller fel: `rps` räknas
inte medan antalet ökar, eftersom den börjar med en användare.

I en anpassad körning för varje fas användarna jämnt till sitt eget antal på sin
egen tid. En fas utan längd hoppar dit direkt:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Tröskelvärden

| Tröskelvärde | Vad det mäter | Godkänns när det är |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Tiden för ett svar: `800ms`, `1.5s`, eller bara ett antal millisekunder | högst så här mycket |
| `errors` | Andelen begäranden som misslyckades, till exempel `1%` | högst så här mycket |
| `rps` | Begäranden per sekund över hela körningen | minst så här mycket |

`p95: 800ms` betyder att 95 av 100 svar kom inom 800 ms. En begäran misslyckas
när inget svar kom, när dess status inte är den som steget förväntar sig, när
ett värde inte kunde sparas eller när en kontroll av dess svar misslyckades.

Utan något tröskelvärde kan en körning inte misslyckas på grund av hastighet
eller fel, och rapporten säger det. Även `sentinel check` varnar för det, och
rapporterar ett tröskelvärde under `requests` som inte nämner någon begäran i
kortet.

## Kommandot

Det tar ett kort eller flera, efter id eller fil, eller en mapp: varje kort i
den som har belastningsinställningar. Flera körs ett efter ett, och det sämsta
av dem avgör hur kommandot slutar. Ett kort i mappen som inte går att läsa
stoppar kommandot före den första körningen, och det gör även två kort med samma
id, eftersom deras rapporter skulle ersätta varandra. `Ctrl+C` hoppar över korten
efter det som körs.

| Val | Vad det gör |
|---|---|
| `--shape` | Använd den här formen i stället för kortets |
| `--users`, `--duration`, `--ramp-up`, `--think` | Ändra en av kortets belastningsinställningar för den här körningen |
| `--env ENVIRONMENT` | Miljön under Testdata vars värden kortet läser |
| `--allow-production` | Kör även när miljön heter `Production`, `prod` eller `live` |
| `--max-users N` | Det högsta antalet användare som tillåts samtidigt, i stället för inställningen |
| `--export FORMATS` | Skriv även rapporten som `html`, `json`, `csv` eller `junit`: ett, eller flera med kommatecken |
| `--export-to FOLDER` | Vart `--export` skriver. Utan det: `load-report` |
| `--json FILE` | Skriv även rapporten till den här filen |
| `--compare RUN` | Misslyckas när körningen är sämre än en tidigare: `baseline`, id:t för en sparad körning, en rapports JSON-fil, eller en mapp med sådana |
| `--tolerance SHARE` | Hur mycket sämre `--compare` låter p95 och takten vara. Utan det: `20%` |
| `--set-baseline` | Jämför kortets senare körningar med den här, när den godkänns |
| `--quiet` | Utelämna raden som skrivs ut en gång i sekunden under körningen |

Under körningen säger en rad varje sekund hur långt den har kommit, hur många
användare som körs, hur många begäranden per sekund som besvaras och p95 för de
senaste fem sekunderna. `Ctrl+C` stoppar körningen, och rapporten visar vad som
hanns med fram till dess.

Kommandot slutar med `0` när körningen godkändes, `1` när den misslyckades och
`2` när den inte kunde starta, till exempel för ett kort som körs i en
webbläsare eller en hemlighet som inte är satt.

## Rapporten

Varje körning sparas som en fil under `.sentinel/load/`, och kommandot skriver ut
var. Den innehåller:

- resultatet, formen, det högsta antalet användare, hur länge körningen pågick
  och varför den slutade;
- begärandena, felen, takten och tiderna för hela körningen;
- samma sak för varje begäran i kortet;
- varje tröskelvärde med sin gräns, vad som uppmättes och om det hölls;
- felen, efter typ och begäran, med hur ofta, när det första kom, och ett
  meddelande av varje, med hemligheter dolda som i alla rapporter;
- varje sekund av körningen: användare, begäranden, fel, p50, p95 och p99;
- varje del av körningen, för en form med flera delar;
- för en breakpoint-körning, var det brast;
- hur upptagen datorn som skickade belastningen var.

Användarna körs alla i en enda Python-process, som arbetar på en kärna åt
gången. När den kärnan var upptagen större delen av körningen säger rapporten
det: tiderna kan då visa gränserna för datorn som skickade belastningen snarare
än serverns. Kör färre användare från den, eller lägg till en betänketid. När
anslutningarna tog slut, så att en del begäranden aldrig lämnade datorn, nämns de
felen för sig och rapporten säger det: kör färre användare, eller låt den öppna
fler filer samtidigt (`ulimit -n`).

## Körningar över tid

Sidan **Prestanda** i webbappen listar varje belastningskörning som är sparad:
från webbappen, från kommandot, och rapporter som hämtats in med **Importera en
rapport**, till exempel JSON-filen från ett CI-jobb. Filtrera dem efter kort,
form, miljö och resultat. För ett enskilt kort ritar den hur p95, felen och
takten har utvecklats från körning till körning, var och en med sitt
tröskelvärde.

**Körningar som behålls** i inställningarna gäller även belastningskörningar:
efter en körning tas de äldre rapporterna utöver det antalet bort. En baslinje
blir kvar.

## Är det långsammare än förut?

Ett tröskelvärde säger vad som är bra nog. För att märka att servern har blivit
långsammare medan den fortfarande är bra nog jämför du en körning med en
tidigare:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

Det första kommandot gör sin körning till kortets baslinje, om den godkänns. I
webbappen gör **Gör till baslinje** på en rapport samma sak. Det andra
misslyckas när dess körning är sämre än baslinjen:

| Mätvärde | Sämre när |
|---|---|
| p95, för hela körningen och för varje begäran | det är mer än 20 % längre, och minst 10 ms längre |
| Begäranden per sekund | de är mer än 20 % färre |
| Felen | deras andel är mer än 1 procentenhet högre |
| Det högsta antalet användare, för två `breakpoint`-körningar | de är mer än 20 % färre. Inget annat avgör då |

En `breakpoint`-körning som bröt ett tröskelvärde kan också vara baslinjen.
Jämförd med en annan sådan körning misslyckas den bara när servern klarade
färre användare än förut.

`--tolerance 10%` ändrar de 20 procenten. De andra tiderna visas bredvid och
avgör inte. Två körningar med olika form, miljö eller antal användare går också
att jämföra, och rapporten säger att de inte är likadana.

I webbappen ställer **Jämför med** på en rapport två valfria körningar av ett
kort sida vid sida, med diagrammen ritade ovanpå varandra.

Ett CI-jobb startar utan det föregående jobbets körningar. Spara rapporten från
en bra körning i repositoryt och jämför med den. Med en mapp jämförs varje kort
med filen som är döpt efter det:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Gör den på samma slags dator som den som jämför med den: en bärbar dator och en
CI-runner skickar inte samma belastning.

## Gränser som håller en körning säker

- En körning vägrar en miljö som heter `Production`, `prod` eller `live` om inte
  `--allow-production` säger att det är meningen: ett belastningstest gör en
  tjänst långsammare för dess riktiga användare.
- En körning startar högst 500 användare samtidigt. Ändra det för projektet i
  `pyproject.toml`, eller för en körning med `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Rapporten som fil

`--export` skriver rapporten så att andra kan läsa den eller arbeta vidare med
den. I webbappen ger **Spara som** på en rapports sida samma filer.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Format | Filer | Vad som finns i dem |
|---|---|---|
| `html` | `<card>.html` | En sida med tröskelvärdena, diagrammen och tabellerna. Den behöver inget nätverk och kan skrivas ut till PDF från en webbläsare |
| `json` | `<card>.json` | Hela rapporten. `format` höjs när en del av den får en annan betydelse |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Siffrorna för varje begäran, och körningen sekund för sekund |
| `junit` | `<card>.junit.xml` | Ett test för körningen och ett för varje tröskelvärde, för en CI-server som visar testresultat |

Hemligheter är dolda i dem precis som i själva rapporten.

## I CI

Kommandot slutar med `1` när ett tröskelvärde inte hålls, så jobbet misslyckas
med det. Med en mapp kör det varje kort i den som har belastningsinställningar,
ett efter ett:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

För GitHub Actions skriver `sentinel ci` ett arbetsflöde som gör detta:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` startas för hand och en gång i veckan, inte vid varje push:
en belastningskörning tar minuter och gör servern den frågar långsammare. Det
visar siffrorna på jobbets sida och sparar rapporterna som en artefakt. Åtgärden
det använder tar `load: true`, `cards`, `environment` och fler av kommandots val
i `args`, till exempel `--users 50 --duration 2m`. För att även pull requests ska
hålla tröskelvärdena lägger du till `pull_request:` i arbetsflödets `on:`, med en
kort `--duration`, eller `--shape smoke`.

## Exempelkort

**Example: Record shop API, load test** loggar in, söker bland skivorna och läser
kontot som fem kunder samtidigt i tjugo sekunder, mot demosidan. Starta demosidan
med `uv run sentinel demo`, eller webbappen, som också tillhandahåller den. I en
vanlig körning går kortet igenom sina steg en gång.

## Vad belastningstester inte kan än

- Alla användare körs på en och samma dator.
