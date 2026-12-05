# Tallennetut elementit

Osa [Sentinelin suomenkielistä dokumentaatiota](README.md).

Paikannin asuu vaiheessa, joka käyttää sitä. Sama painike kymmenessä kortissa
on kymmenen kopiota sen paikantimesta. Tallennettu elementti säilyttää
paikantimen kerran, nimen alla, ja vaiheet käyttävät sitä sillä nimellä. Kun
sovellus muuttuu, elementtiä muutetaan yhdessä paikassa, ja jokainen sen
nimeävä vaihe seuraa mukana.

Sovelluksella, joka on olemassa webille, Androidille ja iOS:lle, on sama
elementti kolmesti, kullakin eri tavalla löydettynä. Tallennettu elementti
sisältää paikantimen kullekin alustalle tai yhteisen kaikille.

## Kirjasto

**Paikantimet › Tallennetut elementit** luettelee kirjaston. **Kaikki**,
**Yhteinen**, **Web**, **Android** ja **iOS** näyttävät elementit, joilla on
siellä paikannin, ja haku katsoo nimistä, siitä mikä elementti on ja
paikantimista.

- **Lisää elementti** kysyy nimen, mikä elementti on ja sen paikantimet kullekin
  paikalle: yksi riviä kohden, kirjoitettuna muodossa
  `{strategy: test_id, value: search}`. Ensimmäistä kokeillaan ensin, muita
  kun se ei löydä mitään.
- **Yhteinen** palvelee jokaista alustaa, jolla ei ole omaa paikanninta.
  Alustan oma paikannin tulee ennen yhteistä.
- Rivin painikkeet kopioivat `element: its_name` vaiheen asetuksiin, muuttavat
  elementtiä ja poistavat sen. Rivi kertoo, kuinka moni vaihe käyttää sitä;
  käytössä olevan elementin nimeä ei voi muuttaa.

[Inspectorissa](../inspector.md) **Tallenna elementiksi** tallentaa valitun
elementin Inspectorin löytämine paikantimineen: sille alustalle, jolla se
valittiin, tai yhteisenä. Yhteinen säilyttää vain sen, mikä tarkoittaa samaa
kaikkialla (tunniste, nimiö, rooli, teksti, paikkamerkki), koska polku yhden
alustan näytön läpi ei löydä mitään toiselta. Olemassa olevalla nimellä
tallentaminen lisää elementtiin kyseisen paikan.

## Kortissa

Vaihe nimeää elementin asetuksissaan:

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Sellainen vaihe ei koskaan käytä Claudea. Samat vaiheet toimivat web-kortissa,
Android-kortissa ja iOS-kortissa: kukin löytää elementin oman alustansa
paikantimella.

- Paikantimet luetaan kirjastosta **joka kerta, kun vaihe ajetaan**, joten
  kirjaston muutos ei vaadi minkään kortin muokkaamista tai kääntämistä
  uudelleen.
- Vaihe, joka nimeää tallentamattoman elementin, tai elementin ilman
  paikanninta alustalleen ja ilman yhteistä, epäonnistuu rivillä, joka kertoo
  sen. `sentinel check` sanoo saman ennen ajoa.
- Elementin nimeävää vaihetta ei korjata itsestään, kun sen paikantimet
  lakkaavat osumasta: muuta elementtiä kirjastossa.

## Tiedosto

Kirjasto on yksi tiedosto korttien joukossa, `cards/elements.yaml`, joten se
commitoidaan ja jaetaan kuten kortit. Sitä voi muokata käsin:

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

Paikka ottaa yhden paikantimen tai luettelon. Henkilökohtainen kortti kansiossa
`cards/local` lukee saman tiedoston.

Kokeiltu täällä esittelysivustolla ja Record Shop -esittelysovelluksella:
elementit lisätty sivulla, ne nimeävä web-kortti ajettu ilman tekoälyä, ja yksi
vaihesarja ajettu Android-laitteen ja iPhonen sijaisilla yhdestä kirjastosta.
