# Accesibilidad

Forma parte de la [documentación de Sentinel en español](README.md).

La accesibilidad se comprueba con [axe-core](https://github.com/dequelabs/axe-core),
que se ejecuta en la página y no necesita IA.

## Niveles

WCAG tiene tres niveles, y cada uno incluye los de debajo: **A** (el mínimo),
**AA** (lo que piden la mayoría de leyes y contratos) y **AAA** (el más
estricto). También tiene versiones, cada una de las cuales conserva las reglas
de las anteriores. Se puede elegir cualquier combinación:

| | A | AA | AAA |
|---|---|---|---|
| WCAG 2.0 | `wcag2a` | `wcag2aa` | `wcag2aaa` |
| WCAG 2.1 | `wcag21a` | `wcag21aa` (por defecto) | `wcag21aaa` |
| WCAG 2.2 | `wcag22a` | `wcag22aa` | `wcag22aaa` |

`best-practice` ejecuta los consejos de axe-core que no forman parte de WCAG.

Un análisis solo encuentra lo que una herramienta puede encontrar. axe-core
4.12, la versión incluida hoy, tiene unas 60 reglas para el nivel A, 7 para AA
y 3 para AAA, así que un análisis AAA superado cubre una pequeña parte de lo
que pide AAA. No tiene reglas propias para 2.2 A, cuyo análisis es por tanto
el mismo que 2.1 A.

## Un paso de Accesibilidad

Un paso de Accesibilidad analiza la página en ese punto de la tarjeta. La
redacción fija el estándar y la gravedad que hace fallar el paso (`minor`,
`moderate`, `serious`, `critical`): `page meets WCAG 2.2 AAA`, `no serious accessibility
problems`. Si falta la versión, es 2.1, y si falta el nivel, AA. En la app
web, los **Detalles** del paso tienen una lista para el estándar y otra para
lo que hace fallar. Las opciones dan un control más fino:

```yaml
- type: accessibility
  text: the checkout form is accessible
  options:
    standard: wcag22aa
    fail_on: serious
    scope: "#checkout"
    disabled_rules: [color-contrast]
```

## Comprobar mientras se ejecuta la tarjeta

Una tarjeta también puede hacer que cada ejecución analice las páginas que
visita, sin un paso para ello. Active **Comprobar la accesibilidad mientras se
ejecuta la tarjeta** en su configuración, o escríbalo en el archivo de la
tarjeta:

```yaml
accessibility:
  standard: wcag21aa      # any standard from the table above
  fail_on: serious        # default: minor, so any problem fails the card
  report_only: false      # true: list the problems, never fail
  scan: pages             # pages: each new page or screen. steps: also after
                          # every step that acts, which finds dialogs and is slower
```

- Una página cuenta como nueva cuando su dirección, su título o sus
  encabezados han cambiado. Se mira después de cada paso, porque la página
  siguiente suele llegar un instante después del clic, cuando una comprobación
  ya la está esperando.
- Un problema hace fallar la tarjeta, pero sus pasos siguen hasta el final.
- Cada problema (una regla incumplida por un elemento) se informa una vez por
  ejecución, aunque su página se vuelva a abrir para cada fila de datos.
- En los informes, los análisis aparecen junto al paso tras el que llegaron,
  marcados con un signo más, y cuentan en el panel como cualquier paso de
  Accesibilidad.
- Los análisis se ejecutan cuando los pasos se reproducen, no mientras Claude
  elabora los pasos de una tarjeta libre.

Para analizar con cualquier tarjeta sin modificarla:

```bash
uv run sentinel run my-card --accessibility wcag22aa
uv run pytest cards --sentinel-accessibility wcag21aaa
```

Cada incumplimiento se informa con su gravedad, los elementos implicados y un
enlace a la corrección.

## Una página, sin tarjeta

**Accesibilidad**, en **Comprobaciones** en el menú, analiza una página web
sin tarjeta. Escribe su dirección, elige la **Sesión del navegador** (una
limpia, o un perfil guardado para llegar a una página detrás de un inicio de
sesión) y la **Norma y nivel**, y pulsa **Comprobar la página**. La página se
abre en el navegador en el que se ejecuta una tarjeta, fuera de la vista salvo
que **Mostrar su ventana** esté activado, y sus problemas se listan como en el
informe de una ejecución. **Guardar como tarjeta** guarda la comprobación como
tarjeta con un paso Navegar y el análisis activado, para ejecutarla otra vez o
en la CI.

## La propia app web

Las páginas de Sentinel se someten a lo que él comprueba en otros sitios. Una
prueba analiza cada página con el mismo análisis que una tarjeta, para WCAG
2.2 en los niveles A y AA y para lo que el análisis llama buenas prácticas,
con el lado claro y el oscuro del tema, y espera que no encuentre nada.

- **Teclado.** Cada página se usa sin ratón. La primera pulsación de Tab
  muestra **Saltar al contenido**, que salta la barra superior y el menú. Lo
  que tiene el foco está rodeado por un anillo. Una tarjeta y una ejecución se
  abren desde su nombre, que es un enlace; una fila del registro de red se
  abre desde su ruta.
- **El Inspector.** La imagen de una página o de una pantalla pide un puntero.
  **Todos los elementos** debajo lista los mismos elementos, y cada fila se
  alcanza con Tab y se elige con Intro.
- **Lectores de pantalla.** Una página indica su idioma, tiene un título
  principal, y cada botón que solo muestra un icono tiene un nombre.
- **Color.** El texto mantiene un contraste de 4,5 a 1 o más en cada tema, y
  un resultado se indica con un icono y una palabra además de con un color.
  **Configuración › Apariencia** ofrece colores para personas daltónicas: vea
  [Configuración](settings.md#appearance).
- **Movimiento.** Un navegador que pide menos movimiento recibe páginas que no
  aparecen con fundido ni se mueven.

Un análisis no puede juzgarlo todo: si un nombre tiene sentido, o si el orden
de la tecla Tab sigue el sentido de una página, lo tiene que decir una
persona.
