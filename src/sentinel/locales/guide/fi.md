## Aloita tästä {#start-here}

**Kortti** on testitapaus: luettelo vaiheista, jotka selain suorittaa
järjestyksessä. Kortti menee läpi, kun jokainen vaihe teki sen, mitä sen piti.

Kortin voi tehdä kolmella tavalla. Kaikki kolme päätyvät samaan: luetteloon
vaiheita, joita voit lukea, muokata ja ajaa.

| Tapa | Mitä teet | Hyvä tähän |
|---|---|---|
| Kirjoita vaiheet | Lisäät vaiheet yksi kerrallaan ja kerrot selkokielellä, mitä kukin tekee | Täysi hallinta |
| Kuvaile se | Kirjoitat koko testin lyhyenä tekstinä; Claude päättelee vaiheet | Nopea ensimmäinen versio |
| Tallenna se | Teet kulun itse selaimessa tai laitteella; jokaisesta napsautuksesta tai napautuksesta tulee vaihe | Pitkät kulut, ilman tekoälyä |

Tee kortti Kortit-sivulla painikkeella **Uusi kortti** tai **Tallenna kulku**.

Claudea käytetään vain, kun vaihe on uusi tai muokattu. Se katsoo sivua kerran,
löytää elementin, jota vaihe tarkoittaa, ja tallentaa sen korttiin. Sen jälkeen
kortti toistetaan ilman Claudea, joten ajot ovat nopeita eivätkä maksa mitään.

### Alustat

Kortit-sivulla on osio kullekin alustalle: **Web**, **API**, **Android** ja
**iOS**. Web-kortit testaavat sivuja selaimessa. API-kortit kutsuvat sovelluksen
takana olevaa palvelinta: katso **API-kortit** alempana. Android-kortit
testaavat sovellusta puhelimessa tai emulaattorissa ja iOS-kortit
iPhone-simulaattorissa: katso **Android-kortit** ja **iOS-kortit** alempana.
**Uusi kortti** kysyy, mille alustalle uusi kortti tehdään.

## Vaiheet {#steps}

Jokaisella vaiheella on tyyppi. Tyyppi ratkaisee, mitä vaihe voi tehdä ja
tarvitseeko se Claudea.

| Tyyppi | Mitä se tekee | Esimerkki | Käyttää Claudea |
|---|---|---|---|
| Siirry | Avaa osoitteen | `open example.com/login` | Ei koskaan |
| Toiminto | Napsauttaa, kirjoittaa, valitsee, rastittaa, painaa näppäintä, odottaa | `click Sign in` | Kerran |
| Tarkistus | Tarkistaa jotain sivulla | `the title contains Welcome` | Kerran |
| Saavutettavuus | Skannaa sivun saavutettavuusongelmien varalta | `page meets WCAG 2.2 AA` | Ei koskaan |
| Poimi | Tallentaa taulukon, luettelon tai lomakkeen tiedostoon | `save every order to orders.csv` | Kerran |
| Pyyntö | Kutsuu palvelimen API:a | `GET /api/orders` | Ei koskaan |

Vaihe on yksi ohje. "Kirjaudu sisään adminina" on kolme vaihetta: kirjoita
nimi, kirjoita salasana, napsauta painiketta.

Vaihe, jossa lukee **Käännettävä**, on uusi tai muokattu: paina **Compile &
run**, niin Claude kääntää sen. Vaihe, jossa lukee **Käännetty**, toistetaan
sellaisenaan.

Kohdassa **Tiedot** voit antaa vaiheelle paikantimen itse, asetuksina. Sellainen
vaihe ei koskaan käytä Claudea. Tallennetut kortit kirjoitetaan näin.

### Tallennetut elementit

Paikannin, jota moni vaihe käyttää, tallennetaan kerran, nimen kanssa.
**Paikantimet › Tallennetut elementit** on kirjasto: elementillä on paikannin
alustoille **Web**, **Android** ja **iOS**, tai **Yhteinen** jokaiselle
alustalle, jolla ei ole omaa. Lisää elementti siellä, tai painikkeella
**Tallenna elementiksi** Inspectorissa valitusta elementistä. Vaihe käyttää sitä
asetuksissaan muodossa `element: its_name`, eikä koskaan käytä Claudea. Samat
vaiheet ajetaan silloin kaikilla alustoilla, ja kun elementti muuttuu
kirjastossa, kaikki sen nimeävät vaiheet seuraavat mukana.

**Paikantimet › Nopeus** näyttää, kuinka kauan kunkin vaiheen elementin
löytäminen kesti aiemmissa ajoissa: tavallisen ajan, hitaimman ajan ja
paikantimen, joka sen löysi, hitain vaihe ensin. Aikaan sisältyy odotus sivulle,
joka latautuu vielä.

### Inspector

Löytääksesi paikantimen kirjoittamatta sitä, paina **Inspector** Kortit-sivulla.
Valitse **Selain**, kirjoita osoite ja paina **Avaa**: sivu näkyy kuvana.
Napauta siinä elementtiä nähdäksesi, mikä se on, ja paikantimet, jotka löytävät
sen eivätkä mitään muuta. Painikkeen, linkin tai kentän osan napauttaminen
valitsee sen säätimen, jolla testitunniste on. **Lisää korttiin** tekee siitä
vaiheen (napsautus, kirjoitettu teksti tai tarkistus) valitsemaasi korttiin tai
uuteen, joka ensin avaa sivun.
**Napsauta sivua**, nuolinäppäimet ja kirjoittaminen liikkuvat sivustolla kuvan
kautta; **Selainistunto** avaa sivun tallennetulla profiililla, kirjautuneena.
**Ajoita ne** kokeilee jokaista valitun elementin paikanninta ja näyttää, kuinka
kauan haku kesti.
Sama sivu katsoo Android-laitteen tai iOS-simulaattorin näyttöä.
**Ota kuvakaappaus** ja **Aloita tallennus** säilyttävät sivun tai näytön
Kaappaukset-kirjastossa; oikea iPhone kaapataan vain näin.

### Toiminnot itse selaimelle

Jotkin toiminnot eivät koske elementtiä: sivun uudelleenlataus, pakotettu
uudelleenlataus (ilman selaimen välimuistia), evästeiden tyhjennys,
internetyhteyden vaihto, vieritys sivun alkuun tai loppuun. Lisää
Toiminto-vaihe, avaa sen **Tiedot** ja valitse yksi kohdasta **Valmis
toiminto**. Nämä eivät koskaan käytä Claudea.

### API-kortit

API-kortti kutsuu sovelluksen takana olevaa palvelinta ja tarkistaa, mitä se
vastaa. Selainta ei avata, eikä Claudea käytetä koskaan. Valitse **API**
Kortit-sivulla ja paina **Uusi kortti**; anna sille API:n osoite, jotta vaihe
voi antaa polun.

- **Pyyntö-vaihe** lähettää yhden pyynnön. Kirjoita metodi ja osoite vaiheen
  tekstiksi, esimerkiksi `POST /api/login`. Kohdassa **Tiedot** ovat otsakkeet,
  runko, tila, joka vastauksella on oltava (tyhjä: mikä tahansa alle 400:n tila
  menee läpi), ja se, mitä vastauksesta säilytetään.
- **Kyselyparametrit** menevät kohtaan *Kyselyn arvot*, yksi riviä kohden,
  esimerkiksi `genre = Jazz`. Ne lisätään osoitteeseen kysymysmerkin jälkeen.
- **Tarkistus-vaihe** tarkistaa sitä edeltävän pyynnön vastauksen: tilan,
  otsakkeen, rungon tai yhden sen kentistä, muodon, kuluneen ajan tai koon.
  Kenttä annetaan sijaintinsa mukaan, kuten `user.name`, `items[0].id`,
  `items.length` (montako alkiota) tai `title.length` (montako merkkiä).
- **Vastauksen skeema.** Valitse *Skeema (JSON Schema)* ja liitä JSON Schema:
  se kertoo, mitkä kentät on oltava ja minkä tyyppisinä. Ajo nimeää jokaisen
  kohdan, jossa vastaus poikkeaa siitä.
- **Datajoukko.** API-kortilla on datarivejä kuten millä tahansa kortilla.
  Käytä `{{column}}` osoitteessa, kyselyn arvossa, rungossa tai odotetussa
  arvossa, niin kortti ajetaan kerran kullekin riville.
- **Säilytä arvo.** Kohtaan *Säilytä vastauksesta* kirjoitetaan nimi ja sen
  arvon sijainti, kuten `token = body.token`. Jokainen myöhempi vaihe käyttää
  sitä muodossa `{{token}}`. Sijainti on `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` tai `body.<field>`.

Ajon sivu näyttää jokaisen pyynnön vastauksineen. Kortin salaisuudet,
säilytetty arvo, jolla on salainen nimi (kuten `token`), ja otsakkeet kuten
`Authorization` näytetään pisteinä.

**API ja selain samassa kortissa.** Lisää Pyyntö-vaihe web-korttiin: se ajetaan
API:a vasten. Käyttääksesi säilytettyä sivuilla, lisää Toiminto-vaihe ja valitse
jokin näistä kohdasta **Valmis toiminto**; aseta sitten oma nimesi ja arvosi
sen asetuksiin:

| Toiminto | Asetukset |
|---|---|
| Anna sivustolle eväste | `verb: set_cookie`, `value: session={{token}}` |
| Laita merkintä sivuston tallennustilaan | `verb: set_storage` (tai `set_session_storage`), `value: token={{token}}` |
| Lähetä otsake selaimen jokaisen pyynnön mukana | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Web-kortin Tarkistus-vaiheessa on kytkin **Tarkista edeltävän pyynnön vastaus,
ei sivua**. API-kortissa selaimessa ajettava vaihe kertoo sen kohdassa
**Ajetaan alustalla**. API-kortin asetuksissa ei ole mitään selaimesta, ennen
kuin jokin sen vaiheista ajetaan selaimessa.

Kuusi esimerkkikorttia näyttää tämän kaiken. Niiden nimet alkavat **Example:
Record shop API**: kirjautuminen ja tilaus, vastauksen skeema, vastauksen aika
ja koko, kyselyparametrit, datajoukko sekä API ja web yhdessä.

### Kuormitustestit

Monta virtuaalikäyttäjää voi ajaa API-korttia yhtä aikaa. Niin näet, kuinka
nopeasti sen palvelin vastaa kuormitettuna ja missä se murtuu. Paina kortin
sivun alaosassa kohdassa **Kuormitustesti** ensin **Määritä** ja sitten
**Aja kuormitus**.

- **Muoto** kertoo, miten käyttäjät tulevat ja menevät: tasaisesti odottamasi
  määrä (*Kuormitus*), yksi käyttäjä sen toteamiseksi, että kortti toimii
  (*Savutesti*), yli tavanomaisen (*Stressi*), äkillinen ryntäys (*Piikki*),
  tuntikausia (*Kestotesti*), lisää, kunnes jokin murtuu (*Murtumispiste*), tai
  omat jaksosi (*Mukautettu*). Kaavio näyttää ajon ennen kuin se alkaa.
- **Raja-arvot** ratkaisevat, meneekö ajo läpi: aika, jonka alle 95 %
  pyynnöistä on jäätävä, osuus, joka saa epäonnistua, tai pyyntömäärä
  sekunnissa, joka on saavutettava. Valitse pyyntö kohdassa
  **Raja-arvot kohteelle**, jos haluat antaa sille omat raja-arvot.
- **Ajon aikana** sivu näyttää käyttäjät, tahdin, ajat ja epäonnistumiset.
  **Pysäytä** lopettaa ajon ja säilyttää sen raportin. Kuormitusajoja on
  käynnissä yksi kerrallaan.
- **Raportissa** ovat ajat ajon varrelta, jokainen pyyntö erikseen ja se, mikä
  meni vikaan. Viimeisimmät raportit luetellaan asetusten alla.
- Valikon **Suorituskyky** luettelee kaikki kuormitusajot. Valitse siellä
  kortti, niin näet, miten sen ajat, epäonnistumiset ja tahti ovat muuttuneet
  ajosta toiseen. Raportissa **Aseta vertailukohdaksi** merkitsee ajon, johon
  myöhempiä verrataan, ja **Vertaa ajoon** asettaa toisen ajon sen rinnalle.

Kuormitusajo lukee yläpalkissa valitun ympäristön muuttujat. Se kysyy ensin,
jos ympäristön nimi on `Production`, `prod` tai `live`: kuormitustesti
hidastaa palvelua niiltä, jotka käyttävät sitä. Sama ajo päätteestä tai
CI:ssä on `uv run sentinel load my-card`.

### Android-kortit

Android-kortti testaa sovellusta puhelimessa, tabletissa tai emulaattorissa.
Kirjoitat sen kuten web-kortin: Toiminto- ja Tarkistus-vaiheita selkokielellä,
jotka Claude kääntää kerran näytön perusteella, tai omalla paikantimella
kohdassa **Tiedot**.

**Ennen ensimmäistä ajoa** (jokainen asennusvaihe on kohdassa **Macin
valmistelu Androidia ja iOS:ää varten**):

1. Asenna Appium ja sen Android-ajuri: `npm install -g appium`, sitten
   `appium driver install uiautomator2`.
2. Käynnistä emulaattori (Android Studio › Device Manager), tai liitä puhelin,
   jossa USB-virheenkorjaus on päällä. `adb devices` näyttää sen.

Ajo käynnistää Appiumin itse, kun se ei ole käynnissä. **Asetukset ›
Puhelimet, tabletit ja emulaattorit** sisältää sen osoitteen ja käytettävän
laitteen.

**Kortin sovellus.** Valitse **Android** Kortit-sivulla, paina **Uusi kortti**
ja anna sovelluksen paketin nimi, kuten `com.example.shop`. Kohdassa **Kortin
asetukset** voit myös antaa `.apk`-tiedoston, joka asennetaan ensin, ja
tyhjentää sovelluksen tiedot ennen jokaista ajoa. Ajo avaa sovelluksen ennen
ensimmäistä vaihetta.

**Mikä on samaa.** Napsauttaminen (napautus), kirjoittaminen, tyhjentäminen,
rastittaminen, valitseminen, odottaminen ja tarkistukset: näkyvä, käytössä,
rastitettu, teksti, määrä, arvo. Pehmeät tarkistukset, datarivit, salaisuudet ja
vaiheet, joilla ei ehkä ole mitään tehtävää, toimivat kuten sivulla.

**Mitä sovellus tuo lisää.** Kohdassa **Valmis toiminto**: paina Takaisin-
näppäintä, pyyhkäise ylös tai alas. Siirry-vaihe, jossa lukee `open the app`,
avaa sovelluksen uudelleen alusta. Pitkän luettelon alempana oleva elementti
tavoitetaan vierittämällä itsestään.

**Miten elementti löytyy.** Tunnisteella (`test_id`), ruudunlukijan kuvauksella
(`label`), sillä mikä se on ja mitä siinä lukee (`role`), tekstillään, tyhjän
kentän vihjeellä (`placeholder`) tai XPathilla. CSS ei löydä sovelluksesta
mitään.

**API:n kanssa.** Lisää Pyyntö-vaihe Android-korttiin: se ajetaan API:a vasten,
ja sen säilyttämää voi käyttää sovelluksen vaiheissa muodossa `{{name}}`.

Saavutettavuusskannaukset, lokalisointitarkistukset, Poimi-vaiheet ja vapaat
kortit ovat vain web-korteille. **Example: Record shop app (Android)** asentaa
Sentinelin mukana tulevan esittelysovelluksen ja ajetaan sitä vasten.

### iOS-kortit

iOS-kortti testaa sovellusta iPhone-simulaattorissa. Se kirjoitetaan ja ajetaan
kuten Android-kortti.

**Ennen ensimmäistä ajoa:** Mac, jossa on Xcode; Appium iOS-ajurineen
(`appium driver install xcuitest`); ja käynnissä oleva simulaattori (Xcode ›
Open Developer Tool › Simulator). Ensimmäinen ajo simulaattorissa kestää
muutaman minuutin, kun Appium rakentaa sitä ohjaavan apuohjelman.

**Kortin sovellus** annetaan bundle id:llä. Kohdassa **Kortin asetukset** voit
antaa `.app`-kansion (tai siitä tehdyn `.zip`-tiedoston), joka asennetaan ensin.

**Mikä muuttuu.** iPhonessa ei ole Takaisin-näppäintä: *Paina
Takaisin-näppäintä* napauttaa näytön takaisin-painiketta. Elementti löytyy
saavutettavuustunnisteella (`test_id`), saavutettavuusnimiöllä (`label`), sillä
mikä se on ja mitä siinä lukee (`role`), tekstillään, kentän esimerkkitekstillä
tai XPathilla.

**Example: Record shop app (iOS)** asentaa esittelysovelluksen käynnissä olevaan
simulaattoriin ja ajaa samat vaiheet kuin Android-esimerkki.

### Laitteet

**Laitteet**-sivu näyttää jokaisen tämän tietokoneen Android-emulaattorin ja
iOS-simulaattorin sekä liitetyt Android-puhelimet, käynnissä olevat ensin.

Androidilla ja iOS:llä on kummallakin oma välilehtensä, ja sivu avaa sen, joka
oli viimeksi auki.

- **Käynnistä** käynnistää laitteen. Sen vieressä oleva nuoli käynnistää sen
  ilman ikkunaa. **Pysäytä** sammuttaa sen.
  Kunnes se on sammunut, se näkyy tilassa **Sammuu**.
- **Käytä ajoille** saa kyseisen alustan ajot käyttämään laitetta. Ajo
  käynnistää nimeämänsä laitteen, kun se on sammuksissa, ja jättää sen päälle.
- Kun laitetta ei ole valittu, ajo käyttää käynnissä olevaa.

**Testien jakaminen**, valikossa, ajaa kortit valitsemillasi laitteilla ja
selaimilla yhtä aikaa. **Peräkkäin** ajaa jokaisen kortin jokaisella
laitteella, yhden toisensa jälkeen; **Rinnakkain** ajaa jokaisen kortin
jokaisella laitteella, kaikilla kerralla; **Jaa** jakaa kortit laitteiden
kesken, joten jokainen kortti ajetaan kerran ja ajo valmistuu aiemmin.
**Näytä suunnitelma** kertoo, mikä laite ajaisi minkäkin kortin. Vain
valittujen alustojen kortit ajetaan; valitse **API** API-korteille. Kortin
sivu tekee saman sille kortille: **Aja**-painikkeen vieressä oleva nuoli
tarjoaa vaihtoehdon **Usealla laitteella tai selaimella…**.

Komentoriviltä: `sentinel devices`, `sentinel devices start <name>` ja
`sentinel devices stop <name>`.

**Laitteen loki.** Käynnissä olevan laitteen rivin lokipainike näyttää
reaaliajassa, mitä laite ja sen sovellukset kirjoittavat: suodata sovelluksen,
rivin vakavuuden ja sanojen mukaan, keskeytä se ja tallenna näkyvä tiedostoon.
Laitteella tehty ajo säilyttää sovelluksensa lokin, ja ajon sivu linkittää
siihen.

**Verkkoloki.** **Verkkoloki** Laitteet-sivulla näyttää, mitä laite pyytää
internetistä ja mitä palaa takaisin, tämän tietokoneen välityspalvelimen
lukemana. Se tarvitsee mitmproxyn: `uv add "shirdal-sentinel[network]"` tai
`brew install mitmproxy`. **Lue sen verkko** ohjaa Android-laitteen
välityspalvelimeen, ja **Luota varmenteeseen** mahdollistaa suojattujen
pyyntöjen lukemisen: heti iOS-simulaattorissa ja emulaattorissa ilman Play
Storea, käsin missä tahansa muussa Android-laitteessa, jolloin sivu kertoo, mitä
napauttaa. Chrome lukee vain käsin asennetun varmenteen: painikkeen vieressä
oleva valikko asentaa sen näin mihin tahansa Android-laitteeseen. Pyynnöt
sovellukselta, joka ei luota varmenteeseen, näkyvät "lukemattomina". Suodata palvelimen,
metodin, vastauksen ja sanojen mukaan; napauta riviä nähdäksesi koko vaihdon;
**Tallenna** antaa HAR-tiedoston. Välityspalvelimen pysäyttäminen vapauttaa
kaikki laitteet. iOS-simulaattori käyttää itse Macin välityspalvelinasetusta,
jota Sentinel ei muuta, ja iPhone määritetään käsin: **Miten sitä luetaan**
luettelee vaiheet. Päätteessä: `sentinel network <device>`. Android-laitteella
tehty ajo säilyttää verkkolokinsa, kun **Asetukset › Todisteet** niin sanoo.

**Sovelluksen tiedot.** Käynnissä olevan laitteen rivin datapainike näyttää,
mitä sovellus tallentaa laitteeseen. Valitse sovellus: ensin tulevat sen
tietokannat, sitten sen asetukset, sitten sen muut tiedostot. Tietokanta näyttää
taulunsa; napauta yhtä tai kirjoita SQL-kysely ja paina **Aja** (Ctrl+Enter).
**Seuraa jatkuvasti** kopioi tiedoston uudelleen viiden sekunnin välein ja ajaa
saman kyselyn, joten näet, mitä sovellus kirjoittaa käyttäessäsi sitä. Vain
kopiota luetaan, ja kysely, joka muuttaisi tietokantaa, hylätään. Minkä tahansa
sovelluksen voi lukea Android-emulaattorissa ilman Play Storea ja
iOS-simulaattorissa; muissa Android-laitteissa virheenkorjausta varten
käännetyt sovellukset. Päätteessä: `sentinel appdata --app <id>`.

**Inspector.** Käynnissä olevan laitteen rivin Inspector-painike näyttää sen
näytön kuvana. Napauta elementtiä: sivu näyttää, mitä laite kertoo siitä, ja
paikantimet, jotka löytävät sen eivätkä mitään muuta, siinä järjestyksessä kuin
kortti niitä kokeilee. **Lisää korttiin** tekee siitä vaiheen (napautus,
kirjoitettu teksti tai tarkistus), joka ei koskaan käytä Claudea;
kopiointipainike kopioi paikantimen vaiheen asetuksiin. **Napauta näyttöä**,
nuolinäppäimet sekä Takaisin, Koti ja Enter liikkuvat sovelluksessa sivun
kautta. Laitteella ajettava kortti ottaa ohjat: paina **Katso uudelleen** sen
jälkeen. Sama sivu katsoo sivua selaimessa: katso **Inspector** kohdassa
**Vaiheet**.

**Oikeat laitteet** näkyvät ensin, sekä se, miten kuhunkin päästään ja mitä
siltä vielä puuttuu.

- **Android-puhelin kaapelilla:** ota USB-virheenkorjaus käyttöön, liitä
  puhelin ja vastaa puhelimessa kyllä, kun se kysyy tästä tietokoneesta.
- **Android-puhelin verkon kautta:** avaa **Yhdistä Android-puhelin verkon
  kautta**. Ota langaton virheenkorjaus käyttöön puhelimessa, muodosta pari
  puhelimen näyttämällä osoitteella ja kuudella numerolla, ja yhdistä sitten
  saman näytön yläreunassa olevaan osoitteeseen. Kaapelilla liitetty puhelin voi
  myös siirtyä Wi-Fiin painikkeella **Käytä Wi-Fin kautta**.
- **Oikea iPhone** näkyy heti, kun se on liitetty ja luottaa tähän
  tietokoneeseen. Ajaaksesi kortin sillä, ota kehittäjätila käyttöön puhelimessa
  ja anna Apple-kehittäjätiimisi kohdassa **Asetukset › Puhelimet, tabletit ja
  emulaattorit**.

### Odotukset

| Tyyppi | Mitä se on | Missä |
|---|---|---|
| Implisiittinen odotus | Kuinka kauan kukin vaihe odottaa elementtiään ja kukin tarkistus toteutumistaan | Asetukset, tai kortin oma aika Kortin asetuksissa |
| Eksplisiittinen odotus | Aika vain yhdelle vaiheelle, pidempi tai lyhyempi | Vaiheen Tiedot |
| Odota kunnes | Toiminto, joka odottaa, kunnes elementti on näkyvä, piilotettu, käytössä tai poissa käytöstä | Kirjoita se vaiheeksi: `wait until the spinner is gone` |
| Kiinteä odotus | Tauko, joka kestää tietyn määrän sekunteja | Valmis toiminto. Käytä sitä viimeisenä: se on joko liian lyhyt tai tuhlaa aikaa |

Tarkistus odottaa jo, kunnes se toteutuu, joten "odota, kunnes sivulla lukee
Tallennettu" on yksinkertaisesti Tarkistus-vaihe.

### Kovat ja pehmeät tarkistukset

Tarkistus- tai Saavutettavuus-vaihe on tarkistus. Kun tarkistus epäonnistuu,
ajo voi tehdä kaksi asiaa:

| Tyyppi | Kun se epäonnistuu | Käytä sitä |
|---|---|---|
| Kova tarkistus (oletus) | Seuraavat vaiheet ohitetaan | Asiaan, josta loput riippuvat: oikea sivu avautui, kirjautuminen onnistui |
| Pehmeä tarkistus | Virhe kirjataan ja ajo jatkuu | Asioihin, jotka voivat olla väärin itsekseen: nimiö, otsikko, hinta |

Kortti epäonnistuu molemmissa tapauksissa. Ero on siinä, kuinka paljon yksi ajo
kertoo sinulle: pehmeillä tarkistuksilla näet kaikki väärät tekstit kerralla,
ei vain ensimmäistä.

Tee tarkistuksesta pehmeä sen kohdassa **Tiedot**. Vain tarkistus voi olla
pehmeä: kun Toiminto epäonnistuu, sivu ei ole siellä, missä seuraava vaihe sitä
odottaa. Tarkistus, jota ei voitu ajaa lainkaan, esimerkiksi koska sitä ei
koskaan käännetty, pysäyttää ajon, vaikka se olisi pehmeä.

## Tallenna kulku {#record-a-flow}

Tallennus tekee selaimessa tekemästäsi kortin.

1. Paina Kortit-sivulla **Tallenna kulku**.
2. Anna kortille nimi ja aloitusosoite. Valitse tallennettu profiili, jos
   sivusto vaatii kirjautumisen.
3. Selainikkuna aukeaa, ja tallentimen ikkuna sen vieressä. Tee kulku.
4. Kun haluat tarkistaa jotain, käytä sivun yläreunan pientä työkalupalkkia: se
   voi tarkistaa, että elementti on näkyvä, mitä tekstiä se näyttää tai mikä
   arvo sillä on. Valitse työkalu ja napsauta sitten elementtiä.
5. Sulje selainikkuna. Uusi kortti aukeaa tänne, yksi vaihe toimintoa kohden.

Mitä kannattaa tietää:

- **Tekoälyä ei käytetä.** Jokaisella tallennetulla vaiheella on oma
  paikantimensa, joten kortti toimii heti painikkeella **Aja**.
- **Kirjoitettu teksti tallennetaan sellaisena kuin kirjoitit sen.** Salasanaa,
  joka kirjoitetaan "password"-nimiseen kenttään, ei tallenneta: vaihe saa
  `{{password}}` ja kortti samannimisen salaisuuden. Aseta sen muuttuja ennen
  kortin ajamista: katso **Salaisuudet** alempana.
- **Yksi välilehti.** Toisessa välilehdessä tai ikkunassa tekemäsi jätetään
  pois, ja kortin kuvaus kertoo sen.
- **Lue vaiheet kerran läpi.** Tallennettu paikannin on se, minkä tallennin
  näki. Jos vaihe nimeää jotain muuttuvaa, kuten rivin, jossa on tämän päivän
  päivämäärä, muokkaa vaihetta tai anna Clauden kääntää se sen sijaan.

Komentoriviltä: `uv run sentinel record "My flow" --url example.com`.

**Sovelluksessa.** Android- tai iOS-sovelluksen kulku tallennetaan
Inspectorissa. Avaa sovellus laitteella, avaa sille Inspector ja paina
**Tallenna kulku**: sovellus aukeaa uudelleen alusta, ja jokaisesta kuvan
napautuksesta, kirjoitetusta tekstistä, pyyhkäisystä ja näppäimestä tulee
vaihe, joka näytetään kuvan vieressä. Valitse elementti ja paina **Lisää
tallenteeseen** tarkistusta varten. **Pysäytä ja tallenna** tekee niistä uuden
kortin. Vain sivun kautta tehty kirjataan, ei itse laitteella tehtyä.

## Datarivit {#data-rows}

Kirjoita vaiheeseen nimi kaksinkertaisiin aaltosulkeisiin, kuten
`search for {{product}}`, niin kortille ilmestyy taulukko. Kortti ajetaan
silloin kerran kullekin riville, ja rivin arvo tulee nimen paikalle.

- Epäonnistuva rivi ei pysäytä sitä seuraavia rivejä.
- **Aja edellisellä kerralla epäonnistuneet rivit** ajaa vain ne rivit
  uudelleen.
- Vaihe, jonka arvo on rivillä tyhjä, ohitetaan sillä rivillä.
- Tarkistus, jossa on `skip_rest: true`, ohittaa rivin loput, kun se toteutuu.
  Käytä sitä tilanteeseen "tämä on jo tehty", jolloin rivi ohitetaan eikä se
  epäonnistu.

## Salaisuudet {#secrets}

Sitä, mikä muuttuu ympäristöstä toiseen, ei kirjoiteta korttiin: sovelluksen
osoitetta, tiliä, salasanaa. Kortti vain nimeää sen, ja arvo luetaan, kun kortti
ajetaan.

1. Avaa **Kortin asetukset** ja etsi **Salaisuudet ja muuttujat**.
2. Anna sille nimi, kuten `password`, ja kerro, mikä muuttuja sitä pitää, kuten
   `SHOP_PASSWORD`. Jätä muuttuja tyhjäksi, niin se ottaa nimen kortista.
3. Kytke **Salainen** päälle salasanalle tai avaimelle: ajot näyttävät silloin
   pisteitä sen tilalla. Se on aluksi pois päältä ja kytkeytyy itsestään päälle
   esimerkiksi nimelle `password`.
4. Käytä nimeä vaiheessa: `type {{password}} into Password`.

### Yksi kortti, monta ympäristöä

Sama kortti ajetaan mitä tahansa ympäristöä vasten. Yläpalkki näyttää
käytössä olevan ympäristön; valitse siellä toinen, niin seuraava ajo lukee sen
arvot. Komentorivillä se on `uv run sentinel run --env UAT`.

Arvoa etsitään näistä paikoista, ja ensimmäinen, josta se löytyy, voittaa:

| Järjestys | Missä | Hyvä tähän |
|---|---|---|
| 1 | Komentotulkki: `UAT__SHOP_URL`, sitten `SHOP_URL` | CI, ja yksi ajo eri arvolla |
| 2 | Tiedosto `.env` ympäristön etuliitteellä: `UAT__SHOP_URL=...` | Ympäristökohtaiset arvot, tallennettuina tiedostoon |
| 3 | **Testidata**, välilehti **Muuttujat**, käytössä oleva ympäristö: oma arvosi, sitten pysyvä | Tähän verkkosovellukseen tallennetut arvot |
| 4 | Tiedosto `.env` ilman etuliitettä: `SHOP_URL=...` | Se, mikä on sama kaikissa ympäristöissä |

Etuliite on ympäristön nimi isoin kirjaimin, `_` kaiken muun paikalla kuin
kirjainten ja numeroiden, ja kaksi `_` perässä: `UAT__`, `PRE_PROD__`. Luettelo
**Salaisuudet ja muuttujat** kertoo kunkin nimen kohdalla, mistä sen arvo
löytyi. Jokainen ajo kirjaa ympäristönsä, ja ajon sivu näyttää sen.

Mitä arvolle tapahtuu:

- Se laitetaan vaiheeseen vasta sillä hetkellä, kun vaihe ajetaan. Sitä ei
  tallenneta korttiin eikä lähetetä Claudelle.
- Tulokset, pääte ja ajohistoria näyttävät sen tilalla `••••••`.
- Kortti, jonka salaisuudella ei ole arvoa, ei käynnisty. Ajo kertoo, mikä
  muuttuja puuttuu. Luettelo **Salaisuudet** näyttää kullekin **Asetettu** tai
  **Ei asetettu**, ja mistä arvo löytyi.
- Kuvakaappaukset ja videot näyttävät sen, mitä sivu näyttää. Salasanakenttä
  näyttää pisteitä, mutta tavalliseen kenttään kirjoitetun salaisuuden voi lukea
  niistä.

Jos kortissa oli aiemmin salasana datariveillä, lisää salaisuus ja paina
**Poista datasarake**. `sentinel check` varoittaa kortista, jossa on yhä
molemmat.

### Muuttujat ympäristöittäin

**Testidata › Muuttujat** säilyttää korttiesi tarvitsemat arvot, yksi joukko
ympäristöä kohden.

- **Ympäristöt.** Valitse yksi luettelosta tai kirjoita oma nimi. Jokainen
  luettelon nimi on oma ympäristönsä: Staging ei ole Pre-prod, eikä UAT ole
  Validation. Luettelo on asetus: **Asetukset › Ympäristöt** sisältää sen, yksi
  nimi riviä kohden, ja se alkaa 21 nimen oletusluettelolla. Korvaa se oman
  projektisi ympäristöillä.
- **Oletusympäristö** on se, jota ajot lukevat. **Käytä oletuksena** vaihtaa
  sen. Ajo voi lukea toista: `uv run sentinel run --env UAT`, tai aseta
  `SENTINEL_ENV=UAT`.
- **Muuttujat.** Kullakin on nimi, arvo ja **Salainen**-kytkin. Salaisuus
  tallennetaan salattuna, sitä ei näytetä enää koskaan, ja se piilotetaan
  ajoissa. Kytke se pois arvolle, jonka saa nähdä, kuten osoitteelle: ajot
  näyttävät sen silloin.
- **Henkilökohtainen tai pysyvä.** Muuttuja tallennetaan vain tälle
  tietokoneelle, kunnes kytket **Pysyvä** päälle. Pysyvä muuttuja tallennetaan
  tiedostoon `cards/variables.yaml`, jonka committaat, joten kaikilla, joilla on
  projekti, on se. Käytä sitä siihen, mitä koko tiimi tarvitsee ja saa nähdä,
  kuten kunkin ympäristön osoitteeseen. Salaisuus ei voi koskaan olla pysyvä.
  Oma samanniminen arvosi käytetään tietokoneellasi pysyvän sijaan.
- **Tuonti ja vienti.** **Tuo CSV** ottaa tiedoston, jossa on sarakkeet
  `environment`, `name`, `value`, `secret` ja `permanent`;
  **Esimerkkitiedosto** lataa sellaisen aloittamista varten. **Vie CSV**
  kirjoittaa kaikki ympäristöt tällaiseen tiedostoon. Salaiset arvot jätetään
  pois, ellet valitse **Salaisten arvojen kanssa**; se tiedosto sisältää ne
  selväkielisinä, joten luovuta se turvallisesti ja poista se.
- **Missä henkilökohtaiset muuttujat säilytetään.** Tiedostossa
  `.sentinel/variables.json`, vain tällä tietokoneella.
  Salaisuudet avaava avain on kansiossa `~/.sentinel/keys/`, projektin
  ulkopuolella, joten projektikansion kopio ei vie sitä mukanaan. Ilman avainta
  salaisuutta ei voi lukea, ja se on tallennettava uudelleen. `SENTINEL_KEY`
  voi sisältää avaimen tiedoston sijaan.

## Saavutettavuus {#accessibility}

Sentinel tarkistaa saavutettavuuden axe-corella, sääntömoottorilla, joka toimii
sivun sisällä. Se ei tarvitse tekoälyä.

### Kolme tasoa

Säännöt tulevat WCAG:stä, saavutettavien verkkosivujen standardista. WCAG:ssä on
kolme tasoa. Jokainen taso sisältää alemmat tasot.

| Taso | Mitä se tarkoittaa | Esimerkkejä vaatimuksista |
|---|---|---|
| A | Vähimmäistaso. Ilman sitä jotkut eivät voi käyttää sivua lainkaan | Kuvilla on tekstivastine; kaikki toimii näppäimistöllä; lomakekentillä on nimiö |
| AA | Se, mitä useimmat lait ja sopimukset vaativat. Tavallinen tavoite | Tekstillä on riittävä kontrasti (4,5:1); kohdistus näkyy; sivu toimii 200 %:n zoomauksella |
| AAA | Tiukin taso. Harvoin vaadittu koko sivustolle | Enemmän kontrastia (7:1); linkin tarkoitus selviää sen omasta tekstistä |

WCAG:llä on myös versioita: 2.0, 2.1 ja 2.2. Uudempi versio säilyttää vanhat
säännöt ja lisää muutaman. Siis "WCAG 2.1 AA" tarkoittaa kaikkia 2.0:n ja 2.1:n
A- ja AA-sääntöjä.

Jos et tiedä, minkä valitset, käytä **WCAG 2.1 AA** tai **WCAG 2.2 AA**.

### Kaksi tapaa tarkistaa

**1. Saavutettavuus-vaihe.** Lisää se kohtaan, jossa sivu pitää skannata,
esimerkiksi heti maksulomakkeen avautumisen jälkeen. Valitse standardi ja taso
vaiheen kohdassa **Tiedot**, tai sano se vaiheen tekstissä:
`page meets WCAG 2.2 AAA`. Voit myös rajata skannauksen sivun osaan
`scope`-asetuksella.

**2. Kortin ajon aikana.** Avaa **Kortin asetukset** ja kytke päälle **Tarkista
saavutettavuus kortin ajon aikana**. Jokainen ajo skannaa silloin myös sivut,
joilla kortti käy, ilman ylimääräisiä vaiheita. Valitset:

- **Standardi ja taso**: A, AA tai AAA WCAG 2.0:sta, 2.1:stä tai 2.2:sta.
- **Kortti epäonnistuu, kun**: löytyy mikä tahansa ongelma, tai vain tietyn
  vakavuuden ongelmat, tai ei koskaan (ongelmat silloin vain raportoidaan).
- **Skannaa**: jokainen uusi sivu tai näkymä, tai jokaisen toimivan vaiheen
  jälkeen. Sivu lasketaan uudeksi, kun sen osoite, otsikko tai väliotsikot ovat
  muuttuneet, joten myös yhtä osoitetta pitävän sovelluksen näkymät löytyvät.
  Toinen vaihtoehto löytää ongelmia myös valintaikkunoista ja valikoista, ja se
  kestää kauemmin.

Näin löydetty ongelma saa kortin epäonnistumaan, mutta sen vaiheet jatkuvat
loppuun. Jokainen ongelma raportoidaan kerran ajoa kohden, vaikka sivulla
käytäisiin uudelleen jokaisella datarivillä. Raportissa nämä skannaukset on
merkitty plusmerkillä.

Skannataksesi minkä tahansa kortin kanssa muuttamatta sitä, komentoriviltä:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Yhden sivun skannaus

Kun haluat tarkistaa yhden sivun kirjoittamatta korttia, avaa valikosta
**Saavutettavuus** kohdasta **Tarkistukset**. Kirjoita sivun osoite, valitse
**Selainistunto** ja **Standardi ja taso** ja paina **Tarkista sivu**.
Tallennettu profiili pääsee sivulle, joka on kirjautumisen takana. Ongelmat
luetellaan kuten ajon raportissa, ja **Säilytä korttina** tallentaa
tarkistuksen korttina, jotta voit ajaa sen uudelleen tai CI:ssä.

### Vakavuus

Jokaisella ongelmalla on vakavuus: vähäinen, kohtalainen, vakava tai kriittinen.
Taso kertoo, mitkä säännöt tarkistetaan; vakavuus kertoo, kuinka paha säännön
rikkominen on. "Epäonnistuu, kun: vakava tai pahempi" raportoi yhä vähäiset
ongelmat, mutta ei epäonnistu niistä.

### Mitä skannaus ei voi kertoa

- **Läpäisty skannaus ei ole sertifikaatti.** Työkalu voi löytää puuttuvan
  nimiön tai heikon kontrastin. Se ei voi arvioida, onko kuvan teksti hyvä
  kuvaus, onko asioiden järjestys järkevä tai onko videolla tekstitys. Siihen
  tarvitaan ihminen.
- **Useimmat säännöt ovat A-tasoa.** Sentinelin mukana tulevassa skannerissa on
  noin 60 sääntöä A-tasolle, 7 AA-tasolle ja 3 AAA-tasolle. AAA-skannaus
  tarkistaa siis vain pienen osan siitä, mitä AAA vaatii.
- **Vain näytöllä oleva skannataan.** Suljettua valintaikkunaa tai avaamatonta
  valikkoa ei tarkisteta. Avaa se ensin vaiheella.

## Lokalisointi {#localization}

Kortti voidaan ajaa kerran kullakin kielellä, ja jokainen sivu tarkistetaan
jokaisella kielellä. Kuten saavutettavuusskannaukset, se ei tarvitse omia
vaiheita eikä tekoälyä.

### Näin otat sen käyttöön

Avaa **Kortin asetukset** ja kytke päälle **Tarkista lokalisointi**. Anna sitten:

- **Kielet.** Lisää kukin luettelosta. Kielellä on kaksi osaa:

  | Osa | Esimerkki | Mihin se on |
  |---|---|---|
  | Koodi | `de-DE` | Näin selaimet tuntevat kielen. Siitä tulee selaimen oma kieli kyseisessä ajossa, ja se kertoo, miltä päivämäärien ja lukujen pitää näyttää |
  | Arvo sovelluksessa | `de_DE` | Se, mitä testattava sovellus itse kirjoittaa kyseiselle kielelle. Tämä asetetaan sovelluksen kieliasetukseen |

  **Arvon muoto** kirjoittaa kunkin kielen arvon yhdellä tavalla: `de_DE`, `de`
  tai `de-DE`. Yksittäisen poikkeavan arvon, kuten `no_NO`, voi korjata sen
  kentässä. Luettelosta puuttuvan kielen voi lisätä kirjoittamalla sen koodin.

  **Ensimmäinen kieli on vertailukohta**: muita verrataan siihen, joten laita
  ensimmäiseksi kieli, jolla sovellus kirjoitettiin. Nuoli siirtää kieltä ylös.

  Vaihe voi käyttää koodia muodossa `{{language}}` ja arvoa muodossa
  `{{language_key}}`, esimerkiksi valitakseen kielen valikosta.

- **Missä sovellus säilyttää kielensä**, ja millä nimellä:

  | Missä | Esimerkkinimi | Huomautus |
  |---|---|---|
  | Selaimen tallennustila | `i18nextLng` | Rastita "tallennettu lainausmerkeissä", jos arvo näkyy lainausmerkkien kanssa selaimen kehittäjätyökaluissa |
  | Eväste | `django_language` | Lähetetään aivan ensimmäisen pyynnön mukana, joten sivusto, joka valitsee kielensä palvelimella, näkee sen |
  | Parametri osoitteessa | `lang` | Lisätään jokaisen Siirry-vaiheen osoitteeseen |
  | Ei mitään muuta | | Sovellus seuraa selaimen kieltä |

  Selvittääksesi, mitä sovellus käyttää, vaihda sen kieli käsin ja katso
  selaimen kehittäjätyökaluista, kohdasta Application: Local storage ja Cookies.

- **Tekstit, joita ei tarvitse kääntää**, yksi riviä kohden: tuotemerkit ja
  tuotteiden nimet.

Jokainen kieli ajetaan uudessa selaimessa, joten edellisestä kielestä ei jää
mitään, kuten kirjautumista.

### Yhden sivun tarkistus

Kun haluat tarkistaa yhden sivun kirjoittamatta korttia, avaa valikosta
**Lokalisointi** kohdasta **Tarkistukset**. Kirjoita sivun osoite, valitse
**Pääkieli**, jolla sivu on kirjoitettu, ja yksi tai useampi
**Kohdekielet**-kohdasta, ja kerro kuten yllä,
**Missä sovellus säilyttää kielensä**. **Tarkista sivu** avaa sivun jokaisella
kielellä, joka kerta uudessa selaimessa, ja luettelee ongelmat kieli
kerrallaan. **Säilytä korttina** tallentaa tarkistuksen korttina.

### Kolme tasoa

| Taso | Mitä raportoidaan |
|---|---|
| Kääntämätön | Teksti, joka kuuluu samoin kuin ensimmäisellä kielellä. Käännösavain, joka näytetään tekstin sijaan, kuten `order.state.label` |
| Sisältö | Paikkamerkki, jota ei täytetty, kuten `{{name}}`. Rikkinäiset merkit. Tekstinä näytetty HTML. Katkennut painike, nimiö tai otsikko. Sivu, joka ilmoittaa eri kielen kuin omansa |
| Muoto | Päivämäärä, kellonaika tai luku, jota ei ole kirjoitettu kielen tavalla: `03/07/2026` tai `1,234.50` saksankielisellä sivulla, `2:05 PM` siellä, missä käytetään 24 tunnin kelloa |

Valitset, mitkä tasot tarkistetaan, ja saako ongelma kortin epäonnistumaan vai
raportoidaanko se vain. Jokainen ongelma raportoidaan kerran kieltä kohden.
Raportissa nämä tarkistukset on merkitty plusmerkillä, kunkin kielen otsikon
alle.

Se, miten kieli kirjoittaa päivämäärät ja luvut, tulee selaimen omista
kielitiedoista, ei Sentinelin luettelosta.

### Tekstiä vertaavat vaiheet

Tarkistuksessa kuten "sivulla lukee Sign in to your account" odotettu teksti on
kirjoitettu ensimmäisellä kielellä. Muilla kielillä se epäonnistuisi, koska
sivulla lukee silloin jotain muuta. Siksi toisella kielellä:

- **Tekstitarkistus vaatii vain, että tekstiä on.** Tämä koskee elementin
  tekstin, luettelon jokaisen tekstin ja sivun otsikon tarkistuksia. Vaihe menee
  läpi ja kertoo, mitä se luki: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Sen, käännettiinkö teksti, raportoi
  lokalisointitarkistus.
- **Kaikkea muuta verrataan tavalliseen tapaan:** kenttien arvoja, määriä,
  attribuutteja, osoitteita, onko jokin näkyvä tai käytössä, koodeja ja lukuja,
  sekä datariviltä tulevaa odotettua tekstiä.
- **Verrataksesi myös tekstiä**, anna vaiheelle kielen teksti sen asetuksen
  `expected_in` alla. `de` koskee kaikkea saksaa, `de-CH` vain Sveitsin
  saksaa:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Tee näistä tekstitarkistuksista **pehmeitä**, jotta väärä teksti yhdellä
kielellä ei ohita sitä seuraavia tarkistuksia.

Vaihe, joka **löytää** elementtinsä tekstin perusteella, kuten "Login-niminen
painike", ei löydä sitä toisella kielellä. Anna sellaisille vaiheille paikannin,
joka ei riipu kielestä, kuten testitunniste.

### Mitä tarkistus ei voi kertoa

- **Onko käännös hyvä.** Se löytää kääntämättömän ja rikkinäisen tekstin. Se ei
  erota väärää tai kömpelöä käännöstä oikeasta: siihen tarvitaan ihminen, joka
  osaa kieltä.
- **Sanat, jotka saavat pysyä samoina.** "Email" tai "Status" voi olla sama
  kahdella kielellä, ja ne raportoidaan silloin kääntämättöminä. Lisää
  sellaiset sanat teksteihin, joita ei tarvitse kääntää.
- **Data.** Taulukon solujen teksti lasketaan dataksi, kuten nimi, eikä sitä
  raportoida kääntämättömänä. Niissä olevat päivämäärät ja luvut tarkistetaan
  silti.
- **Luvut, jotka voi lukea kahdella tavalla.** `1.234` on saksaksi tuhat ja
  englanniksi desimaaliluku, joten se jätetään rauhaan.
- **Vain näytöllä oleva.** Suljettua valintaikkunaa tai valikkoa ei tarkisteta.

Kokeile sitä kortilla **Example: Localization demo**: sen saksankielisellä
sivulla on yksi kutakin tyyppiä oleva virhe.

## Kortin ajaminen {#running-a-card}

- **Aja** toistaa käännetyt vaiheet. Se ei koskaan käytä Claudea.
- **Compile & run** antaa Clauden kääntää uudet tai muokatut vaiheet ja ajaa
  sitten kortin.
- **Tauko** odottaa ennen seuraavaa vaihetta ja pitää selaimen auki.
  **Pysäytä** lopettaa ajon nykyisen vaiheen jälkeen ja säilyttää sen raportin.
- Painikkeiden vieressä oleva valikko voi antaa Clauden korjata rikkinäiset
  paikantimet, aloittaa valitulta riviltä tai ajaa epäonnistuneet rivit
  uudelleen.

Kun sivu on muuttunut ja vaiheen elementti löytyy varapaikantimella, ajo menee
silti läpi, ja korjatut paikantimet odottavat hyväksyntääsi Paikantimet-sivulla.

## Tulokset {#results}

- **Ajot** näyttää kaikki ajot. Avaa yksi nähdäksesi jokaisen vaiheen, sen
  viestin, kuvakaappauksen virheestä ja, jos se on päällä, videon selaimesta tai
  laitteen näytöstä.
- **Lokit.** Ajo voi säilyttää selaimensa verkkolokin (HAR-tiedosto), sen, mitä
  sen sivut kirjoittivat konsoliin, Android-laitteen verkkolokin ja sovelluksen
  lokin. Kytke ne päälle kohdassa **Asetukset › Todisteet**, tai valitse
  yksittäiselle ajolle painikkeella **Tallenna** kortin ajopainikkeiden vieressä.
  Ne on linkitetty ajon sivulta, ja kortin salaisuudet on kirjoitettu pisteinä.
- **Koontinäyttö** näyttää läpäisyprosentit, hitaat tai epävakaat kortit,
  useimmin epäonnistuvat vaiheet ja useimmin rikotut saavutettavuussäännöt.
- Poimi-vaiheiden tallentamat tiedostot on linkitetty vaiheesta, joka ne
  tallensi.

## Kaappaukset {#screen-captures}

**Kaappaukset**, valikon kohdan **Tulokset** alla, ottaa kuvakaappauksia ja
näytön tallenteita ja säilyttää ne kirjastossa.

- **Näyttö** kaappaa koko näytön, ikkunan tai välilehden: selain kysyy mikä.
  Se toimii, kun Sentinel on auki osoitteessa `http://127.0.0.1` tai
  `http://localhost`. **Tallenna myös ääni** ottaa mukaan välilehden tai
  tietokoneen äänen.
- **Verkkosivu** avaa osoitteen omaan selainikkunaansa, siihen selaimeen,
  jossa kortti ajetaan. Käytä sivua siellä ja ota sitten kuvakaappaus tai
  tallenna se.
- **Android** ja **iOS-simulaattori** kaappaavat käynnissä olevan laitteen:
  käynnistä se ensin Laitteet-sivulla. Oikea iPhone kaapataan Inspectorista.
- Kaappauksen nimi on `image` tai `video`, aika sekunnin tarkkuudella ja
  sitten laite ja sen järjestelmä, selain ja sen versio tai näytön kohdalla
  tietokoneen järjestelmä: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Kirjasto** näyttää jokaisen kaappauksen, uusimman ensin, avattavaksi,
  ladattavaksi tai poistettavaksi.
- **Muokkaa**, kirjaston kuvan kohdalla, piirtää kuvaan nuolia, laatikoita,
  ympyröitä, kynänvetoja, korostuksia, muistiinpanoja, numeroituja vaiheita ja
  kuvakkeita sekä mustia laatikoita yksityisten tietojen päälle. **Tallenna**
  säilyttää uuden kuvan, jonka nimessä on `-edited`; alkuperäinen jää
  ennalleen, ja muotoja voi siirtää myöhemmin uudelleen.
- **Leikkaa**, kirjaston videon kohdalla, lyhentää videon alkua ja loppua ja
  poistaa siitä osia, äänen kanssa tai ilman. **Tallenna** säilyttää uuden
  videon, jonka nimessä on `-edited`; alkuperäinen jää ennalleen.
- Pikanäppäin ottaa kuvakaappauksen miltä tahansa Sentinelin sivulta: aseta se
  kohdassa **Asetukset › Kaappaukset**, paina sitä ja vedä sitten sen alueen
  yli, jonka haluat säilyttää, tai paina `Enter`, niin koko kuva säilytetään.
- **Asetukset › Kaappaukset** valitsee kansion, aluksi `.sentinel/captures`,
  ja muodot: kuville PNG, JPEG tai WebP ja videoille MP4, WebM tai GIF.

## Selaimet, laitteet ja istunnot {#browsers-devices-and-sessions}

**Selain.** Chrome, Edge, Firefox, Chromium ja Safarin moottori (WebKit).
Projektin selain valitaan Asetukset-sivulla; kortilla voi olla oma Kortin
asetuksissa. Chrome ja Edge ovat tietokoneellesi asennetut, asennettuna
versiona. Niiden Beta-, Dev- ja Canary-versiot voi myös valita, kun ne on
asennettu. Järjestelmä-sivu näyttää jokaisen version, kohdassa **Web** sen
Alustojen kuntotarkistuksessa.

**Laite.** Kolme työpöytäkokoa, 41 puhelinta ja 6 tablettia. Puhelin tai tabletti
saa myös oman user agentinsa, pikselitiheytensä ja kosketussyötteen. Taas
projektikohtaisesti Asetuksissa tai korttikohtaisesti.

**Yhteys.** Vahva, keskitasoinen, heikko tai offline, projektille, kortille, tai
vaiheen vaihtamana kesken kortin. Yhteyden hidastaminen toimii vain Chromessa,
Edgessä ja Chromiumissa; offline toimii kaikissa.

**User agent.** Sen, mitä selain kertoo sivustolle olevansa, voi korvata,
projektille tai kortille.

**Istunto.** Kortti ajetaan **puhtaassa istunnossa** (mitään ei muisteta) tai
**tallennetussa profiilissa**. Profiili säilyttää evästeet ja kirjautumiset ajojen
välillä: luo se Profiilit-sivulla, kirjaudu sisään käsin kerran, sulje ikkuna ja
valitse sitten profiili kortin asetuksissa.

Jokainen kortti päättää myös, onko sen ikkuna näkyvä ja tallennetaanko video.
Usealla kielellä tarkistettu kortti tallentaa yhden videon kieltä kohden.
Android- tai iOS-kortti tallentaa videon laitteen näytöstä: Androidilla yli
kolmen minuutin ajosta osina.

## Macin valmistelu Androidia ja iOS:ää varten {#setting-up-a-mac-for-android-and-ios}

Web- ja API-kortit eivät tarvitse muuta kuin Sentinelin ja selaimen. Android- ja
iOS-kortit ohjaavat laitetta Appiumin kautta, ja se tarvitsee alla olevat
työkalut. Asenna ne kerran. Komennot käyttävät Homebrew'ta (brew.sh): asenna se
ensin, jos `brew` puuttuu.

Minkä tahansa vaiheen jälkeen Järjestelmä-sivun **Alustojen kuntotarkistus**,
tai `uv run sentinel health`, kertoo, mikä on paikallaan ja mikä vielä puuttuu.

### Molemmille: Node.js ja Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Ajo käynnistää Appiumin itse ja pysäyttää sen taas, joten mitään ei tarvitse
pitää käynnissä.

### Android

1. **Android Studio**, jonka mukana tulevat Android SDK, `adb` ja emulaattori:

   ```bash
   brew install --cask android-studio
   ```

   Avaa se kerran ja anna sen ohjatun asennuksen päättyä: se laittaa SDK:n
   kansioon `~/Library/Android/sdk`.
2. **SDK-työkalut.** Android Studiossa: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Rastita **Android SDK Build-Tools**, **Android SDK
   Platform-Tools** ja **Android Emulator**, ja ota ne käyttöön.
3. **Kerro, missä SDK on.** Appium etsii sitä muuttujasta `ANDROID_HOME`. Lisää
   nämä rivit tiedostoon `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   Toinen rivi on sinua varten: sen ansiosta `adb devices` toimii päätteessä.
4. **Java.** Appium tarvitsee Javan muuttujaan `JAVA_HOME`. Android Studion
   mukana tulee sellainen; kuntotarkistus löytää sen ja antaa rivin
   `export JAVA_HOME=...` kopioitavaksi tiedostoon `~/.zshrc`. Ilman Android
   Studion Javaa:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appiumin Android-ajuri:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Laite.** Emulaattori: Android Studio, Device Manager, plusmerkki.
   Järjestelmäkuva ilman Play Storea ("Google APIs") antaa Sentinelin lukea
   minkä tahansa sovelluksen tiedot ja verkon. Tai puhelin: ota
   USB-virheenkorjaus käyttöön sen kehittäjäasetuksista ja liitä se.

### iOS

iOS-sovelluksia testataan vain Macilla: Xcode ei toimi missään muualla.

1. **Xcode**, App Storesta. Avaa se kerran ja anna sen sitten valmistua
   päätteessä:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **iOS-simulaattorin ajonaikainen ympäristö:** Xcode, Settings, Components,
   tai

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appiumin iOS-ajuri:**

   ```bash
   appium driver install xcuitest
   ```
4. **Laite.** Ajonaikaisen ympäristön mukana tulee simulaattoreita: käynnistä
   yksi Laitteet-sivulla. Ensimmäinen ajo simulaattorissa kestää muutaman
   minuutin, kun Appium rakentaa sitä ohjaavan apusovelluksen. Oikea iPhone
   tarvitsee myös Apple-kehittäjätiimisi: katso **Laitteet** yllä.

### Lokeja varten

| Mihin | Asenna |
|---|---|
| Laitteen verkkoloki | `brew install mitmproxy`, tai `uv add "shirdal-sentinel[network]"` Sentinelin rinnalle |
| Oikean iPhonen loki | `brew install libimobiledevice` |

Android-laitteen ja simulaattorin loki, video laitteen näytöstä sekä selaimen
verkkoloki ja konsoli eivät tarvitse mitään muuta.

### Tarkista se

Käynnistä Sentinel uudesta päätteestä, jotta se näkee tiedostoon `~/.zshrc`
lisätyt rivit, ja katso kuntotarkistusta:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Jokaisen alustan pitäisi sanoa **Valmis**. Käynnistä sitten laite
Laitteet-sivulla ja aja **Example: Record shop app (Android)** tai **(iOS)**: se
asentaa Sentinelin mukana tulevan esittelysovelluksen ja ajetaan sitä vasten.

## Työkalut {#tools}

- **Valikko**, jokaisen sivun reunassa, ryhmittelee sivut: **Rakenna**
  korteille ja sille, mitä ne käyttävät, **Aja** laitteille ja sivulle
  **Testien jakaminen**, **Tarkistukset** yhden sivun saavutettavuudelle ja
  lokalisoinnille ja **Tulokset** ajoille, koontinäytölle ja kaappauksille.
  **Opas**, **Asetukset** ja **Järjestelmä** ovat sen alaosassa. Kapeassa
  ikkunassa se taittuu pois, ja ylimmän palkin valikkopainike avaa sen.
- **Testidata** sisältää kaksi välilehteä. **Muuttujat** säilyttää arvot
  ympäristöittäin, salaisuudet salattuina: katso **Salaisuudet**. **Keksitty
  henkilö** keksii henkilön lomakkeiden täyttämiseen: nimi, puhelin, osoite,
  postinumero, sähköposti, syntymäaika ja muuta, valitun maan tavalla
  kirjoitettuina, kukin Kopioi-painikkeen kanssa.
- **Haku** yläpalkissa hakee korteista, tästä oppaasta, sovelluksen sivuilta ja
  profiileista.
- **Asetukset › Ulkoasu** valitsee verkkosovelluksen ja tämän oppaan kielen,
  kolmestatoista. Se valitsee myös teeman: **Shirdal**, kultaa mustalla kuten
  logo, tai Indigo, Ocean, Plum tai Slate. Jokaisella on vaalea ja tumma puoli,
  joita vaihdetaan yläpalkin kytkimellä. Valinta tallennetaan selaimellesi.
  **Värit värisokeille** samassa paikassa näyttää läpäisyn sinisenä ja
  epäonnistumisen oranssina siellä, missä ne tavallisesti ovat vihreä ja punainen.
- **Näppäimistö.** Jokainen sivu toimii ilman hiirtä: Tab siirtyy eteenpäin, ja
  sen ensimmäinen painallus näyttää **Siirry sisältöön**. Kortti ja ajo avataan
  nimestään. Inspectorissa **Kaikki elementit** näyttää kuvassa olevan, jotta se
  voidaan valita Tabilla ja Enterillä.
- **Järjestelmä** näyttää Sentinelin ja kaiken sen alla toimivan version, ja voi
  tarkistaa uudemmat versiot. Sen **Alustojen kuntotarkistus** kertoo webille,
  Androidille ja iOS:lle, onko kaikki alustan tarvitsema asennettu: jokainen osa
  versioineen ja, kun se puuttuu, miten se korjataan, kopioitavan komennon
  kanssa. Alusta, jota et ole koskaan määrittänyt, näkyy tilassa **Ei
  määritetty**, mikä ei ole virhe. Tarkistus vain katsoo: se ei asenna mitään.
  Se katsoo sieltä, mistä Sentinel käynnistettiin, joten se näkee sen, minkä
  ajo näkee.
- Sivuilla Kortit, Ajot, Paikantimet, Koontinäyttö ja Profiilit on kullakin
  hakukenttä ja suodattimet luettelon yläpuolella.

## Komentorivi {#command-line}

| Komento | Mitä se tekee |
|---|---|
| `uv run sentinel init` | Valmistelee kansion: esimerkkikortit ja se, mitä gitin pitää ohittaa |
| `uv run sentinel ui` | Käynnistää tämän verkkosovelluksen |
| `uv run sentinel run` | Ajaa kaikki kortit, tai antamasi |
| `uv run sentinel run my-card --accessibility wcag21aa` | Ajaa saavutettavuusskannausten kanssa |
| `uv run sentinel run --env UAT` | Ajaa UAT-ympäristön muuttujilla |
| `uv run sentinel run my-card --keep video,network,console` | Ajaa ja säilyttää videon, verkkolokin ja konsolin |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Ajaa kortit kahdella laitteella yhtä aikaa, jokaisen kortin kerran |
| `uv run sentinel load my-card` | Ajaa API-kortin kuormitustestinä, monella virtuaalikäyttäjällä yhtä aikaa |
| `uv run sentinel ci` | Kirjoittaa GitHub Actions -työnkulut, jotka ajavat kortit CI:ssä |
| `uv run sentinel record "Name" --url example.com` | Tallentaa kulun uudeksi kortiksi |
| `uv run sentinel check` | Tarkistaa korttitiedostot ajamatta niitä |
| `uv run sentinel health` | Kertoo, mitä kukin alusta tarvitsee tällä tietokoneella ja mitä puuttuu |
| `uv run sentinel --version` | Kertoo, mikä Sentinelin versio tämä on |
| `uv run pytest cards/` | Samat ajot pytestillä, CI:tä varten |
