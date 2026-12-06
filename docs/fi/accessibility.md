# Saavutettavuus

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Saavutettavuus tarkistetaan [axe-corella](https://github.com/dequelabs/axe-core),
joka toimii sivulla eikä tarvitse tekoälyä.

## Tasot

WCAG:ssa on kolme tasoa, ja kukin sisältää alemmat: **A** (vähimmäistaso),
**AA** (mitä useimmat lait ja sopimukset vaativat) ja **AAA** (tiukin).
Siinä on myös versioita, joista kukin säilyttää aiempien säännöt. Mikä
tahansa yhdistelmä voidaan valita:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (oletus) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` ajaa axe-coren neuvot, jotka eivät kuulu WCAG:hen.

Skannaus löytää vain sen, minkä työkalu voi löytää. axe-core 4.12, nyt mukana
tuleva versio, sisältää noin 60 sääntöä tasolle A, 7 tasolle AA ja 3 tasolle
AAA, joten läpäisty AAA-skannaus kattaa pienen osan siitä, mitä AAA vaatii.
Sillä ei ole omia sääntöjä tasolle 2.2 A, joten sen skannaus on sama kuin
2.1 A.

## Saavutettavuusvaihe

Saavutettavuusvaihe skannaa sivun siinä kohdassa korttia. Sanamuoto määrää
standardin ja vakavuuden, joka saa vaiheen epäonnistumaan (`minor`,
`moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Jos versio puuttuu, se on 2.1, ja jos taso puuttuu, AA.
Verkkosovelluksessa vaiheen **Tiedot** sisältävät luettelon standardille ja
toisen sille, mikä epäonnistuttaa. Valinnat antavat tarkemman hallinnan:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Tarkistus kortin ajon aikana

Kortti voi myös antaa jokaisen ajon skannata vierailemansa sivut ilman sille
tarkoitettua vaihetta. Kytke **Tarkista saavutettavuus kortin ajon aikana**
päälle sen asetuksissa, tai kirjoita se kortin tiedostoon:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Sivu lasketaan uudeksi, kun sen osoite, otsikko tai väliotsikot ovat
  muuttuneet. Tätä katsotaan jokaisen vaiheen jälkeen, koska seuraava sivu
  tulee usein hetken napsautuksen jälkeen, kun tarkistus jo odottaa sitä.
- Ongelma saa kortin epäonnistumaan, mutta sen vaiheet ajetaan silti
  loppuun.
- Jokainen ongelma (elementin rikkoma sääntö) raportoidaan kerran ajoa
  kohden, vaikka sen sivu avattaisiin uudelleen jokaiselle datariville.
- Raporteissa skannaukset näkyvät sen vaiheen vieressä, jonka jälkeen ne
  tulivat, plusmerkillä merkittyinä, ja ne lasketaan koontinäkymässä kuten
  mikä tahansa saavutettavuusvaihe.
- Skannaukset ajetaan, kun vaiheet toistetaan, eivät silloin, kun Claude
  laatii vapaan kortin vaiheita.

Skannataksesi millä tahansa kortilla muuttamatta sitä:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Jokainen rike raportoidaan vakavuuden, asianomaisten elementtien ja korjauksen
linkin kera.

## Yksi sivu ilman korttia

**Saavutettavuus**, valikon kohdassa **Tarkistukset**, skannaa yhden
verkkosivun ilman korttia. Kirjoita sen osoite, valitse **Selainistunto**
(puhdas istunto tai tallennettu profiili, jolla pääsee kirjautumisen takana
olevalle sivulle) ja **Standardi ja taso** ja paina **Tarkista sivu**. Sivu
avautuu selaimeen, jossa kortti ajetaan, piilossa, ellei **Näytä sen ikkuna**
ole päällä, ja sen ongelmat luetellaan kuten ajon raportissa.
**Säilytä korttina** tallentaa tarkistuksen korttina, jossa on yksi
Siirry-vaihe ja skannaus päällä, jotta voit ajaa sen uudelleen tai CI:ssä.

## Itse verkkosovellus

Sentinelin sivuilta vaaditaan sama, minkä se tarkistaa muilta sivustoilta.
Testi skannaa jokaisen sivun samalla skannauksella kuin kortti, WCAG 2.2:n
tasoille A ja AA sekä sille, mitä skannaus kutsuu hyviksi käytännöiksi,
teeman vaalealla ja tummalla puolella, ja odottaa, ettei se löydä mitään.

- **Näppäimistö.** Jokaista sivua voi käyttää ilman hiirtä. Ensimmäinen
  Tab-painallus näyttää **Siirry sisältöön**, joka ohittaa ylimmän palkin ja
  valikon. Kohdistettu kohde saa ympärilleen renkaan. Kortti ja ajo avautuvat
  nimestä, joka on linkki; verkkolokin rivi avautuu polustaan.
- **Inspector.** Sivun tai näytön kuva vaatii osoittimen. **Kaikki elementit**
  sen alla luettelee samat elementit, ja jokaiseen riviin päästään Tabilla ja
  se valitaan Enterillä.
- **Ruudunlukijat.** Sivu kertoo kielensä, sillä on pääotsikko, ja jokaisella
  painikkeella, joka näyttää vain kuvakkeen, on nimi.
- **Väri.** Tekstin kontrasti pysyy vähintään 4,5:1 jokaisessa teemassa, ja
  tulos osoitetaan kuvakkeella ja sanalla eikä vain värillä.
  **Asetukset › Ulkoasu** tarjoaa värit värisokeille: katso
  [Asetukset](settings.md#appearance).
- **Liike.** Selain, joka pyytää vähemmän liikettä, saa sivuja, jotka eivät
  häivy esiin eivätkä liiku.

Skannaus ei voi arvioida kaikkea: onko nimi järkevä tai seuraako Tab-näppäimen
järjestys sivun merkitystä, vaatii ihmisen.
