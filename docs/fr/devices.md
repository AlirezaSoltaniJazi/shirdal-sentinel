# Appareils

Fait partie de la [documentation de Sentinel en français](README.md).

La page **Appareils** liste ce sur quoi les fiches Android et iOS peuvent
s'exécuter : chaque émulateur Android et simulateur iOS de cet ordinateur, et
les téléphones Android branchés. Chacun montre sa version du système et s'il
est en marche, ceux en marche d'abord.

Android et iOS ont chacun leur onglet, et la page ouvre celui qui était ouvert
en dernier.

- **Démarrer** allume un appareil, avec sa fenêtre ; la flèche à côté le démarre
  sans fenêtre. **Arrêter** l'éteint. La page suit un appareil pendant qu'il
  démarre.
- **Utiliser pour les exécutions** fait utiliser l'appareil par les exécutions
  de cette plateforme. C'est enregistré comme `device` (Android) ou
  `ios_device` (iOS) sous `[tool.sentinel.mobile]` : un émulateur par son nom,
  un simulateur par son id. Une fiche peut nommer son propre appareil dans les
  **Paramètres de la fiche**, de la même façon.
- **Une exécution démarre l'appareil qu'elle nomme** s'il est éteint, attend
  qu'il puisse recevoir une app, et le laisse en marche. Sans appareil nommé,
  une exécution utilise celui qui est en marche.

La même chose en ligne de commande :

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Plusieurs appareils à la fois

Une exécution peut utiliser plusieurs appareils, ou plusieurs navigateurs, en même temps. La page **Répartition des tests**, sous **Exécuter** dans le menu, prend les appareils et navigateurs, les fiches (aucune choisie : toutes) et une façon de les exécuter :

| Façon | Ce qu'elle fait |
|---|---|
| **Séquentiel** | Chaque fiche sur chaque appareil, un appareil après l'autre |
| **Parallèle** | Chaque fiche sur chaque appareil, tous les appareils à la fois |
| **Réparti** | Les fiches réparties entre les appareils, pour que chaque fiche tourne une fois |

**Réparti** donne la fiche la plus longue à l'appareil libre le premier, puis la suivante, jusqu'à ce qu'il ne reste aucune fiche. La durée d'une fiche vient de **Pondérer les fiches par** : ses **Dernières durées** (la médiane de ses cinq dernières exécutions ; une fiche jamais exécutée est pesée par ses étapes), ses **Étapes**, ou **Une chacune**. Cinq fiches de 10, 10, 10, 9 et 9 minutes prennent 28 minutes sur deux appareils au lieu de 48 sur un seul. **Afficher le plan** dit quel appareil exécuterait quelle fiche et combien de temps l'exécution devrait prendre, sans rien exécuter.

Une fiche tourne seulement sur les appareils ou navigateurs de sa plateforme. Les fiches d'une plateforme dont rien n'est choisi sont laissées de côté, et le plan les nomme. Les fiches API n'ont besoin d'aucun appareil : choisissez **API**, ou donnez `--on api`, pour les exécuter une fois. Chaque appareil garde ses propres ports Appium, et exécute lui-même les fiches même quand une fiche nomme un autre appareil.

La page d'une fiche exécute cette fiche de la même façon. La flèche à côté de **Exécuter** propose **Sur plusieurs appareils ou navigateurs…** : choisissez les appareils ou navigateurs de la plateforme de la fiche, puis **Séquentiel** ou **Parallèle**. Elle exécute la fiche telle qu'elle est enregistrée ; compilez-la donc d'abord.

La même chose en ligne de commande, avec `--on` une fois pour chaque appareil ou navigateur :

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` est la valeur par défaut.

<a id="real-devices"></a>

## Appareils réels

Les vrais téléphones sont aussi sur la page Appareils, avant les émulateurs et
simulateurs, avec la façon dont chacun est joint (par câble ou par le réseau)
et, quand il n'est pas prêt, ce qui lui manque encore.

**Un téléphone Android par câble.** Activez les options pour les développeurs et
le débogage USB sur le téléphone et branchez-le. Le téléphone demande s'il faut
autoriser cet ordinateur : tant que vous n'avez pas dit oui, la page l'affiche
comme *Attend un oui sur l'appareil*.

**Un téléphone Android par le réseau.** Ouvrez **Connecter un téléphone Android
par le réseau** sur la page. Les deux doivent être sur le même réseau.

1. Sur le téléphone : Paramètres › Options pour les développeurs › Débogage sans fil, activé.
2. Un téléphone jamais connecté à cet ordinateur est d'abord associé : touchez
   *Associer l'appareil avec un code d'association* sur le téléphone, et donnez
   à la page l'adresse et les six chiffres qu'il affiche.
3. Connectez-vous à l'adresse que le téléphone affiche en haut de Débogage sans
   fil.

Les téléphones qui se proposent sur le réseau sont listés avec un bouton
**Connecter**. Un téléphone branché peut aussi passer en Wi-Fi sans
association : appuyez sur **Utiliser en Wi-Fi** dans sa ligne, puis
débranchez-le. **Déconnecter** libère un téléphone du réseau.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Un vrai iPhone ou iPad** est listé dès qu'il est branché et fait confiance à
cet ordinateur ; **Associer** répond à un téléphone qui a demandé. Pour y
exécuter une fiche, il lui faut le mode développeur activé (Réglages ›
Confidentialité et sécurité sur le téléphone), et votre équipe de développeurs
Apple, pour signer l'app d'aide qui le pilote :

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Sans appareil nommé, une exécution iOS utilise le simulateur en marche, et s'il
n'y en a aucun, un iPhone prêt.

Un appareil réel n'est ni démarré ni arrêté depuis la page. Une exécution qui en
nomme un qui n'est pas prêt se termine en indiquant ce qui lui manque encore.

## Journaux des appareils

Un appareil note ce que lui et ses apps font : logcat sur Android, le journal du
système sur iOS. Appuyez sur le bouton du journal dans la ligne d'un appareil en
marche sur la page Appareils pour le lire en direct.

- **App** montre seulement ce qu'une app a écrit : son paquet sur Android, son
  nom sur iOS. La liste propose les apps installées sur l'appareil.
- **Au moins aussi grave** masque ce qui est sous un niveau : verbose, debug,
  info, warning, error, fatal.
- **Mots** garde les lignes qui contiennent chaque mot que vous tapez.
- **Pause** fige la page pendant que le journal continue d'être lu ;
  **Effacer** vide la page ; **Enregistrer** vous donne les lignes affichées
  dans un fichier.

La même chose dans un terminal, jusqu'à Ctrl-C :

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Une exécution garde le journal de son app.** Pendant qu'une fiche Android ou
iOS s'exécute, ce que l'appareil a écrit sur l'app de la fiche est gardé avec
l'exécution, et la page de l'exécution y renvoie sous le nom **Journal de
l'appareil pour l'app**. Il contient les propres lignes de l'app et les erreurs
qui la nomment, comme un plantage. Dans une app iOS, les composants d'Apple
écrivent des milliers de lignes par minute : seuls les avertissements et les
erreurs en sont gardés. Les valeurs des secrets de la fiche sont écrites en
points. Désactivez-le dans **Paramètres › Preuves**, ou :

```toml
[tool.sentinel.capture]
device_log = false
```

Le journal d'un simulateur est lu avec Xcode et celui d'un appareil Android avec
`adb`. Le journal d'un vrai iPhone est lu avec `idevicesyslog`
(`brew install libimobiledevice`), qui n'a pas pu être essayé faute de vrai
iPhone sous la main.

<a id="network-log"></a>

## Journal réseau

Ce qu'un appareil demande à internet, et ce qui revient : chaque requête avec son
adresse, ses en-têtes et son corps, et la réponse. Appuyez sur **Journal
réseau** sur la page Appareils.

Un proxy sur cet ordinateur se place entre l'appareil et internet et lit ce qui
passe. Le proxy est [mitmproxy](https://mitmproxy.org), que Sentinel lance comme
un programme à part. Installez-le une fois, d'une façon ou de l'autre :

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Deux choses sont changées sur un appareil, et la page les retire toutes les
deux ensuite :

1. **Son réglage de proxy**, pour que ses requêtes passent par le proxy.
2. **Un certificat auquel il fait confiance**, pour que les requêtes sécurisées
   (HTTPS) puissent aussi être lues. Sans lui, les requêtes apparaissent quand
   même, « non lues », avec le serveur visé. Le certificat est celui de
   Sentinel, créé une fois par personne sous `~/.sentinel/proxy` ; sa clé privée
   ne quitte jamais cet ordinateur.

| Appareil | Réglage de proxy | Certificat |
| --- | --- | --- |
| Émulateur Android sans Play Store | **Lire son réseau** | **Faire confiance au certificat** : pour toutes les apps, jusqu'à son redémarrage |
| Émulateur Android avec Play Store | **Lire son réseau** | Installé à la main sur son écran ; la page ouvre le bon endroit |
| Téléphone Android, par câble ou en Wi-Fi | **Lire son réseau** | Installé à la main sur son écran |
| Simulateur iOS | À la main : il utilise le réglage de proxy du Mac | **Faire confiance au certificat** |
| iPhone | À la main, dans ses réglages Wi-Fi | À la main, depuis `http://mitm.it` |

Là où une étape se fait à la main, la page liste ce qu'il faut toucher. Quatre
choses à savoir :

- **Un certificat installé à la main sur Android** n'est lu que par les apps
  conçues pour faire confiance à de tels certificats. Les versions de débogage
  le sont en général, et Chrome l'est. Un émulateur sans Play Store n'a pas
  cette limite, car le certificat rejoint ceux du système.
- **Chrome ne lit qu'un certificat installé à la main**, sur tout appareil : il
  apporte sa propre liste d'autorités et ne regarde pas celle du système. Pour
  lire Chrome sur un émulateur sans Play Store, choisissez aussi **L'installer à
  la main** dans le menu à côté du bouton du certificat. Les deux peuvent
  coexister.
- **Une app qui épingle son certificat** refuse celui du proxy, quoi que
  l'appareil accepte. Ses requêtes restent « non lues ».
- **Un simulateur iOS n'a pas de réseau à lui.** Il utilise celui du Mac : le
  lire signifie régler le proxy du Mac, et alors tout ce que le Mac demande
  passe aussi par le proxy. Sentinel ne change pas les réglages du Mac.

Arrêter le proxy, ou Sentinel, libère chaque appareil qui pointait vers lui. Un
appareil qui nomme encore un proxy disparu n'a pas d'internet : la page
l'affiche avec **Retirer le proxy**.

Sur la page :

- **Serveur**, **Méthode**, **Réponse** et **Mots** restreignent la liste. Les
  mots sont cherchés dans l'adresse et dans ce qui a été envoyé et répondu.
- Appuyez sur une ligne pour tout l'échange : en-têtes et corps, JSON mis en
  forme.
- **Pause**, **Effacer** et **Enregistrer**, qui vous donne un fichier HAR : les
  navigateurs et outils d'API l'ouvrent.
- **Autres appareils sur ce réseau** permet à tout appareil du réseau d'utiliser
  le proxy, ce dont un iPhone a besoin. Désactivé, seuls cet ordinateur et les
  appareils qu'il fait tourner le peuvent.

La même chose dans un terminal, jusqu'à Ctrl-C. L'appareil est libéré à la fin :

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Une exécution peut garder le journal réseau de son appareil.** Activez-le dans
**Paramètres › Preuves**, choisissez-le pour une exécution avec **Garder** à
côté des boutons Exécuter (voir
[Journaux d'une exécution](evidence.md#logs-of-a-run)), ou :

```toml
[tool.sentinel.capture]
network_log = true
```

Pendant qu'une fiche Android s'exécute, l'appareil est dirigé vers un proxy
propre à l'exécution puis détaché après, et la page de l'exécution renvoie au
**Journal réseau** sous forme de fichier HAR. Les valeurs des secrets de la fiche
sont écrites en points. Un appareil qui utilise déjà un proxy est laissé tel
quel, et quand le journal ne peut pas être gardé, l'exécution continue et ses
lignes finales disent pourquoi. Les requêtes sécurisées sont lues quand
l'appareil fait confiance au certificat, ce que la page Journal réseau met en
place. Les corps sont gardés jusqu'à 64 000 caractères ; les images et autres
contenus qui ne sont pas du texte sont signalés, pas gardés.

Le proxy écoute sur le port 8899. Un autre port :

```toml
[tool.sentinel.proxy]
port = 8900
```

Essayé ici sur des émulateurs Android 12 et Android 15 sans Play Store (proxy,
certificat parmi ceux du système, HTTPS d'une app lu, les deux retirés ; sur
Android 15 aussi le certificat installé à la main, et Chrome lu avec lui), et sur
un simulateur iOS 26.5 (certificat ajouté puis retiré, vérifié avec une requête
sécurisée via le proxy). Pas essayé : un vrai téléphone ; un vrai iPhone.

## Données des apps

Ce qu'une app garde sur son appareil : ses bases de données, ses préférences et
ses autres fichiers. Appuyez sur le bouton des données dans la ligne d'un
appareil en marche sur la page Appareils, choisissez l'app, et ses fichiers sont
listés : d'abord les bases de données, puis les préférences, puis le reste.

- **Une base de données** (SQLite, qu'utilisent aussi Room et Core Data) montre
  ses tables, chacune avec son nombre de lignes. Appuyez sur une table pour voir
  son contenu, ou écrivez votre propre requête SQL et appuyez sur **Exécuter**
  (Ctrl+Entrée). **Enregistrer les lignes** vous donne la réponse en CSV.
- **Les préférences** s'affichent en noms et valeurs : SharedPreferences sur
  Android, les valeurs par défaut de l'app sur iOS.
- **Tout autre fichier** s'affiche comme texte quand c'est du texte.
  **Télécharger** vous donne une copie de n'importe quel fichier.
- **Regarder à nouveau** copie à nouveau le fichier ouvert et relance la même
  requête ; **Continuer à regarder** le fait toutes les cinq secondes, pour
  voir ce que l'app écrit pendant que vous l'utilisez.

Seule une copie est lue. Un fichier est copié sur cet ordinateur, avec ce qu'une
base de données a écrit sans encore l'avoir mis dans le fichier lui-même, et la
copie est jetée à la fermeture de la page. Rien n'est changé sur l'appareil
depuis ici : une requête qui modifierait la base est refusée. Les 500 premières
lignes d'une réponse sont récupérées, et une requête qui dure plus de huit
secondes est interrompue.

Les apps lisibles dépendent de l'appareil :

| Appareil | Quelles apps |
| --- | --- |
| Émulateur Android sans Play Store | Toutes les apps : l'appareil donne root |
| Tout autre appareil Android | Les apps conçues pour le débogage (versions de débogage), lues en tant que l'app |
| Simulateur iOS | Toutes les apps : leur dossier est sur cet ordinateur |
| iPhone | Aucune pour l'instant |

La même chose dans un terminal :

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Les apps de démonstration Record Shop gardent de quoi regarder : leurs disques et
le panier dans une base de données (`shop.db` sur Android, `shop.sqlite` sur
iOS), et la dernière recherche dans leurs préférences. Celle d'Android est une
version de débogage.

Essayé ici sur des émulateurs Android 12 et Android 15 (l'app de démonstration
lue en tant qu'elle-même, les données de Chrome lues en root) et sur un
simulateur iOS 26.5. Pas essayé : un vrai téléphone. Ce qui n'est pas lu : une
base chiffrée, comme une base gardée avec SQLCipher, et le stockage d'une web
view sur Android, qui n'est pas du SQLite.

## Inspector

Le bouton Inspector dans la ligne d'un appareil en marche montre son écran sous
forme d'image : appuyez sur un élément pour obtenir ses localisateurs,
l'ajouter à une fiche comme étape, ou enregistrer un parcours. Il a sa propre
page : [Inspector](inspector.md).

## Ce dont la page a besoin

La page lit les outils que les systèmes apportent eux-mêmes : `adb` et
`emulator` du SDK Android (trouvés via `ANDROID_HOME`, ou à leur emplacement
habituel), et `xcrun simctl` de Xcode. Sans l'un d'eux, cette moitié de la page
indique quoi installer, et le
[bilan de santé des plateformes](setup-mac.md#platform-health-check) de la page
Système passe en revue tout ce qu'une plateforme demande. Les émulateurs se
créent dans Android Studio (Device Manager), et les simulateurs s'installent
dans Xcode (Settings › Components).

Un émulateur qui vient de démarrer peut afficher la fenêtre d'Android « System
UI isn't responding » par-dessus l'app. Une exécution y appuie sur **Wait**. Une
fenêtre qui dit que l'app testée ne répond pas est laissée telle quelle : c'est
une constatation.
