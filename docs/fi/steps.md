# Vaiheet, paikantimet ja tarkistukset

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

## Paikanninstrategiat

Claude vain osoittaa elementin rakenteesta. Sentinel rakentaa sitten paikantimet
itse, kokeilee strategioita tässä järjestyksessä ja säilyttää vain ne, joiden
oikea sivu vahvistaa osuvan juuri siihen elementtiin:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

Ensimmäinen säilynyt on ensisijainen paikannin; enintään yhdeksän muuta
tallennetaan varapaikantimiksi, yhteensä kymmenen. CSS ja XPath voivat kumpikin
tuoda useita: tunniste, `name`-attribuutti, `href`, käsin kirjoitetut luokkien
nimet, elementin oma teksti ja sen sijainti ovat kaikki eri otteita samasta
elementistä. Voit:

- vaihtaa projektin järjestyksen: `locator_order` kohdassa `[tool.sentinel]`;
- kiinnittää yhden strategian vaiheelle: **Tiedot → Paikanninstrategia**
  verkkosovelluksessa tai `options: {strategy: css}` korttitiedostossa;
- kirjoittaa paikantimen itse ja ohittaa Clauden kokonaan:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Paikannin, jonka monet vaiheet jakavat, säilytetään kerran nimen alla: katso
[Tallennetut elementit](saved-elements.md). Vaihe sanoo silloin
`element: its_name`.

`locator`-kohdan rinnalla `fallbacks` ottaa luettelon paikantimia, joita
kokeillaan, kun ensimmäinen ei löydä mitään. [Inspector](inspector.md) löytää
elementin paikantimet puolestasi: paina elementtiä sivun tai näytön kuvassa.

## Kuinka nopeasti vaihe löytää elementtinsä

Ajo kirjaa jokaisesta elementtiä etsivästä vaiheesta, kuinka kauan kesti ennen
kuin elementti oli paikalla ja mikä paikannin sen löysi. **Paikantimet ›
Nopeus** näyttää tämän viimeisimmistä 300 ajosta: jokaisen vaiheen tavallisen
ajan (sen ajojen keskimmäinen), hitaimman ajan ja montako ajoa ajat perustuvat,
hitain vaihe ensin. **Web**, **Android** ja **iOS** näyttävät yhden alustan
vaiheet, ja haku katsoo korttia, vaihetta, paikanninta ja tallennettua elementtiä,
jonka vaihe mainitsee.

- Aika lasketaan siitä, kun vaihe alkoi etsiä. Sivulla, joka vielä latautuu, se
  sisältää sivun odottamisen, joten se kertoo, mitä vaihe maksoi ajolle, ja hidas
  vaihe on usein hidas sivu eikä hidas paikannin.
- Vaihe, joka löysi elementtinsä vain varapaikantimen kautta, vei vähintään ne
  kaksi sekuntia, jotka ensimmäinen paikannin saa: tällainen vaihe näkyy myös
  Korjaukset-välilehdellä.
- Vain ajot, joissa vaihe läpäisi, lasketaan. Vaiheella, joka ei etsi elementtiä,
  kuten näppäimellä tai pyynnöllä, ei ole aikaa.

Verrataksesi yhden elementin paikantimia keskenään valitse se
[Inspectorissa](inspector.md) ja paina **Ajoita ne**.

## Väittämät

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Arvoja verrataan ehdoilla `contains` (oletus), `equals`, `regex`, `starts_with`,
`ends_with`, `at_least` tai `at_most`; `negate` kääntää minkä tahansa
tarkistuksen. Jokainen väittämä yrittää uudelleen, kunnes se pitää paikkansa tai
aika loppuu, ja epäonnistuminen kertoo, mitä odotettiin ja mitä sivulla oikeasti
oli.

### Kovat ja pehmeät tarkistukset

Tarkistus (väittämä- tai saavutettavuusvaihe) on oletuksena **kova**: kun se
epäonnistuu, sen jälkeiset vaiheet ohitetaan. Merkinnällä `soft: true` sen
epäonnistuminen kirjataan ja ajo jatkuu, joten yksi ajo raportoi jokaisen
epäonnistuvan pehmeän tarkistuksen eikä vain ensimmäistä. Kortti epäonnistuu joka
tapauksessa.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

Verkkosovelluksessa kytkin on vaiheen kohdassa **Tiedot**. Pidä tarkistus kovana,
kun loppu riippuu siitä (oikea sivu aukesi, kirjautuminen onnistui), ja tee siitä
pehmeä, kun se voi olla väärin yksinään (nimiö, otsikko, hinta). `soft` ei kuulu
siihen, mitä Claude käänsi, joten sen muuttaminen ei koskaan käännä vaihetta
uudelleen. Vain tarkistukset voivat olla pehmeitä, ja tarkistus, jota ei voitu
ajaa lainkaan (koska sitä ei esimerkiksi koskaan käännetty), pysäyttää ajon,
vaikka se olisi pehmeä.

## Extract: taulukon tallentaminen tiedostoon

Extract-vaihe lukee jokaisen rivin taulukosta, ARIA-ruudukosta tai luettelosta ja
kirjoittaa nimeämäsi sarakkeet tiedostoon. Claude valitsee taulukon ja sarakkeet
vain kerran; itse lukeminen on tavallista koodia, joten toistot eivät maksa
mitään.

- **Rivit:** rivit, jotka tulevat näkyviin vasta vierittäessä, luetaan
  vierittämällä taulukkoa, ja ”seuraava sivu” -painiketta seurataan, kunnes se on
  pois käytöstä tai ei lisää rivejä.
- **Sarakkeet:** nimi vastaa otsikkoa, joka on sama, alkaa sillä tai sisältää
  sen, joten `Product ID` löytää sarakkeen `Product ID (Product)`.
- **Muoto:** tiedostopääte ratkaisee: `.txt` (pilkuilla erotetut rivit, oletus),
  `.csv`, `.tsv`, `.json` tai `.xlsx`. Excel-tiedosto saa lihavoidun
  otsikkorivin, joka pysyy näkyvissä, suodattimen jokaiseen sarakkeeseen, luvut
  lukuina ja verkko-osoitteet linkkeinä.
- **Minne:** `.sentinel/runs/<run>/<file>` (linkitetty ajosta) ja uusin kopio
  kohteeseen `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Vaihe epäonnistuu, kun nimetty sarake puuttuu tai kun taulukossa ei ole rivejä
(aseta `allow_empty: true` hyväksyäksesi sen).

Extract voi tallentaa myös **lomakkeen kentät**: yhden rivin kenttää kohden,
nimiön ja nykyisen arvon kanssa (”tallenna tietueen kaikki kentät nimellä
`{{product}}.record.json`”). Se lukee tekstikentät, pudotusvalikot,
valintaruudut ja kytkimet, ja mallipohjaisissa Power Apps -lomakkeissa (Dynamics
365) myös hakukentät ja vain luku -arvot. Korttitiedostossa tämä on
`what: fields`.

### Hakutulokset ja muut toistuvat lohkot

Hakutulokset eivät yleensä ole taulukko: jokainen tulos on oma lohkonsa.
Asetuksella `what: records` kerrot, mikä lohko on yksi tietue ja missä kunkin
sarakkeen arvo sen sisällä on. Tämä kirjoitetaan käsin; Claude ei osallistu.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Luettelo, joka lataa lisää tuloksia vierittäessä, vieritetään loppuun asti, ja
`next_page`-painiketta seurataan kuten taulukossa. Jos tulosten päälle aukeaa
ponnahdusikkuna, joka peittää painikkeen, painetaan Escapea ja napsautusta
yritetään vielä kerran.

Records-extract ottaa neljä lisäasetusta:

| Asetus | Mitä se tekee |
|---|---|
| `key: Id` | Sarake, joka erottaa tulokset toisistaan. Uudelleen esiin tuleva tulos, esimerkiksi nostettu kopio, tallennetaan kerran. Ilman avainta täsmälleen samanlaiset tulokset tallennetaan kerran. |
| `drop_if: {Description: 'room to rent'}` | Jättää pois tulokset, joiden sarake vastaa kaavaa (säännöllinen lauseke, kirjainkoosta riippumatta). |
| `at_most: {Rent: 1600}` | Jättää pois tulokset, joiden sarakkeessa on suurempi luku. Arvo, joka ei ole luku, pääsee läpi. |
| `append: true` | Lisää tiedostoon, jonka tämä ajo on jo tallentanut, kortille, joka hakee useammin kuin kerran, esimerkiksi kerran datariviä kohden. Uusi ajo aloittaa uuden tiedoston. Vaatii muodon `.xlsx`, `.csv`, `.tsv` tai `.json`. |

### Kirjoittaminen näppäin kerrallaan

`verb: type` painaa arvon näppäimet yksi kerrallaan aloittaen nimeämästäsi
kentästä. Käytä sitä arvolle, joka on jaettu useaan yhden merkin ruutuun, kuten
kuusinumeroiselle vahvistuskoodille: sivu siirtyy seuraavaan ruutuun jokaisen
näppäimen jälkeen, mitä tavallinen `fill` ei laukaise.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Toiminnot itse selaimelle

Jotkin toiminnot eivät koske elementtiä. Ne eivät tarvitse paikanninta eivätkä
tekoälyä, ja korttieditori tarjoaa ne nimellä **Valmis toiminto** vaiheen
Tiedoissa:

| Asetukset | Mitä se tekee |
|---|---|
| `verb: reload` | Lataa sivun uudelleen (kevyt uudelleenlataus, kuten F5) |
| `verb: hard_reload` | Lataa sen uudelleen ilman selaimen välimuistia (pakotettu uudelleenlataus) |
| `verb: clear_cookies` | Unohtaa kaikki evästeet; arvolla `value: name` vain sen yhden |
| `verb: network`, `value: offline` | Vaihtaa yhteyden: `strong`, `medium`, `weak` tai `offline` |
| `verb: scroll_to`, `value: bottom` | Vierittää sivun alkuun (`top`) tai loppuun (`bottom`); paikantimen kanssa kyseiseen elementtiin |
| `verb: wait`, `value: 5` | Odottaa niin monta sekuntia |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Antaa selaimelle arvon, jonka API-vaihe säilytti: katso [API-kortit](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Odottaminen

- **Implisiittinen odotus.** Jokainen vaihe odottaa elementtiään, ja jokainen
  tarkistus odottaa pitävänsä paikkansa, enintään vaiheen aikarajan:
  `[tool.sentinel.browser] timeout_ms` (10 sekuntia) tai kortin oma
  `session: {wait: 30}` sekunteina.
- **Eksplisiittinen odotus.** Yhdellä vaiheella voi olla oma aikansa:
  `timeout: 60` vaiheessa, sekunteina. Käytä sitä sille yhdelle hitaalle
  vaiheelle tai saadaksesi tarkistuksen luovuttamaan aiemmin. Se ei käännä
  vaihetta uudelleen.
- **Odota kunnes.** Toiminto, joka odottaa, kunnes elementti on `visible`,
  `hidden`, `enabled` tai `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Odottaaksesi tekstiä, rivien määrää tai osoitetta käytä väittämävaihetta: se
  odottaa jo valmiiksi, kunnes se pitää paikkansa.
- **Kiinteä odotus.** `verb: wait` pitää tauon tietyn määrän sekunteja. Suosi
  muita: kiinteä odotus on joko liian lyhyt tai tuhlaa aikaa.

### Vaiheet, joilla ei ehkä ole mitään tehtävää

Käsin kirjoitetun toiminnon voi merkitä `optional: true`. Kun sen elementtiä ei
ole sivulla viiden sekunnin jälkeen, vaihe jätetään pois ja ajo jatkuu. Käytä sitä
asioille, jotka näkyvät vain joskus, kuten evästekysymykselle:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Jo tehdyn työn ohittaminen

Käsin kirjoitetun tarkistuksen voi merkitä `skip_rest: true`. Se kysyy silloin,
onko tämän rivin työ jo tehty. Kun tarkistus pitää paikkansa viiden sekunnin
sisällä, sen jälkeiset vaiheet ohitetaan sillä rivillä, ja rivi lasketaan
ohitetuksi eikä epäonnistuneeksi; kortti läpäisee silti. Kun se ei pidä
paikkaansa, ajo jatkuu. Käytä sitä korteissa, jotka lisäävät dataa, jotta toinen
ajo jättää rauhaan sen, minkä ensimmäinen lisäsi:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Anna tarkistuksen etsiä itse asiaa, ei merkkiä sen puuttumisesta. Hidas tai rikki
oleva sivu siirtyy silloin seuraavaan vaiheeseen ja epäonnistuu siinä sen sijaan,
että sitä luultaisiin tehdyksi työksi. Kortin sivu ja ajon sivu kertovat, montako
riviä ohitettiin, ja ”Aja rivit, jotka epäonnistuivat viime kerralla” jättää ne
pois.

## Itsekorjautuvuus

Kun ensisijainen paikannin lakkaa osumasta, varapaikantimia kokeillaan, ja vaihe
raportoidaan *korjautuneena* sen sijaan, että se läpäisisi hiljaa. Tekoälyä ei
käytetä: elementti on sivulla, joten Sentinel laatii sille uuden joukon
paikantimia ja tallentaa sen **ehdotettuna** muutoksena. Korttiin ei kosketa.

Ehdotetut muutokset näkyvät **Paikantimet**-sivulla (ja komennossa
`uv run sentinel locators`) diffinä: lisätyt, säilytetyt ja poistetut paikantimet
sekä se, mikä muuttui itse elementissä, kuten sen teksti tai tunniste.
**Hyväksy** kirjoittaa uudet paikantimet korttiin; **Hylkää** säilyttää vanhat,
eikä samaa muutosta ehdoteta uudelleen.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Jokaisen elementin jokainen versio säilytetään tiedostossa `.sentinel/locators.db`,
pienessä dokumenttivarastossa: sivu (alkuperä ja polku), elementti (tagi, teksti,
tunniste, testitunniste, luokat ja niin edelleen) ja sen järjestetyt paikantimet.
Korttitiedosto pysyy toistojen totuuden lähteenä, joten CI ja kollegat eivät
tarvitse muuta kuin kortit.

Jos kaikki paikantimet ovat kuolleita, vaihe epäonnistuu; asetuksella
`--sentinel-heal` Claude löytää elementin uudelleen, vaihetta yritetään uudelleen
ja se merkitään **Tarkista**-tilaan, kunnes joku hyväksyy uuden paikantimen.

## Kahden järjestelmän vertailu

Tarkistaaksesi, että yhdessä järjestelmässä on samat tiedot kuin toisessa, ja
yhtenäistääksesi ne siellä, missä ei ole:

1. **Lue molemmat.** Tee kaksi vapaata korttia samoilla datariveillä, yksi
   järjestelmää kohden, jotka avaavat tietueen ja tallentavat sen kentät nimellä
   `{{product}}.<form>.json`. Rivi, jonka tietuetta ei ole olemassa, epäonnistuu.
2. **Vertaa.** `uv run sentinel compare <trusted-card> <other-card>` vertaa
   samannimisiä tiedostoja ja tulostaa, mitkä kentät eroavat ja mitkä tietueet
   toisesta järjestelmästä puuttuvat. Se kirjoittaa tiedoston `differences.csv`
   ja kansioon `by-field` pienen taulukon kenttää kohden sarakkeilla `product`,
   `value` (mitä luotetussa järjestelmässä on) ja `current`.
   `--ignore "Created On" Owner` jättää kenttiä pois.
3. **Sovella.** Tee jokaiselle korjattavalle kentälle kortti, joka asettaa sen,
   kuvauksessaan `{{product}}` ja `{{value}}`, ja tuo kyseisen kentän taulukko sen
   datariveiksi. Mitään ei muuteta ennen kuin ajat tällaisen kortin, joten erot
   voi tarkistaa ensin.

Vertailu on pelkkää tiedostojen lukemista: ei selainta, ei tekoälyä.
