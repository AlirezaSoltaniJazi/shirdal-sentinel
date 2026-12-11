# Todisteet: kuvakaappaukset, video ja lokit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Asetetaan Asetukset-sivulla (tai kohdassa `[tool.sentinel.capture]`):

- **Kuvakaappaukset:** vain kun vaihe epäonnistuu (oletus), tai jokaisen
  vaiheen jälkeen.
- **Video:** tallenna jokainen ajo: verkkokortin selain tiedostoon
  `video.webm`, Android- tai iOS-kortin laitteen näyttö tiedostoon
  `device.mp4`.

Kortti voi päättää videosta itse: sen asetusten **Videotallennus** on **Kuten
Asetuksissa**, **Tallenna aina** tai **Älä tallenna koskaan**
(`session: {video: true}` tai `false` tiedostossa). Käytä sitä tallentaaksesi
yhden kortin tallentamatta kaikkia, tai pitääksesi kortin poissa
tallenteista.

Molemmat näytetään ajon sivulla ja tallennetaan kansioon
`.sentinel/runs/<run id>/`.

**Laitteen video** tehdään sillä, mitä järjestelmissä on valmiina:
Android-laitteen näytön tallentimella, johon päästään `adb`:n kautta, ja
Xcoden tallentimella simulaattorille. Mitään ei asenneta tätä varten.

- Androidin tallennin päättää tiedoston kolmen minuutin jälkeen, joten
  pidempi ajo tulee osina, `device.mp4`, `device-2.mp4` ja niin edelleen,
  kukin näytettynä ajon sivulla. Osa jää laitteelle ajon jatkuessa, ja se
  poistetaan sieltä jälkeenpäin.
- Kortti, joka käyttää sekä selainta että laitetta, saa molemmat videot.
- Xcoden tallennin kirjoittaa kuvan vain, kun näyttö muuttuu. Siksi
  simulaattorin videon viimeistä kuvaa pidetään ajon loppuun asti: ajo
  näytöllä, joka ei koskaan muutu, saa ajon pituisen videon tuosta yhdestä
  kuvasta.
- Oikean iPhonen näyttöä ei vielä tallenneta. Kun videota ei voi tehdä, ajo
  jatkuu, ja sen viimeiset rivit kertovat miksi.
- Video näyttää sen, mitä näyttö näytti: kenttään kirjoitettu salaisuus, jota
  kenttä ei piilota, voidaan lukea siitä.

Kokeiltu täällä Android 16 -emulaattorilla ja iOS 26.5 -simulaattorilla
esimerkkikorteilla: molemmat videot säilyivät ja toistuvat ajon sivulla. Ei
kokeiltu: oikeaa puhelinta, eikä yli kolmen minuutin ajoa, jota on testattu
vain korvaavalla tallentimella.

<a id="logs-of-a-run"></a>

## Ajon lokit

Ajo voi säilyttää sen, mitä internetiltä pyydettiin, ja sen, mitä kirjattiin
kortin ollessa käynnissä. Kukin on tiedosto kansiossa
`.sentinel/runs/<run id>/`, linkitettynä ajon sivulta, ja kortin salaisuuksien
arvot on kirjoitettu pisteinä.

| Mitä | Mille | Tiedosto | Asetus |
|---|---|---|---|
| Selaimen verkkoloki | Verkkokortit | `browser.har` | `network_log` |
| Selaimen konsoli | Verkkokortit | `console.log` | `console_log` |
| Laitteen verkkoloki | Android-kortit | `network.har` | `network_log` |
| Sovelluksen loki | Android- ja iOS-kortit | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Selaimen verkkoloki** sisältää istunnon jokaisen pyynnön sekä sen, mitä
  lähetettiin ja vastattiin: HAR-tiedosto, jonka selaimet ja API-työkalut
  avaavat. Selain kirjoittaa sen itse, joten mitään ei asenneta eikä välissä
  ole välityspalvelinta. Sisältö, joka ei ole tekstiä, kuten kuva, mainitaan
  mutta ei säilytetä, ja sisältöä säilytetään enintään 64 000 merkkiä.
- **Konsoli** sisältää sen, mitä sivut kirjoittivat siihen, kunkin rivin
  vakavuuden ja kohdan skriptissä, josta se tuli, sekä skriptien virheet,
  joita kukaan ei ottanut kiinni. Ajo, jonka sivut eivät kirjoittaneet mitään,
  ei säilytä tiedostoa.
- Kortti, joka tarkistetaan usealla kielellä, avaa selaimen kullekin: se
  säilyttää kieltä kohden yhden tiedoston kutakin lajia, kuten
  `browser-de-DE.har`.
- Android-laitteen verkkoloki ja sovelluksen loki kuvataan sivulla
  [Laitteet](devices.md).
- iOS-ajo ei säilytä verkkolokia. Simulaattori käyttää Macin omaa verkkoa,
  joten sen lukeminen tarkoittaisi Macin välityspalvelimen asettamista, ja
  Sentinel jättää Macin asetukset rauhaan. Sivu
  [Verkkoloki](devices.md#network-log) kertoo, miten simulaattoria luetaan
  käsin.

**Valinta yhdelle ajolle.** **Säilytä** kortin ajopainikkeiden vieressä kertoo,
mitä seuraava ajo säilyttää: video, verkkoloki, konsoli, sovelluksen loki. Se
alkaa asennosta **Kuten Asetukset ja kortti sanovat**; kytke se pois
valitaksesi. Valinta on sinun, pysyy seuraavissa ajoissa ja menee sen edelle,
mitä Asetukset ja kortti sanovat. Komentoriviltä:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Kokeiltu täällä Chromessa ja Chromiumissa esittelysivustolla: pyynnöt
sisältöineen ja konsolin rivi säilyivät, salaisuus kirjoitettiin pisteinä, ja
**Aja**-painikkeen vieressä tehty valinta välittyi ajolle.
