# Webbläsare, fönster och sessioner

En del av [dokumentationen för Sentinel på svenska](README.md).

**Webbläsare.** Väljs på sidan Inställningar (eller med
`[tool.sentinel.browser] name`), och ett kort kan göra valet själv
(`session: {browser: edge}`):

| Namn | Webbläsare | Kommer från |
|---|---|---|
| `chrome` (standard) | Google Chrome | Installerad på din dator |
| `edge` | Microsoft Edge | Installerad på din dator |
| `firefox` | Firefox | Playwrights eget bygge |
| `webkit` | Safaris motor, WebKit | Playwrights eget bygge; inte själva Safari-appen |
| `chromium` | Chromium | Playwrights eget bygge |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Versionerna som kommer efter den stabila | Installerad på din dator |

Kompilerade steg är inte bundna till en webbläsare, så samma kort körs i alla.
`uv run playwright install webkit firefox chromium` laddar ner Playwrights
byggen.

**Webbläsarversion.** En webbläsares version är den som är installerad. Chrome
och Edge körs som de är på datorn, och deras kanaler Beta, Dev och Canary är
egna webbläsare i listan ovan. Chromium, Firefox och WebKit kommer med
Playwright, en fast version per Playwright-utgåva (sidan System visar vilken).
För att använda en annan version, peka `[tool.sentinel.browser] executable_path`
på den webbläsarens program; den måste vara av samma familj som `name`.

**Enhet (responsivt läge).** `device` och `landscape`: tre skrivbordsstorlekar
och en egen, 41 telefoner och 6 surfplattor, från iPhone SE till iPhone 17 Pro
Max och från Pixel 5 till Pixel 10 Pro XL samt serierna Galaxy S, A, Z och Tab.
Telefoner och surfplattor tar skärmstorlek, user agent, pixeltäthet och
pekinmatning från Playwrights enhetslista, som Chromes responsiva läge. Firefox
tillämpar storlek, user agent och pek men kan inte växla en sida till dess
mobila layout. En sida behöver en `<meta name="viewport">`-tagg för att läggas
ut i telefonbredd, som på en riktig telefon. Ett kort kan ha en egen enhet
(`session: {device: iphone-16}`).

**User agent.** `user_agent` ersätter det som webbläsaren säger till en
webbplats att den är, för projektet eller för ett kort
(`session: {user_agent: "MyBot/1.0"}`).

**Internetanslutning.** `network`: `strong` (inte nedsaktad, standard),
`medium` (1,6 Mbit/s, 150 ms fördröjning), `weak` (500 kbit/s, 400 ms
fördröjning) eller `offline`. Offline fungerar i alla webbläsare; att sakta ner
anslutningen går bara att be Chrome, Edge och Chromium om, och en körning i en
annan webbläsare säger det och startar inte. Ett steg kan ändra anslutningen
mitt i ett kort (se
[Åtgärder på själva webbläsaren](../steps.md#actions-on-the-browser-itself)).

**Fönster.** Varje kort väljer **Synligt fönster (headed)**, standard, eller
**Dold (headless)** i sina kortinställningar (`session: {headless: true}` i
filen). `--sentinel-headless` och `--sentinel-headed` åsidosätter alla kort
under en session. På en maskin utan skärm, som CI, körs korten alltid
headless.

**Session.** Ett kort körs som standard i en **ren session**: en
engångsprofil utan kakor. För att testa bakom en inloggning, skapa en **sparad
profil** på sidan Profiler (eller
`uv run sentinel profile open work --url https://example.com/login`), logga in
för hand, stäng fönstret och välj profilen i kortets inställningar. En profils
**startsida** sparas med den och öppnas varje gång du öppnar profilens
webbläsare. Namn och startsida kan ändras senare på sidan Profiler: varje
profil sparas under ett fast id, så att byta namn behåller inloggningarna och
korten som använder den. Inloggningar hålls separat för varje webbläsare.
Sentinel behåller också profilens sessionskakor, som en webbläsare normalt
glömmer när den avslutas, så att inloggningar som bara lever i dem varar tills
webbplatsen själv avslutar sessionen.
