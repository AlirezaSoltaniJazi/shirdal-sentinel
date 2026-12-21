# Captures d'écran

Fait partie de la [documentation de Sentinel en français](README.md).

La page **Captures**, sous **Résultats** dans le menu, prend des captures
d'écran et des enregistrements de l'écran et les garde dans une bibliothèque.
Choisissez quoi capturer, puis appuyez sur **Prendre une capture d'écran** ou
**Démarrer l'enregistrement**, et sur **Arrêter l'enregistrement** pour
terminer un enregistrement. Chaque capture est enregistrée dans le dossier et
le format choisis dans les paramètres, sous un nom qui dit ce qu'elle montre.

<a id="what-it-captures"></a>

## Ce qu'elle capture

| Choix | Ce qui est capturé | Comment |
|---|---|---|
| **Écran** | L'écran entier, une fenêtre ou un onglet | Le navigateur dans lequel l'application web est ouverte demande lequel |
| **Page web** | Une page web, dans une fenêtre de navigateur à part | Le navigateur dans lequel une fiche s'exécute, en session vierge ou avec un profil enregistré |
| **Android** | Un émulateur ou un téléphone en marche | Les outils de l'appareil lui-même, par `adb` |
| **Simulateur iOS** | Un simulateur en marche | `simctl` de Xcode |

**Écran.** Les navigateurs ne laissent une page capturer l'écran que si elle
est ouverte à une adresse sûre : ouvrez donc Sentinel à `http://127.0.0.1` ou
`http://localhost`. Chrome, Edge, Firefox et Safari en sont tous capables.
**Enregistrer aussi le son** ajoute le son de l'onglet ou de l'ordinateur,
quand le navigateur le propose. Un enregistrement se termine avec
**Arrêter l'enregistrement**, ou quand vous arrêtez le partage dans la barre
du navigateur.

**Page web.** Tapez l'adresse et appuyez sur **Ouvrir la page**. La page
s'ouvre dans une fenêtre visible, où vous l'utilisez comme d'habitude : vous
connecter, faire défiler, ouvrir un menu. La capture d'écran et
l'enregistrement montrent cette fenêtre. **Fermer le navigateur** la ferme.

**Android et simulateur iOS.** Démarrez d'abord l'appareil sur la page
Appareils ; la liste montre les appareils en marche, et **Regarder à nouveau**
la relit. Android enregistre par parties de trois minutes, réunies en une
seule vidéo. Un vrai iPhone se capture depuis l'[Inspector](inspector.md), qui
l'atteint par Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Un raccourci pour une capture d'écran

Un raccourci clavier prend une capture de l'écran depuis n'importe quelle page
de Sentinel. Définissez-le sur la page Paramètres, sous **Captures d'écran** :
cliquez dans la case sous **Raccourci de capture d'écran**, puis appuyez sur
les touches ; la case montre les touches pendant que vous les tenez. Un
raccourci, c'est `Ctrl`, `Alt` ou `Command` avec une autre touche, ou une
touche de fonction. Il est conservé pour le navigateur où vous êtes, et
**Supprimer le raccourci** l'enlève.

Appuyez sur les touches, et le navigateur demande quel écran, quelle fenêtre ou
quel onglet capturer. L'image prise s'affiche ensuite par-dessus la page :
faites glisser sur la zone à garder, ou appuyez sur `Enter` pour garder l'image
entière. `Esc` ne prend aucune capture d'écran. L'image est enregistrée dans la
bibliothèque comme toutes les autres. Les touches sont entendues tant qu'une
page de Sentinel est au premier plan : un navigateur ne donne pas à une page
les touches pressées ailleurs.

<a id="file-names"></a>

## Noms des fichiers

Une capture s'appelle `image` ou `video`, puis vient l'heure à laquelle elle a
été prise, à la seconde près, puis ce qu'elle montre :

- un appareil : son modèle et son système, comme `Pixel-9-Android-16` ;
- une page web : le navigateur et sa version, après le téléphone ou la
  tablette que le navigateur imite, quand les paramètres en choisissent un ;
- l'écran : le système de l'ordinateur et sa version, comme `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Un nom déjà pris reçoit `-2`, `-3` et ainsi de suite.

<a id="formats-and-folder"></a>

## Formats et dossier

Réglés sur la page Paramètres, sous **Captures d'écran** (ou sous
`[tool.sentinel.screen_captures]`) :

| Réglage | Choix | Au départ |
|---|---|---|
| **Dossier** | Dans le projet, ou un chemin complet | `.sentinel/captures` |
| **Images** | PNG, JPEG ou WebP | PNG |
| **Qualité du JPEG et du WebP** | De 1 à 100 | 90 |
| **Vidéos** | MP4 (H.264), WebM (VP9) ou GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

Le PNG garde le texte net. Le MP4 se lit partout. Le GIF n'a pas de son et
tient dans un rapport de bogue. Sentinel convertit avec FFmpeg, fourni avec
lui dans le paquet `imageio-ffmpeg` : rien n'est installé pour cela. La vidéo
d'un appareil est déjà en MP4 : elle est donc gardée telle quelle quand le MP4
est choisi.

<a id="the-library"></a>

## La bibliothèque

Sous le panneau, **Bibliothèque** montre chaque capture du dossier, la plus
récente en premier. **Images** et **Vidéos** n'en montrent qu'une sorte, et le
champ de recherche trouve une capture par son nom. Appuyez sur une capture
pour la voir en grand, ou pour lire une vidéo ; là, elle peut être téléchargée
ou supprimée. La suppression demande d'abord confirmation. Un fichier que vous
mettez vous-même dans le dossier apparaît aussi.

<a id="drawing-on-a-picture"></a>

## Dessiner sur une image

Appuyez sur **Modifier** sur une image de la bibliothèque pour dessiner
dessus. Les outils sont en haut :

| Outil | Ce qu'il dessine |
|---|---|
| **Flèche**, **Cadre**, **Cercle** | Tiré sur l'image à la souris |
| **Stylo** | Un trait là où passe la souris |
| **Surligneur** | Une bande de couleur transparente sur ce qui compte |
| **Note** | Du texte tapé là où vous cliquez, sur une bande qui le garde lisible |
| **Masquer une donnée privée** | Une boîte noire sur un mot de passe, un nom ou une adresse |
| **Étape numérotée**, **Coche**, **Croix**, **Point d'exclamation**, **Point d'interrogation** | Une icône là où vous cliquez ; les étapes se numérotent toutes seules |

**Choisir et déplacer** prend une forme pour la déplacer, la redimensionner ou
la faire pivoter, et une couleur ou une épaisseur choisie ensuite la change.
La touche Suppr enlève les formes choisies, `Ctrl+Z` annule et `Ctrl+Shift+Z`
rétablit (`Cmd` sur un Mac).

**Enregistrer** garde l'image comme nouvelle capture à côté de l'originale,
avec `-edited` ajouté à son nom, dans le format que nomment les paramètres.
Les formes sont gardées aussi, dans `.edits` dans le dossier : rouvrir l'image
modifiée les montre, toujours déplaçables, et l'enregistrer la remplace.
L'originale n'est jamais changée. L'éditeur repose sur
[Fabric.js](https://fabricjs.com/), fourni avec Sentinel.

<a id="cutting-a-video"></a>

## Couper une vidéo

Appuyez sur **Couper** sur une vidéo de la bibliothèque pour raccourcir ses
extrémités ou en retirer des parties. Mettez la vidéo en pause là où une
partie commence ou finit ; le bouton à côté de chaque temps prend ce moment,
ou tapez le temps en secondes.

| Zone | Ce qu'elle fait |
|---|---|
| **Garder** | **Début (secondes)** et **Fin (secondes)** raccourcissent le début et la fin |
| **Couper une partie** | **De (secondes)** et **À (secondes)** choisissent une partie, et **Couper** la retire ; le bouton à côté la remet |
| **Garder le son** | Désactivé, la vidéo est enregistrée sans son |

La barre sous la vidéo montre les parties gardées, et pendant la lecture les
parties coupées sont sautées : la vidéo se joue telle qu'elle sera
enregistrée.

**Enregistrer** garde la vidéo coupée comme nouvelle capture à côté de
l'originale, avec `-edited` ajouté à son nom, dans le format que nomment les
paramètres ; FFmpeg la coupe au dixième de seconde. Les coupes sont gardées
aussi, dans `.edits` : rouvrir la vidéo coupée montre l'originale avec les
mêmes coupes, et l'enregistrer la coupe à nouveau.
