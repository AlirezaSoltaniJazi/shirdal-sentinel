# Lokalisointi

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Kortti voidaan ajaa kerran kieltä kohden, jolloin jokainen sivu tarkistetaan
jokaisella kielellä. Se toimii kuten saavutettavuusskannaukset: ei vaihetta
sille, ei tekoälyä. Kytke **Lokalisointi** päälle kortin asetuksissa, tai
kirjoita se kortin tiedostoon:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Jokainen kieli ajetaan uudessa selaimessa, jonka oma kieli on koodi, joten
edellisestä kielestä ei jää mitään. Lisäksi `switch` kertoo, missä sovellus
pitää kieltään:

- `storage`: arvo selaimen localStoragessa, asetettuna sinne ennen kuin mikään
  sivun skripti ajetaan. Jotkin sovellukset pitävät sen JSON-tekstinä,
  lainausmerkeissä (`"de_DE"`), ja ohittavat arvon ilman niitä: aseta
  `quoted: true` niille.
- `cookie`: eväste jokaisen Siirry-vaiheen sivustolle, asetettuna ennen kuin
  sivua pyydetään. Sivusto, joka valitsee kielensä palvelimella, kuten Django
  evästeellä `django_language`, tarvitsee sen aivan ensimmäisestä pyynnöstä.
- `query`: parametri, joka lisätään jokaisen Siirry-vaiheen osoitteeseen.

Vaihe voi myös käyttää muotoja `{{language}}` (koodi) ja `{{language_key}}`
(nimi, jonka sovellus sille antaa), esimerkiksi kielen valitsemiseen
valikosta.

Verkkosovelluksessa kieliä lisätään luettelosta (`sentinel/languages.py`), tai
kirjoittamalla mikä tahansa muu koodi, jonka selain tuntee. **Arvon muoto**
kirjoittaa sovelluksen arvon kaikille yhdellä tavalla (`de_DE`, `de` tai
`de-DE`), ja yksittäisen arvon voi korjata sen ruudussa. Luettelon
ensimmäinen kieli on vertailukohta.

Tarkistus, jonka odotettu teksti on sanamuoto, kuten `the page says Sign in to your
account`, kirjoitetaan ensimmäisellä kielellä. Muilla kielillä elementin
tekstin, luettelon jokaisen tekstin tai sivun otsikon tarkistus vaatii vain,
että tekstiä on, ja sen tulos kertoo, mitä se luki. Arvoja, lukuja,
attribuutteja, osoitteita, koodeja ja datariviltä tulevia tekstejä verrataan
kuten aina. Jos haluat verrata myös sanamuotoa jollakin kielellä, anna
vaiheelle se teksti:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Merkitse nuo sanamuototarkistukset `soft: true`, jotta väärä teksti yhdellä
kielellä ei ohita seuraavia tarkistuksia.

Vaihe, joka löytää elementtinsä sanamuodon perusteella (rooli nimellä,
nimiö, teksti), ei löydä sitä toisella kielellä: sellaiset vaiheet tarvitsevat
paikantimen, joka ei riipu kielestä, kuten test id:n.

Jokaisen läpäistyn vaiheen jälkeen sivun tekstit luetaan: näkyvä teksti sekä
attribuutteihin kirjoitetut paikkamerkkitekstit, työkaluvihjeet, kuvien
kuvaukset ja ruudunlukijoiden nimiöt. Ongelmat raportoidaan kolmella
tasolla:

| Taso | Sääntö | Mitä se löytää |
|---|---|---|
| `untranslated` | `same-as-source` | tekstin, joka kuuluu samoin kuin ensimmäisellä kielellä |
| | `translation-key` | tekstin sijaan näytetyn avaimen: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | paikkamerkin, jota ei täytetty: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | tekstin väärän koodauksen: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` tai `<b>` näytettynä tekstinä |
| | `cut-off` | painikkeen, linkin, nimiön, otsikon tai sarakeotsikon, joka ei mahdu |
| | `page-language` | sivun `lang`-attribuutti nimeää toisen kielen |
| `format` | `date-format` | numeroin kirjoitetun päivämäärän väärällä erottimella tai järjestyksellä |
| | `time-format` | AM tai PM siellä, missä käytetään 24 tunnin kelloa |
| | `number-format` | väärän desimaali- tai tuhaterottimen |

Se, miten kieli kirjoittaa päivämäärät ja luvut, kysytään selaimelta
(`Intl`, jossa on Unicode CLDR -tiedot), eikä sitä pidetä täällä
taulukossa.

- Jokainen ongelma raportoidaan kerran kieltä kohden. Raporteissa tarkistukset
  näkyvät kielikohtaisen otsikon alla, sen vaiheen vieressä, jonka jälkeen ne
  tulivat.
- Taulukon solujen teksti lasketaan dataksi eikä sitä verrata ensimmäiseen
  kieleen. Elementit, jotka on merkitty `translate="no"`, jätetään kokonaan
  pois.
- Kuvakefontin (Material Symbols, Font Awesome) piirtämät kuvakkeet
  kirjoitetaan nimenään, kuten `expand_more`: ne jätetään pois. Vain
  ruudunlukijoille tarkoitettu nimiö luetaan, mutta sitä ei koskaan raportoida
  katkenneeksi.
- Teksti, joka koostuu vain `ignore`-termeistä, luvuista, osoitteista tai alle
  kolmen kirjaimen sanoista, ei ole koskaan ”kääntämätön”.
- Lukua, jonka voi lukea kahdella tavalla (`1.234`), ja kansainvälistä
  päivämäärämuotoa (`2026-03-07`) ei koskaan raportoida.
- Tarkistus löytää puuttuvan ja rikkinäisen tekstin. Se ei voi arvioida, onko
  käännös hyvä.
- Kun videotallennus on päällä, säilytetty video on viimeisen kielen video.

`cards/localization-demo.card.yaml` ajetaan esittelysivulla, jonka
saksankielisessä versiossa on yksi virhe kutakin lajia.

## Yksi sivu ilman korttia

**Lokalisointi**, valikon kohdassa **Tarkistukset**, tarkistaa yhden
verkkosivun ilman korttia. Valitse **Pääkieli**, jolla sivu on kirjoitettu, ja
yksi tai useampi kieli kohdasta **Kohdekielet**.
**Missä sovellus säilyttää kielensä** ja **Arvon muoto** toimivat kuten kortin
asetuksissa. **Tarkista sivu** avaa sivun pääkielellä ja sitten jokaisella
kohdekielellä, kunkin uudessa selaimessa, ja luettelee ongelmat kieli
kerrallaan. **Säilytä korttina** tallentaa tarkistuksen korttina näillä
kielillä, jotta voit ajaa sen uudelleen tai CI:ssä.
