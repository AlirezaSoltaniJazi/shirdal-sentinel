# Gespeicherte Elemente

Teil der [Dokumentation von Sentinel auf Deutsch](README.md).

Ein Locator lebt in dem Schritt, der ihn verwendet. Dieselbe Schaltfläche in
zehn Karten sind zehn Kopien ihres Locators. Ein gespeichertes Element bewahrt
den Locator einmal auf, unter einem Namen, und Schritte verwenden ihn über
diesen Namen. Wenn sich die App ändert, wird das Element an einer Stelle
geändert, und jeder Schritt, der es nennt, folgt.

Eine App, die es für Web, Android und iOS gibt, hat dasselbe Element dreimal,
auf jeder Plattform anders gefunden. Ein gespeichertes Element hält einen
Locator für jede Plattform, oder einen gemeinsamen für alle.

## Die Bibliothek

**Locators › Gespeicherte Elemente** listet die Bibliothek. **Alle**,
**Gemeinsam**, **Web**, **Android** und **iOS** zeigen die Elemente, die dort
einen Locator haben, und die Suche schaut in Namen, in das, was ein Element
ist, und in die Locators.

- **Ein Element hinzufügen** fragt nach einem Namen, danach, was das Element
  ist, und nach seinen Locators für jeden Ort: einer pro Zeile, geschrieben als
  `{strategy: test_id, value: search}`. Der erste wird zuerst versucht, die
  anderen, wenn er nichts findet.
- **Gemeinsam** dient jeder Plattform, die keinen eigenen Locator hat. Der
  eigene Locator einer Plattform kommt vor dem gemeinsamen.
- Die Schaltflächen einer Zeile kopieren `element: its_name` für die Optionen
  eines Schritts, ändern das Element und entfernen es. Eine Zeile sagt, wie
  viele Schritte es verwenden; der Name eines verwendeten Elements kann nicht
  geändert werden.

Im [Inspector](../inspector.md) speichert **Als Element speichern** ein
ausgewähltes Element mit den Locators, die der Inspector gefunden hat: für die
Plattform, auf der es ausgewählt wurde, oder als gemeinsam. Gemeinsam behält
nur, was überall dasselbe bedeutet (eine ID, ein Label, eine Rolle, ein Text,
ein Platzhalter), denn ein Pfad durch den Bildschirm einer Plattform findet auf
einer anderen nichts. Unter einem vorhandenen Namen zu speichern fügt dem
Element diesen Ort hinzu.

## In einer Karte

Ein Schritt nennt das Element in seinen Optionen:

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

Ein solcher Schritt verwendet Claude nie. Dieselben Schritte laufen in einer
Webkarte, einer Android-Karte und einer iOS-Karte: Jede findet das Element über
den Locator ihrer Plattform.

- Die Locators werden **bei jedem Lauf des Schritts** aus der Bibliothek
  gelesen, sodass eine Änderung in der Bibliothek keine Karte erneut bearbeiten
  oder kompilieren lässt.
- Ein Schritt, der ein nicht gespeichertes Element nennt, oder eines ohne
  Locator für seine Plattform und ohne gemeinsamen, schlägt mit einer Zeile
  fehl, die das sagt. `sentinel check` sagt dasselbe vor einem Lauf.
- Ein Schritt, der ein Element nennt, wird nicht von selbst repariert, wenn
  seine Locators nicht mehr passen: Ändern Sie das Element in der Bibliothek.

## Die Datei

Die Bibliothek ist eine Datei unter den Karten, `cards/elements.yaml`, also
wird sie wie die Karten committet und geteilt. Sie lässt sich von Hand
bearbeiten:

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

Ein Ort nimmt einen Locator oder eine Liste. Eine persönliche Karte unter
`cards/local` liest dieselbe Datei.

Hier ausprobiert mit der Demo-Website und der Demo-App Record Shop: Elemente auf
der Seite hinzugefügt, eine Webkarte, die sie nennt, ohne KI ausgeführt, und
eine Reihe von Schritten auf den Stellvertretern eines Android-Geräts und eines
iPhones aus einer Bibliothek ausgeführt.
