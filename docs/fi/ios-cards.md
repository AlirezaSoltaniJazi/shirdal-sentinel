# iOS-kortit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

iOS-kortti testaa sovellusta iPhone-simulaattorissa. Se kirjoitetaan kuten
Android-kortti, ja kuten web-kortti: samat vaihetyypit ja tarkistukset,
selkokieliset vaiheet, jotka Claude kääntää kerran, ja toistot ilman
tekoälyä.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## Mitä se tarvitsee

- **Macin, jossa on Xcode**, ja **käynnissä olevan simulaattorin**: käynnistä
  sellainen Xcodesta (Open Developer Tool › Simulator) tai komennolla
  `xcrun simctl boot "iPhone 17"`.
- **[Appiumin](https://appium.io)** iOS-ajurineen:
  `npm install -g appium`, sitten `appium driver install xcuitest`.

`uv run sentinel health ios` kertoo, mitkä näistä ovat paikallaan: katso
[Alustojen kuntotarkistus](setup-mac.md#platform-health-check). Niiden
asentaminen vaihe vaiheelta:
[Macin valmistelu Androidia ja iOS:ää varten](setup-mac.md).

Ajo käyttää käynnissä olevaa simulaattoria tai käynnistää nimeämänsä (katso
[Laitteet](devices.md)), ilman sen ikkunaa. Ensimmäinen ajo simulaattorissa
kestää muutaman minuutin: Appium rakentaa sitä ohjaavan apusovelluksen.
Myöhemmät ajot käynnistyvät sekunneissa.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Mikä eroaa Androidista

| | iOS:ssä |
|---|---|
| `app.id` | Sovelluksen bundle id |
| `app.file` | Simulaattorille käännetty `.app`-kansio, tai sen `.zip` tai `.ipa` |
| `app.clear` | Kun `app.file` on annettu, sovellus poistetaan ja asennetaan uudelleen, simulaattorissa ja iPhonessa. Ilman sitä poistetaan se, mitä sovellus on tallentanut: vain simulaattorissa. Se, mitä sovellus on pannut avainnippuun, säilyy kummassakin tapauksessa |
| `app.device` | Simulaattorin tunniste |
| Näppäimet (`verb: press`) | `enter`, `home` ja `back`. iPhonessa ei ole Takaisin-näppäintä: `back` napauttaa näytön takaisin-painiketta ja epäonnistuu näytöllä, jolla sitä ei ole |
| `verb: select` | Pyörittää myös valintarullan riville, joka näyttää arvon, kirjoitettuna niin kuin rulla sen näyttää. Vaihe osoittaa rullaan, esimerkiksi `(//XCUIElementTypePickerWheel)[2]` päivämäärän toiselle rullalle, tai kenttään, joka avaa sen. Myös `verb: fill` rullalla pyörittää sitä |
| `verb: type`, `verb: fill` | Teksti menee kenttään, joka saa näppäimistön, kun elementtiä kosketetaan. Kun iOS ei nimeä sellaista kenttää, kuten ruutuihin kirjoitettavassa koodissa, se menee elementtiin, jonka vaihe löysi |
| `verb: scroll_to`, `value: bottom` | Sipaisee sivua nopein vedoin, kunnes se ei enää liiku, enintään kaksi minuuttia |
| Tarkistus `url` | Vertaa `bundle id/title of the screen` |

Paikantimet lukevat, mitä iOS kertoo näkymästä:

| Strategia | Osuu |
|---|---|
| `test_id` | Näkymän saavutettavuustunnisteeseen |
| `label` | Sen saavutettavuusnimiöön, jonka VoiceOver lukee |
| `role` | Siihen, mikä se on (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), ja `name` on sen teksti |
| `text` | Sen nimiöön; kentässä siihen, mitä siinä on |
| `placeholder` | Tyhjän kentän paikkamerkkiin |
| `xpath` | Polkuun näkymien läpi, kuten `//XCUIElementTypeButton[@name='buy']` |

Pyyhkäisyt, pitkät painallukset, vieritys alempana olevaan elementtiin ja API:n
käyttö samassa kortissa toimivat kuten Androidilla.

## Esittelysovellus ja sen esimerkkikortti

Record Shop -esittelysovellus on myös iOS:lle. **Example: Record shop app
(iOS)** asentaa sen käynnissä olevaan simulaattoriin
(`file: sentinel:record-shop-ios.zip`) ja ajaa samat vaiheet kuin
Android-esimerkki. Sen lähdekoodi ja käännösskripti ovat kansiossa
`demo_app/ios/`.

## Mitä iOS-kortit eivät vielä tee

- Oikean iPhonen voi valita, ja ajo allekirjoittaa Apple-tiimillesi (katso
  [Oikeat laitteet](devices.md#real-devices)), mutta oikeaa iPhonea ei ollut
  käsillä sen kokeilemiseksi: iOS-kortit rakennettiin ja testattiin
  simulaattoreilla.
- Ajo käynnistää simulaattorin vain, kun ajo nimeää sen: katso
  [Laitteet](devices.md).
- Kuten Androidilla: ei saavutettavuusskannauksia, lokalisointitarkistuksia,
  Poimi-vaiheita eikä vapaita kortteja.
