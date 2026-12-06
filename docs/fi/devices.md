# Laitteet

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

**Laitteet**-sivu luettelee, millä Android- ja iOS-kortit voivat toimia: tämän
tietokoneen jokaisen Android-emulaattorin ja iOS-simulaattorin sekä kytketyt
Android-puhelimet. Jokainen näyttää järjestelmäversionsa ja sen, onko se
käynnissä, käynnissä olevat ensin.

Androidilla ja iOS:llä on kummallakin oma välilehtensä, ja sivu avaa sen, joka
oli viimeksi auki.

- **Käynnistä** käynnistää laitteen ikkunoineen; vieressä oleva nuoli käynnistää
  sen ilman ikkunaa. **Pysäytä** sammuttaa sen. Sivu seuraa laitetta sen
  käynnistyessä.
- **Käytä ajoille** saa kyseisen alustan ajot käyttämään laitetta. Se tallennetaan
  nimellä `device` (Android) tai `ios_device` (iOS) kohtaan
  `[tool.sentinel.mobile]`: emulaattori nimellään, simulaattori tunnisteellaan.
  Kortti voi nimetä oman laitteensa kohdassa **Kortin asetukset** samalla tavalla.
- **Ajo käynnistää nimeämänsä laitteen**, kun se on sammuksissa, odottaa, kunnes
  se pystyy vastaanottamaan sovelluksen, ja jättää sen käyntiin. Jos laitetta ei
  ole nimetty, ajo käyttää käynnissä olevaa.

Sama komentoriviltä:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Useita laitteita yhtä aikaa

Yksi ajo voi käyttää useita laitteita tai useita selaimia samaan aikaan. Sivu **Testien jakaminen**, valikon kohdassa **Aja**, ottaa laitteet ja selaimet, kortit (ei valintaa: kaikki) ja tavan ajaa ne:

| Tapa | Mitä se tekee |
|---|---|
| **Peräkkäin** | Jokainen kortti jokaisella laitteella, laite kerrallaan |
| **Rinnakkain** | Jokainen kortti jokaisella laitteella, kaikki laitteet yhtä aikaa |
| **Jaa** | Kortit jaetaan laitteiden kesken, joten jokainen kortti ajetaan kerran |

**Jaa** antaa pisimmän kortin sille laitteelle, joka vapautuu ensin, sitten seuraavaksi pisimmän, kunnes kortteja ei ole jäljellä. Kortin kesto tulee asetuksesta **Painota kortit**: sen **Viimeisimmät ajoajat** (viiden viimeisen ajon mediaani; koskaan ajamaton kortti painotetaan vaiheidensa mukaan), sen **Vaiheet**, tai **Yhtä paljon**. Viisi korttia, jotka kestävät 10, 10, 10, 9 ja 9 minuuttia, vievät kahdella laitteella 28 minuuttia yhden laitteen 48 minuutin sijaan. **Näytä suunnitelma** kertoo, mikä laite ajaisi minkäkin kortin ja kauanko ajo kestäisi, eikä aja mitään.

Kortti ajetaan vain oman alustansa laitteilla tai selaimilla. Sellaisen alustan kortit, josta ei ole valittu mitään, jätetään pois, ja suunnitelma nimeää ne. API-kortit eivät tarvitse laitetta: valitse **API** tai anna `--on api`, niin ne ajetaan kerran. Jokainen laite pitää omat Appium-porttinsa ja ajaa kortit itse, vaikka kortti nimeäisi toisen laitteen.

Kortin oma sivu ajaa sen yhden kortin samalla tavalla. **Aja**-painikkeen vieressä oleva nuoli tarjoaa vaihtoehdon **Usealla laitteella tai selaimella…**: valitse kortin alustan laitteet tai selaimet ja sitten **Peräkkäin** tai **Rinnakkain**. Se ajaa kortin sellaisena kuin se on tallennettu, joten käännä se ensin.

Sama komentoriviltä, kun `--on` annetaan kerran kullekin laitteelle tai selaimelle:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` on oletus.

<a id="real-devices"></a>

## Oikeat laitteet

Oikeat puhelimet ovat myös Laitteet-sivulla ennen emulaattoreita ja simulaattoreita,
ja jokaisesta näkyy, miten siihen saadaan yhteys (kaapelilla tai verkon kautta) ja,
kun se ei ole valmis, mitä se vielä tarvitsee.

**Android-puhelin kaapelilla.** Kytke puhelimessa päälle Kehittäjäasetukset ja
USB-vianetsintä ja liitä puhelin. Puhelin kysyy, sallitaanko tämä tietokone: kunnes
vastaat kyllä, sivu näyttää sen tilassa *Vaatii hyväksynnän laitteella*.

**Android-puhelin verkon kautta.** Avaa sivulla **Yhdistä Android-puhelin verkon
kautta**. Molempien on oltava samassa verkossa.

1. Puhelimessa: Asetukset › Kehittäjäasetukset › Langaton vianetsintä, päälle kytkettynä.
2. Puhelin, jota ei ole koskaan yhdistetty tähän tietokoneeseen, muodostaa ensin
   parin: napauta puhelimessa *Muodosta laitepari koodilla* ja anna sivulle osoite
   ja kuusi numeroa, jotka puhelin näyttää.
3. Yhdistä osoitteeseen, jonka puhelin näyttää Langattoman vianetsinnän yläosassa.

Verkossa itseään tarjoavat puhelimet näkyvät **Yhdistä**-painikkeen kanssa.
Kaapelilla liitetty puhelin voi myös jatkaa Wi-Fin kautta ilman paria: paina sen
rivillä **Käytä Wi-Fin kautta** ja irrota sitten kaapeli. **Katkaise yhteys**
päästää verkossa olevan puhelimen.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Oikea iPhone tai iPad** näkyy luettelossa heti, kun se on liitetty ja luottaa
tähän tietokoneeseen; **Muodosta pari** vastaa puhelimelle, joka on kysynyt.
Kortin ajaminen siinä vaatii Kehittäjätilan päälle (Asetukset › Tietosuoja ja
turvallisuus puhelimessa) sekä Apple-kehittäjätiimisi, jotta laitetta ohjaava
apusovellus voidaan allekirjoittaa:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Jos laitetta ei ole nimetty, iOS-ajo käyttää käynnissä olevaa simulaattoria, ja jos
mikään ei ole käynnissä, valmiina olevaa iPhonea.

Oikeaa laitetta ei käynnistetä eikä pysäytetä sivulta. Ajo, joka nimeää laitteen,
joka ei ole valmis, päättyy kertomalla, mitä laite vielä tarvitsee.

## Laitteiden lokit

Laite kirjaa, mitä se ja sen sovellukset tekevät: logcat Androidissa,
järjestelmäloki iOS:ssä. Paina lokipainiketta käynnissä olevan laitteen rivillä
Laitteet-sivulla lukeaksesi sitä reaaliajassa.

- **Sovellus** näyttää vain sen, mitä yksi sovellus kirjoitti: sen paketin
  Androidissa, sen nimen iOS:ssä. Luettelo tarjoaa laitteeseen asennetut
  sovellukset.
- **Näin vakava tai vakavampi** piilottaa sen, mikä on tietyn tason alapuolella:
  verbose, debug, info, warning, error, fatal.
- **Sanat** säilyttää rivit, joissa on jokainen kirjoittamasi sana.
- **Tauko** pitää sivun paikallaan, kun lokia luetaan edelleen; **Tyhjennä**
  tyhjentää sivun; **Tallenna** antaa näytetyt rivit tiedostona.

Sama päätteessä, kunnes painat Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Ajo säilyttää sovelluksensa lokin.** Kun Android- tai iOS-kortti on käynnissä,
se, mitä laite kirjoitti kortin sovelluksesta, säilytetään ajon mukana, ja ajon
sivu linkittää siihen nimellä **Sovelluksen laiteloki**. Siinä ovat sovelluksen
omat rivit ja virheet, jotka mainitsevat sovelluksen, kuten kaatuminen.
iOS-sovelluksen sisällä Applen omat osat kirjoittavat tuhansia rivejä minuutissa:
niistä säilytetään vain varoitukset ja virheet. Kortin salaisuuksien arvot
kirjoitetaan pisteinä. Kytke se pois kohdassa **Asetukset › Todisteet** tai:

```toml
[tool.sentinel.capture]
device_log = false
```

Simulaattorin loki luetaan Xcodella ja Android-laitteen loki komennolla `adb`.
Oikean iPhonen loki luetaan komennolla `idevicesyslog`
(`brew install libimobiledevice`), jota ei ole kokeiltu, koska oikeaa iPhonea ei
ollut käsillä.

<a id="network-log"></a>

## Verkkoloki

Mitä laite pyytää internetiltä ja mitä takaisin tulee: jokainen pyyntö
osoitteineen, otsakkeineen ja sisältöineen sekä vastaus siihen. Paina
**Verkkoloki** Laitteet-sivulla.

Tämän tietokoneen välityspalvelin on laitteen ja internetin välissä ja lukee sen,
mikä kulkee ohi. Välityspalvelin on [mitmproxy](https://mitmproxy.org), jota
Sentinel ajaa omana ohjelmanaan. Asenna se kerran jommallakummalla tavalla:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Laitteessa muutetaan kaksi asiaa, ja sivu poistaa molemmat jälleen:

1. **Sen välityspalvelinasetus**, jotta sen pyynnöt kulkevat välityspalvelimen
   kautta.
2. **Yksi varmenne, johon se luottaa**, jotta myös suojatut pyynnöt (HTTPS)
   voidaan lukea. Ilman sitä pyynnöt näkyvät silti, ”lukemattomina”, sen
   palvelimen kanssa, jolle ne menivät. Varmenne on Sentinelin oma, luotu kerran
   henkilöä kohden kansioon `~/.sentinel/proxy`; sen yksityinen avain ei koskaan
   poistu tältä tietokoneelta.

| Laite | Välityspalvelinasetus | Varmenne |
| --- | --- | --- |
| Android-emulaattori ilman Play Kauppaa | **Lue sen verkko** | **Luota varmenteeseen**: kaikille sovelluksille, kunnes se käynnistyy uudelleen |
| Android-emulaattori, jossa on Play Kauppa | **Lue sen verkko** | Asennettu käsin sen näytöllä; sivu avaa oikean kohdan |
| Android-puhelin, kaapelilla tai Wi-Fin kautta | **Lue sen verkko** | Asennettu käsin sen näytöllä |
| iOS-simulaattori | Käsin: se käyttää Macin välityspalvelinasetusta | **Luota varmenteeseen** |
| iPhone | Käsin, sen Wi-Fi-asetuksissa | Käsin, osoitteesta `http://mitm.it` |

Kun vaihe tehdään käsin, sivu luettelee, mitä napauttaa. Neljä asiaa, jotka on
hyvä tietää:

- **Androidiin käsin asennetun varmenteen** lukevat vain sovellukset, jotka on
  tehty luottamaan tällaisiin varmenteisiin. Vianetsintäversiot yleensä ovat, ja
  Chrome on. Emulaattorissa ilman Play Kauppaa tätä rajaa ei ole, koska varmenne
  menee järjestelmän omien joukkoon.
- **Chrome lukee vain käsin asennetun varmenteen**, kaikissa laitteissa: sillä on
  oma varmentajaluettelonsa, eikä se katso järjestelmän luetteloa. Jotta Chromea
  voi lukea emulaattorissa ilman Play Kauppaa, valitse myös **Asenna käsin**
  varmennepainikkeen vieressä olevasta valikosta. Molemmat voivat olla käytössä
  yhtä aikaa.
- **Sovellus, joka kiinnittää varmenteensa**, hylkää välityspalvelimen varmenteen,
  luotti laite mihin tahansa. Sen pyynnöt jäävät ”lukemattomiksi”.
- **iOS-simulaattorilla ei ole omaa verkkoa.** Se käyttää Macin verkkoa, joten sen
  lukeminen tarkoittaa Macin välityspalvelimen asettamista, ja silloin myös
  kaikki, mitä Mac pyytää, kulkee välityspalvelimen kautta. Sentinel ei muuta Macin
  asetuksia.

Välityspalvelimen tai Sentinelin pysäyttäminen päästää jokaisen laitteen, joka
osoitti siihen. Laitteella, joka yhä nimeää kadonneen välityspalvelimen, ei ole
internetiä: sivu näyttää sen painikkeen **Poista välityspalvelin** kanssa.

Sivulla:

- **Palvelin**, **Menetelmä**, **Vastaus** ja **Sanat** rajaavat luetteloa. Sanoja
  etsitään osoitteesta sekä siitä, mitä lähetettiin ja vastattiin.
- Paina riviä nähdäksesi koko vaihdon: otsakkeet ja sisällöt, JSON muotoiltuna.
- **Tauko**, **Tyhjennä** ja **Tallenna**, joka antaa HAR-tiedoston: selaimet ja
  API-työkalut avaavat sen.
- **Muut laitteet tässä verkossa** antaa minkä tahansa verkon laitteen käyttää
  välityspalvelinta, mitä iPhone tarvitsee. Pois päältä vain tämä tietokone ja sen
  ajamat laitteet voivat käyttää sitä.

Sama päätteessä, kunnes painat Ctrl-C. Laite päästetään lopuksi:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Ajo voi säilyttää laitteensa verkkolokin.** Kytke se päälle kohdassa
**Asetukset › Todisteet**, valitse se yhdelle ajolle **Säilytä**-valinnalla
Aja-painikkeiden vieressä (katso [Ajon lokit](evidence.md#logs-of-a-run)) tai:

```toml
[tool.sentinel.capture]
network_log = true
```

Kun Android-kortti on käynnissä, laite ohjataan ajon omaan välityspalvelimeen ja
siitä pois jälkeenpäin, ja ajon sivu linkittää **Verkkolokiin** HAR-tiedostona.
Kortin salaisuuksien arvot kirjoitetaan pisteinä. Laite, joka jo käyttää
välityspalvelinta, jätetään ennalleen, ja kun lokia ei voi säilyttää, ajo jatkuu
ja sen loppurivit kertovat syyn. Suojatut pyynnöt luetaan, kun laite luottaa
varmenteeseen, minkä Verkkoloki-sivu järjestää. Sisältöjä säilytetään enintään
64 000 merkkiä; kuvat ja muu sisältö, joka ei ole tekstiä, merkitään mutta niitä
ei säilytetä.

Välityspalvelin kuuntelee porttia 8899. Toinen portti:

```toml
[tool.sentinel.proxy]
port = 8900
```

Kokeiltu täällä Android 12- ja Android 15 -emulaattoreilla ilman Play Kauppaa
(välityspalvelin, varmenne järjestelmän varmenteiden joukossa, sovelluksen HTTPS
luettu, molemmat poistettu jälleen; Android 15:ssä myös käsin asennettu varmenne
ja Chrome luettu sen avulla) sekä iOS 26.5 -simulaattorilla (varmenne lisätty ja
poistettu, tarkistettu suojatulla pyynnöllä välityspalvelimen kautta). Ei
kokeiltu: oikea puhelin; oikea iPhone.

## Sovellusten data

Mitä sovellus säilyttää laitteellaan: sen tietokannat, asetukset ja muut
tiedostot. Paina datapainiketta käynnissä olevan laitteen rivillä Laitteet-sivulla,
valitse sovellus, ja sen tiedostot luetellaan: ensin tietokannat, sitten asetukset,
sitten loput.

- **Tietokanta** (SQLite, jota myös Room ja Core Data käyttävät) näyttää
  taulunsa, kunkin rivimäärän kanssa. Paina taulua nähdäksesi sen sisällön, tai
  kirjoita oma SQL-kysely ja paina **Aja** (Ctrl+Enter). **Tallenna rivit** antaa
  vastauksen CSV-muodossa.
- **Asetukset** näkyvät niminä ja arvoina: SharedPreferences Androidissa,
  sovelluksen oletusarvot iOS:ssä.
- **Mikä tahansa muu tiedosto** näkyy tekstinä, kun se on tekstiä. **Lataa**
  antaa kopion mistä tahansa tiedostosta.
- **Katso uudelleen** kopioi avoimen tiedoston uudelleen ja ajaa saman kyselyn;
  **Seuraa jatkuvasti** tekee sen viiden sekunnin välein, joten näet, mitä
  sovellus kirjoittaa, kun käytät sitä.

Vain kopio luetaan. Tiedosto kopioidaan tälle tietokoneelle yhdessä sen kanssa,
mitä tietokanta on kirjoittanut mutta ei vielä siirtänyt itse tiedostoon, ja kopio
heitetään pois, kun sivu suljetaan. Laitteessa ei muuteta mitään täältä käsin:
kysely, joka muuttaisi tietokantaa, hylätään. Vastauksen ensimmäiset 500 riviä
haetaan, ja yli kahdeksan sekuntia kestävä kysely keskeytetään.

Luettavat sovellukset riippuvat laitteesta:

| Laite | Mitkä sovellukset |
| --- | --- |
| Android-emulaattori ilman Play Kauppaa | Kaikki sovellukset: laite antaa root-oikeudet |
| Mikä tahansa muu Android-laite | Vianetsintää varten tehdyt sovellukset (vianetsintäversiot), luettuna sovelluksena |
| iOS-simulaattori | Kaikki sovellukset: niiden kansio on tällä tietokoneella |
| iPhone | Ei vielä mitään |

Sama päätteessä:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Record Shopin esittelysovellukset säilyttävät jotain katsottavaa: levynsä ja
ostoskorin tietokannassa (`shop.db` Androidissa, `shop.sqlite` iOS:ssä) sekä
viimeisimmän haun asetuksissaan. Android-sovellus on vianetsintäversio.

Kokeiltu täällä Android 12- ja Android 15 -emulaattoreilla (esittelysovellus
luettu sovelluksena itsenään, Chromen data luettu root-oikeuksin) sekä iOS 26.5
-simulaattorilla. Ei kokeiltu: oikea puhelin. Mitä ei lueta: salattu tietokanta,
kuten SQLCipherillä säilytetty, eikä Androidin web view'n tallennustila, joka ei
ole SQLitea.

## Inspector

Käynnissä olevan laitteen rivillä oleva Inspector-painike näyttää sen näytön
kuvana: paina elementtiä saadaksesi sen paikantimet, lisätäksesi sen korttiin
vaiheeksi tai nauhoittaaksesi kulun. Sillä on oma sivunsa:
[Inspector](inspector.md).

## Mitä sivu tarvitsee

Sivu lukee työkaluja, jotka järjestelmät tuovat itse: Android SDK:n `adb` ja
`emulator` (löydetään `ANDROID_HOME`-muuttujan kautta tai tavallisesta
paikastaan) sekä Xcoden `xcrun simctl`. Jos jokin niistä puuttuu, sivun kyseinen
puolisko kertoo, mitä asentaa, ja
[alustojen kuntotarkistus](setup-mac.md#platform-health-check) Järjestelmä-sivulla
käy läpi kaiken, mitä alusta tarvitsee. Emulaattorit luodaan Android Studiossa
(Device Manager) ja simulaattorit asennetaan Xcodessa (Settings › Components).

Juuri käynnistynyt emulaattori voi näyttää sovelluksen päällä Androidin oman
ruudun ”System UI isn't responding”. Ajo painaa siinä **Wait**. Ruutu, joka sanoo,
ettei testattava sovellus vastaa, jätetään rauhaan: se on havainto.
