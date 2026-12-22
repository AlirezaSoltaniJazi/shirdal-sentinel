## Empieza aquí {#start-here}

Una **tarjeta** es un caso de prueba: una lista de pasos que un navegador
ejecuta en orden. Una tarjeta se supera cuando cada paso hizo lo que debía.

Hay tres formas de crear una tarjeta. Las tres acaban en lo mismo, una lista de
pasos que puedes leer, editar y ejecutar.

| Forma | Lo que haces | Útil para |
|---|---|---|
| Escribir los pasos | Añades los pasos uno a uno y dices con palabras sencillas qué hace cada uno | Control total |
| Describirla | Escribes la prueba entera como un texto corto; Claude deduce los pasos | Una primera versión rápida |
| Grabarla | Haces el flujo tú mismo en un navegador o en un dispositivo; cada clic o toque se convierte en un paso | Flujos largos, sin IA |

Crea una tarjeta con **Nueva tarjeta** o **Grabar un flujo** en la página
Tarjetas.

Claude solo se usa cuando un paso es nuevo o se ha editado. Mira la página una
vez, encuentra el elemento al que se refiere el paso y lo guarda en la tarjeta.
Después la tarjeta se reproduce sin Claude, así que las ejecuciones son rápidas y
no cuestan nada.

### Plataformas

La página Tarjetas tiene una sección por plataforma: **Web**, **API**,
**Android** e **iOS**. Las tarjetas Web prueban páginas en un navegador. Las
tarjetas API llaman al servidor que hay detrás de la app: consulta **Tarjetas
API** más abajo. Las tarjetas Android prueban una app en un teléfono o un
emulador, y las tarjetas iOS en un simulador de iPhone: consulta **Tarjetas
Android** y **Tarjetas iOS** más abajo. **Nueva tarjeta** pregunta de qué
plataforma es la nueva tarjeta.

## Pasos {#steps}

Cada paso tiene un tipo. El tipo decide qué puede hacer el paso y si necesita a
Claude.

| Tipo | Qué hace | Ejemplo | Usa Claude |
|---|---|---|---|
| Navegar | Abre una dirección | `open example.com/login` | Nunca |
| Acción | Hace clic, escribe, elige, marca, pulsa una tecla, espera | `click Sign in` | Una vez |
| Comprobación | Comprueba algo en la página | `the title contains Welcome` | Una vez |
| Accesibilidad | Analiza la página en busca de problemas de accesibilidad | `page meets WCAG 2.2 AA` | Nunca |
| Extraer | Guarda una tabla, lista o formulario en un archivo | `save every order to orders.csv` | Una vez |
| Petición | Llama a la API de un servidor | `GET /api/orders` | Nunca |

Un paso es una instrucción. "Inicia sesión como admin" son tres pasos: escribir
el nombre, escribir la contraseña, hacer clic en el botón.

Un paso que dice **Hay que compilarlo** es nuevo o se ha editado: pulsa
**Compile & run** y Claude lo compila. Un paso que dice **Compilado** se
reproduce tal cual.

En **Detalles** puedes darle tú mismo a un paso su localizador, como opciones.
Un paso así nunca usa Claude. Las tarjetas grabadas se escriben de esta forma.

### Elementos guardados

Un localizador que comparten muchos pasos se guarda una sola vez, con un nombre.
**Localizadores › Elementos guardados** es la biblioteca: un elemento tiene un
localizador para **Web**, **Android** e **iOS**, o uno **Común** para cada
plataforma que no tenga uno propio. Añade uno allí, o con **Guardar como
elemento** en un elemento elegido en el Inspector. Un paso lo usa en sus
opciones como `element: its_name`, y nunca usa Claude. Los mismos pasos se
ejecutan entonces en cada plataforma, y cuando el elemento cambia en la
biblioteca, todos los pasos que lo nombran lo siguen.

**Localizadores › Velocidad** muestra cuánto tardó cada paso en encontrar su
elemento en ejecuciones anteriores: su tiempo habitual, el más lento y el
localizador que lo encontró, con el paso más lento primero. El tiempo incluye la
espera a una página que aún se está cargando.

### Inspector

Para encontrar un localizador sin escribirlo, pulsa **Inspector** en la página
Tarjetas. Elige **Un navegador**, escribe una dirección y pulsa **Abrir**: la
página aparece como una imagen. Pulsa un elemento en ella para ver qué es y los
localizadores que lo encuentran a él y a nada más. Pulsar una parte de un botón,
un enlace o un campo elige ese control, que es el que tiene el test id.
**Añadir a una tarjeta** hace de él un paso (un clic, un texto escrito o una
comprobación) en una tarjeta que elijas o en una nueva que primero abre la
página.
**Haz clic en la página**, las flechas y la escritura navegan por el sitio desde
la imagen; **Sesión del navegador** abre la página con un perfil guardado, con la
sesión iniciada. **Cronometrarlos** prueba cada localizador del elemento elegido
y muestra cuánto tardó la búsqueda.
La misma página mira la pantalla de un dispositivo Android o de un simulador
iOS.
**Hacer una captura de pantalla** y **Empezar a grabar** guardan la página o
la pantalla en la biblioteca de Capturas; un iPhone real solo se captura así.

### Acciones sobre el propio navegador

Algunas acciones no tratan de un elemento: recargar la página, una recarga
forzada (sin la caché del navegador), borrar las cookies, cambiar la conexión a
internet, desplazarse al principio o al final de la página. Añade un paso
Acción, abre sus **Detalles** y elige una en **Acción predefinida**. Estas nunca
usan Claude.

### Tarjetas API

Una tarjeta API llama al servidor que hay detrás de la app y comprueba lo que
responde. No se abre ningún navegador y Claude nunca se usa. Elige **API** en la
página Tarjetas y pulsa **Nueva tarjeta**; dale la dirección de la API, para que
un paso pueda indicar una ruta.

- **Un paso Petición** envía una petición. Escribe el método y la dirección como
  texto del paso, por ejemplo `POST /api/login`. En **Detalles** están las
  cabeceras, el cuerpo, el estado que debe tener la respuesta (vacío: se supera
  cualquier estado por debajo de 400) y lo que se guarda de la respuesta.
- **Los parámetros de consulta** van en *Valores de la consulta*, uno por línea,
  por ejemplo `genre = Jazz`. Se añaden a la dirección después del signo de
  interrogación.
- **Un paso Comprobación** comprueba la respuesta de la petición anterior: su
  estado, una cabecera, el cuerpo o uno de sus campos, su forma, el tiempo que
  tardó o su tamaño. Un campo se indica por su posición, como `user.name`,
  `items[0].id`, `items.length` (cuántos elementos) o `title.length` (cuántos
  caracteres).
- **El esquema de una respuesta.** Elige *Esquema (JSON Schema)* y pega un JSON
  Schema: dice qué campos deben estar y de qué tipo. Una ejecución indica cada
  lugar en que la respuesta se aparta de él.
- **Un conjunto de datos.** Una tarjeta API tiene filas de datos como cualquier
  otra tarjeta. Usa `{{column}}` en una dirección, un valor de consulta, un
  cuerpo o un valor esperado, y la tarjeta se ejecuta una vez por fila.
- **Guardar un valor.** En *Guardar de la respuesta*, escribe un nombre y la
  posición de su valor, como `token = body.token`. Cada paso posterior lo usa
  como `{{token}}`. Una posición es `status`, `time`, `url`, `header.<name>`,
  `cookie.<name>`, `body` o `body.<field>`.

La página de la ejecución muestra cada petición con su respuesta. Los secretos
de la tarjeta, un valor guardado con nombre de secreto (como `token`) y las
cabeceras como `Authorization` se muestran como puntos.

**La API y el navegador en una sola tarjeta.** Añade un paso Petición a una
tarjeta web: se ejecuta contra la API. Para usar en las páginas lo que guardó,
añade un paso Acción y elige una de estas en **Acción predefinida**; después pon
tu propio nombre y valor en sus opciones:

| Acción | Opciones |
|---|---|
| Darle una cookie al sitio | `verb: set_cookie`, `value: session={{token}}` |
| Poner una entrada en el almacenamiento del sitio | `verb: set_storage` (o `set_session_storage`), `value: token={{token}}` |
| Enviar una cabecera con cada petición del navegador | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Un paso Comprobación en una tarjeta web tiene un interruptor, **Comprobar la
respuesta de la petición anterior, no la página**. En una tarjeta API, un paso en
el navegador lo indica en **Se ejecuta en**. Los ajustes de una tarjeta API no
tienen nada sobre un navegador, hasta que uno de sus pasos se ejecuta en uno.

Seis tarjetas de ejemplo muestran todo esto. Sus nombres empiezan por
**Example: Record shop API**: el inicio de sesión y un pedido, el esquema de la
respuesta, el tiempo y el tamaño de la respuesta, los parámetros de consulta, un
conjunto de datos, y la API junto con la web.

### Pruebas de carga

Muchos usuarios virtuales pueden ejecutar una tarjeta API a la vez, para ver
con qué rapidez responde su servidor bajo carga y dónde se rompe. Pulsa
**Configurar** en **Prueba de carga**, al pie de la página de la tarjeta, y
luego **Ejecutar carga**.

- **La forma** dice cómo llegan y se van los usuarios: mantenidos en lo que
  esperas (*Carga*), un usuario para ver que funciona (*Smoke*), más allá de lo
  habitual (*Estrés*), una ráfaga repentina (*Spike*), durante horas
  (*Resistencia*), cada vez más hasta que algo se rompe (*Punto de ruptura*), o
  fases propias (*Personalizado*). El gráfico muestra la ejecución antes de que
  empiece.
- **Los umbrales** deciden si la ejecución se supera: el tiempo por debajo del
  cual debe quedar el 95 % de las peticiones, la proporción que puede fallar o
  las peticiones por segundo que hay que alcanzar. Elige una petición en
  **Umbrales de** para darle los suyos.
- **Mientras se ejecuta**, la página muestra los usuarios, el ritmo, los tiempos
  y los fallos. **Detener** termina la ejecución y guarda su informe. Solo se
  hace una ejecución de carga a la vez.
- **El informe** tiene los tiempos a lo largo de la ejecución, cada petición por
  separado y lo que falló. Los últimos aparecen debajo de los ajustes.
- **Rendimiento**, en el menú, muestra todas las ejecuciones de carga. Elige ahí
  una tarjeta para ver cómo cambiaron sus tiempos, sus fallos y su ritmo de una
  ejecución a otra. En un informe, **Usar como referencia** marca la ejecución
  con la que se miden las posteriores, y **Comparar con** pone otra ejecución a
  su lado.

Una ejecución de carga lee las variables del entorno elegido en la barra
superior. Pregunta antes cuando ese entorno se llama `Production`, `prod` o
`live`: una prueba de carga ralentiza un servicio para quienes lo están usando.
La misma ejecución desde un terminal o en CI es `uv run sentinel load my-card`.

### Tarjetas Android

Una tarjeta Android prueba una app en un teléfono, una tableta o un emulador. La
escribes como una tarjeta web: pasos Acción y Comprobación con palabras
sencillas, que Claude compila una vez a partir de la pantalla, o con un
localizador tuyo en **Detalles**.

**Antes de la primera ejecución** (cada paso de la instalación está en
**Preparar un Mac para Android e iOS**):

1. Instala Appium y su controlador Android: `npm install -g appium`, y después
   `appium driver install uiautomator2`.
2. Arranca un emulador (Android Studio › Device Manager), o conecta un teléfono
   con la depuración USB activada. `adb devices` debe mostrarlo.

Una ejecución arranca Appium por sí sola cuando no está en marcha.
**Configuración › Teléfonos, tabletas y emuladores** tiene su dirección y el
dispositivo que se usa.

**La app de la tarjeta.** Elige **Android** en la página Tarjetas, pulsa
**Nueva tarjeta** e indica el nombre de paquete de la app, como
`com.example.shop`. En **Ajustes de la tarjeta** también puedes indicar un
archivo `.apk` que se instala primero, y hacer que se borren los datos de la app
antes de cada ejecución. La ejecución abre la app antes del primer paso.

**Lo que es igual.** Hacer clic (un toque), escribir, vaciar, marcar, elegir,
esperar, y las comprobaciones: visible, habilitado, marcado, texto, cantidad,
valor. Las comprobaciones suaves, las filas de datos, los secretos y los pasos
que pueden no tener nada que hacer funcionan como en una página.

**Lo que añade una app.** En **Acción predefinida**: pulsar la tecla Atrás,
deslizar hacia arriba o hacia abajo. Un paso Navegar que dice `open the app`
abre la app de nuevo desde cero. Un elemento más abajo en una lista larga se
alcanza desplazándose solo.

**Cómo se encuentra un elemento.** Por su id (`test_id`), su descripción para
lectores de pantalla (`label`), lo que es y lo que dice (`role`), su texto, la
pista de un campo vacío (`placeholder`) o un XPath. El CSS no encuentra nada en
una app.

**Con la API.** Añade un paso Petición a una tarjeta Android: se ejecuta contra
la API, y lo que guarda se puede usar en los pasos de la app como `{{name}}`.

Los análisis de accesibilidad, las comprobaciones de localización, los pasos
Extraer y las tarjetas libres son solo para tarjetas web. **Example: Record shop
app (Android)** instala la app de demostración que viene con Sentinel y se
ejecuta contra ella.

### Tarjetas iOS

Una tarjeta iOS prueba una app en un simulador de iPhone. Se escribe y se
ejecuta como una tarjeta Android.

**Antes de la primera ejecución:** un Mac con Xcode; Appium con su controlador
iOS (`appium driver install xcuitest`); y un simulador en marcha (Xcode ›
Open Developer Tool › Simulator). La primera ejecución en un simulador tarda unos
minutos, mientras Appium construye el asistente que lo controla.

**La app de la tarjeta** se indica por su bundle id. En **Ajustes de la tarjeta**
puedes indicar una carpeta `.app` (o un `.zip` de ella) que se instala primero.

**Lo que cambia.** Un iPhone no tiene tecla Atrás: *Pulsar la tecla Atrás* toca
el botón de volver de la pantalla. Un elemento se encuentra por su identificador
de accesibilidad (`test_id`), su etiqueta de accesibilidad (`label`), lo que es y
lo que dice (`role`), su texto, el texto de ejemplo de un campo o un XPath.

**Example: Record shop app (iOS)** instala la app de demostración en el
simulador en marcha y ejecuta los mismos pasos que el ejemplo Android.

### Dispositivos

La página **Dispositivos** muestra cada emulador Android y simulador iOS de este
ordenador, y los teléfonos Android conectados, primero los que están en marcha.

Android e iOS tienen cada uno su pestaña, y la página abre la que estaba
abierta por última vez.

- **Arrancar** enciende un dispositivo. La flecha de al lado lo arranca sin su
  ventana. **Detener** lo apaga.
  Hasta que se apaga, aparece como **Apagando**.
- **Usar para ejecuciones** hace que las ejecuciones de esa plataforma usen el
  dispositivo. Una ejecución arranca el dispositivo que indica cuando está
  apagado, y lo deja encendido.
- Si no hay ningún dispositivo elegido, una ejecución usa el que está en marcha.

**Distribución de pruebas**, en el menú, ejecuta tarjetas en los dispositivos
y navegadores que elijas, a la vez. **Secuencial** ejecuta cada tarjeta en
cada uno, uno tras otro; **Paralelo** ejecuta cada tarjeta en cada uno, todos
a la vez; **Repartido** reparte las tarjetas entre ellos, de modo que cada
tarjeta se ejecuta una vez y la ejecución acaba antes. **Mostrar el plan**
dice qué dispositivo ejecutaría cada tarjeta. Solo se ejecutan las tarjetas de
las plataformas elegidas; elige **API** para las tarjetas API. La página de
una tarjeta hace lo mismo para esa tarjeta: la flecha junto a **Ejecutar**
ofrece **En varios dispositivos o navegadores…**.

Desde la línea de comandos: `sentinel devices`, `sentinel devices start <name>`
y `sentinel devices stop <name>`.

**El registro de un dispositivo.** El botón de registro en la fila de un
dispositivo en marcha muestra en directo lo que escriben el dispositivo y sus
apps: fíltralo por app, por la gravedad de la línea y por palabras, ponlo en
pausa y guarda en un archivo lo que se muestra. Una ejecución en un dispositivo
guarda el registro de su app, y la página de la ejecución enlaza a él.

**El registro de red.** **Registro de red** en la página Dispositivos muestra lo
que un dispositivo pide a internet y lo que vuelve, leído por un proxy en este
ordenador. Necesita mitmproxy: `uv add "shirdal-sentinel[network]"` o
`brew install mitmproxy`. **Leer su red** dirige un dispositivo Android al
proxy, y **Confiar en el certificado** permite leer las peticiones seguras: al
momento en un simulador iOS y en un emulador sin Play Store, a mano en cualquier
otro dispositivo Android, donde la página indica qué tocar. Chrome solo lee un
certificado instalado a mano: el menú junto al botón lo instala así en cualquier
dispositivo Android. Las peticiones de una app que no confía en el certificado
aparecen como "sin leer". Filtra por servidor,
método, respuesta y palabras; pulsa una fila para ver el intercambio completo;
**Guardar** te da un archivo HAR. Detener el proxy libera todos los
dispositivos. Un simulador iOS usa el ajuste de proxy del propio Mac, que
Sentinel no cambia, y un iPhone se configura a mano: **Cómo leerlo** enumera los
pasos. En un terminal: `sentinel network <device>`. Una ejecución en un
dispositivo Android guarda su registro de red cuando **Configuración ›
Evidencias** lo indica.

**Datos de la app.** El botón de datos en la fila de un dispositivo en marcha
muestra lo que una app guarda en él. Elige la app: primero vienen sus bases de
datos, luego sus preferencias, luego sus otros archivos. Una base de datos
muestra sus tablas; pulsa una, o escribe una consulta en SQL y pulsa
**Ejecutar** (Ctrl+Intro). **Seguir mirando** vuelve a copiar el archivo cada
cinco segundos y ejecuta la misma consulta, para que veas lo que la app escribe
mientras la usas. Solo se lee una copia, y se rechaza una consulta que cambiaría
la base de datos. Cualquier app se puede leer en un emulador Android sin Play
Store y en un simulador iOS; en cualquier otro dispositivo Android, las apps
compiladas para depuración. En un terminal: `sentinel appdata --app <id>`.

**Inspector.** El botón Inspector en la fila de un dispositivo en marcha muestra
su pantalla como una imagen. Pulsa un elemento: la página muestra lo que el
dispositivo dice de él, y los localizadores que lo encuentran a él y a nada más,
en el orden en que una tarjeta los prueba. **Añadir a una tarjeta** hace de él un
paso (un toque, un texto escrito o una comprobación) que nunca usa Claude; el
botón de copiar copia un localizador para las opciones de un paso. **Toca la
pantalla**, las flechas, y Atrás, Inicio e Intro navegan por la app desde la
página. Una tarjeta que se ejecuta en el dispositivo toma el control: pulsa
**Mirar de nuevo** después. La misma página mira una página en un navegador:
consulta **Inspector** en **Pasos**.

**Los dispositivos reales** aparecen primero, con cómo se llega a cada uno y lo
que aún le falta.

- **Un teléfono Android por cable:** activa la depuración USB, conéctalo y di
  que sí en el teléfono cuando pregunte por este ordenador.
- **Un teléfono Android por la red:** abre **Conectar un teléfono Android por la
  red**. Activa la depuración inalámbrica en el teléfono, vincúlalo con la
  dirección y los seis dígitos que muestra el teléfono, y después conéctate a la
  dirección de la parte superior de esa pantalla. Un teléfono con cable también
  puede pasar a Wi-Fi con **Usar por Wi-Fi**.
- **Un iPhone real** aparece en cuanto está conectado y confía en este
  ordenador. Para ejecutar una tarjeta en él, activa el modo desarrollador en el
  teléfono e indica tu equipo de desarrolladores de Apple en **Configuración ›
  Teléfonos, tabletas y emuladores**.

### Esperas

| Tipo | Qué es | Dónde |
|---|---|---|
| Espera implícita | Cuánto espera cada paso a su elemento, y cada comprobación a cumplirse | Configuración, o un tiempo propio de la tarjeta en Ajustes de la tarjeta |
| Espera explícita | Un tiempo solo para un paso, más largo o más corto | Los Detalles del paso |
| Esperar hasta | Una acción que espera a que un elemento esté visible, oculto, habilitado o deshabilitado | Escríbela como un paso: `wait until the spinner is gone` |
| Espera fija | Una pausa de tantos segundos | Una acción predefinida. Úsala en último lugar: o es demasiado corta o hace perder tiempo |

Una comprobación ya espera hasta cumplirse, así que "esperar hasta que la página
diga Guardado" es simplemente un paso Comprobación.

### Comprobaciones estrictas y suaves

Un paso Comprobación o Accesibilidad es una comprobación. Cuando una
comprobación falla, la ejecución puede hacer dos cosas:

| Tipo | Cuando falla | Úsala para |
|---|---|---|
| Comprobación estricta (la predeterminada) | Se saltan los pasos siguientes | Algo de lo que depende el resto: se abrió la página correcta, el inicio de sesión funcionó |
| Comprobación suave | Se anota el fallo y la ejecución sigue | Cosas que pueden estar mal por sí solas: una etiqueta, un título, un precio |

La tarjeta falla en ambos casos. La diferencia es cuánto te dice una ejecución:
con comprobaciones suaves ves todos los textos erróneos a la vez, no solo el
primero.

Haz suave una comprobación en sus **Detalles**. Solo una comprobación puede ser
suave: cuando una Acción falla, la página no está donde el siguiente paso la
espera. Una comprobación que no pudo ejecutarse en absoluto, por ejemplo porque
nunca se compiló, detiene la ejecución aunque sea suave.

## Grabar un flujo {#record-a-flow}

La grabación convierte lo que haces en un navegador en una tarjeta.

1. En la página Tarjetas pulsa **Grabar un flujo**.
2. Dale a la tarjeta un nombre y la dirección de partida. Elige un perfil
   guardado si el sitio exige que hayas iniciado sesión.
3. Se abre una ventana del navegador, con la ventana del grabador al lado. Haz el
   flujo.
4. Para comprobar algo, usa la pequeña barra de herramientas de la parte superior
   de la página: puede comprobar que un elemento está visible, qué texto muestra
   o qué valor tiene. Elige la herramienta y después haz clic en el elemento.
5. Cierra la ventana del navegador. La nueva tarjeta se abre aquí con un paso por
   acción.

Lo que debes saber:

- **No se usa IA.** Cada paso grabado lleva su propio localizador, así que la
  tarjeta se ejecuta al momento con **Ejecutar**.
- **El texto escrito se guarda tal como lo escribiste.** Una contraseña escrita
  en un campo llamado "password" no se guarda: el paso recibe `{{password}}`, y
  la tarjeta un secreto con ese nombre. Define su variable antes de ejecutar la
  tarjeta: consulta **Secretos** más abajo.
- **Una sola pestaña.** Lo que hagas en una segunda pestaña o ventana se deja
  fuera, y la descripción de la tarjeta lo indica.
- **Lee los pasos una vez.** Un localizador grabado es lo que vio el grabador. Si
  un paso nombra algo que cambia, como una fila con la fecha de hoy, edita ese
  paso o deja que Claude lo compile en su lugar.

Desde la línea de comandos: `uv run sentinel record "My flow" --url example.com`.

**En una app.** Un flujo en una app Android o iOS se graba en el Inspector. Abre
la app en el dispositivo, abre el Inspector para él y pulsa **Grabar un flujo**:
la app se abre de nuevo desde cero, y cada toque en la imagen, texto escrito,
deslizamiento y tecla se convierte en un paso, mostrado junto a la imagen. Elige
un elemento y pulsa **Añadir a la grabación** para una comprobación. **Detener y
guardar** hace con ellos una nueva tarjeta. Solo se anota lo que haces desde la
página, no lo que haces en el propio dispositivo.

## Filas de datos {#data-rows}

Escribe un nombre entre llaves dobles en un paso, como
`search for {{product}}`, y aparece una tabla en la tarjeta. La tarjeta se
ejecuta entonces una vez por fila, con el valor de esa fila en lugar del nombre.

- Una fila que falla no detiene las filas siguientes.
- **Ejecutar las filas que fallaron la última vez** repite solo esas filas.
- Un paso cuyo valor está vacío en una fila se omite en esa fila.
- Una comprobación marcada con `skip_rest: true` se salta el resto de una fila
  cuando se cumple. Úsala para "esto ya está hecho", de modo que la fila se salte
  y no falle.

## Secretos {#secrets}

Lo que cambia de un entorno a otro no se escribe en una tarjeta: la dirección de
la app, una cuenta, una contraseña. La tarjeta solo lo nombra, y el valor se lee
cuando la tarjeta se ejecuta.

1. Abre **Ajustes de la tarjeta** y busca **Secretos y variables**.
2. Dale un nombre, como `password`, e indica qué variable lo contiene, como
   `SHOP_PASSWORD`. Deja la variable vacía y toma el nombre de la tarjeta.
3. Activa **Secreto** para una contraseña o una clave: las ejecuciones muestran
   entonces puntos en su lugar. Al principio está desactivado, y se activa solo
   para un nombre como `password`.
4. Usa el nombre en un paso: `type {{password}} into Password`.

### Una tarjeta, varios entornos

La misma tarjeta se ejecuta contra cualquier entorno. La barra superior muestra
el entorno en uso; elige otro allí y la siguiente ejecución lee sus valores. En
la línea de comandos es `uv run sentinel run --env UAT`.

Un valor se busca en estos lugares, y gana el primero que lo tiene:

| Orden | Dónde | Útil para |
|---|---|---|
| 1 | El shell: `UAT__SHOP_URL`, y después `SHOP_URL` | La CI, y una ejecución con otro valor |
| 2 | El archivo `.env` con el prefijo del entorno: `UAT__SHOP_URL=...` | Valores por entorno, guardados en un archivo |
| 3 | **Datos de prueba**, pestaña **Variables**, el entorno en uso: tu propio valor, y después el permanente | Valores guardados en esta app web |
| 4 | El archivo `.env` sin prefijo: `SHOP_URL=...` | Lo que es igual en todos los entornos |

El prefijo es el nombre del entorno en mayúsculas, con `_` para todo lo que no
es una letra ni un dígito, y dos `_` detrás: `UAT__`, `PRE_PROD__`. La lista de
**Secretos y variables** indica para cada nombre dónde se encontró su valor.
Cada ejecución anota su entorno, y la página de la ejecución lo muestra.

Lo que le ocurre al valor:

- Se pone en el paso solo en el momento en que el paso se ejecuta. No se guarda
  en la tarjeta ni se envía a Claude.
- Los resultados, el terminal y el historial de ejecuciones muestran `••••••` en
  su lugar.
- Una tarjeta cuyo secreto no tiene valor no arranca. La ejecución dice qué
  variable falta. La lista **Secretos** muestra **Definida** o **Sin definir**
  para cada uno, y dónde se encontró el valor.
- Las capturas de pantalla y los vídeos muestran lo que muestra la página. Un
  campo de contraseña muestra puntos, pero un secreto escrito en un campo normal
  se puede leer en ellos.

Si una tarjeta guardaba antes una contraseña en sus filas de datos, añade el
secreto y pulsa **Quitar la columna de datos**. `sentinel check` avisa de una
tarjeta que todavía tiene ambos.

### Variables por entorno

**Datos de prueba › Variables** guarda los valores que necesitan tus tarjetas,
un conjunto por entorno.

- **Entornos.** Elige uno de la lista o escribe un nombre propio. Cada nombre de
  la lista es un entorno distinto: Staging no es Pre-prod, y UAT no es
  Validation. La lista es un ajuste: **Configuración › Entornos** la contiene, un
  nombre por línea, y empieza con una lista predeterminada de 21. Cámbiala por
  los entornos de tu proyecto.
- **El entorno predeterminado** es el que leen las ejecuciones. **Usar por
  defecto** lo cambia. Una ejecución puede leer otro:
  `uv run sentinel run --env UAT`, o define `SENTINEL_ENV=UAT`.
- **Variables.** Cada una tiene un nombre, un valor y un interruptor **Secreto**.
  Un secreto se guarda cifrado, no se vuelve a mostrar nunca y se oculta en las
  ejecuciones. Desactívalo para un valor que se puede ver, como una dirección:
  las ejecuciones lo muestran entonces.
- **Personal o permanente.** Una variable se guarda solo en este ordenador, hasta
  que activas **Permanente**. Una variable permanente se guarda en
  `cards/variables.yaml`, que incluyes en el commit, así que todos los que tienen
  el proyecto la tienen. Úsala para lo que todo el equipo necesita y puede ver,
  como la dirección de cada entorno. Un secreto nunca puede ser permanente. Tu
  propio valor con el mismo nombre se usa en tu ordenador en lugar del
  permanente.
- **Importar y exportar.** **Importar CSV** toma un archivo con las columnas
  `environment`, `name`, `value`, `secret` y `permanent`; **Archivo de ejemplo**
  descarga uno para empezar. **Exportar CSV** escribe todos los entornos en un
  archivo así. Los valores de los secretos se dejan fuera salvo que elijas **Con
  los valores secretos**; ese archivo los contiene en texto plano, así que
  entrégalo de forma segura y bórralo.
- **Dónde se guardan las variables personales.** En `.sentinel/variables.json`,
  solo en este ordenador.
  La clave que abre los secretos está en `~/.sentinel/keys/`, fuera del
  proyecto, así que una copia de la carpeta del proyecto no la lleva. Sin la
  clave un secreto no se puede leer y hay que guardarlo de nuevo. `SENTINEL_KEY`
  puede contener la clave en lugar del archivo.

## Accesibilidad {#accessibility}

Sentinel comprueba la accesibilidad con axe-core, un motor de reglas que se
ejecuta dentro de la página. No necesita IA.

### Los tres niveles

Las reglas vienen de WCAG, la norma para páginas web accesibles. WCAG tiene tres
niveles. Cada nivel incluye los de debajo.

| Nivel | Qué significa | Ejemplos de lo que pide |
|---|---|---|
| A | El mínimo. Sin él algunas personas no pueden usar la página en absoluto | Las imágenes tienen una alternativa de texto; todo funciona con el teclado; los campos de formulario tienen una etiqueta |
| AA | Lo que piden la mayoría de las leyes y los contratos. El objetivo habitual | El texto tiene suficiente contraste (4,5 a 1); el foco es visible; la página funciona con un zoom del 200 % |
| AAA | El nivel más estricto. Rara vez se exige para un sitio entero | Más contraste (7 a 1); el propósito de un enlace queda claro por su propio texto |

WCAG también tiene versiones: 2.0, 2.1 y 2.2. Una versión más nueva mantiene las
reglas anteriores y añade algunas. Así que "WCAG 2.1 AA" significa todas las
reglas A y AA de 2.0 y 2.1.

Si no sabes cuál elegir, usa **WCAG 2.1 AA** o **WCAG 2.2 AA**.

### Dos formas de comprobar

**1. Un paso Accesibilidad.** Añádelo donde haya que analizar la página, por
ejemplo justo después de que se abra el formulario de pago. Elige la norma y el
nivel en los **Detalles** del paso, o dilo en el texto del paso:
`page meets WCAG 2.2 AAA`. También puedes limitar el análisis a una parte de la
página con una opción `scope`.

**2. Mientras se ejecuta la tarjeta.** Abre **Ajustes de la tarjeta** y activa
**Comprobar la accesibilidad mientras se ejecuta la tarjeta**. Cada ejecución
analiza entonces también las páginas que visita la tarjeta, sin pasos de más.
Tú eliges:

- **Norma y nivel**: A, AA o AAA de WCAG 2.0, 2.1 o 2.2.
- **La tarjeta falla con**: cualquier problema, o solo problemas de cierta
  gravedad, o nunca (los problemas solo se informan entonces).
- **Analizar**: cada página o pantalla nueva, o después de cada paso que actúa.
  Una página cuenta como nueva cuando su dirección, su título o sus encabezados
  han cambiado, así que también se encuentran las pantallas de una app que
  mantiene una sola dirección. La segunda opción también encuentra problemas en
  diálogos y menús, y tarda más.

Un problema encontrado así hace fallar la tarjeta, pero sus pasos siguen hasta
el final. Cada problema se informa una vez por ejecución, aunque la página se
visite de nuevo para cada fila de datos. En el informe estos análisis se marcan
con un signo más.

Para analizar con cualquier tarjeta sin cambiarla, desde la línea de comandos:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Analizar una página

Para comprobar una página sin escribir una tarjeta, abre **Accesibilidad** en
**Comprobaciones** en el menú. Escribe la dirección de la página, elige una
**Sesión del navegador** y una **Norma y nivel**, y pulsa
**Comprobar la página**. Un perfil guardado llega a una página detrás de un
inicio de sesión. Los problemas se listan como en el informe de una ejecución,
y **Guardar como tarjeta** guarda la comprobación como tarjeta, para
ejecutarla otra vez o en la CI.

### Gravedad

Cada problema tiene una gravedad: menor, moderada, grave o crítica. El nivel dice
qué reglas se comprueban; la gravedad dice lo malo que es incumplir una regla.
"Falla con: grave o peor" sigue informando de los problemas menores, pero no
falla por ellos.

### Lo que un análisis no puede decirte

- **Un análisis superado no es un certificado.** Una herramienta puede
  encontrar una etiqueta que falta o poco contraste. No puede juzgar si el texto
  de una imagen es una buena descripción, si el orden de las cosas tiene sentido
  o si un vídeo tiene subtítulos. Para eso hace falta una persona.
- **La mayoría de las reglas son de nivel A.** El analizador incluido en
  Sentinel tiene unas 60 reglas para el nivel A, 7 para AA y 3 para AAA. Así que
  un análisis AAA comprueba solo una pequeña parte de lo que pide AAA.
- **Solo se analiza lo que está en pantalla.** Un diálogo cerrado o un menú que
  no está abierto no se comprueba. Ábrelo antes con un paso.

## Localización {#localization}

Una tarjeta puede ejecutarse una vez por idioma, con cada página comprobada en
cada uno. Como los análisis de accesibilidad, no necesita pasos propios ni IA.

### Cómo configurarlo

Abre **Ajustes de la tarjeta** y activa **Comprobar la localización**. Después
indica:

- **Idiomas.** Añade cada uno de la lista. Un idioma tiene dos partes:

  | Parte | Ejemplo | Para qué sirve |
  |---|---|---|
  | Código | `de-DE` | Cómo conocen los navegadores el idioma. Se convierte en el idioma del propio navegador en esa ejecución y dice cómo deben verse las fechas y los números |
  | Valor en la app | `de_DE` | Lo que la propia app que se prueba escribe para ese idioma. Es lo que va en el ajuste de idioma de la app |

  **Formato del valor** escribe el valor de cada idioma de una sola forma:
  `de_DE`, `de` o `de-DE`. Un único valor distinto, como `no_NO`, se puede
  corregir en su casilla. Un idioma que no está en la lista se puede añadir
  escribiendo su código.

  El **primer idioma es la referencia**: los demás se comparan con él, así que
  pon primero el idioma en el que se escribió la app. La flecha sube un idioma.

  Un paso puede usar el código como `{{language}}` y el valor como
  `{{language_key}}`, por ejemplo para elegir el idioma en un menú.

- **Dónde guarda la app su idioma**, y con qué nombre:

  | Dónde | Nombre de ejemplo | Nota |
  |---|---|---|
  | Almacenamiento del navegador | `i18nextLng` | Marca "guardado entre comillas" si el valor aparece con comillas en las herramientas para desarrolladores del navegador |
  | Una cookie | `django_language` | Se envía con la primerísima petición, así que un sitio que elige su idioma en el servidor la ve |
  | Un parámetro en la dirección | `lang` | Se añade a la dirección de cada paso Navegar |
  | Nada más | | La app sigue el idioma del navegador |

  Para averiguar cuál usa una app, cambia su idioma a mano y mira en las
  herramientas para desarrolladores del navegador, en Application: Local storage
  y Cookies.

- **Textos que no necesitan traducción**, uno por línea: nombres de marcas y de
  productos.

Cada idioma se ejecuta en un navegador nuevo, así que no queda nada del idioma
anterior, como un inicio de sesión.

### Comprobar una página

Para comprobar una página sin escribir una tarjeta, abre **Localización** en
**Comprobaciones** en el menú. Escribe la dirección de la página, elige el
**Idioma principal**, en el que se escribió la página, y uno o más
**Idiomas de destino**, e indica **Dónde guarda la app su idioma** como
arriba. **Comprobar la página** abre la página en cada idioma, cada vez en un
navegador nuevo, y lista los problemas idioma por idioma.
**Guardar como tarjeta** guarda la comprobación como tarjeta.

### Los tres niveles

| Nivel | Qué se informa |
|---|---|
| Sin traducir | Un texto que se lee igual que en el primer idioma. Una clave de traducción mostrada en lugar de un texto, como `order.state.label` |
| Contenido | Un marcador que no se rellenó, como `{{name}}`. Caracteres rotos. HTML mostrado como texto. Un botón, una etiqueta o un título cortado. Una página que declara un idioma distinto del suyo |
| Formato | Una fecha, una hora o un número que no está escrito a la manera del idioma: `03/07/2026` o `1,234.50` en una página alemana, `2:05 PM` donde se usa el reloj de 24 horas |

Tú eliges qué niveles se comprueban, y si un problema hace fallar la tarjeta o
solo se informa. Cada problema se informa una vez por idioma. En el informe
estas comprobaciones se marcan con un signo más, bajo un título para cada
idioma.

Cómo escribe un idioma las fechas y los números viene de los datos de idioma del
propio navegador, no de una lista de Sentinel.

### Pasos que comparan el texto

Una comprobación como "la página dice Sign in to your account" tiene su texto
esperado escrito en el primer idioma. En los demás idiomas fallaría, porque la
página dice entonces otra cosa. Así que en otro idioma:

- **Una comprobación de texto solo pide que haya algún texto.** Esto vale para
  las comprobaciones del texto de un elemento, de cada texto de una lista y del
  título de la página. El paso se supera y te dice lo que leyó: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Si ese texto se tradujo es lo que informa la
  comprobación de localización.
- **Todo lo demás se compara como siempre:** valores de campos, cantidades,
  atributos, direcciones, si algo está visible o habilitado, códigos y números, y
  cualquier texto esperado que venga de una fila de datos.
- **Para comparar también el texto**, dale al paso el texto de un idioma en
  `expected_in` en sus opciones. `de` vale para todo alemán, `de-CH` solo para
  el alemán de Suiza:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Haz **suaves** estas comprobaciones de texto, para que un texto erróneo en un
idioma no se salte las comprobaciones siguientes.

Un paso que **encuentra** su elemento por el texto, como "el botón llamado
Login", no puede encontrarlo en otro idioma. Dale a esos pasos un localizador
que no dependa del idioma, como un test id.

### Lo que una comprobación no puede decirte

- **Si una traducción es buena.** Encuentra el texto sin traducir y el texto
  roto. No puede distinguir una traducción errónea o torpe de una correcta: para
  eso hace falta una persona que lea el idioma.
- **Palabras que está bien que se queden igual.** "Email" o "Status" pueden ser
  iguales en dos idiomas y entonces se informan como sin traducir. Añade esas
  palabras a los textos que no necesitan traducción.
- **Datos.** El texto de las celdas de una tabla cuenta como dato, como un
  nombre, y no se informa como sin traducir. Las fechas y los números que
  contiene sí se comprueban.
- **Números que se pueden leer de dos formas.** `1.234` es mil en alemán y una
  fracción en inglés, así que se deja tal cual.
- **Solo lo que está en pantalla.** Un diálogo o un menú cerrado no se
  comprueba.

Pruébalo en la tarjeta **Example: Localization demo**: su página alemana tiene un
defecto de cada tipo.

## Ejecutar una tarjeta {#running-a-card}

- **Ejecutar** reproduce los pasos compilados. Nunca usa Claude.
- **Compile & run** deja que Claude compile los pasos nuevos o editados, y
  después ejecuta la tarjeta.
- **Pausa** espera antes del siguiente paso y mantiene el navegador abierto.
  **Detener** termina la ejecución tras el paso actual y conserva su informe.
- El menú junto a los botones puede dejar que Claude repare localizadores rotos,
  empezar en una fila elegida o repetir las filas que fallaron.

Cuando una página ha cambiado y el elemento de un paso se encuentra con un
localizador de reserva, la ejecución se supera igualmente y los localizadores
corregidos esperan tu aprobación en la página Localizadores.

## Resultados {#results}

- **Ejecuciones** muestra todas las ejecuciones. Abre una para ver cada paso, su
  mensaje, una captura de pantalla de un fallo y, si está activado, un vídeo del
  navegador o de la pantalla del dispositivo.
- **Registros.** Una ejecución puede guardar el registro de red de su navegador
  (un archivo HAR), lo que sus páginas escribieron en la consola, el registro de
  red de un dispositivo Android y el registro de la app. Actívalos en
  **Configuración › Evidencias**, o elige para una ejecución con **Guardar** junto
  a los botones de ejecutar de una tarjeta. Están enlazados desde la página de la
  ejecución, con los secretos de la tarjeta escritos como puntos.
- **Panel** muestra los porcentajes de éxito, las tarjetas lentas o inestables,
  los pasos que más fallan y las reglas de accesibilidad que más se incumplen.
- Los archivos guardados por los pasos Extraer están enlazados desde el paso que
  los guardó.

## Capturas de pantalla {#screen-captures}

**Capturas**, bajo **Resultados** en el menú, hace capturas de pantalla y
grabaciones de la pantalla y las guarda en una biblioteca.

- **Pantalla** captura la pantalla entera, una ventana o una pestaña: el
  navegador pregunta cuál. Funciona cuando Sentinel está abierto en
  `http://127.0.0.1` o `http://localhost`. **Grabar también el sonido** añade
  el sonido de la pestaña o del ordenador.
- **Página web** abre una dirección en una ventana de navegador propia, el
  navegador en el que se ejecuta una tarjeta. Usa la página allí y luego haz
  una captura de pantalla o grábala.
- **Android** y **Simulador de iOS** capturan un dispositivo en marcha:
  inícialo primero en la página Dispositivos. Un iPhone real se captura desde
  el Inspector.
- Una captura se llama `image` o `video`, la hora al segundo y después el
  dispositivo y su sistema, el navegador y su versión, o el sistema del
  ordenador para la pantalla:
  `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Biblioteca** muestra cada captura, la más reciente primero, para abrirla,
  descargarla o eliminarla.
- **Editar**, en una imagen de la biblioteca, dibuja sobre ella flechas,
  recuadros, círculos, trazos de lápiz, marcador, notas, pasos numerados e
  iconos, y recuadros negros sobre los datos privados. **Guardar** guarda una
  imagen nueva con `-edited` en el nombre; la original queda como estaba, y
  las formas se pueden volver a mover más tarde.
- **Recortar**, en un vídeo de la biblioteca, acorta el principio y el final y
  quita partes, con o sin sonido. **Guardar** guarda un vídeo nuevo con
  `-edited` en el nombre; el original queda como estaba.
- Un atajo de teclado hace una captura de pantalla desde cualquier página de
  Sentinel: defínelo en **Configuración › Capturas de pantalla**, púlsalo y
  después arrastra sobre la zona que quieres conservar, o pulsa `Enter` para
  conservar la imagen entera.
- **Configuración › Capturas de pantalla** elige la carpeta,
  `.sentinel/captures` al principio, y los formatos: PNG, JPEG o WebP para las
  imágenes, y MP4, WebM o GIF para los vídeos.

## Navegadores, dispositivos y sesiones {#browsers-devices-and-sessions}

**Navegador.** Chrome, Edge, Firefox, Chromium y el motor de Safari (WebKit). El
navegador del proyecto se elige en la página Configuración; una tarjeta puede
tener el suyo en Ajustes de la tarjeta. Chrome y Edge son los instalados en tu
ordenador, en la versión instalada. Sus versiones Beta, Dev y Canary también se
pueden elegir cuando están instaladas. La página Sistema muestra cada versión,
en **Web** dentro de su Comprobación de salud de las plataformas.

**Dispositivo.** Tres tamaños de escritorio, 41 teléfonos y 6 tabletas. Un
teléfono o una tableta recibe también su user agent, su densidad de píxeles y la
entrada táctil. De nuevo, por proyecto en Configuración o por tarjeta.

**Conexión.** Fuerte, media, débil o sin conexión, para el proyecto, para una
tarjeta, o cambiada por un paso en mitad de una tarjeta. Ralentizar la conexión
solo funciona en Chrome, Edge y Chromium; sin conexión funciona en todos.

**User agent.** Lo que el navegador le dice a un sitio que es se puede
sustituir, para el proyecto o para una tarjeta.

**Sesión.** Una tarjeta se ejecuta en una **sesión limpia** (no se recuerda
nada) o en un **perfil guardado**. Un perfil conserva las cookies y los inicios
de sesión entre ejecuciones: créalo en la página Perfiles, inicia sesión a mano
una vez, cierra la ventana y después elige el perfil en los ajustes de la
tarjeta.

Cada tarjeta decide también si su ventana es visible y si se guarda un vídeo.
Una tarjeta comprobada en varios idiomas guarda un vídeo por idioma. Una tarjeta
Android o iOS guarda un vídeo de la pantalla del dispositivo: de una ejecución de
más de tres minutos en Android, en partes.

## Preparar un Mac para Android e iOS {#setting-up-a-mac-for-android-and-ios}

Las tarjetas Web y API no necesitan nada más que Sentinel y un navegador. Las
tarjetas Android e iOS controlan un dispositivo a través de Appium, que necesita
las herramientas de abajo. Instálalas una vez. Los comandos usan Homebrew
(brew.sh): instálalo primero si `brew` no está.

Después de cualquier paso, la **Comprobación de salud de las plataformas** de la
página Sistema, o `uv run sentinel health`, dice qué está en su sitio y qué
falta aún.

### Para ambos: Node.js y Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Una ejecución arranca Appium por sí sola, y lo vuelve a detener, así que no hay
nada que mantener en marcha.

### Android

1. **Android Studio**, que trae el SDK de Android, `adb` y el emulador:

   ```bash
   brew install --cask android-studio
   ```

   Ábrelo una vez y deja que su asistente de configuración termine: coloca el
   SDK en `~/Library/Android/sdk`.
2. **Las herramientas del SDK.** En Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Marca **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** y **Android Emulator**, y aplica.
3. **Indica dónde está el SDK.** Appium lo busca en `ANDROID_HOME`. Añade estas
   líneas a `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   La segunda línea es para ti: con ella `adb devices` funciona en un terminal.
4. **Java.** Appium necesita un Java en `JAVA_HOME`. Android Studio trae uno; la
   comprobación de salud lo encuentra y da la línea `export JAVA_HOME=...` para
   copiarla en `~/.zshrc`. Sin el de Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **El controlador Android de Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Un dispositivo.** Un emulador: Android Studio, Device Manager, el signo más.
   Una imagen de sistema sin Play Store ("Google APIs") permite a Sentinel leer
   los datos y la red de cualquier app. O un teléfono: activa la depuración USB en
   sus Opciones para desarrolladores y conéctalo.

### iOS

Las apps iOS solo se prueban en un Mac: Xcode no funciona en ningún otro sitio.

1. **Xcode**, desde la App Store. Ábrelo una vez y después deja que termine desde
   un terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Un runtime de simulador iOS:** Xcode, Settings, Components, o

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **El controlador iOS de Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Un dispositivo.** El runtime trae simuladores: arranca uno en la página
   Dispositivos. La primera ejecución en un simulador tarda unos minutos,
   mientras Appium construye la app auxiliar que lo controla. Un iPhone real
   necesita también tu equipo de desarrolladores de Apple: consulta
   **Dispositivos** más arriba.

### Para los registros

| Para | Instalar |
|---|---|
| El registro de red de un dispositivo | `brew install mitmproxy`, o `uv add "shirdal-sentinel[network]"` junto a Sentinel |
| El registro de un iPhone real | `brew install libimobiledevice` |

El registro de un dispositivo Android y de un simulador, un vídeo de la pantalla
del dispositivo, y el registro de red y la consola de un navegador no necesitan
nada más.

### Compruébalo

Arranca Sentinel desde un terminal nuevo, para que vea las líneas añadidas a
`~/.zshrc`, y mira la comprobación de salud:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Cada plataforma debería decir **Listo**. Después arranca un dispositivo en la
página Dispositivos y ejecuta **Example: Record shop app (Android)** o **(iOS)**:
instala la app de demostración que viene con Sentinel y se ejecuta contra ella.

## Herramientas {#tools}

- **Menú**, al costado de cada página, agrupa las páginas: **Crear** para las
  tarjetas y lo que usan, **Ejecutar** para los dispositivos y la
  **Distribución de pruebas**, **Comprobaciones** para la accesibilidad y la
  localización de una página y **Resultados** para las ejecuciones, el panel y
  las capturas. **Guía**, **Configuración** y **Sistema** están al pie. En una
  ventana estrecha se pliega, y el botón del menú en la barra superior lo
  abre.
- **Datos de prueba** tiene dos pestañas. **Variables** guarda valores por
  entorno, con los secretos cifrados: consulta **Secretos**. **Persona
  inventada** inventa una persona para rellenar formularios: nombre, teléfono,
  dirección, código postal, correo electrónico, fecha de nacimiento y más, tal
  como los escribe el país elegido, cada uno con un botón Copiar.
- **Buscar**, en la barra superior, busca en las tarjetas, esta guía, las
  páginas de la app y los perfiles.
- **Configuración › Apariencia** elige el idioma de la app web y de esta guía,
  entre trece. También elige un tema: **Shirdal**, dorado sobre negro como el
  logotipo, o Indigo, Ocean, Plum o Slate. Cada uno tiene un lado claro y otro
  oscuro, que se alternan con el interruptor de la barra superior. La elección se
  guarda para tu navegador. **Colores para personas con daltonismo**, en el mismo
  sitio, muestra lo superado en azul y lo fallido en naranja donde por costumbre
  son verde y rojo.
- **Teclado.** Cada página funciona sin ratón: Tab avanza, y su primera
  pulsación muestra **Saltar al contenido**. Una tarjeta y una ejecución se abren
  desde su nombre. En el Inspector, **Todos los elementos** muestra lo que hay en
  la imagen, para elegirlo con Tab e Intro.
- **Sistema** muestra la versión de Sentinel y de todo aquello sobre lo que
  funciona, y puede comprobar si hay versiones más nuevas. Su **Comprobación de
  salud de las plataformas** dice, para web, Android e iOS, si está instalado todo
  lo que necesita la plataforma: cada elemento con su versión y, cuando falta,
  cómo arreglarlo, con el comando para copiar. Una plataforma que nunca has
  configurado aparece como **Sin configurar**, lo cual no es un fallo. La
  comprobación solo mira: no instala nada. Mira desde donde se arrancó Sentinel,
  así que ve lo que ve una ejecución.
- Las páginas Tarjetas, Ejecuciones, Localizadores, Panel y Perfiles tienen cada
  una un cuadro de búsqueda y filtros encima de su lista.

## Línea de comandos {#command-line}

| Comando | Qué hace |
|---|---|
| `uv run sentinel init` | Prepara una carpeta: tarjetas de ejemplo, y lo que git debe ignorar |
| `uv run sentinel ui` | Arranca esta app web |
| `uv run sentinel run` | Ejecuta todas las tarjetas, o las que indiques |
| `uv run sentinel run my-card --accessibility wcag21aa` | Ejecuta con análisis de accesibilidad |
| `uv run sentinel run --env UAT` | Ejecuta con las variables del entorno UAT |
| `uv run sentinel run my-card --keep video,network,console` | Ejecuta y guarda un vídeo, el registro de red y la consola |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Ejecuta las tarjetas en dos dispositivos a la vez, cada tarjeta una vez |
| `uv run sentinel load my-card` | Ejecuta una tarjeta API como prueba de carga, con muchos usuarios virtuales a la vez |
| `uv run sentinel ci` | Escribe flujos de trabajo de GitHub Actions que ejecutan las tarjetas en la CI |
| `uv run sentinel record "Name" --url example.com` | Graba un flujo como una tarjeta nueva |
| `uv run sentinel check` | Comprueba los archivos de tarjetas sin ejecutarlos |
| `uv run sentinel health` | Dice qué necesita cada plataforma en este ordenador, y qué falta |
| `uv run sentinel --version` | Dice qué versión de Sentinel es esta |
| `uv run pytest cards/` | Las mismas ejecuciones con pytest, para la CI |
