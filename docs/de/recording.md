# Einen Ablauf aufnehmen

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Statt Schritte zu schreiben, können Sie den Ablauf selbst durchführen und
Sentinel sie schreiben lassen. Drücken Sie auf der Seite Karten **Einen Ablauf
aufnehmen**, oder von der Befehlszeile:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

Ein Browserfenster öffnet sich mit eingeschaltetem Recorder von Playwright.
Jeder Klick, jeder getippte Text, jede gewählte Option und jedes angekreuzte
Kästchen wird zu einem Schritt. Die kleine Werkzeugleiste oben auf der Seite
fügt Prüfungen hinzu: dass ein Element sichtbar ist, welchen Text es zeigt oder
welchen Wert es hat. Schließen Sie das Browserfenster, und die neue Karte
öffnet sich.

- **Es wird keine KI verwendet.** Jeder Schritt trägt den Locator, den der
  Recorder gefunden hat, als von Hand geschriebene Optionen, sodass die Karte
  sofort mit **Ausführen** abgespielt wird.
- Der Browser ist der, in dem eine Karte laufen würde: Browser und Gerät aus
  den Einstellungen, und das gewählte gespeicherte Profil, bereits angemeldet.
- Ein Enter in einem gerade ausgefüllten Feld wird Teil dieses Schritts
  (`submit: true`), und der Klick, der nur den Cursor in ein Feld setzte, fällt
  weg.
- Ein Passwort, das in ein Feld namens „password" getippt wird, wird nicht
  gespeichert. Der Schritt bekommt `{{password}}` und die Karte ein Geheimnis
  dieses Namens, gelesen aus einer nach der Karte benannten Variable: siehe
  [Geheimnisse und Variablen](../secrets-and-variables.md#secrets-and-variables).
  Anderer getippter Text wird so gespeichert, wie Sie ihn getippt haben.
- Nur der erste Tab wird aufgenommen. Aktionen in einem anderen Tab oder
  Fenster, Datei-Uploads und Snapshot-Prüfungen werden ausgelassen, und die
  Beschreibung der Karte sagt das.
- Ein Element, das in einem anderen gefunden wird, etwa „die Schaltfläche in
  der Zeile Beta", behält den Selektor, den der Recorder verwendet hat,
  geschrieben als `css`-Locator mit `>>` zwischen seinen Teilen.

Die Aufnahme verwendet den eigenen Recorder von Playwright, gestartet über einen
internen Aufruf, den das Python-Paket von Playwright nicht dokumentiert. Wenn
ein Playwright-Update ihn ändert, sagt `sentinel record` das, und
`tests/test_record_browser.py` schlägt fehl.

## Einen Ablauf in einer App aufnehmen

Ein Ablauf in einer Android- oder iOS-App wird im [Inspector](../inspector.md)
aufgenommen. Öffnen Sie die App auf dem Gerät, öffnen Sie den Inspector für
dieses Gerät (**Einen Ablauf aufnehmen** auf der Seite Karten führt Sie aus
einem Android- oder iOS-Bereich dorthin) und drücken Sie **Einen Ablauf
aufnehmen**. Die App wird neu geöffnet, so wie ein Lauf sie öffnet. Von da an
wird festgehalten, was Sie von der Seite aus mit dem Gerät tun:

| Sie tun | Der Schritt |
|---|---|
| Auf ein Element im Bild tippen | `tap the button Search`, mit den Locators des Elements |
| Einen Text tippen | `type "blue" into the textbox Search records`; das Tippen, das den Cursor ins Feld setzte, fällt weg |
| Nach dem Tippen Enter drücken | Der Tipp-Schritt bekommt `submit: true` |
| Wischen, oder Zurück oder Home drücken | `swipe up`, `press back` |
| Ein Element wählen und **Zur Aufnahme hinzufügen** drücken | Eine Prüfung: dass es sichtbar ist, oder was darauf steht |

Die Schritte erscheinen neben dem Bild, wie sie kommen, jeder mit einer
Schaltfläche, die ihn wieder herausnimmt. **Beenden und speichern** fragt nach
einem Namen und speichert sie als neue Karte dieser Plattform, für die App, die
auf dem Bildschirm war. **Verwerfen** beendet die Aufnahme und behält nichts.

- **Es wird keine KI verwendet.** Jeder Schritt trägt seine Locators, den
  ersten und seine Ausweichlösungen, sodass die Karte sofort mit **Ausführen**
  abgespielt wird.
- Ein in ein Passwortfeld getippter Text wird nicht gespeichert. Der Schritt
  bekommt `{{password}}` und die Karte ein Geheimnis dieses Namens, wie in
  einem Browser.
- Nur was von der Seite aus getan wird, wird festgehalten. Was Sie im eigenen
  Fenster des Emulators oder auf dem Telefon selbst tun, wird nicht gesehen:
  Drücken Sie danach **Erneut ansehen**, und die Aufnahme geht von dort weiter.
- Ein Tippen, wo das Gerät kein Element beschreibt, wird nicht behalten, und
  die Beschreibung der Karte sagt das. Langes Drücken und Doppeltippen werden
  nicht aufgenommen: Fügen Sie einen solchen Schritt von Hand hinzu.

- Ein iPhone sagt nicht, welches Feld den Cursor hat: Unter iOS wird ein
  getippter Text festgehalten, wenn zuvor auf sein Feld getippt wurde.

Hier ausprobiert mit der Demo-App Record Shop: auf einem Emulator mit Android
16 ein Ablauf von fünf Schritten, von der Seite aus aufgenommen, und auf einem
Simulator mit iOS 26.5 derselbe Ablauf, von einem Skript über den Inspector
durchgeführt. Beide wurden gespeichert und ohne KI ausgeführt.
