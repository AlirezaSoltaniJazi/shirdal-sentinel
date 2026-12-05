# Browser, Fenster und Sitzungen

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

**Browser.** Gewählt auf der Seite Einstellungen (oder mit
`[tool.sentinel.browser] name`), und eine Karte kann die Wahl für sich selbst
übernehmen (`session: {browser: edge}`):

| Name | Browser | Stammt von |
|---|---|---|
| `chrome` (Standard) | Google Chrome | Auf Ihrem Computer installiert |
| `edge` | Microsoft Edge | Auf Ihrem Computer installiert |
| `firefox` | Firefox | Der eigene Build von Playwright |
| `webkit` | Die Engine von Safari, WebKit | Der eigene Build von Playwright; nicht die Safari-App selbst |
| `chromium` | Chromium | Der eigene Build von Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Die Versionen, die nach der stabilen kommen | Auf Ihrem Computer installiert |

Kompilierte Schritte sind an keinen Browser gebunden, also läuft dieselbe Karte
in allen. `uv run playwright install webkit firefox chromium` lädt die Builds
von Playwright herunter.

**Browserversion.** Die Version eines Browsers ist die installierte. Chrome und
Edge laufen so, wie sie auf dem Computer sind, und ihre Kanäle Beta, Dev und
Canary sind eigene Browser in der Liste oben. Chromium, Firefox und WebKit
kommen mit Playwright, eine feste Version pro Playwright-Release (die Seite
System zeigt welche). Um eine andere Version zu verwenden, richten Sie
`[tool.sentinel.browser] executable_path` auf das Programm dieses Browsers; es
muss zur selben Familie gehören wie `name`.

**Gerät (responsiver Modus).** `device` und `landscape`: drei Desktopgrößen und
eine eigene, 41 Telefone und 6 Tablets, vom iPhone SE bis zum iPhone 17 Pro Max
und vom Pixel 5 bis zum Pixel 10 Pro XL sowie die Reihen Galaxy S, A, Z und
Tab. Telefone und Tablets übernehmen Bildschirmgröße, User Agent, Pixeldichte
und Toucheingabe aus der Geräteliste von Playwright, wie der responsive Modus
von Chrome. Firefox übernimmt Größe, User Agent und Touch, kann eine Seite aber
nicht auf ihr mobiles Layout umschalten. Eine Seite braucht ein
`<meta name="viewport">`-Tag, um sich auf Telefonbreite anzuordnen, wie auf
einem echten Telefon. Eine Karte kann ein eigenes Gerät haben
(`session: {device: iphone-16}`).

**User Agent.** `user_agent` ersetzt, was der Browser einer Website über sich
sagt, für das Projekt oder für eine Karte
(`session: {user_agent: "MyBot/1.0"}`).

**Internetverbindung.** `network`: `strong` (nicht gebremst, der Standard),
`medium` (1,6 Mbit/s, 150 ms Verzögerung), `weak` (500 kbit/s, 400 ms
Verzögerung) oder `offline`. Offline funktioniert in jedem Browser; die
Verbindung zu bremsen lässt sich nur Chrome, Edge und Chromium sagen, und ein
Lauf in einem anderen Browser sagt das und startet nicht. Ein Schritt kann die
Verbindung mitten in einer Karte ändern (siehe
[Aktionen am Browser selbst](../steps.md#actions-on-the-browser-itself)).

**Fenster.** Jede Karte wählt in ihren Karteneinstellungen **Sichtbares Fenster
(headed)**, den Standard, oder **Verborgen (headless)** (`session: {headless: true}`
in der Datei). `--sentinel-headless` und `--sentinel-headed` übersteuern jede
Karte für eine Sitzung. Auf einem Rechner ohne Bildschirm, etwa in der CI,
laufen Karten immer headless.

**Sitzung.** Eine Karte läuft standardmäßig in einer **sauberen Sitzung**: ein
Wegwerfprofil ohne Cookies. Um hinter einer Anmeldung zu testen, legen Sie auf
der Seite Profile ein **gespeichertes Profil** an (oder
`uv run sentinel profile open work --url https://example.com/login`), melden
sich von Hand an, schließen das Fenster und wählen das Profil in den
Karteneinstellungen. Die **Startseite** eines Profils wird mit ihm gespeichert
und öffnet sich jedes Mal, wenn Sie den Browser des Profils öffnen. Name und
Startseite lassen sich später auf der Seite Profile ändern: Jedes Profil wird
unter einer festen ID gespeichert, sodass eine Umbenennung seine Anmeldungen und
die Karten, die es verwenden, behält. Anmeldungen werden für jeden Browser
getrennt aufbewahrt. Sentinel behält auch die Sitzungscookies des Profils, die
ein Browser beim Beenden normalerweise vergisst, sodass Anmeldungen, die nur in
diesen leben, bestehen bleiben, bis die Website selbst die Sitzung beendet.
