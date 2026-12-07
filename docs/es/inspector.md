# Inspector

Forma parte de la [documentación de Sentinel en español](README.md).

¿Qué localizador encuentra un elemento? El Inspector muestra una página en un
navegador, o la pantalla de un dispositivo, como una imagen. Pulse sobre un
elemento y obtendrá sus localizadores. Ábralo con **Inspector** en la página
Tarjetas, o con el botón Inspector en la fila de un dispositivo encendido en
la página Dispositivos, y elija un navegador o un dispositivo arriba.

- **Elegir un elemento.** Pulse sobre un elemento de la imagen. La página lo
  marca y muestra qué es: su tipo, su id, su texto, su etiqueta, su pista y su
  estado. Debajo están los localizadores que lo encuentran a él y a nada más,
  en el orden en que una tarjeta los prueba: el primero es el localizador
  principal, los demás sus alternativas.
- **Una pulsación sobre una parte de un control elige el control.** Un botón
  suele estar hecho de piezas más pequeñas, como un span que dibuja sus
  palabras. El id, el nombre y el test id (`data-testid`) están en el botón,
  así que una pulsación en cualquier lugar dentro de un botón, un enlace o un
  campo elige ese, y una pulsación sobre una etiqueta elige su campo. **Elegir
  solo esa parte** da entonces la pieza misma. Una pieza con su propio test id
  se elige tal cual.
- **Qué lo contiene** elige el elemento en el que está el elegido, como la fila
  de un texto. **Todos los elementos** los lista todos, para un elemento
  difícil de alcanzar.
- **Añadir a una tarjeta** lo convierte en un paso: un clic o un toque, un
  texto escrito, una comprobación de que es visible, o una comprobación de lo
  que muestra. El paso va al final de una tarjeta de esa plataforma, o a una
  tarjeta nueva: para la app de la pantalla, o una que primero abre la
  página.
- El botón de copiar junto a un localizador lo copia en la forma
  `locator: {...}`, para pegarlo en las opciones de un paso bajo **Detalles**.
- **Guardar como elemento** guarda el elemento elegido con un nombre en la
  biblioteca de [elementos guardados](saved-elements.md), para esta plataforma
  o como común, para que los pasos lo usen por ese nombre.
- **Haz clic en la página** (en un dispositivo: **Toca la pantalla**) convierte
  una pulsación sobre la imagen en un clic o un toque. Las flechas desplazan o
  deslizan, y los botones de al lado vuelven atrás, pulsan Intro, recargan la
  página o pulsan Inicio. Un texto escrito debajo va al campo que tiene el
  cursor. Después de cada una de estas acciones la imagen se vuelve a leer.
  **Mirar de nuevo** la vuelve a leer tras un cambio que ocurrió por sí solo.

**Cronometrarlos**, encima de los localizadores de un elemento elegido, prueba
cada uno ahora y escribe al lado cuánto tardó la búsqueda: el valor central de
cinco intentos, y cuántos elementos encuentra cuando no es uno solo.

- **En un navegador** se pregunta a la página por cada localizador, así que
  cada uno tiene su propio tiempo, y uno lento se nota.
- **En un dispositivo** Sentinel lee la pantalla una vez y busca en lo que
  leyó. La lectura se lleva casi todo el tiempo y es la misma sea cual sea el
  localizador: la página dice cuánto tardó, y el tiempo junto a cada
  localizador es solo la búsqueda. En un dispositivo, por tanto, ningún
  localizador es el lento, y el que hay que elegir es el que sigue encontrando
  el elemento cuando la app cambia: un id antes que un texto, un texto antes
  que una ruta.

Un paso añadido aquí lleva sus localizadores como opciones, así que nunca usa
Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Cada localizador se prueba en la página o la pantalla antes de listarse, como
los de un paso compilado: un id o un nombre que comparten varios elementos se
deja fuera. Un elemento sin id, texto o etiqueta propios solo se encuentra por
su lugar en el árbol, lo que se rompe cuando cambia el diseño.

**Un navegador.** Escriba una dirección y pulse **Abrir**. El navegador es
aquel en el que se ejecuta una tarjeta, según la configuración, y **Sesión del
navegador** lo abre con un perfil guardado, ya con la sesión iniciada. No
tiene ventana: la imagen de la página es el navegador. **Mostrar su ventana**
lo abre con su propia ventana, para usar la página también allí; después
pulse **Mirar de nuevo**. Lo que se lista es lo que se ve en la ventana:
desplácese para llegar al resto. Lo que está en una página incrustada (un
iframe) no se lista: el marco es un solo elemento.

**Un dispositivo.** La página necesita Appium, como las tarjetas, y retiene el
dispositivo mientras está abierta. Mirar no cambia nada en el dispositivo. Una
tarjeta que se ejecuta en ese dispositivo toma el control; **Mirar de nuevo**
vuelve a conectarse al dispositivo.

**Capturas de pantalla y grabaciones.** **Hacer una captura de pantalla** y
**Empezar a grabar**, arriba, capturan la página o la pantalla que muestra el
Inspector; **Dejar de grabar** termina la grabación. Ambas se guardan en la
biblioteca de [Capturas](captures.md) y se nombran como la página Capturas
nombra las suyas. Un iPhone real solo se captura aquí: Appium lo graba, media
hora como mucho, con un programa llamado `ffmpeg`. A un Appium que inicia
Sentinel se le presta el FFmpeg que trae Sentinel; uno que inicies tú necesita
FFmpeg en su PATH (`brew install ffmpeg`). Un dispositivo Android y un
simulador de iOS se graban como los graba la página Capturas.

Probado aquí en Chrome con el sitio de demostración, y en un emulador Android
16 y un simulador iOS 26.5 con la app de demostración Record Shop: en cada
uno, una tarjeta construida solo con el Inspector pasó sin IA. No probado: un
teléfono real; un iPhone real.
