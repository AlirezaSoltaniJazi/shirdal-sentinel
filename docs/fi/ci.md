# Korttien ajaminen CI:ssä

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

`sentinel ci` kirjoittaa GitHub Actions -työnkulut, jotka ajavat projektin kortit, yhden kullekin alustalle, kansioon `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Työnkulku | Ajetaan | Mitä se tekee |
|---|---|---|
| `sentinel-web.yml` | Linux | Verkkokortit selaimessa, yksi työ kullekin listan selaimelle |
| `sentinel-api.yml` | Linux | API-kortit, ilman selainta |
| `sentinel-android.yml` | Linux ja KVM | Android-kortit emulaattorissa, yksi työ kullekin listan Android-versiolle |
| `sentinel-ios.yml` | macOS | iOS-kortit simulaattorissa: uusin iPhone, ellei jotain nimetä |

Valmiiksi olemassa oleva työnkulku jätetään ennalleen. Työnkulut ovat alku: muuta mielesi mukaan, milloin ne ajetaan, selaimet ja Android-versiot.

## Toiminto

Jokainen työnkulku käyttää Sentinelin repositorion toimintoa siinä versiossa, joka sen kirjoitti. Toiminto asentaa Sentinelin ja sen, mitä alusta tarvitsee: selaimen tai Appiumin ja sen ajurin. macOS:ssä se myös käynnistää simulaattorin. Sitten se ajaa alustan kortit:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Syöte | Oletus | Mikä se on |
|---|---|---|
| `platform` | `web` | Ajettavat kortit alustan mukaan: `web`, `api`, `android`, `ios` tai `all` |
| `cards` | `cards` | Korttitiedostot tai -kansiot |
| `browser` | `chromium` | Verkkokorttien selain |
| `simulator` | uusin iPhone | iOS-korttien simulaattori nimen tai tunnisteen mukaan |
| `markers` | ei mitään | Vain kortit, joilla on nämä tunnisteet, kuten `smoke and not slow` |
| `environment` | oletusympäristö | Ympäristö, jonka muuttujia kortit lukevat |
| `args` | ei mitään | Lisää pytestille, kuten `--sentinel-keep video` |
| `sentinel` | projektin oma | Mistä Sentinel tulee: versio projektin tiedostossa `uv.lock`, muuten toiminnon oma; tai vaatimus kuten `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` vain asentaa, kortteja varten, jotka ajetaan myöhemmässä vaiheessa |

Android-kortit ajetaan emulaattorin vaiheen sisällä. Siksi Android-työnkulku kutsuu toimintoa asetuksella `run: "false"` ja ajaa sitten pytestin toiminnossa
`reactivecircus/android-emulator-runner`.

## Salaisuudet

Salaisuus, jota kortit lukevat, tulee työlle samannimisenä ympäristömuuttujana. Lisää se repositoriossa kohdassa **Settings**, **Secrets and variables**, **Actions** ja anna se vaiheelle:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Lisää nimistä ja ympäristöistä: [Salaisuudet, muuttujat ja testidata](secrets-and-variables.md). Kun ajo epäonnistuu, työnkulku säilyttää kansion
`.sentinel/runs` kuvakaappauksineen ja lokeineen työn artefaktina.
