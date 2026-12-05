# Kulun tallentaminen

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Vaiheiden kirjoittamisen sijaan voit tehdä kulun itse ja antaa Sentinelin
kirjoittaa ne. Paina Kortit-sivulla **Tallenna kulku**, tai komentoriviltä:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Selainikkuna avautuu, ja Playwrightin tallennin on päällä. Jokaisesta
napsautuksesta, kirjoitetusta tekstistä, valitusta vaihtoehdosta ja
rastitetusta ruudusta tulee vaihe. Sivun yläreunan pieni työkalupalkki lisää
tarkistuksia: että elementti on näkyvä, mitä tekstiä se näyttää tai mikä arvo
sillä on. Sulje selainikkuna, niin uusi kortti avautuu.

- **Tekoälyä ei käytetä.** Jokaisella vaiheella on tallentimen löytämä
  paikannin käsin kirjoitettuina asetuksina, joten kortti toistetaan heti
  painikkeella **Aja**.
- Selain on se, jossa kortti ajettaisiin: asetusten selain ja laite, ja
  valitsemasi tallennettu profiili, valmiiksi kirjautuneena.
- Juuri täyttämässäsi kentässä painettu Enter tulee osaksi sitä vaihetta
  (`submit: true`), ja napsautus, joka vain asetti kohdistimen kenttään,
  jätetään pois.
- Kenttään nimeltä ”password” kirjoitettua salasanaa ei tallenneta. Vaihe saa
  `{{password}}` ja kortti samannimisen salaisuuden, joka luetaan kortin mukaan
  nimetystä muuttujasta: katso
  [Salaisuudet ja muuttujat](../secrets-and-variables.md#secrets-and-variables).
  Muu kirjoitettu teksti tallennetaan sellaisena kuin kirjoitit sen.
- Vain ensimmäinen välilehti tallennetaan. Toiminnot toisessa välilehdessä tai
  ikkunassa, tiedostojen lataukset ja snapshot-tarkistukset jätetään pois, ja
  kortin kuvaus kertoo sen.
- Toisen sisältä löytyvä elementti, kuten ”painike rivillä Beta”, säilyttää
  tallentimen käyttämän valitsimen, kirjoitettuna `css`-paikantimena, jonka
  osien välissä on `>>`.

Tallennus käyttää Playwrightin omaa tallenninta, joka käynnistetään sisäisellä
kutsulla, jota Playwrightin Python-paketti ei dokumentoi. Jos Playwrightin
päivitys muuttaa sitä, `sentinel record` kertoo sen ja
`tests/test_record_browser.py` epäonnistuu.

## Kulun tallentaminen sovelluksessa

Android- tai iOS-sovelluksen kulku tallennetaan [Inspectorissa](../inspector.md).
Avaa sovellus laitteella, avaa Inspector kyseiselle laitteelle (**Tallenna
kulku** Kortit-sivulla vie sinut sinne Android- tai iOS-osiosta) ja paina
**Tallenna kulku**. Sovellus avataan uudelleen alusta, kuten ajo sen avaa.
Siitä eteenpäin kirjataan, mitä teet laitteelle sivun kautta:

| Teet | Vaihe |
|---|---|
| Napautat elementtiä kuvassa | `tap the button Search`, elementin paikantimineen |
| Kirjoitat tekstin | `type "blue" into the textbox Search records`; napautus, joka asetti kohdistimen kenttään, jätetään pois |
| Painat Enteriä kirjoittamisen jälkeen | Kirjoitusvaihe saa `submit: true` |
| Pyyhkäiset, tai painat Takaisin tai Koti | `swipe up`, `press back` |
| Valitset elementin ja painat **Lisää tallenteeseen** | Tarkistus: että se on näkyvä, tai mitä siinä lukee |

Vaiheet näkyvät kuvan vieressä sitä mukaa kuin ne tulevat, kukin painikkeen
kanssa, joka poistaa sen taas. **Pysäytä ja tallenna** kysyy nimen ja tallentaa
ne uudeksi kortiksi kyseiselle alustalle, näytöllä olleelle sovellukselle.
**Hylkää** lopettaa tallennuksen eikä säilytä mitään.

- **Tekoälyä ei käytetä.** Jokaisella vaiheella on paikantimensa, ensimmäinen
  ja sen varavaihtoehdot, joten kortti toistetaan heti painikkeella **Aja**.
- Salasanakenttään kirjoitettua tekstiä ei tallenneta. Vaihe saa
  `{{password}}` ja kortti samannimisen salaisuuden, kuten selaimessa.
- Vain sivun kautta tehty kirjataan. Sitä, mitä teet emulaattorin omassa
  ikkunassa tai itse puhelimessa, ei nähdä: paina sen jälkeen **Katso
  uudelleen**, niin tallennus jatkuu siitä.
- Napautusta kohtaan, jossa laite ei kuvaa elementtiä, ei säilytetä, ja kortin
  kuvaus kertoo sen. Pitkiä painalluksia ja kaksoisnapautuksia ei tallenneta:
  lisää sellainen vaihe käsin.

- iPhone ei kerro, missä kentässä kohdistin on: iOS:ssä kirjoitettu teksti
  kirjataan, kun sen kenttää on ensin napautettu.

Kokeiltu täällä Record Shop -esittelysovelluksella: Android 16 -emulaattorilla
viiden vaiheen kulku tallennettu sivun kautta, ja iOS 26.5 -simulaattorilla
sama kulku tehty skriptillä Inspectorin kautta. Molemmat tallennettiin ja
ajettiin ilman tekoälyä.
