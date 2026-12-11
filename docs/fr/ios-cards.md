# Fiches iOS

Fait partie de la [documentation de Sentinel en français](README.md).

Une fiche iOS teste une application sur un simulateur d'iPhone. Elle s'écrit
comme une fiche Android, et comme une fiche web : les mêmes types d'étapes et
de vérifications, des étapes en mots simples que Claude compile une fois, et
des relectures sans IA.

```yaml
name: Search for a record
platform: ios
app:
  id: com.example.shop          # the app's bundle id
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: action
  text: go back
```

## Ce qu'il lui faut

- **Un Mac avec Xcode**, et **un simulateur en marche** : démarrez-en un depuis
  Xcode (Open Developer Tool › Simulator), ou avec
  `xcrun simctl boot "iPhone 17"`.
- **[Appium](https://appium.io)** avec son pilote iOS :
  `npm install -g appium`, puis `appium driver install xcuitest`.

`uv run sentinel health ios` dit lesquels sont en place : voir
[Bilan de santé des plateformes](setup-mac.md#platform-health-check). Les
installer étape par étape :
[Préparer un Mac pour Android et iOS](setup-mac.md).

Une exécution utilise le simulateur en marche, ou démarre celui qu'elle nomme
(voir [Appareils](devices.md)), sans sa fenêtre. La première exécution sur
un simulateur prend quelques minutes : Appium construit l'application d'aide
qui le pilote. Les exécutions suivantes démarrent en quelques secondes.

```toml
[tool.sentinel.mobile]
ios_device = ""    # the id of a simulator, from 'xcrun simctl list devices'; empty: the one running
```

## Ce qui diffère d'Android

| | Sur iOS |
|---|---|
| `app.id` | Le bundle id de l'application |
| `app.file` | Un dossier `.app` construit pour le simulateur, ou un `.zip` ou `.ipa` de celui-ci |
| `app.clear` | Avec `app.file`, l'application est supprimée puis réinstallée, sur un simulateur comme sur un iPhone. Sans lui, ce que l'application a conservé est effacé : sur un simulateur seulement. Ce que l'application a mis dans le trousseau reste dans les deux cas |
| `app.device` | L'id d'un simulateur |
| Touches (`verb: press`) | `enter`, `home` et `back`. Un iPhone n'a pas de touche Retour : `back` touche le bouton retour de l'écran, et échoue sur un écran qui n'en a pas |
| `verb: select` | Tourne aussi une roue de sélection jusqu'à la ligne qui affiche la valeur, écrite comme la roue l'affiche. L'étape vise la roue, par exemple `(//XCUIElementTypePickerWheel)[2]` pour la deuxième roue d'une date, ou le champ qui l'ouvre. `verb: fill` sur une roue la tourne aussi |
| `verb: type`, `verb: fill` | Le texte va dans le champ qui prend le clavier quand l'élément est touché. Quand iOS ne désigne aucun champ, comme pour un code saisi dans des cases, il va à l'élément que l'étape a trouvé |
| `verb: scroll_to`, `value: bottom` | Fait défiler la page par à-coups jusqu'à ce qu'elle ne bouge plus, pendant deux minutes au plus |
| Vérification `url` | Compare `bundle id/title of the screen` |

Les localisateurs lisent ce qu'iOS dit d'une vue :

| Stratégie | Correspond à |
|---|---|
| `test_id` | L'identifiant d'accessibilité de la vue |
| `label` | Son libellé d'accessibilité, que VoiceOver prononce |
| `role` | Ce qu'elle est (`button`, `link`, `textbox`, `text`, `heading`, `switch`, `img`, `slider`, `combobox`, `list`, `dialog`), avec `name` pour son texte |
| `text` | Son libellé ; pour un champ, ce qu'il contient |
| `placeholder` | Le texte indicatif d'un champ vide |
| `xpath` | Un chemin à travers les vues, comme `//XCUIElementTypeButton[@name='buy']` |

Balayer, appuyer longuement, faire défiler jusqu'à un élément plus bas et
utiliser l'API dans la même fiche fonctionnent comme sur Android.

## L'application de démonstration et sa fiche d'exemple

L'application de démonstration Record Shop existe aussi pour iOS. **Example:
Record shop app (iOS)** l'installe sur le simulateur en marche
(`file: sentinel:record-shop-ios.zip`) et exécute les mêmes étapes que
l'exemple Android. Son code source et son script de construction sont dans
`demo_app/ios/`.

## Ce que les fiches iOS ne font pas encore

- Un vrai iPhone peut être choisi et une exécution signe pour votre équipe
  Apple (voir [Appareils réels](devices.md#real-devices)), mais aucun vrai
  iPhone n'était sous la main pour l'essayer : les fiches iOS ont été
  construites et testées sur des simulateurs.
- Un simulateur n'est démarré par une exécution que si l'exécution le nomme :
  voir [Appareils](devices.md).
- Comme sur Android : pas d'analyses d'accessibilité, de vérifications de
  localisation, d'étapes d'extraction, ni de fiches libres.
