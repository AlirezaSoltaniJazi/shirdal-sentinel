# Inspector

Del av [Sentinel-dokumentasjonen på norsk](README.md).

Hvilken lokator finner et element? Inspector viser en side i en nettleser,
eller skjermen på en enhet, som et bilde. Trykk på et element, og du får
lokatorene for det. Åpne den med **Inspector** på siden Kort, eller med
Inspector-knappen på raden til en enhet som kjører på siden Enheter, og velg en
nettleser eller en enhet øverst.

- **Velge et element.** Trykk på et element i bildet. Siden markerer det og
  viser hva det er: sort, id, tekst, etikett, hint og tilstand. Under står
  lokatorene som finner det og ingenting annet, i den rekkefølgen et kort
  prøver dem: den første er hovedlokatoren, resten er reservene.
- **Et trykk på en del av en kontroll velger kontrollen.** En knapp er ofte
  laget av mindre biter, som en span som tegner ordene. Id-en, navnet og test
  id-en (`data-testid`) sitter på knappen, så et trykk hvor som helst inne i
  en knapp, en lenke eller et felt velger den, og et trykk på en etikett
  velger feltet dens. **Velg bare den delen** gir deretter selve biten. En bit
  med egen test id velges som den er.
- **Hva som holder det** velger elementet det valgte ligger i, som raden til
  en tekst. **Alle elementer** viser dem alle, for et element som er vanskelig
  å nå.
- **Legg til et kort** gjør det til et trinn: et klikk eller trykk, skrevet
  tekst, en sjekk av at det er synlig, eller en sjekk av hva det viser.
  Trinnet havner sist i et kort for den plattformen, eller i et nytt kort: for
  appen på skjermen, eller et som først åpner siden.
- Kopieringsknappen ved siden av en lokator kopierer den som
  `locator: {...}`, til å lime inn i valgene til et trinn under **Detaljer**.
- **Lagre som et element** lagrer det valgte elementet under et navn i
  biblioteket med [lagrede elementer](saved-elements.md), for denne
  plattformen eller som felles, slik at trinn bruker det med det navnet.
- **Klikk på siden** (på en enhet: **Trykk på skjermen**) gjør et trykk på
  bildet til et klikk eller et trykk. Pilene ruller eller sveiper, og knappene
  ved siden av går tilbake, trykker Enter, laster siden på nytt eller trykker
  Hjem. Tekst skrevet under går til feltet som har markøren. Etter hver av
  disse handlingene leses bildet på nytt. **Se igjen** leser det på nytt etter
  en endring som skjedde av seg selv.

**Ta tiden**, over lokatorene til et valgt element, prøver hver av dem nå og
skriver ved siden av hvor lang tid søket tok: midterste av fem forsøk, og hvor
mange elementer den finner når det ikke er ett.

- **I en nettleser** spørres siden for hver lokator, så hver har sin egen tid,
  og en treg en synes.
- **På en enhet** leser Sentinel skjermen én gang og søker i det den leste.
  Lesingen tar nesten all tiden og er den samme uansett lokator: siden sier
  hvor lang tid den tok, og tiden ved hver lokator er bare søket. På en enhet
  er altså ingen lokator den trege, og den du bør velge, er den som fortsatt
  finner elementet når appen endrer seg: en id før en tekst, en tekst før en
  sti.

Et trinn som legges til her, har lokatorene sine som valg, så det bruker
aldri Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Hver lokator prøves på siden eller skjermen før den vises, som lokatorene til
et kompilert trinn: en id eller et navn som flere elementer deler, utelates.
Et element uten egen id, tekst eller etikett finnes bare via plassen sin i
treet, noe som brekker når oppsettet endres.

**En nettleser.** Skriv en adresse og trykk **Åpne**. Nettleseren er den et
kort kjører i, etter innstillingene, og **Nettleserøkt** åpner den med en
lagret profil, allerede innlogget. Den har ikke noe vindu: bildet på siden er
nettleseren. **Vis vinduet** åpner den med eget vindu, for å bruke siden der
også; trykk deretter **Se igjen**. Det som vises, er det som er synlig i
vinduet: rull for å nå resten. Det som ligger i en innebygd side (en iframe),
vises ikke: rammen er ett element.

**En enhet.** Siden trenger Appium, som kortene, og holder enheten så lenge
den er åpen. Å se endrer ingenting på enheten. Et kort som kjører på den
enheten, tar den over; **Se igjen** kobler seg til enheten på nytt.

**Skjermbilder og opptak.** **Ta et skjermbilde** og **Start opptak**, øverst,
fanger siden eller skjermen som Inspector viser; **Stopp opptak** avslutter
opptaket. Begge tas vare på i biblioteket [Skjermklipp](captures.md) og får
navn slik siden Skjermklipp gir sine navn. En ekte iPhone fanges bare her:
Appium tar den opp, i høyst en halvtime, med et program som heter `ffmpeg`. En
Appium som Sentinel starter, får låne FFmpeg-en som følger med Sentinel; en du
starter selv, trenger FFmpeg i sin PATH (`brew install ffmpeg`). En
Android-enhet og en iOS-simulator tas opp slik siden Skjermklipp tar dem opp.

Prøvd her i Chrome med demonettstedet, og på en Android 16-emulator og en
iOS 26.5-simulator med demoappen Record Shop: på hver av dem besto et kort
bygd bare med Inspector uten KI. Ikke prøvd: en ekte telefon; en ekte
iPhone.
