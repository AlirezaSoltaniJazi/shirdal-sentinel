# Asetukset, kustannukset ja rajoitukset

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

## Asetukset

Kaikki asetukset ovat kohdassa `[tool.sentinel]` tiedostossa `pyproject.toml`,
joten verkkosovellus, pytest ja CI jakavat ne. Asetukset-sivu muokkaa
tavallisimpia (selain ja sen ohjelma, laite ja ikkunan koko, implisiittinen
odotus, internetyhteys, user agent, kuvakaappaukset, video, Clauden malli,
vaivannäkö, kulukatto, rakenteen koko, tarjolla olevat ympäristöt) ja
kirjoittaa ne takaisin tiedostoon jättäen muun ennalleen. Kortti voi itse
päättää selaimen, laitteen, yhteyden, odotuksen ja user agentin.

<a id="appearance"></a>

## Ulkoasu

Asetukset-sivun välilehti **Ulkoasu** valitsee, miltä verkkosovellus näyttää ja mitä kieltä
se puhuu. Valinta tallennetaan selaimelle, jossa olet, ei tiedostoon
`pyproject.toml`, ja se tulee voimaan heti.

**Kieli** tarjoaa englannin, persian, arabian, portugalin, hollannin, saksan,
italian, ranskan, espanjan, norjan, ruotsin, suomen ja tšekin, kunkin omin
sanoin. Persia ja arabia asetellaan oikealta.

- Jokainen sivu on käännetty, ja opas myös. Dokumentaatio käännetään sivu
  kerrallaan: jokaisella kielellä on sivunsa kansiossa `docs/<code>/`, ja
  sivuun, jota ei ole vielä käännetty, linkitetään englanniksi. Se, mitä ajo
  kirjaa, pysyy englanniksi: mitä vaihe teki ja miksi se epäonnistui,
  säilytetään historiassa ja luetaan CI:ssä.
- Käännökset on kirjoitettu Clauden avulla, eivätkä kutakin kieltä puhuvat
  ihmiset ole vielä lukeneet niitä. Parempi sanamuoto on tervetullut issuena.

| Teema | Sen värit |
|---|---|
| **Shirdal** | Kultaa mustalla, logon värit. Pääteema |
| **Indigo** | Ulkoasu, joka Sentinelillä oli ennen logoa |
| **Ocean** | Rauhallinen sinivihreä |
| **Plum** | Syvä violetti |
| **Slate** | Harmaa, ilman omaa väriä |

Jokaisella teemalla on vaalea ja tumma puoli; yläpalkin kytkin vaihtaa niiden
välillä. Jokaisen teeman teksti pitää kontrastin 4,5:1 tai enemmän taustaansa
nähden, WCAG:n AA-tason, vaaleana ja tummana. Siksi logon kulta täyttää
painikkeet, tumma teksti päällä, ja vaalealla sivulla tekstiin käytetään
tummempaa kultaa.

**Värit värisokeille** muuttaa tulosten värit. Tavallisesti läpäisty on
vihreä ja epäonnistunut punainen, ja noin joka kahdestoista mies ei erota sitä
vihreää siitä punaisesta. Kun kytkin on päällä:

| Tulos | Tavallisesti | Värisokeille |
|---|---|---|
| Läpäisty, valmis | Vihreä | Sininen |
| Epäonnistunut, puuttuu | Punainen | Oranssi |
| Ei voitu ajaa, vaatii katsomista | Meripihka | Violetti vaalealla sivulla, keltainen tummalla |

Nämä pysyvät erillään kolmessa värisokeuden tyypissä (ei tappisoluja
punaiselle, vihreälle tai siniselle), minkä testi tarkistaa laskemalla, miten
kukin tyyppi ne näkee. Se ulottuu jokaiselle sivulle: tuloksen merkkeihin,
vaiheen reunaan, kuntotarkistukseen, laitteisiin, muuttuneeseen paikantimeen.
Tulosta ei koskaan kerrota pelkällä värillä: jokaisella on myös kuvake ja sana.
Koontinäytön kaaviot käyttävät jo värejä, jotka pysyvät erillään, eivätkä ne
muutu.

## Kustannukset

Mitattu esittelykortilla Claude CLI:n silloisella oletusmallilla (Opus 5.5):
noin 2 300–3 000 syöte- ja 170–300 tulostetokenia käännettyä vaihetta kohden,
noin 0,015–0,02 $. Toistot eivät maksa mitään. Kuluttaaksesi vähemmän, aseta
pienempi malli:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Rajoitukset

- Sivustot, joilla on bottisuojaus, voivat estää automatisoidut selaimet.
  DuckDuckGo torjuu headless-selaimen (virhe 418) mutta toimii näkyvässä, joten
  pidä mukana tuleva DuckDuckGo-kortti ikkunallisena. Google näyttää CAPTCHAn
  joka tapauksessa.
- Claudelle lähetettävä sivun rakenne kasvaa sivun mukana. Raskas sivu, kuten
  hakutulossivu, voi saavuttaa katon `snapshot_max_chars` (noin 12 000
  syötetokenia käännettyä vaihetta kohden). Sen pitämiseksi pienenä
  merkityksettömät kääreet jätetään pois, ja pitkä taulukko näyttää 5
  ensimmäistä riviään solu kerrallaan, seuraavat 40 kukin yhtenä rivinä ja
  loput lukumääränä. Vaihe, jonka on toimittava alempana olevalla rivillä,
  tarvitsee taulukon ensin suodatettuna tai haettuna.
- Sivun rakenne kattaa päädokumentin, avoimen shadow DOMin ja näkyvät iframet
  (enintään 8 kehystä, 3 tasoa syvälle). Kehyksen sisällä olevalla
  paikantimella on `frame:`-luettelo iframe-valitsimia. Saavutettavuusskannaukset
  kattavat edelleen vain päädokumentin.
- Safaria testataan WebKitin, sen moottorin, kautta. Itse Safari-sovellusta ja
  Internet Exploreria ei voi ohjata.
- Selaimen versiota ei voi valita luettelosta: katso ”Selaimen versio”.
