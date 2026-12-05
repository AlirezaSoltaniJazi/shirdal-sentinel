# Navigateur, fenêtre et sessions

Fait partie de la [documentation de Sentinel en français](README.md).

**Navigateur.** Choisi sur la page Paramètres (ou avec
`[tool.sentinel.browser] name`), et une fiche peut reprendre ce choix pour
elle-même (`session: {browser: edge}`) :

| Nom | Navigateur | Provenance |
|---|---|---|
| `chrome` (par défaut) | Google Chrome | Installé sur votre ordinateur |
| `edge` | Microsoft Edge | Installé sur votre ordinateur |
| `firefox` | Firefox | La version propre à Playwright |
| `webkit` | Le moteur de Safari, WebKit | La version propre à Playwright ; pas l'application Safari elle-même |
| `chromium` | Chromium | La version propre à Playwright |
| `chrome-beta`, `chrome-canary`, `edge-beta`, `edge-dev` | Les versions qui suivent la version stable | Installé sur votre ordinateur |

Les étapes compilées ne sont liées à aucun navigateur, donc la même fiche
s'exécute dans tous. `uv run playwright install webkit firefox chromium`
télécharge les versions de Playwright.

**Version du navigateur.** La version d'un navigateur est celle qui est
installée. Chrome et Edge s'exécutent tels qu'ils sont sur l'ordinateur, et
leurs canaux Beta, Dev et Canary sont des navigateurs à part entière dans la
liste ci-dessus. Chromium, Firefox et WebKit viennent avec Playwright, une
version fixe par version de Playwright (la page Système indique laquelle). Pour
utiliser une autre version, faites pointer `[tool.sentinel.browser] executable_path`
vers le programme de ce navigateur ; il doit être de la même famille que
`name`.

**Appareil (mode responsive).** `device` et `landscape` : trois tailles de
bureau et une sur mesure, 41 téléphones et 6 tablettes, de l'iPhone SE à
l'iPhone 17 Pro Max et du Pixel 5 au Pixel 10 Pro XL, ainsi que les gammes
Galaxy S, A, Z et Tab. Les téléphones et tablettes reprennent la taille
d'écran, le user agent, la densité de pixels et la saisie tactile de la liste
d'appareils de Playwright, comme le mode responsive de Chrome. Firefox applique
la taille, le user agent et le tactile, mais ne peut pas faire passer une page
à sa mise en page mobile. Une page a besoin d'une balise
`<meta name="viewport">` pour se mettre en page à la largeur d'un téléphone,
comme sur un vrai téléphone. Une fiche peut avoir son propre appareil
(`session: {device: iphone-16}`).

**User agent.** `user_agent` remplace ce que le navigateur dit à un site sur
lui-même, pour le projet ou pour une fiche
(`session: {user_agent: "MyBot/1.0"}`).

**Connexion internet.** `network` : `strong` (non ralentie, la valeur par
défaut), `medium` (1,6 Mbit/s, 150 ms de délai), `weak` (500 kbit/s, 400 ms de
délai) ou `offline`. Le mode hors ligne fonctionne dans tous les navigateurs ;
ralentir la connexion ne peut être demandé qu'à Chrome, Edge et Chromium, et
une exécution dans un autre navigateur le signale et ne démarre pas. Une étape
peut changer la connexion au milieu d'une fiche (voir
[Actions sur le navigateur lui-même](../steps.md#actions-on-the-browser-itself)).

**Fenêtre.** Chaque fiche choisit **Fenêtre visible (headed)**, la valeur par
défaut, ou **Masqué (headless)** dans ses paramètres (`session: {headless: true}`
dans le fichier). `--sentinel-headless` et `--sentinel-headed` passent outre
chaque fiche pour une session. Sur une machine sans écran, comme en CI, les
fiches s'exécutent toujours en headless.

**Session.** Une fiche s'exécute par défaut dans une **session vierge** : un
profil jetable sans cookies. Pour tester derrière une connexion, créez un
**profil enregistré** sur la page Profils (ou
`uv run sentinel profile open work --url https://example.com/login`),
connectez-vous à la main, fermez la fenêtre et choisissez le profil dans les
paramètres de la fiche. La **page de départ** d'un profil est enregistrée avec
lui et s'ouvre chaque fois que vous ouvrez le navigateur du profil. Le nom et
la page de départ peuvent être changés plus tard sur la page Profils : chaque
profil est stocké sous un identifiant fixe, donc le renommer garde ses
connexions et les fiches qui l'utilisent. Les connexions sont gardées à part
pour chaque navigateur. Sentinel garde aussi les cookies de session du profil,
qu'un navigateur oublie normalement en se fermant, si bien que les connexions
qui ne vivent que dans ceux-ci durent jusqu'à ce que le site lui-même termine
la session.
