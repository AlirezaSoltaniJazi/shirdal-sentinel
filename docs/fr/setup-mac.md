# Préparer un Mac pour Android et iOS

Fait partie de la [documentation de Sentinel en français](README.md).

## Préparer un Mac pour Android et iOS

Les fiches web et API n'ont besoin que de Sentinel et d'un navigateur. Les
fiches Android et iOS pilotent un appareil via [Appium](https://appium.io), qui
a besoin des outils ci-dessous. Installez-les une fois. Les commandes utilisent
[Homebrew](https://brew.sh) : installez-le d'abord si `brew` n'est pas là.

Après chaque étape, le **Bilan de santé des plateformes** sur la page Système,
ou `uv run sentinel health`, dit ce qui est en place et ce qui manque encore.

### Pour les deux : Node.js et Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Une exécution démarre Appium elle-même, et l'arrête ensuite, donc il n'y a rien
à garder en marche.

### Android

1. **Android Studio**, qui apporte le SDK Android, `adb` et l'émulateur :

   ```bash
   brew install --cask android-studio
   ```

   Ouvrez-le une fois et laissez son assistant de configuration finir : il
   place le SDK dans `~/Library/Android/sdk`.
2. **Les outils du SDK.** Dans Android Studio : Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Cochez **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** et **Android Emulator**, et appliquez.
3. **Indiquer où est le SDK.** Appium le cherche sous `ANDROID_HOME`. Ajoutez
   ces lignes à `~/.zshrc` :

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La deuxième ligne est pour vous : avec elle, `adb devices` fonctionne dans
   un terminal.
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
6. **Un appareil.** Un émulateur : Android Studio, Device Manager, le signe
   plus. Une image système sans Play Store (« Google APIs ») permet à Sentinel
   de lire les données et le réseau de toute application. Ou un téléphone :
   activez le débogage USB dans ses options pour les développeurs et
   branchez-le.

### iOS

Les applications iOS ne se testent que sur un Mac : Xcode ne fonctionne nulle
part ailleurs.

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
   page Appareils. La première exécution sur un simulateur prend quelques
   minutes, pendant qu'Appium construit l'application d'aide qui le pilote. Un
   vrai iPhone a aussi besoin de votre équipe de développeurs Apple : voir
   [Appareils réels](devices.md#real-devices).

### Pour les journaux

| Pour | Installer |
|---|---|
| Le journal réseau d'un appareil | `brew install mitmproxy`, ou `uv add "shirdal-sentinel[network]"` à côté de Sentinel |
| Le journal d'un vrai iPhone | `brew install libimobiledevice` |

Le journal d'un appareil Android et d'un simulateur, une vidéo de l'écran de
l'appareil, et le journal réseau et la console d'un navigateur n'ont besoin de
rien de plus.

### Vérifier

Démarrez Sentinel depuis un nouveau terminal, pour qu'il voie les lignes
ajoutées à `~/.zshrc`, et regardez le bilan de santé :

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Chaque plateforme devrait dire **Prêt**. Démarrez ensuite un appareil sur la
page Appareils et exécutez **Example: Record shop app (Android)** ou
**(iOS)** : elle installe l'application de démonstration fournie avec
Sentinel et s'exécute dessus.

<a id="platform-health-check"></a>

## Bilan de santé des plateformes

Tout ce dont une plateforme a besoin est-il installé ? La page **Système** y
répond par plateforme, et `sentinel health` aussi. Chaque élément dit s'il est
en place, quelle version il est et comment le corriger, avec la commande à
copier quand une commande le fait. Le bilan ne fait que regarder : il
n'installe rien et ne change rien.

| Plateforme | Ce qui est recherché |
|---|---|
| Web | Le navigateur qu'utilisent les exécutions, selon les paramètres, et les autres qu'une fiche peut demander : Chrome, Edge, et Chromium, Firefox et WebKit de Playwright. L'enregistreur vidéo, nécessaire quand les exécutions enregistrent une vidéo |
| Android | Le SDK Android et si `ANDROID_HOME` le désigne, `adb`, les outils de build du SDK, le programme d'émulateur, un appareil sur lequel s'exécuter (un émulateur ou un téléphone), Java, Node.js, Appium et son pilote `uiautomator2` |
| iOS | Xcode (en entier, avec son premier démarrage fait), un runtime de simulateur iOS, un appareil sur lequel s'exécuter (un simulateur ou un iPhone), Node.js, Appium et son pilote `xcuitest` |
| Extras | mitmproxy pour le journal réseau, et `idevicesyslog` pour le journal d'un vrai iPhone |

Une plateforme est **Prêt**, a **des choses à corriger**, ou est **Non
configuré** : sa base (le SDK Android, Xcode) n'est pas là du tout, ce qui
n'est pas une faute pour quelqu'un qui ne teste qu'une plateforme. Un élément
marqué facultatif ne retient pas une plateforme.

Le bilan regarde depuis l'endroit où Sentinel s'exécute, donc il voit ce que
voit une exécution. Un outil que seul un terminal connaît (son dossier est
ajouté au `PATH` par le fichier de démarrage de ce terminal) manque quand
Sentinel a été lancé d'ailleurs. Deux autres choses qu'il trouve et qu'on
manque facilement : un SDK que Sentinel trouve à sa place habituelle alors que
`ANDROID_HOME` n'est pas défini, ce dont Appium a besoin ; et un `JAVA_HOME`
qui désigne un dossier sans Java.

Quand Appium s'exécute sur un autre ordinateur (`appium_url`), on vérifie
seulement s'il répond : ses pilotes ne peuvent pas être lus d'ici.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

La commande se termine par 1 quand quelque chose doit être corrigé. Une
plateforme jamais configurée ne compte que si elle est nommée : sur un
ordinateur sans SDK Android, `sentinel health android` se termine par 1 et
`sentinel health` non.

Le bilan fonctionne sous macOS, Linux et Windows, et ce qu'il dit pour
installer une chose convient au système sur lequel il tourne. Sous Linux, il
cherche aussi KVM, dont l'émulateur Android a besoin. Essayé à la main sur un
Mac seulement : pour Linux et Windows, des tests tiennent lieu de ces systèmes.
