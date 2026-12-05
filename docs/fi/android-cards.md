# Android-kortit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Android-kortti testaa sovellusta puhelimella, tabletilla tai emulaattorilla.
Se kirjoitetaan kuten verkkokortti: samat vaihetyypit, samat tarkistukset,
vaiheet tavallisin sanoin, jotka Claude kääntää kerran ja jotka toistetaan
ilman tekoälyä.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

Valitse verkkosovelluksessa Kortit-sivulla **Android** ja paina
**Uusi kortti**.

## Mitä se tarvitsee

- **Laitteen**: emulaattorin Android Studion Device Managerista, tai
  puhelimen, jossa USB-virheenkorjaus on päällä. `adb devices` -komennon on
  lueteltava se.
- **[Appiumin](https://appium.io)** ja sen Android-ajurin:
  `npm install -g appium`, sitten `appium driver install uiautomator2`. Appium
  tarvitsee Javan ja Android SDK:n (`ANDROID_HOME`).

Sentinel puhuu Appiumin kanssa itse eikä lisää sitä varten Python-pakettia.
Kun Appium ei ole käynnissä, ajo käynnistää sen ja pysäyttää sen jälkeenpäin.
[Macin valmistelu Androidia ja iOS:ää varten](setup-mac.md)
käy läpi kaiken asennuksen vaihe vaiheelta.
`uv run sentinel health android` kertoo, mitkä näistä ovat kunnossa: katso
[Alustojen kuntotarkistus](setup-mac.md#platform-health-check).

**Asetukset › Puhelimet, tabletit ja emulaattorit**, tai `pyproject.toml`:

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## Kortin sovellus

| `app` | Mikä se on |
|---|---|
| `id` | Sovelluksen pakettinimi, kuten `com.example.shop`. Ajo avaa tämän sovelluksen ennen ensimmäistä vaihetta |
| `file` | Ensin asennettava `.apk`-tiedosto, polkuna projektikansiosta. Tyhjä: sovellus on jo laitteella |
| `clear: true` | Sovelluksen tiedot tyhjennetään ennen ajoa, joten se käynnistyy kuin asennuksen jälkeen |
| `device` | Laite, jolla ajetaan, sarjanumeron mukaan. Tyhjä: kuten asetukset sanovat |

## Vaiheet sovelluksessa

| Vaihe | Sovelluksessa |
|---|---|
| Siirry | `open the app` käynnistää kortin sovelluksen alusta. Linkillä (`open shop://records/8`) sovellus avaa sen linkin; pakettinimellä (`open com.android.settings`) se sovellus tulee etualalle |
| Toiminto | `click` napauttaa, `fill` kirjoittaa kenttään (ja `submit`-valinnalla painaa Enteriä), `clear`, `check` ja `uncheck` kytkimelle tai valintaruudulle, `select`, `double_click`, `wait`, `wait_until`, sekä alla olevat |
| Tarkistus | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` ja `attribute`. `url` vertaa arvoa `package/activity`, näkymää, jossa sovellus on |

Toiminnot, jotka vain sovelluksella on, tarjolla myös valmiina toimintoina:

| Valinnat | Mitä se tekee |
|---|---|
| `verb: press`, `value: back` | Painaa laitteen näppäintä: `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` ja nuolet |
| `verb: swipe`, `value: up` | Vetää sormea suuntaan `up`, `down`, `left` tai `right`. Ylös näyttää sen, mikä on alempana. Paikantimen kanssa sen luettelon sisällä |
| `verb: long_press` | Pitää sormea elementin päällä |

**Vieritys.** Sovellus pitää pitkästä luettelosta vain näkyvän osan. Vaihe,
jonka elementti ei ole näytöllä, vierittää alas ja sitten takaisin ylös
etsien sitä, ennen kuin se epäonnistuu. Vaihe, joka on merkitty `optional`, ja
ohitustarkistus eivät tee niin.

## Paikantimet sovelluksessa

Samat strategiat kuin sivulla, luettuna siitä, mitä Android kertoo
näkymästä:

| Strategia | Löytää | Esimerkki |
|---|---|---|
| `test_id` | Näkymän id:n, paketin kanssa tai ilman | `{strategy: test_id, value: search_button}` |
| `label` | Sen sisällön kuvauksen, jonka ruudunlukija lausuu | `{strategy: label, value: Open basket}` |
| `role` | Mikä se on (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), ja `name` sen tekstinä | `{strategy: role, value: button, name: Search}` |
| `text` | Sen tekstin | `{strategy: text, value: Blue Train}` |
| `placeholder` | Tyhjän kentän vihjeen | `{strategy: placeholder, value: Search records}` |
| `xpath` | Polun näkymien läpi, tai ehtoja niiden attribuuteille | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt ja title kuuluvat verkkosivuille eivätkä löydä sovelluksesta mitään.
Kun Claude kääntää vaiheen, näkymän id:tä kokeillaan ensin: se pysyy, kun
sanamuoto muuttuu. Muut paikantimet säilytetään varavaihtoehtoina, kuten
sivulla.

## Yksi kortti usealla alustalla

Pyyntö ajetaan API:ssa missä tahansa kortissa, joten Android-kortti voi
valmistella tietonsa API:n kautta ja tarkistaa sovelluksen API-vaiheen
säilyttämillä arvoilla. Verkkokortin vaihe voi nimetä `platform: android`, ja
ajo avaa silloin selaimen ja sovelluksen.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## Esittelysovellus ja sen esimerkkikortti

Sentinelin mukana tulee pieni Android-sovellus, Record Shop, kuten
esittelysivusto verkkokorteille. **Example: Record shop app (Android)**
asentaa sen liitetylle laitteelle ja ajetaan sitä vastaan: kortti nimeää sen
muodossa `file: sentinel:record-shop.apk`. Sen lähdekoodi ja käännösskripti
ovat kansiossa `demo_app/android/`.

## Missä laitetta ei ole

Android- tai iOS-kortti, joka ei löydä Appiumia tai laitetta, ei mene läpi:
se päättyy virheeseen, joka kertoo, mitä puuttuu. Kortin alusta on
pytest-merkki, joten kone ilman laitetta, kuten useimmat CI-koneet, jättää
nuo kortit pois:

```bash
uv run pytest cards -m "not android and not ios"
```

## Mitä Android-kortit eivät vielä tee

- Saavutettavuusskannaukset, lokalisointitarkistukset ja poimintavaiheet
  toimivat vain selaimessa, ja `sentinel check` kertoo sen.
- Vapaa kortti toimii vain selaimessa.
- Sovelluksen verkkonäkymän sisältö näkyy vain niin pitkälle kuin Android sen
  kuvaa.
- Ajo käynnistää emulaattorin vain, kun ajo nimeää sen: katso
  [Laitteet](../devices.md).
