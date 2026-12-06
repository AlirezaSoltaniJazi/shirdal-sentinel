# Dispositivos

Forma parte de la [documentación de Sentinel en español](README.md).

La página **Dispositivos** lista en qué pueden ejecutarse las tarjetas de Android
e iOS: cada emulador de Android y simulador de iOS de este ordenador, y los
teléfonos Android conectados. Cada uno muestra su versión del sistema y si está
en marcha, primero los que lo están.

Android e iOS tienen cada uno su pestaña, y la página abre la que estaba
abierta por última vez.

- **Arrancar** enciende un dispositivo, con su ventana; la flecha de al lado lo
  arranca sin ella. **Detener** lo apaga. La página sigue a un dispositivo
  mientras arranca.
- **Usar para ejecuciones** hace que las ejecuciones de esa plataforma usen el
  dispositivo. Se guarda como `device` (Android) o `ios_device` (iOS) bajo
  `[tool.sentinel.mobile]`: un emulador por su nombre, un simulador por su id.
  Una tarjeta puede nombrar su propio dispositivo en los **Ajustes de la
  tarjeta**, de la misma forma.
- **Una ejecución arranca el dispositivo que nombra** cuando está apagado,
  espera hasta que pueda recibir una app y lo deja en marcha. Sin dispositivo
  nombrado, una ejecución usa el que está en marcha.

Lo mismo desde la línea de comandos:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Varios dispositivos a la vez

Una ejecución puede usar varios dispositivos, o varios navegadores, al mismo tiempo. La página **Distribución de pruebas**, en **Ejecutar** del menú, toma los dispositivos y navegadores, las tarjetas (ninguna elegida: todas) y una forma de ejecutarlas:

| Forma | Qué hace |
|---|---|
| **Secuencial** | Cada tarjeta en cada dispositivo, un dispositivo tras otro |
| **Paralelo** | Cada tarjeta en cada dispositivo, todos los dispositivos a la vez |
| **Repartido** | Las tarjetas repartidas entre los dispositivos, para que cada tarjeta se ejecute una vez |

**Repartido** da la tarjeta más larga al dispositivo que quede libre primero, luego la siguiente, hasta que no queda ninguna. Lo que tarda una tarjeta sale de **Pesar las tarjetas por**: sus **Últimas duraciones** (la mediana de sus cinco últimas ejecuciones; una tarjeta que nunca se ejecutó se pesa por sus pasos), sus **Pasos**, o **Una cada una**. Cinco tarjetas de 10, 10, 10, 9 y 9 minutos tardan 28 minutos en dos dispositivos en lugar de 48 en uno. **Mostrar el plan** dice qué dispositivo ejecutaría cada tarjeta y cuánto debería tardar la ejecución, sin ejecutar nada.

Una tarjeta se ejecuta solo en los dispositivos o navegadores de su plataforma. Las tarjetas de una plataforma de la que no se elige nada se quedan fuera, y el plan las nombra. Las tarjetas API no necesitan dispositivo: elige **API**, o pasa `--on api`, para ejecutarlas una vez. Cada dispositivo mantiene sus propios puertos de Appium y ejecuta él mismo las tarjetas aunque una tarjeta nombre otro dispositivo.

La página de una tarjeta ejecuta esa tarjeta de la misma forma. La flecha junto a **Ejecutar** ofrece **En varios dispositivos o navegadores…**: elige los dispositivos o navegadores de la plataforma de la tarjeta, y luego **Secuencial** o **Paralelo**. Ejecuta la tarjeta tal como está guardada, así que compílala primero.

Lo mismo desde la línea de comandos, con `--on` una vez por cada dispositivo o navegador:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` es el valor por defecto.

<a id="real-devices"></a>

## Dispositivos reales

Los teléfonos reales también están en la página Dispositivos, antes de los
emuladores y simuladores, con cómo se llega a cada uno (por cable o por la red)
y, cuando no está listo, lo que aún le falta.

**Un teléfono Android por cable.** Activa en el teléfono las Opciones para
desarrolladores y la Depuración por USB y conéctalo. El teléfono pregunta si
permitir este ordenador: hasta que digas que sí, la página lo muestra como
*Necesita un sí en el dispositivo*.

**Un teléfono Android por la red.** Abre **Conectar un teléfono Android por la
red** en la página. Ambos deben estar en la misma red.

1. En el teléfono: Ajustes › Opciones para desarrolladores › Depuración inalámbrica, activada.
2. Un teléfono que nunca se conectó a este ordenador se vincula primero: toca
   *Vincular dispositivo con código de sincronización* en el teléfono, y dale a
   la página la dirección y los seis dígitos que muestra.
3. Conéctate a la dirección que muestra el teléfono arriba en Depuración
   inalámbrica.

Los teléfonos que se ofrecen en la red aparecen con un botón **Conectar**. Un
teléfono conectado por cable también puede seguir por Wi-Fi sin vincularse:
pulsa **Usar por Wi-Fi** en su fila y luego desconecta el cable.
**Desconectar** suelta un teléfono de la red.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Un iPhone o iPad real** aparece en cuanto está conectado y confía en este
ordenador; **Vincular** responde a un teléfono que lo pidió. Para ejecutar una
tarjeta en él necesita el Modo de desarrollador activado (Ajustes › Privacidad y
seguridad en el teléfono), y tu equipo de desarrolladores de Apple, para firmar
la app auxiliar que lo controla:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Sin dispositivo nombrado, una ejecución de iOS usa el simulador en marcha, y si
no hay ninguno, un iPhone que esté listo.

Un dispositivo real no se arranca ni se detiene desde la página. Una ejecución
que nombra uno que no está listo termina diciendo lo que aún le falta.

## Registros de los dispositivos

Un dispositivo anota lo que hacen él y sus apps: logcat en Android, el registro
del sistema en iOS. Pulsa el botón del registro en la fila de un dispositivo en
marcha en la página Dispositivos para leerlo en directo.

- **App** muestra solo lo que escribió una app: su paquete en Android, su nombre
  en iOS. La lista ofrece las apps instaladas en el dispositivo.
- **Esta gravedad o más** oculta lo que está por debajo de un nivel: verbose,
  debug, info, warning, error, fatal.
- **Palabras** conserva las líneas que tienen cada palabra que escribas.
- **Pausa** deja quieta la página mientras el registro se sigue leyendo;
  **Borrar** vacía la página; **Guardar** te da las líneas mostradas como
  archivo.

Lo mismo en un terminal, hasta Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Una ejecución guarda el registro de su app.** Mientras se ejecuta una tarjeta
de Android o iOS, lo que el dispositivo escribió sobre la app de la tarjeta se
guarda con la ejecución, y la página de la ejecución lo enlaza como **Registro
del dispositivo de la app**. Contiene las líneas propias de la app y los errores
que la nombran, como un cierre inesperado. Dentro de una app de iOS, las partes
de Apple escriben miles de líneas por minuto: de esas solo se guardan los avisos
y los errores. Los valores de los secretos de la tarjeta se escriben como puntos.
Desactívalo en **Configuración › Evidencias**, o:

```toml
[tool.sentinel.capture]
device_log = false
```

El registro de un simulador se lee con Xcode y el de un dispositivo Android con
`adb`. El registro de un iPhone real se lee con `idevicesyslog`
(`brew install libimobiledevice`), que no se ha podido probar por no tener a
mano un iPhone real.

<a id="network-log"></a>

## Registro de red

Lo que un dispositivo pide a internet, y lo que vuelve: cada petición con su
dirección, cabeceras y cuerpo, y la respuesta. Pulsa **Registro de red** en la
página Dispositivos.

Un proxy en este ordenador se coloca entre el dispositivo e internet y lee lo que
pasa. El proxy es [mitmproxy](https://mitmproxy.org), que Sentinel ejecuta como
programa aparte. Instálalo una vez, de una de estas formas:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

En un dispositivo se cambian dos cosas, y la página vuelve a quitar ambas:

1. **Su ajuste de proxy**, para que sus peticiones pasen por el proxy.
2. **Un certificado en el que confía**, para que también puedan leerse las
   peticiones seguras (HTTPS). Sin él, las peticiones aparecen igualmente, como
   «sin leer», con el servidor al que fueron. El certificado es el propio de
   Sentinel, creado una vez por persona en `~/.sentinel/proxy`; su clave privada
   nunca sale de este ordenador.

| Dispositivo | Ajuste de proxy | Certificado |
| --- | --- | --- |
| Emulador de Android sin Play Store | **Leer su red** | **Confiar en el certificado**: para todas las apps, hasta que se reinicie |
| Emulador de Android con Play Store | **Leer su red** | Instalado a mano en su pantalla; la página abre el sitio correcto |
| Teléfono Android, por cable o por Wi-Fi | **Leer su red** | Instalado a mano en su pantalla |
| Simulador de iOS | A mano: usa el ajuste de proxy del Mac | **Confiar en el certificado** |
| iPhone | A mano, en sus ajustes de Wi-Fi | A mano, desde `http://mitm.it` |

Donde un paso se hace a mano, la página indica qué tocar. Cuatro cosas que
conviene saber:

- **Un certificado instalado a mano en Android** solo lo leen las apps hechas
  para confiar en esos certificados. Las versiones de depuración suelen serlo, y
  Chrome lo es. Un emulador sin Play Store no tiene ese límite, porque el
  certificado va entre los del propio sistema.
- **Chrome solo lee un certificado instalado a mano**, en cualquier dispositivo:
  trae su propia lista de autoridades y no mira la del sistema. Para leer Chrome
  en un emulador sin Play Store, elige también **Instalarlo a mano** en el menú
  junto al botón del certificado. Pueden estar los dos a la vez.
- **Una app que fija su certificado** rechaza el del proxy, confíe en lo que
  confíe el dispositivo. Sus peticiones se quedan «sin leer».
- **Un simulador de iOS no tiene red propia.** Usa la del Mac, así que leerlo
  significa configurar el proxy del Mac, y entonces todo lo que pide el Mac pasa
  también por el proxy. Sentinel no cambia los ajustes del Mac.

Detener el proxy, o Sentinel, suelta todos los dispositivos que apuntaban a él.
Un dispositivo que todavía nombra un proxy que ya no está se queda sin internet:
la página lo muestra con **Quitar el proxy**.

En la página:

- **Servidor**, **Método**, **Respuesta** y **Palabras** reducen la lista. Las
  palabras se buscan en la dirección y en lo que se envió y se respondió.
- Pulsa una fila para ver el intercambio completo: cabeceras y cuerpos, JSON
  ordenado.
- **Pausa**, **Borrar** y **Guardar**, que te da un archivo HAR: los navegadores
  y las herramientas de API lo abren.
- **Otros dispositivos de esta red** deja que cualquier dispositivo de la red use
  el proxy, cosa que un iPhone necesita. Desactivado, solo pueden este ordenador
  y los dispositivos que ejecuta.

Lo mismo en un terminal, hasta Ctrl-C. Al final se suelta el dispositivo:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Una ejecución puede guardar el registro de red de su dispositivo.** Actívalo
en **Configuración › Evidencias**, elígelo para una ejecución con **Guardar**
junto a los botones de Ejecutar (consulta
[Registros de una ejecución](evidence.md#logs-of-a-run)), o:

```toml
[tool.sentinel.capture]
network_log = true
```

Mientras se ejecuta una tarjeta de Android, el dispositivo se dirige a un proxy
propio de la ejecución y se aparta de él después, y la página de la ejecución
enlaza el **Registro de red** como archivo HAR. Los valores de los secretos de la
tarjeta se escriben como puntos. Un dispositivo que ya usa un proxy se deja como
está, y cuando no se puede guardar el registro la ejecución sigue y sus líneas
finales dicen por qué. Las peticiones seguras se leen cuando el dispositivo
confía en el certificado, cosa que prepara la página Registro de red. Los cuerpos
se guardan hasta 64.000 caracteres; las imágenes y demás contenido que no es
texto se anotan, no se guardan.

El proxy escucha en el puerto 8899. Otro puerto:

```toml
[tool.sentinel.proxy]
port = 8900
```

Probado aquí en emuladores de Android 12 y Android 15 sin Play Store (proxy,
certificado entre los del sistema, HTTPS de una app leído, ambos retirados; en
Android 15 también el certificado instalado a mano, y Chrome leído con él), y en
un simulador de iOS 26.5 (certificado añadido y quitado, comprobado con una
petición segura a través del proxy). Sin probar: un teléfono real; un iPhone
real.

## Datos de las apps

Lo que una app guarda en su dispositivo: sus bases de datos, sus preferencias y
sus demás archivos. Pulsa el botón de datos en la fila de un dispositivo en
marcha en la página Dispositivos, elige la app, y se listan sus archivos:
primero las bases de datos, luego las preferencias, luego el resto.

- **Una base de datos** (SQLite, que también usan Room y Core Data) muestra sus
  tablas, cada una con su número de filas. Pulsa una tabla para ver lo que tiene,
  o escribe tu propia consulta en SQL y pulsa **Ejecutar** (Ctrl+Enter).
  **Guardar filas** te da la respuesta en CSV.
- **Las preferencias** se muestran como nombres y valores: SharedPreferences en
  Android, los valores por defecto de la app en iOS.
- **Cualquier otro archivo** se muestra como texto cuando es texto.
  **Descargar** te da una copia de cualquier archivo.
- **Mirar de nuevo** vuelve a copiar el archivo abierto y ejecuta la misma
  consulta; **Seguir mirando** lo hace cada cinco segundos, para que veas lo que
  escribe la app mientras la usas.

Solo se lee una copia. Un archivo se copia a este ordenador, con lo que una base
de datos ha escrito y aún no ha pasado al propio archivo, y la copia se desecha
al cerrar la página. Desde aquí no se cambia nada en el dispositivo: una consulta
que cambiaría la base de datos se rechaza. Se traen las primeras 500 filas de una
respuesta, y una consulta que tarda más de ocho segundos se corta.

Qué apps se pueden leer depende del dispositivo:

| Dispositivo | Qué apps |
| --- | --- |
| Emulador de Android sin Play Store | Todas las apps: el dispositivo da root |
| Cualquier otro dispositivo Android | Apps hechas para depurar (versiones de depuración), leídas como la propia app |
| Simulador de iOS | Todas las apps: su carpeta está en este ordenador |
| iPhone | Ninguna todavía |

Lo mismo en un terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Las apps de demostración Record Shop guardan algo que mirar: sus discos y la
cesta en una base de datos (`shop.db` en Android, `shop.sqlite` en iOS), y la
última búsqueda en sus preferencias. La de Android es una versión de depuración.

Probado aquí en emuladores de Android 12 y Android 15 (la app de demostración
leída como la propia app, los datos de Chrome leídos como root) y en un simulador
de iOS 26.5. Sin probar: un teléfono real. Lo que no se lee: una base de datos
cifrada, como una guardada con SQLCipher, y el almacenamiento de una web view en
Android, que no es SQLite.

## Inspector

El botón Inspector en la fila de un dispositivo en marcha muestra su pantalla como
imagen: pulsa un elemento para obtener sus localizadores, añadirlo a una tarjeta
como paso o grabar un flujo. Tiene su propia página: [Inspector](inspector.md).

## Lo que necesita la página

La página lee las herramientas que traen los propios sistemas: `adb` y `emulator`
del SDK de Android (encontrados mediante `ANDROID_HOME`, o en su sitio
habitual), y `xcrun simctl` de Xcode. Sin alguna de ellas, esa mitad de la página
dice qué instalar, y el
[comprobación de salud de las plataformas](setup-mac.md#platform-health-check) de la
página Sistema repasa todo lo que necesita una plataforma. Los emuladores se crean
en Android Studio (Device Manager), y los simuladores se instalan en Xcode
(Settings › Components).

Un emulador recién arrancado puede mostrar sobre la app el cuadro propio de
Android «System UI isn't responding». Una ejecución pulsa **Wait** en él. Un
cuadro que dice que la app probada no responde se deja como está: eso es un
hallazgo.
