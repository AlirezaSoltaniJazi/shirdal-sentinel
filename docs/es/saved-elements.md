# Elementos guardados

Parte de la [documentación de Sentinel en español](README.md).

Un localizador vive dentro del paso que lo usa. El mismo botón en diez tarjetas
son diez copias de su localizador. Un elemento guardado conserva el localizador
una sola vez, con un nombre, y los pasos lo usan por ese nombre. Cuando la app
cambia, el elemento se cambia en un solo sitio y todos los pasos que lo nombran
lo siguen.

Una app que existe para web, Android e iOS tiene el mismo elemento tres veces,
encontrado de forma distinta en cada una. Un elemento guardado tiene un
localizador para cada plataforma, o uno común para todas.

## La biblioteca

**Localizadores › Elementos guardados** muestra la biblioteca. **Todos**,
**Común**, **Web**, **Android** e **iOS** muestran los elementos que tienen un
localizador ahí, y la búsqueda mira en los nombres, en lo que es un elemento y
en los localizadores.

- **Añadir un elemento** pide un nombre, qué es el elemento y sus
  localizadores para cada sitio: uno por línea, escrito como
  `{strategy: test_id, value: search}`. El primero se prueba primero, los
  demás cuando no encuentra nada.
- **Común** sirve a cada plataforma que no tiene localizador propio. El
  localizador propio de una plataforma va antes que el común.
- Los botones de una fila copian `element: its_name` para las opciones de un
  paso, cambian el elemento y lo quitan. Una fila dice cuántos pasos lo usan; el
  nombre de un elemento en uso no se puede cambiar.

En el [Inspector](../inspector.md), **Guardar como elemento** guarda un
elemento elegido con los localizadores que encontró el Inspector: para la
plataforma en la que se eligió, o como común. Común conserva solo lo que
significa lo mismo en todas partes (un id, una etiqueta, un rol, un texto, un
texto de ejemplo), porque una ruta por la pantalla de una plataforma no
encuentra nada en otra. Guardar con un nombre que ya existe añade ese sitio al
elemento.

## En una tarjeta

Un paso nombra el elemento en sus opciones:

```yaml
- type: action
  text: search for blue
  options: {verb: fill, value: blue, element: search_field}
- type: action
  text: press search
  options: {element: search_button}
- type: assert
  text: the status says 3 records
  options: {check: text, expected: 3 records, element: status}
```

Un paso así nunca usa Claude. Los mismos pasos se ejecutan en una tarjeta web,
una tarjeta Android y una tarjeta iOS: cada una encuentra el elemento con el
localizador de su plataforma.

- Los localizadores se leen de la biblioteca **cada vez que se ejecuta el
  paso**, así que un cambio en la biblioteca no obliga a editar ni a volver a
  compilar ninguna tarjeta.
- Un paso que nombra un elemento no guardado, o uno sin localizador para su
  plataforma y sin uno común, falla con una línea que lo dice. `sentinel check`
  dice lo mismo antes de una ejecución.
- Un paso que nombra un elemento no se repara solo cuando sus localizadores
  dejan de coincidir: cambia el elemento en la biblioteca.

## El archivo

La biblioteca es un archivo entre las tarjetas, `cards/elements.yaml`, así que
se incluye en los commits y se comparte como las tarjetas. Se puede editar a
mano:

```yaml
search_button:
  about: The button that starts a search
  common:
  - {strategy: test_id, value: search_button}

search_field:
  web:
  - {strategy: role, value: searchbox, name: Search records}
  - {strategy: css, value: '#q'}
  android:
  - {strategy: test_id, value: search}
  ios:
  - {strategy: test_id, value: search}
```

Un sitio admite un localizador o una lista. Una tarjeta personal en
`cards/local` lee el mismo archivo.

Probado aquí con el sitio de demostración y la app de demostración Record Shop:
elementos añadidos en la página, una tarjeta web que los nombra ejecutada sin
IA, y una misma serie de pasos ejecutada en los sustitutos de un dispositivo
Android y de un iPhone desde una sola biblioteca.
