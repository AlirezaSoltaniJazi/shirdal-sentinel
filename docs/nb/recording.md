# Ta opp en flyt

Del av [dokumentasjonen for Sentinel på norsk](README.md).

I stedet for å skrive trinn kan du gjøre flyten selv og la Sentinel skrive dem.
Trykk **Ta opp en flyt** på Kort-siden, eller fra kommandolinjen:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Et nettleservindu åpnes med Playwrights opptaker slått på. Hvert klikk, hver
skrevne tekst, hvert valgte alternativ og hver avkryssede boks blir et trinn.
Den lille verktøylinjen øverst på siden legger til sjekker: at et element er
synlig, hvilken tekst det viser eller hvilken verdi det har. Lukk
nettleservinduet, så åpnes det nye kortet.

- **Ingen KI brukes.** Hvert trinn har lokatoren opptakeren fant, som
  håndskrevne alternativer, så kortet spilles av med én gang med **Kjør**.
- Nettleseren er den et kort ville kjørt i: nettleseren og enheten fra
  innstillingene, og den lagrede profilen du valgte, allerede innlogget.
- Enter trykket i et felt du nettopp fylte ut, blir en del av det trinnet
  (`submit: true`), og klikket som bare satte markøren i et felt, droppes.
- Et passord skrevet i et felt kalt «password» lagres ikke. Trinnet får
  `{{password}}`, og kortet en hemmelighet med det navnet, lest fra en variabel
  oppkalt etter kortet: se
  [Hemmeligheter og variabler](../secrets-and-variables.md#secrets-and-variables).
  Annen skrevet tekst lagres slik du skrev den.
- Bare den første fanen tas opp. Handlinger i en annen fane eller et annet
  vindu, filopplastinger og snapshot-sjekker utelates, og kortets beskrivelse
  sier det.
- Et element funnet inne i et annet, som «knappen i raden Beta», beholder
  selektoren opptakeren brukte, skrevet som en `css`-lokator med `>>` mellom
  delene.

Opptak bruker Playwrights egen opptaker, startet gjennom et internt kall som
Python-pakken til Playwright ikke dokumenterer. Hvis en Playwright-oppdatering
endrer det, sier `sentinel record` fra, og `tests/test_record_browser.py`
feiler.

## Ta opp en flyt i en app

En flyt i en Android- eller iOS-app tas opp i [Inspector](../inspector.md).
Åpne appen på enheten, åpne Inspector for den enheten (**Ta opp en flyt** på
Kort-siden tar deg dit fra en Android- eller iOS-del), og trykk **Ta opp en
flyt**. Appen åpnes på nytt fra start, slik en kjøring åpner den. Fra da av
skrives det ned hva du gjør med enheten fra siden:

| Du gjør | Trinnet |
|---|---|
| Trykker på et element på bildet | `tap the button Search`, med elementets lokatorer |
| Skriver en tekst | `type "blue" into the textbox Search records`; trykket som satte markøren i feltet, droppes |
| Trykker Enter etter å ha skrevet | Skrivetrinnet får `submit: true` |
| Sveiper, eller trykker Tilbake eller Hjem | `swipe up`, `press back` |
| Velger et element og trykker **Legg til i opptaket** | En sjekk: at det er synlig, eller hva det sier |

Trinnene vises ved siden av bildet etter hvert som de kommer, hvert med en knapp
som tar det ut igjen. **Stopp og lagre** spør etter et navn og lagrer dem som et
nytt kort for den plattformen, for appen som var på skjermen. **Kast** avslutter
opptaket og beholder ingenting.

- **Ingen KI brukes.** Hvert trinn har lokatorene sine, den første og
  reservene, så kortet spilles av med én gang med **Kjør**.
- En tekst skrevet i et passordfelt lagres ikke. Trinnet får `{{password}}` og
  kortet en hemmelighet med det navnet, som i en nettleser.
- Bare det som gjøres fra siden, skrives ned. Det du gjør i emulatorens eget
  vindu, eller på selve telefonen, blir ikke sett: trykk **Se igjen** etterpå,
  så fortsetter opptaket derfra.
- Et trykk der enheten ikke beskriver noe element, beholdes ikke, og kortets
  beskrivelse sier det. Lange trykk og dobbelttrykk tas ikke opp: legg til et
  slikt trinn for hånd.

- En iPhone sier ikke hvilket felt som har markøren: på iOS skrives en skrevet
  tekst ned når det først ble trykket på feltet.

Prøvd her med demo-appen Record Shop: på en Android 16-emulator en flyt på fem
trinn tatt opp fra siden, og på en iOS 26.5-simulator den samme flyten gjort
gjennom Inspector av et skript. Begge ble lagret og kjørt uten KI.
