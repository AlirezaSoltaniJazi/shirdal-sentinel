# Pruebas de carga

Forma parte de la [documentación de Sentinel en español](README.md).

Una prueba de carga ejecuta una [tarjeta de API](api-cards.md) con muchos
usuarios virtuales a la vez y mide cómo aguanta el servidor: con qué rapidez
responde, con qué frecuencia falla y cuántas peticiones por segundo atiende.
Los umbrales de la tarjeta dicen qué es suficiente, así que una ejecución se
supera o falla como cualquier otra prueba, en su ordenador o en CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## Cómo ejecuta una tarjeta un usuario virtual

Cada usuario virtual es un cliente independiente. Ejecuta los pasos de la
tarjeta del primero al último, hace una pausa y vuelve a empezar, hasta que
termina la ejecución:

- Tiene su propia sesión, así que las cookies que pone un servidor se quedan
  con ese usuario.
- Mantiene abierta su conexión con el servidor entre peticiones, como hacen un
  navegador o una app, de modo que solo su primera petición tarda lo que
  cuesta conectarse. Cuando el servidor cierra la conexión, la petición
  siguiente abre una nueva. Una petición que se perdió porque el servidor
  cerró la conexión justo cuando llegaba se envía una vez más si es seguro
  hacerlo (`GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS`), y el informe dice
  cuántas fueron; cualquier otra cuenta como fallida. Una ejecución normal de
  la tarjeta abre una conexión para cada petición.
- Un valor guardado con `save` lo usan los pasos siguientes, como en una
  ejecución única. Cada vuelta empieza sin nada guardado.
- Una comprobación de una respuesta que falla marca como fallida la petición
  anterior. Una comprobación dura termina la vuelta del usuario; una suave
  la deja seguir.
- Las filas de datos se reparten entre los usuarios, una fila por vuelta.

En una ejecución de carga solo puede haber peticiones, comprobaciones de una
respuesta y acciones `wait`: no se abre ningún navegador ni se usa IA. Una
ejecución de carga envía muchas más peticiones que una ejecución única, así
que una tarjeta que cambia datos, como una que hace pedidos, los cambia muchas
veces.

## Los ajustes de carga de una tarjeta

La parte `load:` de una tarjeta dice cómo se ejecuta bajo carga. Sin ella,
cualquier tarjeta de API se puede ejecutar igualmente bajo carga con los
ajustes habituales, y el comando puede cambiar cada uno de ellos.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Ajuste | Qué es | Por defecto |
|---|---|---|
| `shape` | Cómo cambia el número de usuarios durante la ejecución: vea la tabla de abajo | `load` |
| `users` | Cuántos usuarios virtuales | `10` |
| `duration` | Cuánto tiempo se mantienen los usuarios: `30s`, `5m`, `1h` o `1h30m` | lo que suele durar la forma |
| `ramp_up` | Cuánto tardan los usuarios en arrancar, uno tras otro a ritmo constante | `10s` |
| `ramp_down` | Cuánto tardan en detenerse al final | `0s` |
| `think` | Una pausa entre las vueltas de un usuario: `1s`, o `1s-3s` para una al azar | `0s` |
| `rows` | `turn` reparte las filas de datos en orden, `random` elige una en cada vuelta | `turn` |
| `thresholds` | Los límites que debe respetar toda la ejecución para superarse | ninguno |
| `requests` | Umbrales para una sola petición, por su línea tal como la escribe la tarjeta | ninguno |
| `max_errors` | La ejecución se detiene tras este número de peticiones fallidas | nunca |
| `stages` | Para la forma `custom`: las partes de la ejecución, una tras otra | ninguna |

## Formas de una ejecución

| Forma | Qué hacen los usuarios | A qué responde | Duración habitual |
|---|---|---|---|
| `smoke` | Un usuario durante poco tiempo | ¿Funciona la tarjeta, antes de una ejecución mayor? Un solo error la hace fallar | 30 s |
| `load` | Suben hasta el número de usuarios, se mantienen y vuelven a bajar | ¿Va bien el servidor con el tráfico que espera? | 5 min |
| `stress` | Suben hasta el número de usuarios, luego a 1,5, 2 y 3 veces ese número, y después vuelven a él | ¿Dónde se rompe, y se recupera después? | 10 min |
| `spike` | Una décima parte de los usuarios, luego todos de golpe, y otra vez una décima parte | ¿Sobrevive a una ráfaga repentina? | 5 min |
| `soak` | Los usuarios se mantienen durante mucho tiempo | ¿Se vuelve lento o pierde memoria con las horas? | 1 h |
| `breakpoint` | Cada vez más usuarios, hasta `users`, mientras no se incumpla un umbral | ¿Cuánto puede aguantar? | 10 min, o hasta que se rompa |
| `custom` | Las fases que indica la tarjeta | Cualquier otra cosa | la de las fases |

Una ejecución de estrés informa de cada parte por separado, para poder
comparar los tiempos de cuando más se le exigía con los de cuando volvió a los
usuarios habituales. Una ejecución de punto de ruptura mira los últimos cinco
segundos, una vez por segundo, y se detiene en el primer umbral que incumplen.
Informa de cuántos usuarios había entonces y de cuántas peticiones por segundo
atendía el servidor. Se supera si no se incumplió nada hasta llegar a `users`,
así que necesita un umbral de tiempos o de errores: `rps` no cuenta mientras
sube, porque empieza con un solo usuario.

En una ejecución personalizada, cada fase lleva a los usuarios de forma
constante hasta su propio número en su propio tiempo. Una fase sin duración
salta a él de golpe:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Umbrales

| Umbral | Qué mide | Se cumple cuando |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | El tiempo de una respuesta: `800ms`, `1.5s`, o solo un número de milisegundos | es como mucho este |
| `errors` | La proporción de peticiones que fallaron, como `1%` | es como mucho esta |
| `rps` | Las peticiones por segundo en toda la ejecución | son al menos estas |

`p95: 800ms` significa que 95 de cada 100 respuestas llegaron en 800 ms o
menos. Una petición falla cuando no llega ninguna respuesta, cuando su estado
no es el que espera el paso, cuando no se pudo guardar un valor o cuando falló
una comprobación de su respuesta.

Sin ningún umbral, una ejecución no puede fallar por velocidad ni por errores,
y el informe lo dice. `sentinel check` también avisa de ello, e informa de un
umbral de `requests` que no nombra ninguna petición de la tarjeta.

## El comando

Toma una tarjeta o varias, por id o archivo, o una carpeta: todas las tarjetas
que contiene con ajustes de carga. Si son varias, se ejecutan una tras otra, y
la peor decide cómo termina el comando. Una tarjeta de la carpeta que no se
puede leer detiene el comando antes de la primera ejecución, y lo mismo hacen
dos tarjetas con el mismo id, porque el informe de una sustituiría al de la
otra. `Ctrl+C` deja fuera las tarjetas que siguen a la que se está ejecutando.

| Opción | Qué hace |
|---|---|
| `--shape` | Usa esta forma en lugar de la de la tarjeta |
| `--users`, `--duration`, `--ramp-up`, `--think` | Cambia uno de los ajustes de carga de la tarjeta para esta ejecución |
| `--env ENVIRONMENT` | El entorno de Datos de prueba cuyos valores lee la tarjeta |
| `--allow-production` | Ejecuta aunque el entorno se llame `Production`, `prod` o `live` |
| `--max-users N` | El máximo de usuarios permitidos a la vez, en lugar del ajuste |
| `--export FORMATS` | Escribe además el informe como `html`, `json`, `csv` o `junit`: uno, o varios separados por comas |
| `--export-to FOLDER` | Dónde escribe `--export`. Sin ella: `load-report` |
| `--json FILE` | Escribe además el informe en este archivo |
| `--compare RUN` | Falla cuando la ejecución es peor que una anterior: `baseline`, el id de una ejecución conservada, el archivo JSON de un informe, o una carpeta con varios |
| `--tolerance SHARE` | Cuánto deja `--compare` que empeoren el p95 y el ritmo. Sin ella: `20%` |
| `--set-baseline` | Compara con esta ejecución las siguientes de la tarjeta, si se supera |
| `--quiet` | Omite la línea que se imprime cada segundo durante la ejecución |

Mientras se ejecuta, una línea por segundo dice hasta dónde ha llegado,
cuántos usuarios hay activos, cuántas peticiones por segundo reciben respuesta
y el p95 de los últimos cinco segundos. `Ctrl+C` detiene la ejecución, y el
informe muestra lo que se hizo hasta ese momento.

El comando termina con `0` si la ejecución se superó, con `1` si falló y con
`2` si no pudo empezar, por ejemplo con una tarjeta que se ejecuta en un
navegador o con un secreto sin definir.

## El informe

Cada ejecución se conserva como un archivo en `.sentinel/load/`, y el comando
imprime dónde. Contiene:

- el resultado, la forma, el máximo de usuarios, cuánto duró y por qué
  terminó;
- las peticiones, los fallos, el ritmo y los tiempos de toda la ejecución;
- lo mismo para cada petición de la tarjeta;
- cada umbral con su límite, lo que se midió y si se cumplió;
- los errores, por tipo y petición, con cuántas veces, cuándo fue la primera y
  un mensaje de cada uno, con los secretos ocultos como en cualquier informe;
- cada segundo de la ejecución: usuarios, peticiones, fallos, p50, p95 y p99;
- cada parte de la ejecución, si la forma tiene varias;
- en una ejecución de punto de ruptura, dónde se rompió;
- lo ocupado que estaba el ordenador que enviaba la carga.

Todos los usuarios se ejecutan en un solo proceso de Python, que trabaja en un
núcleo a la vez. Si ese núcleo estuvo ocupado la mayor parte de la ejecución,
el informe lo dice: los tiempos pueden mostrar entonces los límites del
ordenador que envió la carga y no los del servidor. Ejecute menos usuarios
desde él o añada una pausa entre vueltas. Si se quedó sin conexiones, de modo
que algunas peticiones nunca salieron de él, esos errores se nombran aparte y
el informe lo dice: ejecute menos usuarios, o permítale abrir más archivos a la
vez (`ulimit -n`).

## Las ejecuciones a lo largo del tiempo

La página **Rendimiento** de la app web muestra todas las ejecuciones de carga
que se conservan: las de la app web, las del comando y los informes traídos con
**Importar un informe**, como el archivo JSON de un job de CI. Se pueden
filtrar por tarjeta, forma, entorno y resultado. Para una sola tarjeta, dibuja
cómo cambiaron el p95, los fallos y el ritmo de una ejecución a otra, cada uno
con su umbral.

**Ejecuciones que se conservan**, en la configuración, vale también para las
ejecuciones de carga: después de una ejecución se eliminan los informes más
antiguos que pasan de ese número. Una referencia se queda.

## ¿Es más lento que antes?

Un umbral dice qué es suficiente. Para darse cuenta de que el servidor se ha
vuelto más lento aunque siga siendo suficiente, compare una ejecución con una
anterior:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

El primer comando convierte su ejecución en la referencia de la tarjeta, si se
supera. En la app web, **Usar como referencia** en un informe hace lo mismo. El
segundo falla cuando su ejecución es peor que la referencia:

| Medida | Es peor cuando |
|---|---|
| El p95, de toda la ejecución y de cada petición | es más de un 20 % más largo, y la diferencia es de al menos 10 ms |
| Las peticiones por segundo | son más de un 20 % menos |
| Los fallos | su proporción sube más de 1 punto porcentual |
| El máximo de usuarios, entre dos ejecuciones `breakpoint` | son más de un 20 % menos. En ese caso no decide nada más |

Una ejecución `breakpoint` que incumplió un umbral también puede ser la
referencia. Comparada con otra igual, solo falla cuando el servidor aguantó
menos usuarios que antes.

`--tolerance 10%` cambia ese 20 %. Los demás tiempos se muestran junto a estos
y no deciden. También se pueden comparar dos ejecuciones con otra forma, otro
entorno u otro número de usuarios, y el informe dice que no son equivalentes.

En la app web, **Comparar con** en un informe pone lado a lado dos ejecuciones
cualesquiera de una tarjeta, con sus gráficos superpuestos.

Un job de CI empieza sin las ejecuciones del anterior. Guarde en el repositorio
el informe de una buena ejecución y compare con él. Si se le da una carpeta,
cada tarjeta se compara con el archivo que lleva su nombre:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Hágalo en el mismo tipo de ordenador que luego compara con él: un portátil y un
runner de CI no envían la misma carga.

## Límites que mantienen segura una ejecución

- Una ejecución rechaza un entorno llamado `Production`, `prod` o `live` salvo
  que `--allow-production` diga que es a propósito: una prueba de carga
  ralentiza un servicio para sus usuarios reales.
- Una ejecución arranca como mucho 500 usuarios a la vez. Cámbielo para el
  proyecto en `pyproject.toml`, o para una ejecución con `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## El informe como archivo

`--export` escribe el informe para que otros lo lean o trabajen con él. En la
app web, **Guardar como** en la página de un informe da los mismos archivos.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Formato | Archivos | Qué contiene |
|---|---|---|
| `html` | `<card>.html` | Una página con los umbrales, los gráficos y las tablas. No necesita red, y se imprime a PDF desde un navegador |
| `json` | `<card>.json` | Todo el informe. `format` aumenta cuando una parte cambia de significado |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Las cifras de cada petición, y la ejecución segundo a segundo |
| `junit` | `<card>.junit.xml` | Una prueba para la ejecución y una para cada umbral, para un servidor de CI que muestra resultados de pruebas |

Los secretos están ocultos en ellos como en el propio informe.

## En CI

El comando termina con `1` cuando se incumple un umbral, así que el job falla
con él. Si se le da una carpeta, ejecuta una tras otra todas las tarjetas que
contiene con ajustes de carga:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Para GitHub Actions, `sentinel ci` escribe un workflow que hace esto:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` se inicia a mano y una vez por semana, no en cada push: una
ejecución de carga tarda minutos y ralentiza el servidor al que llama. Muestra
las cifras en la página del job y guarda los informes como artefacto. La acción
que usa admite `load: true`, `cards`, `environment`, y más opciones del comando
en `args`, como `--users 50 --duration 2m`. Para exigir los umbrales a las pull
requests, añada `pull_request:` al `on:` del workflow, con una `--duration`
corta, o `--shape smoke`.

## Tarjeta de ejemplo

**Example: Record shop API, load test** inicia sesión, busca en los discos y
lee la cuenta como cinco compradores a la vez durante veinte segundos, contra
el sitio de demostración. Inicie el sitio de demostración con
`uv run sentinel demo`, o con la app web, que lo sirve. En una ejecución
normal, la tarjeta recorre sus pasos una vez.

## Lo que las pruebas de carga aún no hacen

- Todos los usuarios se ejecutan en un solo ordenador.
