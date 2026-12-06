# Exécuter les fiches en CI

Fait partie de la [documentation de Sentinel en français](README.md).

`sentinel ci` écrit des workflows GitHub Actions qui exécutent les fiches d'un projet, un pour chaque plateforme, dans `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Tourne sur | Ce qu'il fait |
|---|---|---|
| `sentinel-web.yml` | Linux | Les fiches web dans un navigateur, un job pour chaque navigateur de sa liste |
| `sentinel-api.yml` | Linux | Les fiches API, sans navigateur |
| `sentinel-android.yml` | Linux avec KVM | Les fiches Android sur un émulateur, un job pour chaque version d'Android de sa liste |
| `sentinel-ios.yml` | macOS | Les fiches iOS sur un simulateur : le plus récent des iPhone, sauf si un autre est nommé |

Un workflow déjà présent est laissé tel quel. Les workflows sont un point de départ : changez à votre guise quand ils tournent, les navigateurs et les versions d'Android.

## L'action

Chaque workflow utilise l'action du dépôt de Sentinel, dans la version qui l'a écrit. L'action installe Sentinel et ce dont la plateforme a besoin : le navigateur, ou Appium et son pilote. Sous macOS, elle démarre aussi un simulateur. Puis elle exécute les fiches de cette plateforme :

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Entrée | Par défaut | Ce que c'est |
|---|---|---|
| `platform` | `web` | Les fiches à exécuter, selon leur plateforme: `web`, `api`, `android`, `ios` ou `all` |
| `cards` | `cards` | Les fichiers ou dossiers de fiches |
| `browser` | `chromium` | Le navigateur des fiches web |
| `simulator` | le plus récent des iPhone | Le simulateur des fiches iOS, par son nom ou son identifiant |
| `markers` | aucun | Seulement les fiches avec ces étiquettes, par exemple `smoke and not slow` |
| `environment` | celui par défaut | L'environnement dont les fiches lisent les variables |
| `args` | aucun | D'autres arguments pour pytest, par exemple `--sentinel-keep video` |
| `sentinel` | celui du projet | D'où vient Sentinel : la version du fichier `uv.lock` du projet, sinon celle de l'action ; ou une exigence comme `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` installe seulement, pour des fiches qui tournent dans une étape suivante |

Les fiches Android tournent dans l'étape de l'émulateur. Le workflow Android appelle donc l'action avec `run: "false"`, puis lance pytest dans
`reactivecircus/android-emulator-runner`.

## Secrets

Un secret que les fiches lisent arrive au job comme variable d'environnement du même nom. Ajoutez-le dans le dépôt sous **Settings**, **Secrets and variables**, **Actions**, et passez-le à l'étape :

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Plus sur les noms et les environnements : [Secrets, variables et données de test](secrets-and-variables.md). Quand une exécution échoue, le workflow garde
`.sentinel/runs`, avec ses captures d'écran et ses journaux, comme artefact du job.
