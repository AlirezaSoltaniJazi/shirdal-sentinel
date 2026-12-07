# Inspector

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Welcher Locator findet ein Element? Der Inspector zeigt eine Seite in einem
Browser, oder den Bildschirm eines Geräts, als Bild. Drücken Sie auf ein Element
darin, und Sie bekommen seine Locators. Öffnen Sie ihn mit **Inspector** auf der
Seite Karten, oder mit der Inspector-Schaltfläche in der Zeile eines laufenden
Geräts auf der Seite Geräte, und wählen Sie oben einen Browser oder ein Gerät.

- **Ein Element wählen.** Drücken Sie auf ein Element im Bild. Die Seite
  markiert es und zeigt, was es ist: seine Art, ID, Text, Label, Hinweis und
  Zustand. Darunter stehen die Locators, die es finden und nichts anderes, in
  der Reihenfolge, in der eine Karte sie versucht: Der erste ist der primäre
  Locator, die anderen sind seine Ausweichlösungen.
- **Ein Druck auf einen Teil eines Steuerelements wählt das Steuerelement.**
  Eine Schaltfläche ist oft aus kleineren Teilen gebaut, etwa einem span, das
  ihre Worte zeichnet. ID, Name und Test-ID (`data-testid`) liegen auf der
  Schaltfläche, also wählt ein Druck irgendwo in einer Schaltfläche, einem Link
  oder einem Feld dieses, und ein Druck auf ein Label wählt sein Feld. **Nur
  diesen Teil wählen** gibt dann das Teil selbst. Ein Teil mit einer eigenen
  Test-ID wird so gewählt, wie es ist.
- **Was es enthält** wählt das Element, in dem das gewählte sitzt, etwa die
  Zeile eines Texts. **Alle Elemente** listet sie alle, für eines, das schwer
  zu drücken ist.
- **Zu einer Karte hinzufügen** macht einen Schritt daraus: einen Klick oder
  ein Tippen, getippten Text, eine Prüfung, dass es sichtbar ist, oder eine
  Prüfung dessen, was darauf steht. Der Schritt kommt ans Ende einer Karte
  dieser Plattform, oder in eine neue Karte: für die App, die auf dem
  Bildschirm ist, oder eine, die zuerst die Seite öffnet.
- Die Kopieren-Schaltfläche neben einem Locator kopiert ihn als
  `locator: {...}`, zum Einfügen in die Optionen eines Schritts unter
  **Details**.
- **Als Element speichern** bewahrt das gewählte Element unter einem Namen in
  der Bibliothek der [gespeicherten Elemente](saved-elements.md) auf, für diese
  Plattform oder als gemeinsam, sodass Schritte es über diesen Namen verwenden
  können.
- **Auf die Seite klicken** (auf einem Gerät: **Auf den Bildschirm tippen**)
  macht aus einem Druck auf das Bild einen Klick oder ein Tippen. Die Pfeile
  scrollen oder wischen, und die Schaltflächen daneben gehen zurück, drücken
  Enter, laden die Seite neu oder drücken Home. Ein darunter getippter Text
  geht in das Feld, das den Cursor hat. Nach jedem davon wird das Bild neu
  gelesen. **Erneut ansehen** liest es, nachdem sich etwas von selbst geändert
  hat.

**Messen**, über den Locators eines gewählten Elements, versucht jeden jetzt
und schreibt daneben, wie lange das Finden dauerte: die Mitte aus fünf
Versuchen, und wie viele Elemente er findet, wenn es nicht eines ist.

- **In einem Browser** wird die Seite nach jedem Locator gefragt, also hat
  jeder eine eigene Zeit, und ein langsamer fällt auf.
- **Auf einem Gerät** liest Sentinel den Bildschirm einmal und schaut in das
  Gelesene. Das Lesen braucht fast die ganze Zeit und ist gleich, welcher
  Locator auch verwendet wird: Die Seite sagt, wie lange es dauerte, und die
  Zeit neben jedem Locator ist allein das Schauen. Auf einem Gerät ist also
  kein Locator der langsame, und der zu wählende ist der, der das Element
  weiter findet, wenn sich die App ändert: eine ID vor einem Text, ein Text vor
  einem Pfad.

Ein hier hinzugefügter Schritt trägt seine Locators als Optionen, also
verwendet er Claude nie:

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

Jeder Locator wird auf der Seite oder dem Bildschirm ausprobiert, bevor er
gelistet wird, so wie die Locators eines kompilierten Schritts: Eine ID oder
ein Name, den mehrere Elemente teilen, wird weggelassen. Ein Element ohne
eigene ID, eigenen Text oder eigenes Label wird nur über seinen Platz im Baum
gefunden, was bricht, wenn sich das Layout ändert.

**Ein Browser.** Tippen Sie eine Adresse und drücken Sie **Öffnen**. Der
Browser ist der, in dem eine Karte läuft, wie die Einstellungen sagen, und
**Browsersitzung** öffnet ihn mit einem gespeicherten Profil, bereits
angemeldet. Er hat kein Fenster: Das Bild auf der Seite ist der Browser. **Sein
Fenster zeigen** öffnet ihn mit eigenem Fenster, um die Seite auch dort zu
bedienen; drücken Sie danach **Erneut ansehen**. Gelistet wird, was im Fenster
zu sehen ist: Scrollen Sie, um den Rest zu erreichen. Was in einer
eingebetteten Seite (einem iframe) ist, wird nicht gelistet: Der Frame ist ein
Element.

**Ein Gerät.** Die Seite braucht Appium, wie Karten auch, und hält das Gerät,
solange sie offen ist. Das Ansehen ändert nichts auf dem Gerät. Eine Karte, die
auf diesem Gerät läuft, übernimmt es; **Erneut ansehen** erreicht das Gerät neu.

**Screenshots und Aufnahmen.** **Screenshot aufnehmen** und
**Aufnahme starten**, oben, halten die Seite oder den Bildschirm fest, die der
Inspector zeigt; **Aufnahme beenden** beendet die Aufnahme. Beides wird in der
Bibliothek [Bildschirmaufnahmen](captures.md) aufbewahrt und so benannt, wie
die Seite Bildschirmaufnahmen ihre Aufnahmen benennt. Ein echtes iPhone wird
nur hier aufgenommen: Appium nimmt es auf, höchstens eine halbe Stunde lang,
mit einem Programm namens `ffmpeg`. Ein Appium, das Sentinel startet, bekommt
das FFmpeg geliehen, das mit Sentinel kommt; eines, das Sie selbst starten,
braucht FFmpeg in seinem PATH (`brew install ffmpeg`). Ein Android-Gerät und
ein iOS-Simulator werden so aufgenommen, wie die Seite Bildschirmaufnahmen sie
aufnimmt.

Hier ausprobiert in Chrome mit der Demo-Website und auf einem Emulator mit
Android 16 und einem Simulator mit iOS 26.5 mit der Demo-App Record Shop: Auf
jedem bestand eine allein mit dem Inspector gebaute Karte ohne KI. Nicht
ausprobiert: ein echtes Telefon; ein echtes iPhone.
