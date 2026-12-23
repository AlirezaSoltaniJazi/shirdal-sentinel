# Kuormitustestaus

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Kuormitustesti ajaa [API-korttia](api-cards.md) monella virtuaalikäyttäjällä
yhtä aikaa ja mittaa, miten palvelin kestää: kuinka nopeasti se vastaa, kuinka
usein se epäonnistuu ja montako pyyntöä sekunnissa se ottaa vastaan. Kortin
raja-arvot kertovat, mikä on riittävän hyvä, joten ajo onnistuu tai
epäonnistuu kuten mikä tahansa testi, omalla koneellasi tai CI:ssä.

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

## Miten virtuaalikäyttäjä ajaa korttia

Jokainen virtuaalikäyttäjä on oma asiakkaansa. Se käy kortin vaiheet läpi
ensimmäisestä viimeiseen, pitää kierrosten välisen tauon ja aloittaa alusta,
kunnes ajo päättyy:

- Sillä on oma istunto, joten palvelimen asettamat evästeet pysyvät kyseisellä
  käyttäjällä.
- Se pitää yhteyden palvelimeen auki pyyntöjen välillä, kuten selain tai
  sovellus, joten vain sen ensimmäiseltä pyynnöltä kuluu aikaa yhteyden
  avaamiseen. Kun palvelin sulkee yhteyden, seuraava pyyntö avaa uuden.
  Pyyntö, joka katosi, koska palvelin sulki yhteyden juuri sen saapuessa,
  lähetetään vielä kerran, kun se on turvallista (`GET`, `HEAD`, `PUT`,
  `DELETE`, `OPTIONS`), ja raportti kertoo, montako niitä oli; muut lasketaan
  epäonnistuneiksi. Kortin tavallinen ajo avaa yhteyden jokaiselle pyynnölle.
- Arvoa, joka on säilytetty valinnalla `save`, käytetään sen jälkeisissä
  vaiheissa, kuten yksittäisessä ajossa. Jokainen kierros alkaa ilman
  säilytettyjä arvoja.
- Vastauksen tarkistus, joka epäonnistuu, merkitsee sitä edeltävän pyynnön
  epäonnistuneeksi. Kova tarkistus päättää käyttäjän kierroksen, pehmeä antaa
  sen jatkua.
- Datarivit jaetaan käyttäjien kesken, yksi rivi kierrosta kohti.

Kuormitusajossa voi olla vain pyyntöjä, vastauksen tarkistuksia ja
`wait`-toimintoja: selainta ei avata eikä tekoälyä käytetä. Kuormitusajo
lähettää paljon enemmän pyyntöjä kuin yksittäinen ajo, joten kortti, joka
muuttaa tietoja, esimerkiksi tekee tilauksia, muuttaa niitä monta kertaa.

## Kortin kuormitusasetukset

Kortin osa `load:` kertoo, miten korttia ajetaan kuormitettuna. Ilman sitäkin
minkä tahansa API-kortin voi ajaa kuormitettuna tavanomaisilla asetuksilla, ja
komennolla voi muuttaa niistä jokaista.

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

| Asetus | Mikä se on | Oletus |
|---|---|---|
| `shape` | Miten käyttäjien määrä muuttuu ajon aikana: katso alla oleva taulukko | `load` |
| `users` | Montako virtuaalikäyttäjää | `10` |
| `duration` | Kuinka kauan käyttäjämäärä pidetään: `30s`, `5m`, `1h` tai `1h30m` | muodon tavanomainen kesto |
| `ramp_up` | Kuinka kauan käyttäjien käynnistyminen kestää, tasaisesti yksi toisensa jälkeen | `10s` |
| `ramp_down` | Kuinka kauan niiden lopettaminen kestää ajon lopussa | `0s` |
| `think` | Tauko käyttäjän kierrosten välillä: `1s`, tai `1s-3s` satunnaista taukoa varten | `0s` |
| `rows` | `turn` jakaa datarivit järjestyksessä, `random` valitsee satunnaisen joka kierrokselle | `turn` |
| `thresholds` | Rajat, joissa koko ajon on pysyttävä onnistuakseen | ei mitään |
| `requests` | Raja-arvot yhdelle pyynnölle, sen rivin mukaan sellaisena kuin kortti sen kirjoittaa | ei mitään |
| `max_errors` | Ajo pysähtyy, kun näin monta pyyntöä on epäonnistunut | ei koskaan |
| `stages` | Muodolle `custom`: ajon osat, yksi toisensa jälkeen | ei mitään |

## Ajon muodot

| Muoto | Mitä käyttäjät tekevät | Mihin se vastaa | Tavanomainen kesto |
|---|---|---|---|
| `smoke` | Yksi käyttäjä lyhyen aikaa | Toimiiko kortti ylipäätään, ennen isompaa ajoa? Yksikin virhe kaataa sen | 30 s |
| `load` | Nousu käyttäjämäärään, tasainen vaihe ja lasku | Selviääkö palvelin hyvin odotetusta liikenteestä? | 5 min |
| `stress` | Nousu käyttäjämäärään, sitten 1,5-, 2- ja 3-kertaiseen, sitten takaisin käyttäjämäärään | Missä se murtuu, ja palautuuko se sen jälkeen? | 10 min |
| `spike` | Kymmenesosa käyttäjistä, sitten kaikki yhtä aikaa, sitten taas kymmenesosa | Selviääkö se äkillisestä ryntäyksestä? | 5 min |
| `soak` | Käyttäjämäärä pidetään pitkään | Hidastuuko tai vuotaako se tuntien kuluessa? | 1 h |
| `breakpoint` | Yhä enemmän käyttäjiä, enintään `users`, kunnes raja-arvo rikkoutuu | Kuinka paljon se kestää? | 10 min, tai kunnes se murtuu |
| `custom` | Kortin luettelemat jaksot | Kaikki muu | jaksojen oma |

Stressiajo raportoi ajon jokaisen osan erikseen, joten kovimman kuormituksen
aikaisia aikoja voi verrata aikoihin sen jälkeen, kun käyttäjiä oli taas
tavanomainen määrä. Murtumispisteajo katsoo kerran sekunnissa viimeisiä viittä
sekuntia ja pysähtyy ensimmäiseen raja-arvoon, jonka ne rikkovat. Se
raportoi, montako käyttäjää silloin oli käynnissä ja montako pyyntöä
sekunnissa palvelin otti vastaan. Se onnistuu, kun mikään ei murtunut määrään
`users` mennessä, joten se tarvitsee raja-arvon ajoille tai virheille: `rps`
ei vaikuta nousun aikana, koska ajo alkaa yhdellä käyttäjällä.

Mukautetussa ajossa jokainen jakso vie käyttäjämäärän tasaisesti omaan
lukuunsa omassa ajassaan. Jakso, jolla ei ole kestoa, hyppää siihen heti:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Raja-arvot

| Raja-arvo | Mitä se mittaa | Onnistuu, kun tulos on |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | Vastauksen aika: `800ms`, `1.5s` tai pelkkä luku millisekunteina | enintään tämä |
| `errors` | Epäonnistuneiden pyyntöjen osuus, kuten `1%` | enintään tämä |
| `rps` | Pyyntöjä sekunnissa koko ajon aikana | vähintään tämä |

`p95: 800ms` tarkoittaa, että 95 vastausta sadasta tuli 800 ms:n kuluessa.
Pyyntö epäonnistuu, kun vastausta ei tullut, kun sen tila ei ole se, jota
vaihe odottaa, kun arvoa ei voitu säilyttää tai kun vastauksen tarkistus
epäonnistui.

Ilman raja-arvoja ajo ei voi epäonnistua nopeuden tai virheiden vuoksi, ja
raportti sanoo sen. Myös `sentinel check` varoittaa siitä, ja se ilmoittaa
kohdan `requests` raja-arvosta, joka ei nimeä mitään kortin pyyntöä.

## Komento

Komennolle annetaan yksi tai useampi kortti tunnisteen tai tiedoston mukaan,
tai kansio: siitä ajetaan jokainen kortti, jolla on kuormitusasetukset. Useat
kortit ajetaan yksi toisensa jälkeen, ja huonoin niistä ratkaisee, miten
komento päättyy. Kansion kortti, jota ei voi lukea, pysäyttää komennon ennen
ensimmäistä ajoa, ja samoin kaksi korttia, joilla on sama tunniste, koska
niiden raportit korvaisivat toisensa. `Ctrl+C` jättää pois käynnissä olevan
kortin jälkeiset kortit.

| Valinta | Mitä se tekee |
|---|---|
| `--shape` | Käyttää tätä muotoa kortin oman sijaan |
| `--users`, `--duration`, `--ramp-up`, `--think` | Muuttaa yhtä kortin kuormitusasetusta tässä ajossa |
| `--env ENVIRONMENT` | Kohdan Testidata ympäristö, jonka arvoja kortti lukee |
| `--allow-production` | Ajaa, vaikka ympäristön nimi olisi `Production`, `prod` tai `live` |
| `--max-users N` | Suurin sallittu yhtäaikaisten käyttäjien määrä asetuksen sijaan |
| `--export FORMATS` | Kirjoittaa raportin myös muodossa `html`, `json`, `csv` tai `junit`: yksi, tai useampi pilkuilla erotettuna |
| `--export-to FOLDER` | Mihin `--export` kirjoittaa. Ilman tätä: `load-report` |
| `--json FILE` | Kirjoittaa raportin myös tähän tiedostoon |
| `--compare RUN` | Epäonnistuu, kun ajo on aiempaa huonompi: `baseline`, säilytetyn ajon tunniste, raportin JSON-tiedosto tai kansio niitä |
| `--tolerance SHARE` | Kuinka paljon huonompia p95 ja tahti saavat olla, kun käytössä on `--compare`. Ilman tätä: `20%` |
| `--set-baseline` | Kortin myöhempiä ajoja verrataan tähän, jos tämä onnistuu |
| `--quiet` | Jättää pois rivin, joka tulostetaan ajon aikana kerran sekunnissa |

Ajon aikana sekunnin välein tulostuva rivi kertoo, kuinka pitkällä ajo on,
montako käyttäjää on käynnissä, moneenko pyyntöön sekunnissa vastataan ja mikä
on viimeisten viiden sekunnin p95. `Ctrl+C` pysäyttää ajon, ja raportti
näyttää, mitä siihen mennessä tehtiin.

Komento päättyy arvoon `0`, kun ajo onnistui, arvoon `1`, kun se epäonnistui,
ja arvoon `2`, kun se ei voinut alkaa, esimerkiksi koska kortti ajetaan
selaimessa tai salaisuutta ei ole asetettu.

## Raportti

Jokainen ajo säilytetään tiedostona kansiossa `.sentinel/load/`, ja komento
tulostaa sen sijainnin. Raportissa on:

- tulos, muoto, suurin käyttäjämäärä, ajon kesto ja syy sen päättymiseen;
- koko ajon pyynnöt, epäonnistumiset, tahti ja ajat;
- samat jokaisesta kortin pyynnöstä;
- jokainen raja-arvo: sen raja, mitattu tulos ja se, pitikö raja;
- virheet lajin ja pyynnön mukaan: kuinka usein niitä tuli, milloin
  ensimmäisen kerran, ja yksi viesti kustakin, salaisuudet piilotettuina kuten
  kaikissa raporteissa;
- ajon jokainen sekunti: käyttäjät, pyynnöt, epäonnistumiset, p50, p95 ja p99;
- ajon jokainen osa, jos muodossa on useita osia;
- murtumispisteajosta se, missä palvelin murtui;
- kuinka kuormittunut kuorman lähettänyt tietokone oli.

Kaikki käyttäjät ajetaan yhdessä Python-prosessissa, joka käyttää yhtä ydintä
kerrallaan. Kun ydin oli varattuna suurimman osan ajosta, raportti sanoo sen:
ajat voivat silloin kertoa kuorman lähettäneen tietokoneen rajoista eivätkä
palvelimen. Aja siltä vähemmän käyttäjiä tai lisää kierrosten välille tauko.
Kun siltä loppuivat yhteydet, niin että osa pyynnöistä ei koskaan lähtenyt,
nämä virheet nimetään erikseen ja raportti sanoo sen: aja vähemmän käyttäjiä
tai anna sen avata enemmän tiedostoja yhtä aikaa (`ulimit -n`).

## Ajot ajan mittaan

Verkkosovelluksen sivu **Suorituskyky** luettelee kaikki säilytetyt
kuormitusajot: verkkosovelluksessa ja komennolla tehdyt sekä raportit, jotka on
tuotu painikkeella **Tuo raportti**, kuten CI-työn JSON-tiedosto. Suodata niitä
kortin, muodon, ympäristön ja tuloksen mukaan. Yhdestä kortista sivu piirtää,
miten p95, epäonnistumiset ja tahti ovat muuttuneet ajosta toiseen, kukin oman
raja-arvonsa kanssa.

Asetusten **Säilytettävät ajot** koskee myös kuormitusajoja: ajon jälkeen tämän
määrän ylittävät vanhemmat raportit poistetaan. Vertailukohta säilyy.

## Onko se hitaampi kuin ennen?

Raja-arvo kertoo, mikä on riittävän hyvä. Jos haluat huomata, että palvelin on
hidastunut, vaikka se on yhä riittävän hyvä, vertaa ajoa aiempaan:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

Ensimmäinen komento tekee ajostaan kortin vertailukohdan, jos ajo onnistuu.
Verkkosovelluksessa raportin **Aseta vertailukohdaksi** tekee saman. Toinen
epäonnistuu, kun sen ajo on vertailukohtaa huonompi:

| Mittari | Huonompi, kun |
|---|---|
| p95, koko ajon ja jokaisen pyynnön | se on yli 20 % pidempi, ja eroa on vähintään 10 ms |
| Pyyntöjä sekunnissa | niitä on yli 20 % vähemmän |
| Epäonnistumiset | niiden osuus on yli 1 prosenttiyksikön suurempi |
| Suurin käyttäjämäärä, kun verrataan kahta `breakpoint`-ajoa | se on yli 20 % pienempi. Mikään muu ei silloin ratkaise |

Myös `breakpoint`-ajo, jossa raja-arvo rikkoutui, voi olla vertailukohta.
Toiseen samanlaiseen verrattuna se epäonnistuu vain, kun palvelin kesti
vähemmän käyttäjiä kuin ennen.

`--tolerance 10%` muuttaa 20 prosentin rajaa. Muut ajat näytetään näiden
rinnalla, mutta ne eivät ratkaise. Myös kahta ajoa, joiden muoto, ympäristö tai
käyttäjämäärä on eri, voi verrata, ja raportti sanoo, etteivät ne vastaa
toisiaan.

Verkkosovelluksessa raportin **Vertaa ajoon** asettaa mitkä tahansa kaksi
kortin ajoa rinnakkain ja piirtää niiden kaaviot päällekkäin.

CI-työ alkaa ilman edellisen työn ajoja. Säilytä hyvän ajon raportti
repositoriossa ja vertaa siihen. Kun annat kansion, jokaista korttia verrataan
sen mukaan nimettyyn tiedostoon:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Tee raportti samanlaisella tietokoneella kuin se, jolla siihen verrataan:
kannettava ja CI-ajuri eivät lähetä samaa kuormaa.

## Rajat, jotka pitävät ajon turvallisena

- Ajo kieltäytyy ympäristöstä, jonka nimi on `Production`, `prod` tai `live`,
  ellei `--allow-production` kerro, että se on tarkoitus: kuormitustesti
  hidastaa palvelua sen oikeilta käyttäjiltä.
- Ajo käynnistää enintään 500 käyttäjää yhtä aikaa. Muuta rajaa projektille
  tiedostossa `pyproject.toml` tai yhdelle ajolle valinnalla `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## Raportti tiedostona

`--export` kirjoittaa raportin muiden luettavaksi tai käsiteltäväksi.
Verkkosovelluksessa raporttisivun **Tallenna muodossa** antaa samat tiedostot.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Muoto | Tiedostot | Mitä siinä on |
|---|---|---|
| `html` | `<card>.html` | Yksi sivu, jolla ovat raja-arvot, kaaviot ja taulukot. Se ei tarvitse verkkoa, ja selaimesta sen voi tulostaa PDF:ksi |
| `json` | `<card>.json` | Koko raportti. `format` kasvaa, kun jonkin sen osan merkitys muuttuu |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Jokaisen pyynnön luvut, ja ajo sekunti sekunnilta |
| `junit` | `<card>.junit.xml` | Yksi testi ajolle ja yksi jokaiselle raja-arvolle, CI-palvelimelle, joka näyttää testituloksia |

Salaisuudet on piilotettu niissä kuten itse raportissakin.

## CI:ssä

Komento päättyy arvoon `1`, kun raja-arvo rikkoutuu, joten työ epäonnistuu sen
mukana. Kun sille annetaan kansio, se ajaa yksi toisensa jälkeen kaikki kansion
kortit, joilla on kuormitusasetukset:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

GitHub Actionsia varten `sentinel ci` kirjoittaa työnkulun, joka tekee tämän:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` käynnistetään käsin ja kerran viikossa, ei jokaisella
pushilla: kuormitusajo kestää minuutteja ja hidastaa palvelinta, jota se
kutsuu. Se näyttää luvut työn sivulla ja säilyttää raportit artefaktina. Sen
käyttämä toiminto ottaa syötteet `load: true`, `cards`, `environment` ja lisää
komennon valintoja syötteessä `args`, kuten `--users 50 --duration 2m`. Jos
haluat, että raja-arvot koskevat pull requesteja, lisää työnkulun kohtaan `on:`
rivi `pull_request:` ja käytä lyhyttä kestoa (`--duration`) tai valintaa
`--shape smoke`.

## Esimerkkikortti

**Example: Record shop API, load test** kirjautuu sisään, hakee levyjä ja lukee
tilin tiedot viitenä yhtäaikaisena ostajana kahdenkymmenen sekunnin ajan
demosivustoa vasten. Käynnistä demosivusto komennolla `uv run sentinel demo`
tai käynnistä verkkosovellus, joka tarjoaa sen. Tavallisessa ajossa kortti käy
vaiheensa läpi kerran.

## Mitä kuormitustestit eivät vielä tee

- Ne eivät jaa käyttäjiä usealle koneelle: kaikki ajetaan yhdellä tietokoneella.
