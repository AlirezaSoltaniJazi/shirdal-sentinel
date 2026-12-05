# Salaisuudet, muuttujat ja testidata

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

<a id="secrets-and-variables"></a>

## Salaisuudet ja muuttujat

Se, mikä vaihtelee ympäristöstä toiseen, ei kuulu korttitiedostoon:
sovelluksen osoite, tili, salasana. Kortti nimeää ne, kertoo, mistä
avaimesta kukin luetaan, eikä mitään muuta:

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

Verkkosovelluksessa tämä on **Kortin asetukset › Salaisuudet ja muuttujat**:
nimi, avain, **Salainen**-kytkin ja se, mistä arvo löytyy tällä tietokoneella
(ei koskaan itse arvo). Uusi nimi on muuttuja, ellei kytkin ole päällä; se
kytkeytyy päälle itsestään nimelle kuten `password` tai `API_KEY`. Sama koskee
uutta muuttujaa Testidata-kohdassa.

### Yksi kortti, monta ympäristöä

Sama kortti ajetaan mitä tahansa ympäristöä vastaan. Jokainen ympäristö
antaa samoille avaimille omat arvonsa, ja ajo lukee käytössä olevan
ympäristön. Verkkosovelluksen yläpalkki näyttää tämän ympäristön ja vaihtaa
sen; komentorivillä se on `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Arvon voi antaa kolmessa paikassa. Tiedostossa `.env` ja komentotulkissa
avain, jossa on ympäristön etuliite, kuuluu vain siihen ympäristöön. Etuliite
on ympäristön nimi isoin kirjaimin, `_` kaikelle, mikä ei ole kirjain tai
numero, ja kaksi `_` perään: `UAT__` ympäristölle UAT, `PRE_PROD__`
ympäristölle Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Ensimmäinen näistä, jossa on arvo, voittaa:

| Järjestys | Missä | Hyvä mihin |
|---|---|---|
| 1 | Komentotulkki: `UAT__SHOP_URL`, sitten `SHOP_URL` | CI, ja yksi ajo toisella arvolla |
| 2 | `.env` etuliitteellä: `UAT__SHOP_URL` | Ympäristökohtaiset arvot tiedostossa. Git ohittaa tiedoston. |
| 3 | **Testidata › Muuttujat**, käytössä oleva ympäristö: oma arvosi, sitten pysyvä | Verkkosovelluksessa säilytettävät arvot |
| 4 | `.env` ilman etuliitettä: `SHOP_URL` | Mikä on sama joka ympäristössä |

Komentotulkki voittaa siis tiedostot ja verkkosovelluksen, ja yhden
ympäristön arvo voittaa kaikkien ympäristöjen arvon. Jokainen ajo kirjaa
ympäristönsä: ajon sivu ja päätteen raportti kertovat, missä se ajettiin.

- Arvo pannaan vaiheeseen vasta sillä hetkellä, kun vaihe suoritetaan. Sitä
  ei koskaan tallenneta korttiin, eikä Claude koskaan saa sitä: vaihe
  käännetään niin, että siinä on `{{password}}`, ja jokainen arvo poistetaan
  siitä, mitä Claudelta kysytään.
- Vaiheiden tekstit, viestit, pääte, tapahtumatiedosto ja ajohistoria
  näyttävät sen paikalla `••••••`.
- Kortti, jonka salaisuudella ei ole arvoa, ei käynnisty: ajo epäonnistuu
  heti ja nimeää muuttujan.
- Muuttuja näytetään sellaisenaan. Salaisuus piilotetaan, ja niin myös
  muuttuja, jonka Testidata merkitsee salaiseksi, kutsuipa kortti sitä
  miksi tahansa.
- `uv run sentinel check` raportoi kortin, jonka datariveillä on yhä sarake,
  jonka nimi on salaisuuden tai muuttujan nimi, ja varoittaa sellaisesta, jota
  mikään vaihe ei käytä.
- Kuvakaappaukset ja videot näyttävät sen, mitä sivu näyttää. Salasanakenttä
  näyttää pisteitä; tavalliseen kenttään kirjoitettu salaisuus voidaan lukea
  niistä.

### Ympäristökohtaiset muuttujat

**Testidata › Muuttujat** säilyttää arvoja verkkosovelluksessa, yhden joukon
ympäristöä kohden. Valitse ympäristö luettelosta tai kirjoita oma nimi.

Luettelo on asetus. Se alkaa 21 tavallisella ympäristöllä: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow ja Production. Jokainen nimi on
oma ympäristönsä; mikään ei korvaa toista. Muuta luettelo projektisi
ympäristöiksi kohdassa **Asetukset › Ympäristöt**, tai tiedostossa
`pyproject.toml`, jonka koko tiimi silloin jakaa:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

Luettelo kertoo vain, mitä tarjotaan. Jo lisättyjä ympäristöjä ja niiden
muuttujia se ei muuta.

**Henkilökohtaiset ja pysyvät muuttujat.** Muuttuja on henkilökohtainen,
kunnes teet siitä pysyvän, samalla tavalla kuin kortin.

| | Tallennettu | Versionhallinnassa | Kenellä se on |
|---|---|---|---|
| Henkilökohtainen muuttuja (oletus) | `.sentinel/variables.json` | Ei | Sinulla |
| Pysyvä muuttuja | `cards/variables.yaml` | Kyllä | Kaikilla, joilla on projekti |

Kytke **Pysyvä** päälle sille, mitä koko tiimi tarvitsee ja saa nähdä, kuten
kunkin ympäristön osoitteelle. Salaisuus ei voi koskaan olla pysyvä: se olisi
tiedostossa, joka viedään versionhallintaan. Oma samanniminen arvosi korvaa
pysyvän omalla tietokoneellasi muuttamatta sitä kenellekään muulle.

**Tuonti ja vienti.** Muuttujat-välilehti tuo CSV-tiedoston ja vie sellaisen,
joten muuttujajoukon voi antaa kollegalle tai pitää lähtökohtana. Sarakkeet
ovat `environment`, `name`, `value`, `secret` ja `permanent`; kaksi viimeistä
voi jättää pois:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Tuonti lisää uudet ympäristöt, korvaa samannimisen muuttujan ja kertoo,
mitkä rivit se jätti pois ja miksi. Rivi, joka ei sano kohdassa `secret` yes
eikä no, on salaisuus vain, kun sen nimi sanoo niin, kuten `SHOP_PASSWORD`.
Vienti jättää salaisuuksien arvot tyhjiksi, ellet pyydä niitä; tiedosto,
jossa ne ovat, sisältää jokaisen salasanan selväkielisenä.
**Esimerkkitiedosto** lataa pienen tiedoston tässä muodossa.

Yksi ympäristö on oletus: ajot lukevat sitä. Toisen voi nimetä ajolle:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Jokaisella muuttujalla on nimi, arvo ja **Salainen**-kytkin. Salaisuus
tallennetaan salattuna (Fernet: AES ja HMAC), sitä ei enää koskaan näytetä ja
se piilotetaan ajoissa. Muuttuja, joka ei ole salaisuus, kuten osoite,
näytetään sellaisenaan.

Henkilökohtaiset muuttujat tallennetaan tiedostoon
`.sentinel/variables.json`, jonka Git ohittaa, joten ne pysyvät
tietokoneellasi. Salaisuudet avaava avain säilytetään kansiossa
`~/.sentinel/keys/`, projektin ulkopuolella: projektikansion kopio ei vie sitä
mukanaan, ja ilman sitä salaisuus on tallennettava uudelleen. `SENTINEL_KEY`
voi sisältää avaimen tiedoston sijaan. Aseta CI:ssä samannimiset
ympäristömuuttujat: ne voittavat sen, mitä verkkosovellukseen on
tallennettu.

## Testidata

**Testidata**-sivulla on kaksi välilehteä. **Muuttujat** säilyttää arvoja
ympäristöittäin: katso ”Salaisuudet ja muuttujat”. **Keksitty henkilö**
keksii henkilön lomakkeiden täyttämiseen: etu- ja sukunimi, puhelinnumero
(maatunnuksen kanssa ja ilman), osoite, kaupunki, postinumero, alue,
sähköpostiosoite, syntymäaika, UUID ja valitsemasi pituinen satunnaisluku,
kukin Kopioi-painikkeen kanssa. Nimet ja osoitteet tulevat Faker-kirjastosta
ja näyttävät valitun maan nimiltä ja osoitteilta; tarjolla on 35 maata, ne,
joille Fakerilla on omat osoitteet ja puhelinnumerot. Sähköpostiosoitteet
käyttävät verkkotunnusta `example.com`, joka on varattu esimerkeille, ellet
anna omaasi. Puhelinnumerot noudattavat maan mallia, mutta niitä ei
tarkisteta oikeaa numerointisuunnitelmaa vasten.
