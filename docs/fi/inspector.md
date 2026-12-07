# Inspector

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Mikä paikannin löytää elementin? Inspector näyttää selaimessa olevan sivun,
tai laitteen näytön, kuvana. Paina elementtiä, niin saat sen paikantimet. Avaa
se **Inspector**-painikkeella Kortit-sivulla, tai Inspector-painikkeella
käynnissä olevan laitteen rivillä Laitteet-sivulla, ja valitse ylhäältä selain
tai laite.

- **Elementin valinta.** Paina elementtiä kuvassa. Sivu merkitsee sen ja
  näyttää, mikä se on: sen laji, id, teksti, nimiö, vihje ja tila. Alla ovat
  paikantimet, jotka löytävät sen eikä mitään muuta, siinä järjestyksessä,
  jossa kortti kokeilee niitä: ensimmäinen on pääpaikannin, muut sen
  varavaihtoehtoja.
- **Painallus säätimen osaan valitsee säätimen.** Painike koostuu usein
  pienemmistä palasista, kuten span-elementistä, joka piirtää sen sanat. Id,
  nimi ja test id (`data-testid`) ovat painikkeessa, joten painallus missä
  tahansa painikkeen, linkin tai kentän sisällä valitsee sen, ja painallus
  nimiöön valitsee sen kentän. **Valitse vain se osa** antaa sitten itse
  palasen. Palanen, jolla on oma test id, valitaan sellaisenaan.
- **Mikä sisältää sen** valitsee elementin, jonka sisällä valittu on, kuten
  tekstin rivin. **Kaikki elementit** luettelee ne kaikki, vaikeasti
  tavoitettavaa elementtiä varten.
- **Lisää korttiin** tekee siitä vaiheen: napsautus tai napautus,
  kirjoitettu teksti, tarkistus että se on näkyvissä, tai tarkistus siitä,
  mitä se näyttää. Vaihe menee kyseisen alustan kortin loppuun, tai uuteen
  korttiin: näytöllä olevalle sovellukselle, tai sellaiseen, joka avaa ensin
  sivun.
- Paikantimen vieressä oleva kopiointipainike kopioi sen muodossa
  `locator: {...}`, liitettäväksi vaiheen valintoihin kohdassa **Tiedot**.
- **Tallenna elementiksi** säilyttää valitun elementin nimellä
  [tallennettujen elementtien](saved-elements.md) kirjastossa, tälle
  alustalle tai yhteisenä, jotta vaiheet käyttävät sitä sillä nimellä.
- **Napsauta sivua** (laitteella: **Napauta näyttöä**) tekee kuvan
  painalluksesta napsautuksen tai napautuksen. Nuolet vierittävät tai
  pyyhkäisevät, ja vieressä olevat painikkeet palaavat takaisin, painavat
  Enteriä, lataavat sivun uudelleen tai painavat Kotia. Alle kirjoitettu
  teksti menee kenttään, jossa kohdistin on. Jokaisen näistä toimista jälkeen
  kuva luetaan uudelleen. **Katso uudelleen** lukee sen uudelleen itsestään
  tapahtuneen muutoksen jälkeen.

**Ajoita ne**, valitun elementin paikantimien yläpuolella, kokeilee kutakin
nyt ja kirjoittaa viereen, kauanko haku kesti: viiden yrityksen keskimmäinen,
ja montako elementtiä se löytää, kun niitä ei ole yksi.

- **Selaimessa** sivulta kysytään jokaisen paikantimen kohdalla, joten
  jokaisella on oma aikansa, ja hidas erottuu.
- **Laitteella** Sentinel lukee näytön kerran ja hakee luetusta. Lukeminen vie
  lähes kaiken ajan ja on sama paikantimesta riippumatta: sivu kertoo, kauanko
  se kesti, ja kunkin paikantimen vieressä oleva aika on pelkkä haku.
  Laitteella mikään paikannin ei siis ole se hidas, ja valittava on se, joka
  löytää elementin yhä, kun sovellus muuttuu: id ennen tekstiä, teksti ennen
  polkua.

Täällä lisätty vaihe kantaa paikantimiaan valintoina, joten se ei koskaan
käytä Claudea:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Jokaista paikanninta kokeillaan sivulla tai näytöllä ennen kuin se
luetellaan, kuten käännetyn vaiheen paikantimia: useamman elementin jakama id
tai nimi jätetään pois. Elementti, jolla ei ole omaa id:tä, tekstiä tai
nimiötä, löytyy vain paikastaan puussa, mikä rikkoutuu asettelun
muuttuessa.

**Selain.** Kirjoita osoite ja paina **Avaa**. Selain on se, jossa kortti
ajetaan, asetusten mukaan, ja **Selainistunto** avaa sen tallennetulla
profiililla, valmiiksi kirjautuneena. Sillä ei ole ikkunaa: sivun kuva on
selain. **Näytä sen ikkuna** avaa sen omalla ikkunallaan, jotta sivua voi
käyttää myös siellä; paina sitten **Katso uudelleen**. Luetteloon tulee se,
mikä näkyy ikkunassa: vieritä nähdäksesi loput. Upotetulla sivulla (iframe)
olevaa ei luetella: kehys on yksi elementti.

**Laite.** Sivu tarvitsee Appiumin, kuten kortitkin, ja pitää laitetta niin
kauan kuin se on auki. Katsominen ei muuta laitteella mitään. Laitteella
ajettava kortti ottaa sen haltuunsa; **Katso uudelleen** yhdistää laitteeseen
uudelleen.

**Kuvakaappaukset ja tallenteet.** **Ota kuvakaappaus** ja
**Aloita tallennus** ylhäällä kaappaavat sivun tai näytön, jonka Inspector
näyttää; **Lopeta tallennus** lopettaa tallennuksen. Molemmat säilytetään
[Kaappaukset](captures.md)-kirjastossa ja nimetään niin kuin Kaappaukset-sivu
nimeää omansa. Oikea iPhone kaapataan vain täällä: Appium tallentaa sen,
enintään puoli tuntia, `ffmpeg`-nimisellä ohjelmalla. Sentinelin käynnistämä
Appium saa lainaksi Sentinelin mukana tulevan FFmpegin; itse käynnistämäsi
Appium tarvitsee FFmpegin PATH-polulleen (`brew install ffmpeg`).
Android-laite ja iOS-simulaattori tallennetaan niin kuin Kaappaukset-sivu ne
tallentaa.

Kokeiltu täällä Chromessa esittelysivustolla, sekä Android 16 -emulaattorilla
ja iOS 26.5 -simulaattorilla Record Shop -esittelysovelluksella: kullakin
pelkällä Inspectorilla rakennettu kortti meni läpi ilman tekoälyä. Ei
kokeiltu: oikeaa puhelinta; oikeaa iPhonea.
