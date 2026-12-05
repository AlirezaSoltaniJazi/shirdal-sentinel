# Secretos, variables y datos de prueba

Forma parte de la [documentación de Sentinel en español](README.md).

<a id="secrets-and-variables"></a>

## Secretos y variables

Lo que cambia de un entorno a otro no va en un archivo de tarjeta: la
dirección de la app, una cuenta, una contraseña. Una tarjeta los nombra, dice
de qué clave se lee cada uno, y nada más:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

En la app web esto es **Ajustes de la tarjeta › Secretos y variables**: un
nombre, la clave, un interruptor **Secreto**, y dónde está el valor en este
ordenador (nunca el valor en sí). Un nombre nuevo es una variable salvo que el
interruptor esté activado; se activa solo para un nombre como `password` o
`API_KEY`. Lo mismo vale para una variable nueva en Datos de prueba.

### Una tarjeta, varios entornos

La misma tarjeta se ejecuta contra cualquier entorno. Cada entorno da a las
mismas claves sus propios valores, y una ejecución lee el entorno que está en
uso. La barra superior de la app web muestra ese entorno y lo cambia; en la
línea de comandos es `--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Un valor se puede dar en tres sitios. En `.env` y en la shell, una clave con
el prefijo de un entorno pertenece solo a ese entorno. El prefijo es el nombre
del entorno en mayúsculas, con `_` para todo lo que no es una letra o un
dígito, y dos `_` detrás: `UAT__` para UAT, `PRE_PROD__` para Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

Gana el primero de estos que tenga un valor:

| Orden | Dónde | Útil para |
|---|---|---|
| 1 | La shell: `UAT__SHOP_URL`, luego `SHOP_URL` | CI, y una ejecución con otro valor |
| 2 | `.env` con el prefijo: `UAT__SHOP_URL` | Valores por entorno, guardados en un archivo. Git ignora el archivo. |
| 3 | **Datos de prueba › Variables**, el entorno en uso: su propio valor, luego el permanente | Valores guardados en la app web |
| 4 | `.env` sin prefijo: `SHOP_URL` | Lo que es igual en todos los entornos |

Así que la shell gana a los archivos y a la app web, y un valor para un
entorno gana a un valor para todos. Cada ejecución anota su entorno: la página
de la ejecución y el informe del terminal dicen dónde se ejecutó.

- El valor se pone en un paso solo en el momento en que el paso se realiza.
  Nunca se guarda en la tarjeta, y Claude nunca lo recibe: un paso se compila
  con `{{password}}` dentro, y cada valor se quita de lo que se pregunta a
  Claude.
- Los textos de los pasos, los mensajes, el terminal, el archivo de eventos y
  el historial de ejecuciones muestran `••••••` en su lugar.
- Una tarjeta cuyo secreto no tiene valor no arranca: la ejecución falla de
  inmediato y nombra la variable.
- Una variable se muestra tal cual. Un secreto se oculta, y también una
  variable que Datos de prueba marca como secreto, la llame como la llame la
  tarjeta.
- `uv run sentinel check` informa de una tarjeta cuyas filas de datos aún
  tienen una columna con el nombre de un secreto o de una variable, y avisa de
  uno que ningún paso usa.
- Las capturas y los vídeos muestran lo que muestra la página. Un campo de
  contraseña muestra puntos; un secreto escrito en un campo normal se puede
  leer en ellos.

### Variables por entorno

**Datos de prueba › Variables** guarda valores en la app web, un conjunto por
entorno. Elija un entorno de la lista o escriba un nombre propio.

La lista es un ajuste. Empieza con 21 entornos habituales: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow y Production. Cada nombre es un
entorno propio; ninguno sustituye a otro. Cambie la lista por los entornos de
su proyecto en **Configuración › Entornos**, o en `pyproject.toml`, que
entonces comparte todo el equipo:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

La lista solo dice lo que se ofrece. Los entornos ya añadidos, y sus
variables, no cambian por ella.

**Variables personales y permanentes.** Una variable es personal hasta que la
hace permanente, igual que una tarjeta.

| | Guardada en | En el repositorio | Quién la tiene |
|---|---|---|---|
| Variable personal (por defecto) | `.sentinel/variables.json` | No | Usted |
| Variable permanente | `cards/variables.yaml` | Sí | Todos los que tienen el proyecto |

Active **Permanente** para lo que todo el equipo necesita y puede ver, como la
dirección de cada entorno. Un secreto nunca puede ser permanente: estaría en
un archivo que va al repositorio. Su propio valor con el mismo nombre ocupa el
lugar de uno permanente en su ordenador, sin cambiarlo para nadie más.

**Importar y exportar.** La pestaña Variables importa un archivo CSV y exporta
uno, para que un conjunto de variables se pueda pasar a un compañero o guardar
como punto de partida. Las columnas son `environment`, `name`, `value`,
`secret` y `permanent`; las dos últimas se pueden omitir:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Una importación añade los entornos nuevos, sustituye una variable del mismo
nombre y dice qué filas dejó fuera y por qué. Una fila que no dice ni yes ni
no bajo `secret` es un secreto solo cuando su nombre lo dice, como
`SHOP_PASSWORD`. Una exportación deja vacíos los valores de los secretos salvo
que los pida; un archivo con ellos tiene cada contraseña en texto plano.
**Archivo de ejemplo** descarga un archivo pequeño con este formato.

Un entorno es el predeterminado: las ejecuciones lo leen. Se puede nombrar
otro para una ejecución:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Cada variable tiene un nombre, un valor y un interruptor **Secreto**. Un
secreto se guarda cifrado (Fernet: AES con un HMAC), no se vuelve a mostrar y
se oculta en las ejecuciones. Una variable que no es un secreto, como una
dirección, se muestra tal cual.

Las variables personales se guardan en `.sentinel/variables.json`, que Git
ignora, así que se quedan en su ordenador. La clave que abre los secretos se
guarda en `~/.sentinel/keys/`, fuera del proyecto: una copia de la carpeta del
proyecto no la lleva, y sin ella un secreto hay que guardarlo de nuevo.
`SENTINEL_KEY` puede contener la clave en lugar del archivo. En CI, defina
variables de entorno con los mismos nombres: ganan a lo guardado en la app
web.

## Datos de prueba

La página **Datos de prueba** tiene dos pestañas. **Variables** guarda valores
por entorno: vea «Secretos y variables». **Persona inventada** inventa una
persona para rellenar formularios: nombre y apellido, número de teléfono (con
y sin el prefijo del país), dirección, ciudad, código postal, región, correo
electrónico, fecha de nacimiento, un UUID y un número aleatorio de la longitud
que elija, cada uno con un botón Copiar. Los nombres y las direcciones vienen
de la biblioteca Faker y tienen el aspecto de los del país elegido; se ofrecen
35 países, aquellos para los que Faker tiene direcciones y teléfonos propios.
Los correos usan `example.com`, un dominio reservado para ejemplos, salvo que
dé uno propio. Los números de teléfono siguen el patrón del país pero no se
comprueban contra un plan de numeración real.
