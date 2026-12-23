## Commencer ici {#start-here}

Une **fiche** est un cas de test : une liste d'étapes qu'un navigateur exécute
dans l'ordre. Une fiche réussit quand chaque étape a fait ce qu'elle devait.

Il y a trois façons de créer une fiche. Toutes trois aboutissent à la même chose,
une liste d'étapes que vous pouvez lire, modifier et exécuter.

| Façon | Ce que vous faites | Idéal pour |
|---|---|---|
| Écrire les étapes | Vous ajoutez les étapes une à une et dites en mots simples ce que fait chacune | Un contrôle total |
| La décrire | Vous écrivez tout le test sous forme d'un court texte ; Claude en déduit les étapes | Une première version rapide |
| L'enregistrer | Vous faites le parcours vous-même dans un navigateur ou sur un appareil ; chaque clic ou toucher devient une étape | Les longs parcours, sans IA |

Créez une fiche avec **Nouvelle fiche** ou **Enregistrer un parcours** sur la
page Fiches.

Claude n'est utilisé que lorsqu'une étape est nouvelle ou a été modifiée. Il
regarde la page une fois, trouve l'élément que vise l'étape et l'enregistre dans
la fiche. Ensuite la fiche se rejoue sans Claude : les exécutions sont rapides et
ne coûtent rien.

### Plateformes

La page Fiches a une section par plateforme : **Web**, **API**, **Android** et
**iOS**. Les fiches Web testent des pages dans un navigateur. Les fiches API
appellent le serveur derrière l'app : voir **Fiches API** plus bas. Les fiches
Android testent une app sur un téléphone ou un émulateur, et les fiches iOS sur
un simulateur d'iPhone : voir **Fiches Android** et **Fiches iOS** plus bas.
**Nouvelle fiche** demande de quelle plateforme est la nouvelle fiche.

## Étapes {#steps}

Chaque étape a un type. Le type décide ce que l'étape peut faire et si elle a
besoin de Claude.

| Type | Ce qu'elle fait | Exemple | Utilise Claude |
|---|---|---|---|
| Naviguer | Ouvre une adresse | `open example.com/login` | Jamais |
| Action | Clique, saisit, choisit, coche, appuie sur une touche, attend | `click Sign in` | Une fois |
| Vérification | Vérifie quelque chose sur la page | `the title contains Welcome` | Une fois |
| Accessibilité | Analyse la page à la recherche de problèmes d'accessibilité | `page meets WCAG 2.2 AA` | Jamais |
| Extraire | Enregistre un tableau, une liste ou un formulaire dans un fichier | `save every order to orders.csv` | Une fois |
| Requête | Appelle l'API d'un serveur | `GET /api/orders` | Jamais |

Une étape est une instruction. « Se connecter en admin » fait trois étapes :
saisir le nom, saisir le mot de passe, cliquer sur le bouton.

Une étape marquée **À compiler** est nouvelle ou a été modifiée : appuyez sur
**Compile & run** et Claude la compile. Une étape marquée **Compilée** se rejoue
telle quelle.

Dans **Détails**, vous pouvez donner vous-même son localisateur à une étape, sous
forme d'options. Une telle étape n'utilise jamais Claude. Les fiches enregistrées
sont écrites ainsi.

### Éléments enregistrés

Un localisateur que partagent plusieurs étapes est gardé une seule fois, sous un
nom. **Localisateurs › Éléments enregistrés** est la bibliothèque : un élément a
un localisateur pour **Web**, **Android** et **iOS**, ou un localisateur
**Commun** pour chaque plateforme qui n'en a pas de propre. Ajoutez-en un là, ou
avec **Enregistrer comme élément** sur un élément choisi dans l'Inspector. Une
étape l'utilise dans ses options sous la forme `element: its_name`, et n'utilise
jamais Claude. Les mêmes étapes s'exécutent alors sur chaque plateforme, et
quand l'élément change dans la bibliothèque, chaque étape qui le nomme suit.

**Localisateurs › Vitesse** montre combien de temps chaque étape a mis à trouver
son élément lors des exécutions passées : son temps habituel, son plus lent et le
localisateur qui l'a trouvé, l'étape la plus lente en premier. Le temps inclut
l'attente d'une page encore en chargement.

### Inspector

Pour trouver un localisateur sans l'écrire, appuyez sur **Inspector** sur la
page Fiches. Choisissez **Un navigateur**, saisissez une adresse et appuyez sur
**Ouvrir** : la page s'affiche comme une image. Appuyez sur un élément pour voir
ce que c'est et les localisateurs qui le trouvent, lui et rien d'autre. Appuyer
sur une partie d'un bouton, d'un lien ou d'un champ choisit ce contrôle, celui
qui porte le test id. **Ajouter à une fiche** en fait une étape (un clic, un
texte saisi ou une vérification) dans une fiche de votre choix ou dans une
nouvelle qui ouvre d'abord la page.
**Cliquer sur la page**, les flèches et la saisie parcourent le site depuis
l'image ; **Session du navigateur** ouvre la page avec un profil enregistré,
connecté. **Les chronométrer** essaie chaque localisateur de l'élément choisi et
montre combien de temps la recherche a pris.
La même page regarde l'écran d'un appareil Android ou d'un simulateur iOS.
**Prendre une capture d'écran** et **Démarrer l'enregistrement** gardent la
page ou l'écran dans la bibliothèque des Captures ; c'est la seule façon de
capturer un vrai iPhone.

### Actions sur le navigateur lui-même

Certaines actions ne portent pas sur un élément : actualiser la page, une
actualisation forcée (sans le cache du navigateur), effacer les cookies, changer
la connexion internet, défiler jusqu'en haut ou en bas de la page. Ajoutez une
étape Action, ouvrez ses **Détails** et choisissez-en une sous **Action prête à
l'emploi**. Celles-ci n'utilisent jamais Claude.

### Fiches API

Une fiche API appelle le serveur derrière l'app et vérifie ce qu'il répond. Aucun
navigateur ne s'ouvre et Claude n'est jamais utilisé. Choisissez **API** sur la
page Fiches et appuyez sur **Nouvelle fiche** ; donnez-lui l'adresse de l'API,
pour qu'une étape puisse nommer un chemin.

- **Une étape Requête** envoie une requête. Écrivez la méthode et l'adresse
  comme texte de l'étape, par exemple `POST /api/login`. Sous **Détails** se
  trouvent les en-têtes, le corps, le statut que la réponse doit avoir (vide :
  tout statut inférieur à 400 réussit) et ce qu'il faut garder de la réponse.
- **Les paramètres de requête** vont dans *Valeurs de requête*, un par ligne,
  par exemple `genre = Jazz`. Ils sont ajoutés à l'adresse après le point
  d'interrogation.
- **Une étape Vérification** vérifie la réponse de la requête qui la précède :
  son statut, un en-tête, le corps ou un de ses champs, sa forme, le temps qu'elle
  a pris ou sa taille. Un champ se désigne par sa place, par exemple
  `user.name`, `items[0].id`, `items.length` (combien d'éléments) ou
  `title.length` (combien de caractères).
- **Le schéma d'une réponse.** Choisissez *Schéma (JSON Schema)* et collez un
  JSON Schema : il dit quels champs doivent être présents et de quel type. Une
  exécution signale chaque endroit où la réponse s'en écarte.
- **Un jeu de données.** Une fiche API a des lignes de données comme toute autre
  fiche. Utilisez `{{column}}` dans une adresse, une valeur de requête, un corps
  ou une valeur attendue, et la fiche s'exécute une fois par ligne.
- **Garder une valeur.** Sous *Garder de la réponse*, écrivez un nom et la place
  de sa valeur, par exemple `token = body.token`. Chaque étape suivante l'utilise
  sous la forme `{{token}}`. Une place est `status`, `time`, `url`,
  `header.<name>`, `cookie.<name>`, `body` ou `body.<field>`.

La page de l'exécution montre chaque requête avec sa réponse. Les secrets de la
fiche, une valeur gardée qui porte un nom de secret (comme `token`) et les
en-têtes comme `Authorization` s'affichent sous forme de points.

**L'API et le navigateur dans une seule fiche.** Ajoutez une étape Requête à une
fiche web : elle s'exécute sur l'API. Pour utiliser dans les pages ce qu'elle a
gardé, ajoutez une étape Action et choisissez l'une de celles-ci sous **Action
prête à l'emploi**, puis mettez votre propre nom et votre valeur dans ses
options :

| Action | Options |
|---|---|
| Donner un cookie au site | `verb: set_cookie`, `value: session={{token}}` |
| Mettre une entrée dans le stockage du site | `verb: set_storage` (ou `set_session_storage`), `value: token={{token}}` |
| Envoyer un en-tête avec chaque requête du navigateur | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Une étape Vérification dans une fiche web a un interrupteur, **Vérifier la
réponse de la requête précédente, pas la page**. Dans une fiche API, une étape
dans le navigateur l'indique sous **S'exécute sur**. Les paramètres d'une fiche
API ne contiennent rien sur un navigateur, tant qu'aucune de ses étapes ne
s'exécute dans un navigateur.

Six fiches d'exemple montrent tout cela. Leurs noms commencent par **Example:
Record shop API** : la connexion et une commande, le schéma de la réponse, le
temps et la taille de la réponse, les paramètres de requête, un jeu de données,
et l'API avec le web.

### Tests de charge

Une fiche API peut être exécutée par de nombreux utilisateurs virtuels à la
fois, pour voir à quelle vitesse son serveur répond sous la charge et où il
cède. Appuyez sur **Configurer** sous **Test de charge**, en bas de la page de
la fiche, puis sur **Lancer la charge**.

- **La forme** dit comment les utilisateurs arrivent et repartent : maintenus au
  niveau que vous attendez (*Charge*), un seul utilisateur pour voir si tout
  fonctionne (*Smoke*), au-delà de l'habitude (*Stress*), une affluence soudaine
  (*Spike*), pendant des heures (*Endurance*), toujours plus jusqu'à ce que
  quelque chose cède (*Point de rupture*), ou vos propres phases
  (*Personnalisé*). Le graphique montre l'exécution avant qu'elle ne commence.
- **Les seuils** décident si l'exécution réussit : le temps sous lequel 95 % des
  requêtes doivent rester, la part qui peut échouer, ou le nombre de requêtes
  par seconde à atteindre. Choisissez une requête sous **Seuils de** pour lui
  donner les siens.
- **Pendant l'exécution**, la page montre les utilisateurs, le débit, les temps
  et les échecs. **Arrêter** termine l'exécution et garde son rapport. Une seule
  exécution de charge a lieu à la fois.
- **Le rapport** contient les temps au cours de l'exécution, chaque requête
  séparément et ce qui a échoué. Les derniers sont listés sous les paramètres.
- **Performances**, dans le menu, liste toutes les exécutions de charge.
  Choisissez-y une fiche pour voir comment ses temps, ses échecs et son débit ont
  évolué d'une exécution à l'autre. Sur un rapport, **En faire la référence**
  marque l'exécution à laquelle les suivantes sont comparées, et **Comparer
  avec** met une autre exécution à côté.

Une exécution de charge lit les variables de l'environnement choisi dans la
barre du haut. Elle demande d'abord confirmation quand celui-ci s'appelle
`Production`, `prod` ou `live` : un test de charge ralentit un service pour les
personnes qui l'utilisent. La même exécution depuis un terminal ou en CI est
`uv run sentinel load my-card`.

### Fiches Android

Une fiche Android teste une app sur un téléphone, une tablette ou un émulateur.
Vous l'écrivez comme une fiche web : des étapes Action et Vérification en mots
simples, que Claude compile une fois depuis l'écran, ou avec votre propre
localisateur sous **Détails**.

**Avant la première exécution** (chaque étape de l'installation se trouve sous
**Préparer un Mac pour Android et iOS**) :

1. Installez Appium et son pilote Android : `npm install -g appium`, puis
   `appium driver install uiautomator2`.
2. Démarrez un émulateur (Android Studio › Device Manager), ou branchez un
   téléphone avec le débogage USB activé. `adb devices` doit le lister.

Une exécution démarre Appium d'elle-même s'il ne tourne pas. **Paramètres ›
Téléphones, tablettes et émulateurs** contient son adresse et l'appareil à
utiliser.

**L'app de la fiche.** Choisissez **Android** sur la page Fiches, appuyez sur
**Nouvelle fiche** et donnez le nom de paquet de l'app, par exemple
`com.example.shop`. Sous **Paramètres de la fiche**, vous pouvez aussi nommer un
fichier `.apk` à installer d'abord, et faire effacer les données de l'app avant
chaque exécution. L'exécution ouvre l'app avant la première étape.

**Ce qui est pareil.** Cliquer (un toucher), saisir, vider, cocher, choisir,
attendre, et les vérifications : visible, activé, coché, texte, nombre, valeur.
Les vérifications souples, les lignes de données, les secrets et les étapes qui
peuvent n'avoir rien à faire fonctionnent comme sur une page.

**Ce qu'une app ajoute.** Sous **Action prête à l'emploi** : appuyer sur la
touche Retour, balayer vers le haut ou vers le bas. Une étape Naviguer qui dit
`open the app` relance l'app à neuf. Un élément plus bas dans une longue liste
est atteint en défilant tout seul.

**Comment un élément est trouvé.** Par son id (`test_id`), sa description pour
les lecteurs d'écran (`label`), ce qu'il est et ce qu'il dit (`role`), son
texte, l'indication d'un champ vide (`placeholder`) ou un XPath. Le CSS ne
trouve rien dans une app.

**Avec l'API.** Ajoutez une étape Requête à une fiche Android : elle s'exécute
sur l'API, et ce qu'elle garde peut servir dans les étapes de l'app sous la forme
`{{name}}`.

Les analyses d'accessibilité, les vérifications de localisation, les étapes
Extraire et les fiches libres sont réservées aux fiches web. **Example: Record
shop app (Android)** installe l'app de démonstration fournie avec Sentinel et
s'exécute dessus.

### Fiches iOS

Une fiche iOS teste une app sur un simulateur d'iPhone. Elle s'écrit et
s'exécute comme une fiche Android.

**Avant la première exécution :** un Mac avec Xcode ; Appium avec son pilote iOS
(`appium driver install xcuitest`) ; et un simulateur en cours d'exécution
(Xcode › Open Developer Tool › Simulator). La première exécution sur un
simulateur prend quelques minutes, le temps qu'Appium construise l'assistant qui
le pilote.

**L'app de la fiche** se désigne par son bundle id. Sous **Paramètres de la
fiche**, vous pouvez nommer un dossier `.app` (ou un `.zip` de celui-ci) à
installer d'abord.

**Ce qui change.** Un iPhone n'a pas de touche Retour : *Appuyer sur la touche
Retour* touche le bouton retour de l'écran. Un élément est trouvé par son
identifiant d'accessibilité (`test_id`), son libellé d'accessibilité (`label`),
ce qu'il est et ce qu'il dit (`role`), son texte, le texte indicatif d'un champ
ou un XPath.

**Example: Record shop app (iOS)** installe l'app de démonstration sur le
simulateur en cours et exécute les mêmes étapes que l'exemple Android.

### Appareils

La page **Appareils** liste chaque émulateur Android et simulateur iOS de cet
ordinateur, et les téléphones Android branchés, ceux en cours d'exécution en
premier.

Android et iOS ont chacun leur onglet, et la page ouvre celui qui était ouvert
en dernier.

- **Démarrer** allume un appareil. La flèche à côté le démarre sans sa fenêtre.
  **Arrêter** l'éteint.
  Tant qu'il n'est pas éteint, il s'affiche comme **Arrêt en cours**.
- **Utiliser pour les exécutions** fait utiliser l'appareil par les exécutions
  de cette plateforme. Une exécution démarre l'appareil qu'elle nomme s'il est
  éteint, et le laisse allumé.
- Si aucun appareil n'est choisi, une exécution utilise celui qui tourne.

**Répartition des tests**, dans le menu, exécute des fiches sur les appareils
et navigateurs que vous choisissez, en même temps. **Séquentiel** exécute
chaque fiche sur chacun, l'un après l'autre ; **Parallèle** exécute chaque
fiche sur chacun, tous à la fois ; **Réparti** partage les fiches entre eux,
pour que chaque fiche s'exécute une fois et que l'exécution finisse plus tôt.
**Afficher le plan** indique quel appareil exécuterait quelle fiche. Seules
les fiches des plateformes choisies s'exécutent ; choisissez **API** pour les
fiches API. La page d'une fiche fait de même pour cette fiche : la flèche à
côté de **Exécuter** propose **Sur plusieurs appareils ou navigateurs…**.

En ligne de commande : `sentinel devices`, `sentinel devices start <name>` et
`sentinel devices stop <name>`.

**Le journal d'un appareil.** Le bouton journal dans la ligne d'un appareil en
cours montre en direct ce qu'écrivent l'appareil et ses apps : filtrez par app,
par gravité de la ligne et par mots, mettez en pause et enregistrez dans un
fichier ce qui est affiché. Une exécution sur un appareil garde le journal de son
app, et la page de l'exécution y renvoie.

**Le journal réseau.** **Journal réseau** sur la page Appareils montre ce qu'un
appareil demande à internet et ce qui revient, lu par un proxy sur cet
ordinateur. Il faut mitmproxy : `uv add "shirdal-sentinel[network]"` ou
`brew install mitmproxy`. **Lire son réseau** oriente un appareil Android vers le
proxy, et **Faire confiance au certificat** permet de lire les requêtes
sécurisées : tout de suite sur un simulateur iOS et sur un émulateur sans Play
Store, à la main sur tout autre appareil Android, où la page liste quoi toucher.
Chrome ne lit qu'un certificat installé à la main : le menu à côté du bouton
l'installe de cette façon sur n'importe quel appareil Android. Les requêtes d'une
app qui ne fait pas confiance au certificat apparaissent comme « non lues ».
Filtrez par serveur,
méthode, réponse et mots ; appuyez sur une ligne pour voir l'échange entier ;
**Enregistrer** vous donne un fichier HAR. Arrêter le proxy libère tous les
appareils. Un simulateur iOS utilise le réglage de proxy du Mac lui-même, que
Sentinel ne change pas, et un iPhone se règle à la main : **Comment le lire**
liste les étapes. Dans un terminal : `sentinel network <device>`. Une exécution
sur un appareil Android garde son journal réseau quand **Paramètres › Preuves**
le prévoit.

**Données d'app.** Le bouton données dans la ligne d'un appareil en cours montre
ce qu'une app y garde. Choisissez l'app : viennent d'abord ses bases de données,
puis ses préférences, puis ses autres fichiers. Une base de données montre ses
tables ; appuyez sur l'une d'elles, ou écrivez une requête en SQL et appuyez sur
**Exécuter** (Ctrl+Entrée). **Continuer à regarder** recopie le fichier toutes
les cinq secondes et relance la même requête, pour que vous voyiez ce que l'app
écrit pendant que vous l'utilisez. Seule une copie est lue, et une requête qui
modifierait la base est refusée. Toute app peut être lue sur un émulateur
Android sans Play Store et sur un simulateur iOS ; sur tout autre appareil
Android, les apps compilées pour le débogage. Dans un terminal :
`sentinel appdata --app <id>`.

**Inspector.** Le bouton Inspector dans la ligne d'un appareil en cours montre
son écran comme une image. Appuyez sur un élément : la page montre ce que
l'appareil en dit, et les localisateurs qui le trouvent, lui et rien d'autre,
dans l'ordre où une fiche les essaie. **Ajouter à une fiche** en fait une étape
(un toucher, un texte saisi ou une vérification) qui n'utilise jamais Claude ; le
bouton copier copie un localisateur pour les options d'une étape. **Toucher
l'écran**, les flèches, et Retour, Accueil et Entrée parcourent l'app depuis la
page. Une fiche qui s'exécute sur l'appareil en prend le contrôle : appuyez sur
**Regarder à nouveau** ensuite. La même page regarde une page dans un
navigateur : voir **Inspector** sous **Étapes**.

**Les appareils réels** sont listés en premier, avec la façon dont chacun est
joint et ce qui lui manque encore.

- **Un téléphone Android par câble :** activez le débogage USB, branchez-le et
  répondez oui sur le téléphone quand il demande à propos de cet ordinateur.
- **Un téléphone Android par le réseau :** ouvrez **Connecter un téléphone
  Android par le réseau**. Activez le débogage sans fil sur le téléphone,
  associez-le avec l'adresse et les six chiffres que le téléphone affiche, puis
  connectez-vous à l'adresse en haut de cet écran. Un téléphone sur câble peut
  aussi passer en Wi-Fi avec **Utiliser en Wi-Fi**.
- **Un vrai iPhone** apparaît dès qu'il est branché et fait confiance à cet
  ordinateur. Pour y exécuter une fiche, activez le mode développeur sur le
  téléphone, et indiquez votre équipe de développement Apple sous **Paramètres ›
  Téléphones, tablettes et émulateurs**.

### Attentes

| Type | Ce que c'est | Où |
|---|---|---|
| Attente implicite | Combien de temps chaque étape attend son élément, et chaque vérification attend d'être vraie | Paramètres, ou un temps propre à la fiche dans Paramètres de la fiche |
| Attente explicite | Un temps pour une seule étape, plus long ou plus court | Les Détails de l'étape |
| Attendre que | Une action qui attend qu'un élément soit visible, caché, activé ou désactivé | Écrivez-la comme une étape : `wait until the spinner is gone` |
| Attente fixe | Une pause de tant de secondes | Une action prête à l'emploi. À utiliser en dernier : elle est soit trop courte, soit une perte de temps |

Une vérification attend déjà d'être vraie, donc « attendre que la page dise
Enregistré » est simplement une étape Vérification.

### Vérifications strictes et souples

Une étape Vérification ou Accessibilité est une vérification. Quand une
vérification échoue, l'exécution peut faire deux choses :

| Type | Quand elle échoue | À utiliser pour |
|---|---|---|
| Vérification stricte (par défaut) | Les étapes suivantes sont sautées | Ce dont dépend le reste : la bonne page s'est ouverte, la connexion a marché |
| Vérification souple | L'échec est noté et l'exécution continue | Ce qui peut être faux à lui seul : un libellé, un titre, un prix |

La fiche échoue dans les deux cas. La différence est ce qu'une exécution vous
apprend : avec des vérifications souples, vous voyez tous les textes faux d'un
coup, pas seulement le premier.

Rendez une vérification souple dans ses **Détails**. Seule une vérification peut
être souple : quand une Action échoue, la page n'est pas là où l'étape suivante
l'attend. Une vérification qui n'a pas pu s'exécuter du tout, par exemple parce
qu'elle n'a jamais été compilée, arrête l'exécution même si elle est souple.

## Enregistrer un parcours {#record-a-flow}

L'enregistrement transforme ce que vous faites dans un navigateur en une fiche.

1. Sur la page Fiches, appuyez sur **Enregistrer un parcours**.
2. Donnez à la fiche un nom et l'adresse de départ. Choisissez un profil
   enregistré si le site exige d'être connecté.
3. Une fenêtre de navigateur s'ouvre, avec la fenêtre de l'enregistreur à côté.
   Faites le parcours.
4. Pour vérifier quelque chose, utilisez la petite barre d'outils en haut de la
   page : elle peut vérifier qu'un élément est visible, quel texte il affiche ou
   quelle valeur il a. Choisissez l'outil, puis cliquez sur l'élément.
5. Fermez la fenêtre du navigateur. La nouvelle fiche s'ouvre ici avec une étape
   par action.

Ce qu'il faut savoir :

- **Aucune IA n'est utilisée.** Chaque étape enregistrée porte son propre
  localisateur, donc la fiche s'exécute tout de suite avec **Exécuter**.
- **Le texte saisi est enregistré tel que vous l'avez saisi.** Un mot de passe
  saisi dans un champ nommé « password » n'est pas enregistré : l'étape reçoit
  `{{password}}`, et la fiche un secret de ce nom. Définissez sa variable avant
  d'exécuter la fiche : voir **Secrets** plus bas.
- **Un seul onglet.** Ce que vous faites dans un deuxième onglet ou une deuxième
  fenêtre est laissé de côté, et la description de la fiche le dit.
- **Relisez les étapes une fois.** Un localisateur enregistré est ce que
  l'enregistreur a vu. Si une étape nomme quelque chose qui change, comme une
  ligne avec la date du jour, modifiez cette étape ou laissez plutôt Claude la
  compiler.

En ligne de commande : `uv run sentinel record "My flow" --url example.com`.

**Dans une app.** Un parcours dans une app Android ou iOS s'enregistre dans
l'Inspector. Ouvrez l'app sur l'appareil, ouvrez l'Inspector pour celui-ci et
appuyez sur **Enregistrer un parcours** : l'app est rouverte à neuf, et chaque
toucher sur l'image, texte saisi, balayage et touche devient une étape, affichée
à côté de l'image. Choisissez un élément et appuyez sur **Ajouter à
l'enregistrement** pour une vérification. **Arrêter et enregistrer** en fait une
nouvelle fiche. Seul ce que vous faites depuis la page est noté, pas ce que vous
faites sur l'appareil lui-même.

## Lignes de données {#data-rows}

Écrivez un nom entre doubles accolades dans une étape, par exemple
`search for {{product}}`, et un tableau apparaît sur la fiche. La fiche
s'exécute alors une fois par ligne, avec la valeur de cette ligne à la place du
nom.

- Une ligne qui échoue n'arrête pas les lignes suivantes.
- **Exécuter les lignes qui ont échoué la dernière fois** ne répète que ces
  lignes.
- Une étape dont la valeur est vide dans une ligne est omise pour cette ligne.
- Une vérification marquée `skip_rest: true` saute le reste d'une ligne quand
  elle est vraie. Utilisez-la pour « c'est déjà fait », afin qu'une ligne soit
  sautée et non en échec.

## Secrets {#secrets}

Ce qui change d'un environnement à l'autre ne s'écrit pas dans une fiche :
l'adresse de l'app, un compte, un mot de passe. La fiche ne fait que le nommer,
et la valeur est lue quand la fiche s'exécute.

1. Ouvrez **Paramètres de la fiche** et trouvez **Secrets et variables**.
2. Donnez-lui un nom, par exemple `password`, et indiquez quelle variable le
   contient, par exemple `SHOP_PASSWORD`. Laissez la variable vide et elle prend
   le nom de la fiche.
3. Activez **Secret** pour un mot de passe ou une clé : les exécutions affichent
   alors des points à sa place. Il est désactivé au départ, et s'active tout seul
   pour un nom comme `password`.
4. Utilisez le nom dans une étape : `type {{password}} into Password`.

### Une fiche, plusieurs environnements

La même fiche s'exécute sur n'importe quel environnement. La barre du haut
montre l'environnement utilisé ; choisissez-en un autre là et l'exécution
suivante lit ses valeurs. En ligne de commande, c'est
`uv run sentinel run --env UAT`.

Une valeur est cherchée à ces endroits, et le premier qui l'a l'emporte :

| Ordre | Où | Idéal pour |
|---|---|---|
| 1 | Le shell : `UAT__SHOP_URL`, puis `SHOP_URL` | La CI, et une exécution avec une autre valeur |
| 2 | Le fichier `.env` avec le préfixe de l'environnement : `UAT__SHOP_URL=...` | Des valeurs par environnement, gardées dans un fichier |
| 3 | **Données de test**, onglet **Variables**, l'environnement utilisé : votre propre valeur, puis la permanente | Des valeurs gardées dans cette web app |
| 4 | Le fichier `.env` sans préfixe : `SHOP_URL=...` | Ce qui est identique dans tous les environnements |

Le préfixe est le nom de l'environnement en majuscules, avec `_` pour tout ce qui
n'est ni une lettre ni un chiffre, et deux `_` après : `UAT__`, `PRE_PROD__`. La
liste sous **Secrets et variables** indique pour chaque nom où sa valeur a été
trouvée. Chaque exécution note son environnement, et la page de l'exécution
l'affiche.

Ce qui arrive à la valeur :

- Elle n'est mise dans l'étape qu'au moment où l'étape s'exécute. Elle n'est ni
  enregistrée dans la fiche ni envoyée à Claude.
- Les résultats, le terminal et l'historique des exécutions affichent `••••••` à
  sa place.
- Une fiche dont un secret n'a pas de valeur ne démarre pas. L'exécution dit
  quelle variable manque. La liste **Secrets** affiche **Définie** ou **Non
  définie** pour chacun, et où la valeur a été trouvée.
- Les captures d'écran et les vidéos montrent ce que montre la page. Un champ mot
  de passe affiche des points, mais un secret saisi dans un champ ordinaire peut
  s'y lire.

Si une fiche gardait auparavant un mot de passe dans ses lignes de données,
ajoutez le secret et appuyez sur **Retirer la colonne de données**.
`sentinel check` signale une fiche qui a encore les deux.

### Variables par environnement

**Données de test › Variables** garde les valeurs dont vos fiches ont besoin, un
jeu par environnement.

- **Environnements.** Choisissez-en un dans la liste ou tapez un nom à vous.
  Chaque nom de la liste est un environnement à part : Staging n'est pas
  Pre-prod, et UAT n'est pas Validation. La liste est un paramètre :
  **Paramètres › Environnements** la contient, un nom par ligne, et commence avec
  une liste par défaut de 21. Remplacez-la par les environnements de votre
  projet.
- **L'environnement par défaut** est celui que lisent les exécutions.
  **Utiliser par défaut** le change. Une exécution peut en lire un autre :
  `uv run sentinel run --env UAT`, ou définissez `SENTINEL_ENV=UAT`.
- **Variables.** Chacune a un nom, une valeur et un interrupteur **Secret**. Un
  secret est enregistré chiffré, n'est plus jamais affiché et est masqué dans les
  exécutions. Désactivez-le pour une valeur qui peut être vue, comme une adresse :
  les exécutions l'affichent alors.
- **Personnelle ou permanente.** Une variable n'est enregistrée que sur cet
  ordinateur, jusqu'à ce que vous activiez **Permanente**. Une variable
  permanente est enregistrée dans `cards/variables.yaml`, que vous commitez, donc
  tous ceux qui ont le projet l'ont. Utilisez-la pour ce dont toute l'équipe a
  besoin et peut voir, comme l'adresse de chaque environnement. Un secret ne peut
  jamais être permanent. Votre propre valeur du même nom est utilisée sur votre
  ordinateur à la place d'une permanente.
- **Import et export.** **Importer un CSV** prend un fichier avec les colonnes
  `environment`, `name`, `value`, `secret` et `permanent` ; **Fichier
  d'exemple** en télécharge un pour commencer. **Exporter en CSV** écrit chaque
  environnement dans un tel fichier. Les valeurs des secrets sont omises sauf si
  vous choisissez **Avec les valeurs secrètes** ; ce fichier les contient en
  clair, transmettez-le donc de façon sûre et supprimez-le.
- **Où sont enregistrées les variables personnelles.** Dans
  `.sentinel/variables.json`, sur cet ordinateur seulement.
  La clé qui ouvre les secrets est dans `~/.sentinel/keys/`, hors du projet,
  donc une copie du dossier du projet ne l'emporte pas. Sans la clé, un secret ne
  peut pas être lu et doit être enregistré à nouveau. `SENTINEL_KEY` peut contenir
  la clé à la place du fichier.

## Accessibilité {#accessibility}

Sentinel vérifie l'accessibilité avec axe-core, un moteur de règles qui
s'exécute dans la page. Il n'a besoin d'aucune IA.

### Les trois niveaux

Les règles viennent des WCAG, la norme pour des pages web accessibles. Les WCAG
ont trois niveaux. Chaque niveau inclut ceux en dessous.

| Niveau | Ce qu'il signifie | Exemples de ce qu'il demande |
|---|---|---|
| A | Le minimum. Sans lui, certaines personnes ne peuvent pas du tout utiliser la page | Les images ont une alternative textuelle ; tout fonctionne au clavier ; les champs de formulaire ont un libellé |
| AA | Ce que demandent la plupart des lois et des contrats. La cible habituelle | Le texte a assez de contraste (4,5 pour 1) ; le focus est visible ; la page fonctionne avec un zoom de 200 % |
| AAA | Le niveau le plus strict. Rarement exigé pour un site entier | Un contraste plus élevé (7 pour 1) ; le but d'un lien est clair d'après son propre texte |

Les WCAG ont aussi des versions : 2.0, 2.1 et 2.2. Une version plus récente
garde les anciennes règles et en ajoute quelques-unes. Donc « WCAG 2.1 AA »
signifie toutes les règles A et AA de 2.0 et 2.1.

Si vous ne savez pas laquelle choisir, utilisez **WCAG 2.1 AA** ou **WCAG 2.2
AA**.

### Deux façons de vérifier

**1. Une étape Accessibilité.** Ajoutez-la là où la page doit être analysée, par
exemple juste après l'ouverture du formulaire de paiement. Choisissez la norme et
le niveau dans les **Détails** de l'étape, ou dites-le dans son texte :
`page meets WCAG 2.2 AAA`. Vous pouvez aussi limiter l'analyse à une partie de la
page avec une option `scope`.

**2. Pendant l'exécution de la fiche.** Ouvrez **Paramètres de la fiche** et
activez **Vérifier l'accessibilité pendant l'exécution de la fiche**. Chaque
exécution analyse alors aussi les pages que la fiche visite, sans étape de plus.
Vous choisissez :

- **Norme et niveau** : A, AA ou AAA des WCAG 2.0, 2.1 ou 2.2.
- **La fiche échoue sur** : tout problème, ou seulement les problèmes d'une
  certaine gravité, ou jamais (les problèmes sont alors seulement signalés).
- **Analyser** : chaque nouvelle page ou nouvel écran, ou après chaque étape qui
  agit. Une page compte comme nouvelle quand son adresse, son titre ou ses
  intertitres ont changé, donc les écrans d'une app qui garde une seule adresse
  sont aussi trouvés. Le second choix trouve aussi des problèmes dans les
  boîtes de dialogue et les menus, et prend plus de temps.

Un problème trouvé ainsi fait échouer la fiche, mais ses étapes vont quand même
jusqu'au bout. Chaque problème est signalé une fois par exécution, même quand la
page est revisitée pour chaque ligne de données. Dans le rapport, ces analyses
sont marquées d'un signe plus.

Pour analyser avec n'importe quelle fiche sans la modifier, en ligne de
commande : `uv run sentinel run my-card --accessibility wcag22aa`.

### Analyser une page

Pour vérifier une page sans écrire de fiche, ouvrez **Accessibilité** sous
**Vérifications** dans le menu. Saisissez l'adresse de la page, choisissez une
**Session du navigateur** et une **Norme et niveau**, puis appuyez sur
**Vérifier la page**. Un profil enregistré atteint une page derrière une
connexion. Les problèmes sont listés comme dans le rapport d'une exécution, et
**Garder comme fiche** enregistre la vérification comme fiche, pour l'exécuter
à nouveau ou en CI.

### Gravité

Chaque problème a une gravité : mineure, modérée, sérieuse ou critique. Le niveau
dit quelles règles sont vérifiées ; la gravité dit à quel point une règle enfreinte
est grave. « Échoue sur : sérieuse ou pire » signale toujours les problèmes
mineurs, mais n'échoue pas pour eux.

### Ce qu'une analyse ne peut pas vous dire

- **Une analyse réussie n'est pas un certificat.** Un outil peut trouver un
  libellé manquant ou un contraste faible. Il ne peut pas juger si le texte d'une
  image est une bonne description, si l'ordre des choses a du sens ou si une
  vidéo a des sous-titres. Il faut une personne pour cela.
- **La plupart des règles sont de niveau A.** L'analyseur fourni avec Sentinel a
  environ 60 règles pour le niveau A, 7 pour AA et 3 pour AAA. Une analyse AAA
  ne vérifie donc qu'une petite partie de ce que demande AAA.
- **Seul ce qui est à l'écran est analysé.** Une boîte de dialogue fermée ou un
  menu qui n'est pas ouvert n'est pas vérifié. Ouvrez-le d'abord avec une étape.

## Localisation {#localization}

Une fiche peut s'exécuter une fois par langue, avec chaque page vérifiée dans
chacune. Comme les analyses d'accessibilité, elle n'a besoin ni d'étapes propres
ni d'IA.

### Mise en place

Ouvrez **Paramètres de la fiche** et activez **Vérifier la localisation**. Puis
indiquez :

- **Langues.** Ajoutez chacune depuis la liste. Une langue a deux parties :

  | Partie | Exemple | À quoi elle sert |
  |---|---|---|
  | Code | `de-DE` | Comment les navigateurs connaissent la langue. Il devient la langue du navigateur lui-même pour cette exécution et dit à quoi doivent ressembler les dates et les nombres |
  | Valeur dans l'app | `de_DE` | Ce que l'app testée écrit elle-même pour cette langue. C'est ce qui va dans le réglage de langue de l'app |

  **Format de la valeur** écrit la valeur de chaque langue d'une seule façon :
  `de_DE`, `de` ou `de-DE`. Une valeur isolée qui diffère, comme `no_NO`, peut
  être corrigée dans sa case. Une langue absente de la liste peut être ajoutée en
  tapant son code.

  La **première langue est la référence** : les autres sont comparées à elle,
  donc mettez en premier la langue dans laquelle l'app a été écrite. La flèche
  fait monter une langue.

  Une étape peut utiliser le code sous la forme `{{language}}` et la valeur sous
  la forme `{{language_key}}`, par exemple pour choisir la langue dans un menu.

- **Où l'app garde sa langue**, et sous quel nom :

  | Où | Nom d'exemple | Remarque |
  |---|---|---|
  | Stockage du navigateur | `i18nextLng` | Cochez « stockée entre guillemets » si la valeur apparaît avec des guillemets dans les outils de développement du navigateur |
  | Un cookie | `django_language` | Envoyé dès la toute première requête, donc un site qui choisit sa langue sur le serveur le voit |
  | Un paramètre dans l'adresse | `lang` | Ajouté à l'adresse de chaque étape Naviguer |
  | Rien de plus | | L'app suit la langue du navigateur |

  Pour savoir lequel une app utilise, changez sa langue à la main et regardez
  dans les outils de développement du navigateur, sous Application : Local
  storage et Cookies.

- **Textes qui n'ont pas besoin de traduction**, un par ligne : noms de marques
  et de produits.

Chaque langue s'exécute dans un navigateur neuf, donc rien de la langue
précédente ne reste, comme une connexion.

### Vérifier une page

Pour vérifier une page sans écrire de fiche, ouvrez **Localisation** sous
**Vérifications** dans le menu. Saisissez l'adresse de la page, choisissez la
**Langue principale**, celle dans laquelle la page a été écrite, et une ou
plusieurs **Langues cibles**, et indiquez **Où l'app garde sa langue** comme
plus haut. **Vérifier la page** ouvre la page dans chaque langue, chaque fois
dans un navigateur neuf, et liste les problèmes langue par langue.
**Garder comme fiche** enregistre la vérification comme fiche.

### Les trois niveaux

| Niveau | Ce qui est signalé |
|---|---|
| Non traduit | Un texte qui se lit comme dans la première langue. Une clé de traduction affichée au lieu d'un texte, comme `order.state.label` |
| Contenu | Un espace réservé non rempli, comme `{{name}}`. Des caractères cassés. Du HTML affiché comme texte. Un bouton, un libellé ou un titre coupé. Une page qui annonce une autre langue que la sienne |
| Format | Une date, une heure ou un nombre qui n'est pas écrit à la manière de la langue : `03/07/2026` ou `1,234.50` sur une page allemande, `2:05 PM` là où l'on utilise l'horloge de 24 heures |

Vous choisissez quels niveaux sont vérifiés, et si un problème fait échouer la
fiche ou est seulement signalé. Chaque problème est signalé une fois par langue.
Dans le rapport, ces vérifications sont marquées d'un signe plus, sous un titre
pour chaque langue.

La façon dont une langue écrit les dates et les nombres vient des données de
langue du navigateur lui-même, pas d'une liste dans Sentinel.

### Étapes qui comparent un libellé

Une vérification comme « la page dit Sign in to your account » a son texte
attendu écrit dans la première langue. Dans les autres langues, elle échouerait,
car la page dit alors autre chose. Donc, dans une autre langue :

- **Une vérification de libellé demande seulement qu'il y ait du texte.** Cela
  vaut pour les vérifications du texte d'un élément, de chaque texte d'une liste
  et du titre de la page. L'étape réussit et vous dit ce qu'elle a lu : `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Si ce texte a été traduit, c'est la vérification de
  localisation qui le signale.
- **Tout le reste est comparé comme toujours :** valeurs des champs, nombres,
  attributs, adresses, si quelque chose est visible ou activé, codes et nombres,
  et tout texte attendu qui vient d'une ligne de données.
- **Pour comparer aussi le libellé**, donnez à l'étape le texte d'une langue
  sous `expected_in` dans ses options. `de` vaut pour tout allemand, `de-CH`
  pour l'allemand de Suisse seulement :

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Rendez ces vérifications de libellé **souples**, pour qu'un texte faux dans une
langue ne saute pas les vérifications suivantes.

Une étape qui **trouve** son élément par son libellé, comme « le bouton nommé
Login », ne peut pas le trouver dans une autre langue. Donnez à ces étapes un
localisateur qui ne dépend pas de la langue, comme un test id.

### Ce qu'une vérification ne peut pas vous dire

- **Si une traduction est bonne.** Elle trouve le texte non traduit et le texte
  cassé. Elle ne peut pas distinguer une traduction fausse ou maladroite d'une
  bonne : il faut pour cela une personne qui lit la langue.
- **Les mots qui ont raison de rester.** « Email » ou « Status » peuvent être
  identiques dans deux langues et sont alors signalés comme non traduits. Ajoutez
  ces mots aux textes qui n'ont pas besoin de traduction.
- **Les données.** Le texte dans les cellules d'un tableau compte comme donnée,
  comme un nom, et n'est pas signalé comme non traduit. Les dates et nombres
  qu'il contient sont quand même vérifiés.
- **Les nombres qui se lisent de deux façons.** `1.234` vaut mille en allemand et
  une fraction en anglais, donc il est laissé de côté.
- **Seulement ce qui est à l'écran.** Une boîte de dialogue ou un menu fermé
  n'est pas vérifié.

Essayez sur la fiche **Example: Localization demo** : sa page allemande a un
défaut de chaque sorte.

## Exécuter une fiche {#running-a-card}

- **Exécuter** rejoue les étapes compilées. N'utilise jamais Claude.
- **Compile & run** laisse Claude compiler les étapes nouvelles ou modifiées,
  puis exécute la fiche.
- **Pause** attend avant l'étape suivante et garde le navigateur ouvert.
  **Arrêter** termine l'exécution après l'étape en cours et garde son rapport.
- Le menu à côté des boutons peut laisser Claude réparer les localisateurs
  cassés, commencer à une ligne choisie ou répéter les lignes qui ont échoué.

Quand une page a changé et que l'élément d'une étape est trouvé par un
localisateur de secours, l'exécution réussit quand même et les localisateurs
corrigés attendent votre approbation sur la page Localisateurs.

## Résultats {#results}

- **Exécutions** liste chaque exécution. Ouvrez-en une pour voir chaque étape,
  son message, une capture d'écran d'un échec et, si c'est activé, une vidéo du
  navigateur ou de l'écran de l'appareil.
- **Journaux.** Une exécution peut garder le journal réseau de son navigateur (un
  fichier HAR), ce que ses pages ont écrit dans la console, le journal réseau
  d'un appareil Android et le journal de l'app. Activez-les sous **Paramètres ›
  Preuves**, ou choisissez pour une exécution avec **Garder** à côté des boutons
  d'exécution d'une fiche. Ils sont liés depuis la page de l'exécution, avec les
  secrets de la fiche écrits sous forme de points.
- **Tableau de bord** montre les taux de réussite, les fiches lentes ou
  instables, les étapes qui échouent le plus et les règles d'accessibilité les
  plus enfreintes.
- Les fichiers enregistrés par les étapes Extraire sont liés depuis l'étape qui
  les a enregistrés.

## Captures d'écran {#screen-captures}

**Captures**, sous **Résultats** dans le menu, prend des captures d'écran et
des enregistrements de l'écran et les garde dans une bibliothèque.

- **Écran** capture l'écran entier, une fenêtre ou un onglet : le navigateur
  demande lequel. Cela marche quand Sentinel est ouvert à `http://127.0.0.1`
  ou `http://localhost`. **Enregistrer aussi le son** ajoute le son de
  l'onglet ou de l'ordinateur.
- **Page web** ouvre une adresse dans une fenêtre de navigateur à part, celui
  dans lequel une fiche s'exécute. Utilisez la page là-bas, puis prenez une
  capture d'écran ou enregistrez-la.
- **Android** et **Simulateur iOS** capturent un appareil en marche :
  démarrez-le d'abord sur la page Appareils. Un vrai iPhone se capture depuis
  l'Inspector.
- Une capture s'appelle `image` ou `video`, puis l'heure à la seconde, puis
  l'appareil et son système, le navigateur et sa version, ou le système de
  l'ordinateur pour l'écran :
  `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Bibliothèque** montre chaque capture, la plus récente en premier, à
  ouvrir, télécharger ou supprimer.
- **Modifier**, sur une image de la bibliothèque, dessine dessus des flèches,
  des cadres, des cercles, des traits de stylo, du surligneur, des notes, des
  étapes numérotées et des icônes, et des boîtes noires sur les données
  privées. **Enregistrer** garde une nouvelle image avec `-edited` dans son
  nom ; l'originale reste telle qu'elle était, et les formes peuvent être
  déplacées plus tard.
- **Couper**, sur une vidéo de la bibliothèque, raccourcit son début et sa fin
  et en retire des parties, avec ou sans le son. **Enregistrer** garde une
  nouvelle vidéo avec `-edited` dans son nom ; l'originale reste telle qu'elle
  était.
- Un raccourci clavier prend une capture d'écran depuis n'importe quelle page
  de Sentinel : définissez-le sous **Paramètres › Captures d'écran**, appuyez
  dessus, puis faites glisser sur la zone à garder, ou appuyez sur `Enter` pour
  garder l'image entière.
- **Paramètres › Captures d'écran** choisit le dossier, `.sentinel/captures`
  au départ, et les formats : PNG, JPEG ou WebP pour les images, et MP4, WebM
  ou GIF pour les vidéos.

## Navigateurs, appareils et sessions {#browsers-devices-and-sessions}

**Navigateur.** Chrome, Edge, Firefox, Chromium et le moteur de Safari (WebKit).
Le navigateur du projet se choisit sur la page Paramètres ; une fiche peut avoir
le sien dans Paramètres de la fiche. Chrome et Edge sont ceux installés sur votre
ordinateur, dans la version installée. Leurs versions Beta, Dev et Canary peuvent
aussi être choisies quand elles sont installées. La page Système montre chaque
version, sous **Web** dans son Bilan de santé des plateformes.

**Appareil.** Trois tailles d'ordinateur, 41 téléphones et 6 tablettes. Un
téléphone ou une tablette reçoit aussi son user agent, sa densité de pixels et
la saisie tactile. Là encore, par projet dans Paramètres ou par fiche.

**Connexion.** Forte, moyenne, faible ou hors ligne, pour le projet, pour une
fiche, ou changée par une étape au milieu d'une fiche. Ralentir la connexion ne
fonctionne que dans Chrome, Edge et Chromium ; hors ligne fonctionne partout.

**User agent.** Ce que le navigateur dit de lui-même à un site peut être
remplacé, pour le projet ou pour une fiche.

**Session.** Une fiche s'exécute dans une **session vierge** (rien n'est retenu)
ou dans un **profil enregistré**. Un profil garde les cookies et les connexions
entre les exécutions : créez-le sur la page Profils, connectez-vous une fois à la
main, fermez la fenêtre, puis choisissez le profil dans les paramètres de la
fiche.

Chaque fiche décide aussi si sa fenêtre est visible et si une vidéo est gardée.
Une fiche vérifiée en plusieurs langues garde une vidéo par langue. Une fiche
Android ou iOS garde une vidéo de l'écran de l'appareil : pour une exécution de
plus de trois minutes sur Android, en plusieurs parties.

## Préparer un Mac pour Android et iOS {#setting-up-a-mac-for-android-and-ios}

Les fiches Web et API n'ont besoin que de Sentinel et d'un navigateur. Les fiches
Android et iOS pilotent un appareil via Appium, qui a besoin des outils
ci-dessous. Installez-les une fois. Les commandes utilisent Homebrew (brew.sh) :
installez-le d'abord si `brew` n'est pas là.

Après chaque étape, le **Bilan de santé des plateformes** sur la page Système, ou
`uv run sentinel health`, dit ce qui est en place et ce qui manque encore.

### Pour les deux : Node.js et Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Une exécution démarre Appium d'elle-même, et l'arrête ensuite, donc il n'y a
rien à laisser tourner.

### Android

1. **Android Studio**, qui apporte le SDK Android, `adb` et l'émulateur :

   ```bash
   brew install --cask android-studio
   ```

   Ouvrez-le une fois et laissez son assistant de configuration terminer : il
   place le SDK dans `~/Library/Android/sdk`.
2. **Les outils du SDK.** Dans Android Studio : Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Cochez **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** et **Android Emulator**, et appliquez.
3. **Indiquez où est le SDK.** Appium le cherche sous `ANDROID_HOME`. Ajoutez ces
   lignes à `~/.zshrc` :

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La seconde ligne est pour vous : avec elle, `adb devices` fonctionne dans un
   terminal.
4. **Java.** Appium a besoin d'un Java sous `JAVA_HOME`. Android Studio en
   apporte un ; le bilan de santé le trouve et donne la ligne
   `export JAVA_HOME=...` à copier dans `~/.zshrc`. Sans celui d'Android
   Studio :

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Le pilote Android d'Appium :**

   ```bash
   appium driver install uiautomator2
   ```
6. **Un appareil.** Un émulateur : Android Studio, Device Manager, le signe plus.
   Une image système sans Play Store (« Google APIs ») permet à Sentinel de lire
   les données et le réseau de chaque app. Ou un téléphone : activez le débogage
   USB dans ses options pour les développeurs et branchez-le.

### iOS

Les apps iOS ne se testent que sur un Mac : Xcode ne tourne nulle part
ailleurs.

1. **Xcode**, depuis l'App Store. Ouvrez-le une fois, puis laissez-le terminer
   depuis un terminal :

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Un runtime de simulateur iOS :** Xcode, Settings, Components, ou

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Le pilote iOS d'Appium :**

   ```bash
   appium driver install xcuitest
   ```
4. **Un appareil.** Le runtime apporte des simulateurs : démarrez-en un sur la
   page Appareils. La première exécution sur un simulateur prend quelques minutes,
   le temps qu'Appium construise l'app d'assistance qui le pilote. Un vrai iPhone
   a aussi besoin de votre équipe de développement Apple : voir **Appareils**
   plus haut.

### Pour les journaux

| Pour | Installer |
|---|---|
| Le journal réseau d'un appareil | `brew install mitmproxy`, ou `uv add "shirdal-sentinel[network]"` à côté de Sentinel |
| Le journal d'un vrai iPhone | `brew install libimobiledevice` |

Le journal d'un appareil Android et d'un simulateur, une vidéo de l'écran de
l'appareil, et le journal réseau et la console d'un navigateur n'ont besoin de
rien de plus.

### Vérifier

Démarrez Sentinel depuis un nouveau terminal, pour qu'il voie les lignes ajoutées
à `~/.zshrc`, et regardez le bilan de santé :

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Chaque plateforme doit afficher **Prêt**. Démarrez ensuite un appareil sur la page
Appareils et exécutez **Example: Record shop app (Android)** ou **(iOS)** : elle
installe l'app de démonstration fournie avec Sentinel et s'exécute dessus.

## Outils {#tools}

- **Menu**, sur le côté de chaque page, range les pages en groupes : **Créer**
  pour les fiches et ce qu'elles utilisent, **Exécuter** pour les appareils et
  la **Répartition des tests**, **Vérifications** pour l'accessibilité et la
  localisation d'une page, et **Résultats** pour les exécutions, le tableau de
  bord et les captures. **Guide**, **Paramètres** et **Système** se trouvent
  en bas. Dans une fenêtre étroite, il se replie, et le bouton du menu dans la
  barre du haut l'ouvre.
- **Données de test** a deux onglets. **Variables** garde des valeurs par
  environnement, avec les secrets chiffrés : voir **Secrets**. **Personne
  inventée** invente une personne pour remplir des formulaires : nom, téléphone,
  adresse, code postal, e-mail, date de naissance et plus, tels que les écrit le
  pays choisi, chacun avec un bouton Copier.
- **Rechercher**, dans la barre du haut, cherche dans les fiches, ce guide, les
  pages de l'app et les profils.
- **Paramètres › Apparence** choisit la langue de la web app et de ce guide,
  parmi treize. Il choisit aussi un thème : **Shirdal**, or sur noir comme le
  logo, ou Indigo, Ocean, Plum ou Slate. Chacun a un côté clair et un côté
  sombre, qu'on bascule avec l'interrupteur de la barre du haut. Le choix est
  gardé pour votre navigateur. **Couleurs pour les personnes daltoniennes**, au
  même endroit, affiche la réussite en bleu et l'échec en orange là où ils sont
  d'habitude en vert et en rouge.
- **Clavier.** Chaque page fonctionne sans souris : Tab avance, et sa première
  pression affiche **Aller au contenu**. Une fiche et une exécution s'ouvrent
  depuis leur nom. Dans l'Inspector, **Tous les éléments** liste ce qui est sur
  l'image, à choisir avec Tab et Entrée.
- **Système** montre la version de Sentinel et de tout ce sur quoi il tourne, et
  peut vérifier s'il existe des versions plus récentes. Son **Bilan de santé des
  plateformes** dit, pour le web, Android et iOS, si tout ce dont la plateforme a
  besoin est installé : chaque élément avec sa version et, quand il manque, comment
  y remédier, avec la commande à copier. Une plateforme que vous n'avez jamais
  configurée apparaît comme **Non configuré**, ce qui n'est pas un défaut. Le
  bilan ne fait que regarder : il n'installe rien. Il regarde depuis l'endroit où
  Sentinel a été démarré, donc il voit ce que voit une exécution.
- Les pages Fiches, Exécutions, Localisateurs, Tableau de bord et Profils ont
  chacune un champ de recherche et des filtres au-dessus de leur liste.

## Ligne de commande {#command-line}

| Commande | Ce qu'elle fait |
|---|---|
| `uv run sentinel init` | Prépare un dossier : des fiches d'exemple, et ce que git doit ignorer |
| `uv run sentinel ui` | Démarre cette web app |
| `uv run sentinel run` | Exécute toutes les fiches, ou celles que vous nommez |
| `uv run sentinel run my-card --accessibility wcag21aa` | Exécute avec des analyses d'accessibilité |
| `uv run sentinel run --env UAT` | Exécute avec les variables de l'environnement UAT |
| `uv run sentinel run my-card --keep video,network,console` | Exécute et garde une vidéo, le journal réseau et la console |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Exécute les fiches sur deux appareils à la fois, chaque fiche une fois |
| `uv run sentinel load my-card` | Exécute une fiche API comme test de charge, avec de nombreux utilisateurs virtuels à la fois |
| `uv run sentinel ci` | Écrit les workflows GitHub Actions qui exécutent les fiches en CI |
| `uv run sentinel record "Name" --url example.com` | Enregistre un parcours comme nouvelle fiche |
| `uv run sentinel check` | Vérifie les fichiers de fiches sans les exécuter |
| `uv run sentinel health` | Dit ce dont chaque plateforme a besoin sur cet ordinateur, et ce qui manque |
| `uv run sentinel --version` | Dit quelle version de Sentinel c'est |
| `uv run pytest cards/` | Les mêmes exécutions via pytest, pour la CI |
