# Kortit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

## Korttityypit

Kun luot kortin, valitset, miten se kirjoitetaan.

**Vaiheet.** Edellä kuvattu kortti: kirjoitat yhden vaiheen riville ja valitset
sen tyypin. Se antaa eniten hallintaa ja käyttää vähiten tokeneita.

**Vapaa kuvaus.** Kirjoitat testin omin sanoin:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Kun painat **Compile & run**, Claude käy kuvauksen läpi oikealla sivulla ohje
kerrallaan. Jokainen ohje tarkistetaan, suoritetaan ja tallennetaan tavallisena
käännettynä vaiheena, joten myöhemmät ajot toistavat sen ilman tekoälyä. Hyvä
tietää:

- Kääntäminen maksaa enemmän kuin vaihekortissa: yksi Claude-kutsu jokaista
  syntyvää vaihetta kohden, ja jokaisessa kulkee koko kuvaus. Yllä oleva
  esittelykortti vaati seitsemän vaihetta ja noin 0,20 $ kertaalleen.
- Epäonnistunut tarkistus kirjataan, ja loput kuvauksesta ajetaan silti, joten
  tallennetut vaiheet kattavat koko kuvauksen.
- Jos toiminto epäonnistuu tai Claude ei pääse eteenpäin, kortti jää
  kääntämättä, ja seuraava käännös alkaa taas kuvauksesta.
- Kuvauksen (tai aloitus-URL:n) muokkaaminen vanhentaa vaiheet; ne laaditaan
  uudelleen seuraavassa käännöksessä.
- Vaiheet ovat vain luku -tilassa. Kortin valikon **Muunna vaihekortiksi**
  luovuttaa ne sinulle käsin muokattaviksi.
- Ole tarkka arvoista ja elementeistä. ”Tarkista, että tulokset näyttävät
  oikeilta” ei anna Claudelle mitään tarkistettavaa.

## Pysyvät ja henkilökohtaiset kortit, ryhmät ja suosikit

**Uusi kortti on henkilökohtainen.** Se tallennetaan kansioon `cards/local/`,
jota git ei koskaan näe, joten se on olemassa vain tietokoneellasi. Jokainen voi
pitää omia korttejaan committaamatta niitä.

**Pysyvä kortti on kaikille.** Kytke **Pysyvä kortti** päälle kortin luonnin
yhteydessä tai myöhemmin sen **Kortin asetukset** -kohdassa. Sentinel siirtää
tiedoston kansioon `cards/`, jonka committaat. Kytke valitsin pois, niin tiedosto
palaa kansioon `cards/local/`. Kortti säilyttää tunnisteensa, joten sen osoite ja
ajohistoria pysyvät samoina. Sentinelin mukana tulevat esimerkkikortit ovat
pysyviä.

| | Kansio | Commitissa |
|---|---|---|
| Henkilökohtainen kortti (oletus) | `cards/local/` | Ei |
| Pysyvä kortti | `cards/` | Kyllä |

Pysyvä kortti kuuluu seuraavaan committiisi. Tarkista ensin, ettei siinä ole
salasanaa tai yksityisiä tietoja: `uv run sentinel check` varoittaa vaiheista,
jotka saattavat kirjoittaa salaisuuden. Pidä salasanat poissa tiedostosta kortin
**Salaisuuksien** avulla: katso
[Salaisuudet ja muuttujat](secrets-and-variables.md#secrets-and-variables).

**Ryhmät.** Anna kortille **Ryhmä** sen asetuksissa. Taulu näyttää silloin
kyseiselle ryhmälle välilehden **Kaikki**-välilehden jälkeen. Välilehti on
olemassa niin kauan kuin ryhmässä on kortti. Ryhmä tallennetaan korttitiedostoon,
joten pysyvä kortti tuo ryhmänsä mukanaan.

**Kolmen pisteen valikko.** Jokaisella taulun kortilla on sellainen. Sen kautta
voit lisätä kortin ryhmään, poistaa sen ryhmästään, lisätä tai poistaa tageja ja
poistaa kortin avaamatta sitä.

**Suosikit.** Napsauta kortin tähteä. Suosikkisi saavat oman välilehden. Ne
tallennetaan tiedostoon `.sentinel/favorites.json`, joten ne ovat vain sinun.

**Haku, lajittelu ja suodatus.** Välilehden korttien yläpuolella on hakukenttä,
lajittelujärjestys ja rivejä suodatinsiruja. Kortit voi lajitella nimen,
luontipäivän, viimeisimmän ajon, tuloksen, ajoajan tai vaiheiden määrän mukaan.
Vieressä oleva painike kertoo järjestyksen suunnan, esimerkiksi ”Uusimmat ensin”,
ja napsautus kääntää järjestyksen. Sirut suodattavat viimeisimmän ajon tuloksen,
tagin ja sen mukaan, millainen kortti on: pysyvä tai henkilökohtainen, vapaa
kuvaus, kääntämistä vaativa, datarivejä sisältävä tai saavutettavuutta
tarkistava. Tulos- ja tagisirut laajentavat valintaa (epäonnistunut tai
pysäytetty); muut sirut rajaavat sitä. Jokainen siru näyttää, montako välilehden
korttia sen takana on. Valintasi säilyy selaimessa. ”Luontipäivä” perustuu siihen,
milloin korttitiedosto luotiin.

Molemmat kansiot voi vaihtaa tiedostossa `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` ja `uv run sentinel run` ajavat molempien kansioiden kortit.
CI:ssä on olemassa vain pysyvät kortit.

<a id="data-rows-one-card-many-values"></a>

## Datarivit: yksi kortti, monta arvoa

Anna kortille pieni taulukko, niin se ajetaan kerran jokaista riviä kohden.
Kirjoita sarakkeiden nimet paikkamerkeiksi `{{column}}` sinne, minne arvot
kuuluvat, vapaan kortin kuvaukseen tai vaihekortin vaiheisiin. Heti kun kortti
käyttää paikkamerkkiä, sen sivulle ilmestyy taulukko **Datarivit**, jossa on yksi
sarake paikkamerkkiä kohden. Kirjoita rivit tai käytä toimintoa **Tuo CSV**:
tiedoston ensimmäisellä rivillä on oltava sarakkeiden nimet (arvojen välissä
pilkkuja, puolipisteitä tai sarkaimia), ja sarake vastaa paikkamerkkiä, kun nimet
ovat samat kirjainkokoa, välilyöntejä ja välimerkkejä lukuun ottamatta, joten
`Music Genre` täyttää paikkamerkin `{{music_genre}}`. Sarakkeet, joita kortti ei
käytä, jätetään pois, ja täysin tyhjät rivit poistetaan, kun kortti tallennetaan.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Hinta:** Claude kääntää kortin vain ensimmäisellä rivillä. Rivin arvot
  vaihdetaan sitten takaisin paikkamerkeiksi, joten kaikki muut rivit toistetaan
  ilman tekoälyä.
- **Rivit ovat toisistaan riippumattomia:** epäonnistuva rivi ei pysäytä sen
  jälkeisiä rivejä. Ajon sivu ja pytest-raportti ryhmittelevät vaiheet riveittäin.
- **Ei arvailua:** elementti, joka tunnistetaan vain rivin arvosta, kuten
  hakuluettelon vastaava kohta, löydetään vain sen arvon perusteella. Jos arvo ei
  vastaa mitään tai vastaa useaa kohtaa, vaihe epäonnistuu sen sijaan, että se
  toimisi jonkin toisen kohdan kanssa.
- **Rajoitukset:** alle 3 merkin arvoja ei vaihdeta takaisin, eivätkä datarivejä
  sisältävät kortit ehdota paikanninkorjauksia.

### Lomakkeiden täyttäminen datariveistä

Lomaketta täyttävässä kortissa on yleensä yksi sarake kenttää kohden, eikä
jokaisella rivillä ole jotain jokaiseen kenttään.

- **Tyhjä solu jättää kentän rauhaan.** Jokainen vaihe, joka käyttää kyseistä
  saraketta, jätetään pois sillä rivillä ja raportoidaan nimellä ”Jätetty pois”.
  Vaihe voi mainita sarakkeen pelkästään tekstissään (”avaa maan {{country}}
  rivi”) sitoutuakseen kyseiseen soluun.
- **`<empty>` tyhjentää kentän.** Käytä sitä solussa, kun arvo pitää poistaa eikä
  ohittaa. Se toimii tekstikentissä.
- **Pudotusvalikot** asetetaan yhdellä `select`-vaiheella, käyttipä sivu oikeaa
  select-elementtiä tai painiketta, joka avaa vaihtoehtoluettelon. Vaihtoehdolla
  on oltava täsmälleen annettu nimi; jos sitä ei tarjota, vaihe epäonnistuu.
- **Valintaruudut ja kytkimet** asetetaan `check`-toiminnolla ja arvolla: `Yes`
  valitsee, `No` poistaa valinnan, oli tila ennen mikä tahansa.
- **Monta saraketta:** kirjoita vaihekortti, jossa on yksi vaihe kenttää kohden.
  Jokainen vaihe käännetään vain omalla sarakkeellaan, joten ”Box” yksikkönä ei
  koskaan kirjoita uudelleen kentän nimeä ”Pieces per Box”.

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Tällaisella paikantimella kirjoitetut vaiheet eivät tarvitse tekoälyä lainkaan.

## Korttien ajaminen

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Uusi tai muokattu vaihe epäonnistuu viestillä ”needs compiling”, ellei
`--sentinel-compile` ole annettu, joten CI-ajo ei voi koskaan kuluttaa tokeneita
vahingossa. Päätteen yhteenveto näyttää jokaisen istunnon tokenit ja hinnan.

### Ajon keskeyttäminen ja pysäyttäminen

Kun kortti on käynnissä verkkosovelluksessa, sen tilarivillä on **Tauko** ja
**Pysäytä**. Molemmat tulevat voimaan ennen seuraavaa vaihetta, joten käynnissä
oleva vaihe valmistuu aina ensin.

- **Tauko** pitää ajon paikallaan selain auki; **Jatka** jatkaa seuraavasta
  vaiheesta.
- **Pysäytä** lopettaa ajon. Ajo saa silti raporttinsa, merkittynä
  *Pysäytetty*, ja selain sulkeutuu tavalliseen tapaan, joten tallennettu profiili
  säilyttää kirjautumisensa.
- Kun datarivejä sisältävä kortti on pysäytetty, **Jatka riviltä N** aloittaa
  uuden ajon keskeytyneeltä riviltä. Valikossa ⋮ on **Aja valitusta rivistä…**,
  jolla voi aloittaa mistä tahansa.
- Kun rivejä on epäonnistunut, **Aja N epäonnistunutta riviä uudelleen** toistaa
  vain ne rivit. Valikossa ⋮ on sama toiminto, joka perustuu kortin viimeisimpään
  ajoon.

Mitä ajo tallentaa, ja milloin:

| Mitä | Milloin |
|---|---|
| Extract-vaiheiden kirjoittamat tiedostot | heti, vaihe vaiheelta, kansioon `.sentinel/exports/<card-id>/` ja ajon kansioon |
| Clauden kääntämät vaiheet | kun rivi, jolla ne käännettiin, on valmis |
| Kuvakaappaukset | heti |
| Ajon raportti (Ajot-sivu) | kun ajo päättyy tai pysäytetään |

Pysäyttäminen ei siis koskaan hukkaa jo tallennettuja tiedostoja. Vain ulkoa
lopetettu ajo (prosessi päättyy, tietokone menee lepotilaan) menettää raporttinsa;
sen tiedostot jäävät.

## Haku ja suodattimet

Yläpalkin **Haku** etsii korteista (nimi, ryhmä, tagit, kuvaus, vaiheiden tekstit),
oppaan osioista, sovelluksen sivuilta ja tallennetuista profiileista. Enter avaa
ensimmäisen löydetyn.

Ajot-sivu suodattaa kortin, tuloksen, ajanjakson sekä sen mukaan, onko ajoja
korjattu, käyttivätkö ne Claudea, onko niissä video tai ajettiinko ne usealla
kielellä. Paikantimet-sivu suodattaa kortin, vaiheen, sivun tai paikantimen sekä
tilan mukaan. Koontinäytön voi rajata ryhmään, tageihin tai kortteihin nimen
mukaan. Profiilit-sivu suodattaa nimen, aloitussivun ja sen mukaan, käyttääkö
jokin kortti profiilia.

## Koontinäyttö

Koontinäyttö-sivu tiivistää viimeiset 7, 30 tai 90 päivää: ajojen määrän,
läpäisyprosentin verrattuna edelliseen jaksoon, keskimääräisen ajoajan, Clauden
kulut, ajot päivittäin tuloksen mukaan, korttikohtaisen terveystaulukon
(läpäisyprosentti, Clauden kulut, viimeisimmät tulokset, merkintä *Epävakaa*, kun
tulokset vaihtelevat jatkuvasti), vaiheet, jotka pysäyttävät ajoja useimmin, sekä
useimmin rikotut saavutettavuussäännöt.

Korttitaulukko alkaa ylimpänä viimeksi ajetusta kortista. Napsauta sarakkeen
otsikkoa lajitellaksesi sen mukaan, ja napsauta uudelleen kääntääksesi
järjestyksen; valinta muistetaan.

Tokenien käyttö ja hinta kirjataan jokaisesta ajosta: ajojen luetteloon, ajon
sivulle (käännettyä vaihetta kohden), kortin tilapalkkiin ajon jälkeen ja pytestin
päätteen yhteenvetoon. Toisto ei näytä hintaa, koska se ei kutsu tekoälyä.
