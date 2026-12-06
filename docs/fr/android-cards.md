# Fiches Android

Fait partie de la [documentation de Sentinel en français](README.md).

Une fiche Android teste une application sur un téléphone, une tablette ou un
émulateur. Elle s'écrit comme une fiche web : les mêmes sortes d'étapes, les
mêmes vérifications, des étapes en mots simples que Claude compile une fois, et
qui sont rejouées sans IA.

```yaml
name: Search for a record
platform: android
app:
  id: com.example.shop          # the app's package name
steps:
- type: action
  text: search for blue
- type: assert
  text: the status says 3 records
- type: action
  text: open Blue Train
- type: assert
  text: the add to basket button is enabled
```

Dans l'application web, choisissez **Android** sur la page Fiches et appuyez
sur **Nouvelle fiche**.

## Ce dont elle a besoin

- **Un appareil** : un émulateur du Device Manager d'Android Studio, ou un
  téléphone avec le débogage USB activé. `adb devices` doit le lister.
- **[Appium](https://appium.io)** avec son pilote Android :
  `npm install -g appium`, puis `appium driver install uiautomator2`. Appium a
  besoin de Java et du SDK Android (`ANDROID_HOME`).

Sentinel parle lui-même à Appium et n'ajoute aucun paquet Python pour cela.
Quand Appium ne tourne pas, une exécution le démarre et l'arrête ensuite.
[Préparer un Mac pour Android et iOS](setup-mac.md)
passe en revue toute l'installation, étape par étape.
`uv run sentinel health android` dit lesquels sont en place : voir
[Bilan de santé des plateformes](setup-mac.md#platform-health-check).

**Paramètres › Téléphones, tablettes et émulateurs**, ou `pyproject.toml` :

```toml
[tool.sentinel.mobile]
appium_url = "http://127.0.0.1:4723"
start_appium = true     # start Appium for a run when nothing answers there
device = ""             # a serial number from 'adb devices'; empty: the one connected
```

## L'application d'une fiche

| `app` | Ce que c'est |
|---|---|
| `id` | Le nom de paquet de l'application, comme `com.example.shop`. L'exécution ouvre cette application avant la première étape |
| `file` | Un fichier `.apk` à installer d'abord, sous forme de chemin depuis le dossier du projet. Vide : l'application est déjà sur l'appareil |
| `clear: true` | Les données de l'application sont effacées avant l'exécution, pour qu'elle démarre comme après son installation |
| `device` | L'appareil sur lequel s'exécuter, par son numéro de série. Vide : comme le disent les paramètres |

## Étapes dans une application

| Étape | Dans une application |
|---|---|
| Naviguer | `open the app` redémarre l'application de la fiche. Avec un lien (`open shop://records/8`), l'application ouvre ce lien ; avec un nom de paquet (`open com.android.settings`), cette application passe au premier plan |
| Action | `click` touche, `fill` saisit dans un champ (et avec `submit` appuie sur Entrée), `clear`, `check` et `uncheck` pour un interrupteur ou une case, `select`, `double_click`, `wait`, `wait_until`, et celles ci-dessous |
| Vérification | `visible`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked`, `focused`, `text`, `each_text`, `count`, `value` et `attribute`. `url` compare `package/activity`, l'écran où est l'application |

Les actions que seule une application a, aussi proposées comme actions toutes
prêtes :

| Options | Ce qu'elle fait |
|---|---|
| `verb: press`, `value: back` | Appuie sur une touche de l'appareil : `back`, `home`, `enter`, `search`, `tab`, `delete`, `menu`, `recents` et les flèches |
| `verb: swipe`, `value: up` | Fait glisser un doigt vers `up`, `down`, `left` ou `right`. Vers le haut montre ce qui est plus bas. Avec un localisateur, dans cette liste |
| `verb: long_press` | Maintient un doigt sur un élément |

**Défilement.** Une application ne garde que la partie d'une longue liste qui
est affichée. Une étape dont l'élément n'est pas à l'écran fait défiler vers le
bas, puis vers le haut, pour le chercher, avant d'échouer. Une étape marquée
`optional` et une vérification de saut ne le font pas.

## Localisateurs dans une application

Les mêmes stratégies que sur une page, lues dans ce qu'Android dit d'une vue :

| Stratégie | Trouve | Exemple |
|---|---|---|
| `test_id` | L'id de la vue, avec ou sans son paquet | `{strategy: test_id, value: search_button}` |
| `label` | Sa description de contenu, que lit un lecteur d'écran | `{strategy: label, value: Open basket}` |
| `role` | Ce qu'elle est (`button`, `textbox`, `text`, `heading`, `switch`, `checkbox`, `radio`, `img`, `combobox`, `slider`, `list`), avec `name` pour son texte | `{strategy: role, value: button, name: Search}` |
| `text` | Son texte | `{strategy: text, value: Blue Train}` |
| `placeholder` | L'indication d'un champ vide | `{strategy: placeholder, value: Search records}` |
| `xpath` | Un chemin à travers les vues, ou des conditions sur leurs attributs | `{strategy: xpath, value: "//*[contains(@text, 'Box')]"}` |

CSS, alt et title appartiennent aux pages web et ne trouvent rien dans une
application. Quand Claude compile une étape, l'id d'une vue est essayé
d'abord : il reste quand la formulation change. Les autres localisateurs sont
gardés comme solutions de repli, comme sur une page.

## Une fiche sur plusieurs plateformes

Une requête passe par l'API dans n'importe quelle fiche, donc une fiche Android
peut préparer ses données via l'API et vérifier l'application, avec les
valeurs que l'étape API a gardées. Une étape d'une fiche web peut nommer
`platform: android`, et l'exécution ouvre alors le navigateur et
l'application.

```yaml
name: An order placed through the API shows in the app
platform: android
app: {id: com.example.shop}
start_url: https://shop.example      # where a request's path is added
steps:
- type: request
  text: POST /api/orders
  options:
    body: {record_id: 8}
    save: {record: body.record}
- type: action
  text: open my orders
- type: assert
  text: the order of {{record}} is listed
```

## L'application de démonstration et sa fiche d'exemple

Sentinel est livré avec une petite application Android, le Record Shop, comme
le site de démonstration l'est pour les fiches web.
**Example: Record shop app (Android)** l'installe sur l'appareil connecté et
s'exécute dessus : la fiche la désigne par `file: sentinel:record-shop.apk`.
Son code source et son script de build sont dans `demo_app/android/`.

## Là où il n'y a pas d'appareil

Une fiche Android ou iOS qui ne trouve pas Appium ou pas d'appareil ne réussit
pas : elle se termine par une erreur qui dit ce qui manque. La plateforme d'une
fiche est un marqueur pytest, donc une machine sans appareil, comme la plupart
des machines de CI, laisse ces fiches de côté :

```bash
uv run pytest cards -m "not android and not ios"
```

## Ce que les fiches Android ne font pas encore

- Les analyses d'accessibilité, les vérifications de localisation et les
  étapes d'extraction ne fonctionnent que dans un navigateur, et
  `sentinel check` le signale.
- Une fiche libre ne fonctionne que dans un navigateur.
- Ce qui est dans une vue web d'une application n'est visible que dans la
  mesure où Android le décrit.
- Un émulateur n'est démarré par une exécution que si l'exécution le nomme :
  voir [Appareils](../devices.md).
