# Nettleser, vindu og økter

Del av [dokumentasjonen for Sentinel på norsk](README.md).

**Nettleser.** Velges på Innstillinger-siden (eller med
`[tool.sentinel.browser] name`), og et kort kan ta valget selv
(`session: {browser: edge}`):

| Navn | Nettleser | Kommer fra |
|---|---|---|
| `chrome` (standard) | Google Chrome | Installert på datamaskinen din |
| `edge` | Microsoft Edge | Installert på datamaskinen din |
| `firefox` | Firefox | Playwrights eget bygg |
| `webkit` | Safaris motor, WebKit | Playwrights eget bygg; ikke selve Safari-appen |
| `chromium` | Chromium | Playwrights eget bygg |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Versjonene som kommer etter den stabile | Installert på datamaskinen din |

Kompilerte trinn er ikke knyttet til en nettleser, så det samme kortet kjører i
alle. `uv run playwright install webkit firefox chromium` laster ned Playwrights
bygg.

**Nettleserversjon.** En nettlesers versjon er den som er installert. Chrome og
Edge kjører slik de er på datamaskinen, og kanalene Beta, Dev og Canary er egne
nettlesere i listen over. Chromium, Firefox og WebKit kommer med Playwright, én
fast versjon per Playwright-utgivelse (System-siden viser hvilken). For å bruke
en annen versjon, pek `[tool.sentinel.browser] executable_path` på programmet
til den nettleseren; den må være av samme familie som `name`.

**Enhet (responsiv modus).** `device` og `landscape`: tre
skrivebordsstørrelser og én egendefinert, 41 telefoner og 6 nettbrett, fra
iPhone SE til iPhone 17 Pro Max og fra Pixel 5 til Pixel 10 Pro XL samt
seriene Galaxy S, A, Z og Tab. Telefoner og nettbrett tar skjermstørrelse, user
agent, pikseltetthet og berøringsinndata fra Playwrights enhetsliste, som
Chromes responsive modus. Firefox bruker størrelse, user agent og berøring, men
kan ikke bytte en side til mobiloppsettet. En side trenger en
`<meta name="viewport">`-tagg for å legge seg ut i telefonbredde, som på en ekte
telefon. Et kort kan ha sin egen enhet (`session: {device: iphone-16}`).

**User agent.** `user_agent` erstatter det nettleseren sier til et nettsted at
den er, for prosjektet eller for ett kort
(`session: {user_agent: "MyBot/1.0"}`).

**Internettforbindelse.** `network`: `strong` (ikke bremset, standard),
`medium` (1,6 Mbit/s, 150 ms forsinkelse), `weak` (500 kbit/s, 400 ms
forsinkelse) eller `offline`. Frakoblet virker i alle nettlesere; å bremse
tilkoblingen kan bare Chrome, Edge og Chromium be om, og en kjøring i en annen
nettleser sier fra og starter ikke. Et trinn kan endre tilkoblingen midt i et
kort (se [Handlinger på selve nettleseren](../steps.md#actions-on-the-browser-itself)).

**Vindu.** Hvert kort velger **Synlig vindu (headed)**, standard, eller
**Skjult (headless)** i kortinnstillingene (`session: {headless: true}` i
filen). `--sentinel-headless` og `--sentinel-headed` overstyrer alle kort for
én økt. På en maskin uten skjerm, som CI, kjører kortene alltid headless.

**Økt.** Et kort kjører som standard i en **ren økt**: en engangsprofil uten
informasjonskapsler. For å teste bak en innlogging, lag en **lagret profil** på
Profiler-siden (eller
`uv run sentinel profile open work --url https://example.com/login`), logg inn
for hånd, lukk vinduet og velg profilen i kortinnstillingene. En profils
**startside** lagres med den og åpnes hver gang du åpner profilens nettleser.
Navn og startside kan endres senere på Profiler-siden: hver profil lagres under
en fast id, så å gi den nytt navn beholder innlogginger og kortene som bruker
den. Innlogginger holdes atskilt for hver nettleser. Sentinel beholder også
profilens øktinformasjonskapsler, som en nettleser vanligvis glemmer når den
avsluttes, slik at innlogginger som bare lever i dem, varer til nettstedet selv
avslutter økten.
