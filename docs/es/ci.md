# Ejecutar las tarjetas en CI

Forma parte de la [documentación de Sentinel en español](README.md).

`sentinel ci` escribe workflows de GitHub Actions que ejecutan las tarjetas de un proyecto, uno por plataforma, en `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Se ejecuta en | Qué hace |
|---|---|---|
| `sentinel-web.yml` | Linux | Las tarjetas web en un navegador, un job por cada navegador de su lista |
| `sentinel-api.yml` | Linux | Las tarjetas API, sin navegador |
| `sentinel-android.yml` | Linux con KVM | Las tarjetas Android en un emulador, un job por cada versión de Android de su lista |
| `sentinel-ios.yml` | macOS | Las tarjetas iOS en un simulador: el iPhone más reciente, salvo que se nombre otro |

Un workflow que ya existe se deja como está. Los workflows son un punto de partida: cambie a su gusto cuándo se ejecutan, los navegadores y las versiones de Android.

## La action

Cada workflow usa la action del repositorio de Sentinel, en la versión que lo escribió. La action instala Sentinel y lo que necesita la plataforma: el navegador, o Appium y su driver. En macOS también arranca un simulador. Después ejecuta las tarjetas de esa plataforma:

```yaml
- uses: actions/checkout@v7
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Entrada | Por defecto | Qué es |
|---|---|---|
| `platform` | `web` | Las tarjetas que se ejecutan, por su plataforma: `web`, `api`, `android`, `ios` o `all` |
| `cards` | `cards` | Los archivos o carpetas de tarjetas |
| `browser` | `chromium` | El navegador de las tarjetas web |
| `simulator` | el iPhone más reciente | El simulador de las tarjetas iOS, por su nombre o id |
| `markers` | ninguno | Solo las tarjetas con estas etiquetas, como `smoke and not slow` |
| `environment` | el predeterminado | El entorno cuyas variables leen las tarjetas |
| `args` | ninguno | Más para pytest, como `--sentinel-keep video` |
| `sentinel` | el del proyecto | De dónde viene Sentinel: la versión del archivo `uv.lock` del proyecto, si no la de la action; o un requisito como `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` solo instala, para tarjetas que se ejecutan en un paso posterior |

Las tarjetas Android se ejecutan dentro del paso del emulador. Por eso el workflow de Android llama a la action con `run: "false"`, y luego ejecuta pytest en
`reactivecircus/android-emulator-runner`.

## Secretos

Un secreto que leen las tarjetas llega al job como variable de entorno con el mismo nombre. Añádalo en el repositorio, en **Settings**, **Secrets and variables**, **Actions**, y páselo al paso:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Más sobre nombres y entornos: [Secretos, variables y datos de prueba](secrets-and-variables.md). Cuando una ejecución falla, el workflow guarda
`.sentinel/runs`, con sus capturas de pantalla y registros, como artefacto del job.
