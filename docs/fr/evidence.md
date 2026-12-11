# Preuves : captures d'écran, vidéo et journaux

Fait partie de la [documentation de Sentinel en français](README.md).

Réglé sur la page Paramètres (ou sous `[tool.sentinel.capture]`) :

- **Captures d'écran :** seulement quand une étape échoue (par défaut), ou
  après chaque étape.
- **Vidéo :** enregistrer chaque exécution : le navigateur d'une fiche web en
  `video.webm`, l'écran de l'appareil d'une fiche Android ou iOS en
  `device.mp4`.

Une fiche peut décider elle-même de la vidéo : **Enregistrement vidéo** dans
ses paramètres vaut **Comme dans les Paramètres**, **Toujours enregistrer** ou
**Ne jamais enregistrer** (`session: {video: true}` ou `false` dans le
fichier). Servez-vous-en pour enregistrer une fiche sans les enregistrer
toutes, ou pour tenir une fiche à l'écart des enregistrements.

Les deux sont montrés sur la page de l'exécution et rangés sous
`.sentinel/runs/<run id>/`.

**La vidéo d'un appareil** est faite avec ce que les systèmes fournissent :
l'enregistreur d'écran de l'appareil Android, atteint via `adb`, et celui de
Xcode pour un simulateur. Rien n'est installé pour cela.

- L'enregistreur d'Android termine un fichier au bout de trois minutes, donc
  une exécution plus longue arrive en plusieurs parties, `device.mp4`,
  `device-2.mp4` et ainsi de suite, chacune montrée sur la page de
  l'exécution. Une partie reste sur l'appareil pendant que l'exécution
  continue, et en est retirée ensuite.
- Une fiche qui utilise un navigateur et un appareil reçoit les deux vidéos.
- L'enregistreur de Xcode n'écrit une image que lorsque l'écran change. La
  dernière image de la vidéo d'un simulateur est donc maintenue jusqu'à la
  fin de l'exécution : une exécution sur un écran qui ne change jamais garde
  une vidéo aussi longue qu'elle, faite de cette seule image.
- L'écran d'un vrai iPhone n'est pas encore enregistré. Quand une vidéo ne peut
  pas être faite, l'exécution continue, et ses dernières lignes disent
  pourquoi.
- Une vidéo montre ce que l'écran montrait : un secret saisi dans un champ qui
  ne le masque pas peut y être lu.

Essayé ici sur un émulateur Android 16 et un simulateur iOS 26.5 avec les
fiches d'exemple : les deux vidéos ont été gardées et se lisent sur la page de
l'exécution. Pas essayé : un vrai téléphone, et une exécution de plus de trois
minutes, qui n'est testée qu'avec un enregistreur de substitution.

<a id="logs-of-a-run"></a>

## Journaux d'une exécution

Une exécution peut garder ce qui a été demandé à internet et ce qui a été noté
pendant que sa fiche s'exécutait. Chacun est un fichier sous
`.sentinel/runs/<run id>/`, lié depuis la page de l'exécution, avec les valeurs
des secrets de la fiche écrites en points.

| Quoi | Pour | Fichier | Paramètre |
|---|---|---|---|
| Journal réseau du navigateur | Fiches web | `browser.har` | `network_log` |
| Console du navigateur | Fiches web | `console.log` | `console_log` |
| Journal réseau de l'appareil | Fiches Android | `network.har` | `network_log` |
| Journal de l'application | Fiches Android et iOS | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **Le journal réseau d'un navigateur** contient chaque requête de la session
  avec ce qui a été envoyé et répondu : un fichier HAR, que les navigateurs et
  les outils d'API ouvrent. Le navigateur l'écrit lui-même, donc rien n'est
  installé et aucun proxy n'intervient. Un contenu qui n'est pas du texte,
  comme une image, est signalé mais pas gardé, et un contenu est gardé jusqu'à
  64 000 caractères.
- **La console** contient ce que les pages y ont écrit, avec la gravité de
  chaque ligne et l'endroit du script d'où elle vient, et les erreurs de
  scripts que personne n'a interceptées. Une exécution dont les pages n'ont
  rien écrit ne garde aucun fichier.
- Une fiche vérifiée dans plusieurs langues ouvre un navigateur pour chacune :
  elle garde un fichier de chaque sorte par langue, comme
  `browser-de-DE.har`.
- Le journal réseau d'un appareil Android et le journal d'une application sont
  décrits dans [Appareils](devices.md).
- Une exécution iOS ne garde pas de journal réseau. Un simulateur utilise le
  réseau du Mac lui-même, donc le lire voudrait dire régler le proxy du Mac, et
  Sentinel laisse les réglages du Mac tranquilles. La page
  [Journal réseau](devices.md#network-log) indique comment lire un
  simulateur à la main.

**Choisir pour une exécution.** **Garder** à côté des boutons d'exécution d'une
fiche dit ce que la prochaine exécution garde : vidéo, journal réseau, console,
journal de l'application. Il commence sur **Comme le disent les Paramètres et
la fiche** ; désactivez-le pour choisir. Le choix est le vôtre, reste pour les
exécutions suivantes et passe avant ce que disent les Paramètres et la fiche.
Depuis la ligne de commande :

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Essayé ici dans Chrome et Chromium avec le site de démonstration : les
requêtes avec leur contenu et une ligne de la console ont été gardées, un
secret a été écrit en points, et le choix à côté de **Exécuter** a été transmis
à l'exécution.
