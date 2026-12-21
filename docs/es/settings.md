# Configuración, coste y límites

Parte de la [documentación de Sentinel en español](README.md).

## Configuración

Todos los ajustes están bajo `[tool.sentinel]` en `pyproject.toml`, así que la
app web, pytest y la CI los comparten. La página Configuración edita los
habituales (el navegador y su programa, el dispositivo y el tamaño de la
ventana, la espera implícita, la conexión a internet, el user agent, las
capturas de pantalla, el vídeo, el modelo de Claude, el esfuerzo, el tope de
gasto, el tamaño del esquema, los entornos disponibles) y los vuelve a escribir
en ese archivo, sin tocar el resto. Una tarjeta puede decidir por sí misma el
navegador, el dispositivo, la conexión, la espera y el user agent.

<a id="appearance"></a>

## Apariencia

La pestaña **Apariencia** de la página Configuración elige cómo se ve la app web y qué
idioma habla. Se guarda para el navegador en el que estás, no en
`pyproject.toml`, y se aplica al momento.

**Idioma** ofrece inglés, persa, árabe, portugués, neerlandés, alemán,
italiano, francés, español, noruego, sueco, finés y checo, cada uno en sus
propias palabras. El persa y el árabe se maquetan de derecha a izquierda.

- Cada página está traducida, y también la guía. La documentación se traduce
  página a página: cada idioma tiene sus páginas en `docs/<code>/`, y una
  página aún sin traducir se enlaza en inglés. Lo que anota una ejecución sigue
  en inglés: qué hizo un paso y por qué falló se guardan en el historial y se
  leen en la CI.
- Las traducciones se escribieron con Claude y aún no las han leído personas
  que hablan cada idioma. Una redacción mejor es bienvenida como issue.

| Tema | Sus colores |
|---|---|
| **Shirdal** | Dorado sobre negro, los colores del logotipo. El tema principal |
| **Indigo** | El aspecto que tenía Sentinel antes de su logotipo |
| **Ocean** | Un azul verdoso tranquilo |
| **Plum** | Un morado intenso |
| **Slate** | Gris, sin color propio |

Cada tema tiene un lado claro y otro oscuro; el interruptor de la barra
superior cambia entre ellos. El texto de cada tema mantiene un contraste de 4,5
a 1 o más con lo que tiene debajo, el nivel AA de WCAG, en claro y en oscuro.
Por eso el dorado del logotipo rellena los botones, con texto oscuro encima, y
para el texto sobre una página clara se usa un dorado más oscuro.

**Colores para personas con daltonismo** cambia los colores de los
resultados. Por costumbre, superado es verde y fallido es rojo, y más o menos
uno de cada doce hombres no distingue ese verde de ese rojo. Con el
interruptor activado:

| Resultado | Por costumbre | Para personas con daltonismo |
|---|---|---|
| Superado, listo | Verde | Azul |
| Fallido, falta | Rojo | Naranja |
| No pudo ejecutarse, hay que mirarlo | Ámbar | Morado sobre una página clara, amarillo sobre una oscura |

Estos se siguen distinguiendo con los tres tipos de daltonismo (sin conos para
el rojo, para el verde o para el azul), lo que comprueba un test calculando
cómo los ve cada tipo. Llega a todas las páginas: las etiquetas de un
resultado, el borde de un paso, la comprobación de salud, los dispositivos, un
localizador cambiado. Un resultado nunca se indica solo con el color: cada uno
tiene también un icono y una palabra. Los gráficos del panel ya usan colores
que se distinguen, y no cambian.

## Coste

Medido en la tarjeta de demostración con el modelo predeterminado de la CLI de
Claude en ese momento (Opus 5.5): unos 2.300–3.000 tokens de entrada y 170–300
de salida por paso compilado, aproximadamente 0,015–0,02 $. Las
reproducciones no cuestan nada. Para gastar menos, pon un modelo más pequeño:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Límites

- Los sitios con protección contra bots pueden bloquear los navegadores
  automatizados. DuckDuckGo rechaza un navegador headless (error 418) pero
  funciona en uno visible, así que deja con ventana la tarjeta de DuckDuckGo
  incluida. Google muestra un CAPTCHA en ambos casos.
- El esquema de la página que se envía a Claude crece con la página. Una
  página pesada, como una de resultados de búsqueda, puede llegar al tope
  `snapshot_max_chars` (unos 12.000 tokens de entrada por paso compilado). Para
  mantenerlo pequeño, se omiten los contenedores sin significado, y una tabla
  larga muestra sus 5 primeras filas celda a celda, las 40 siguientes como una
  línea cada una y el resto como un recuento. Un paso que deba actuar sobre una
  fila más abajo necesita que la tabla se filtre o se busque antes.
- El esquema de la página cubre el documento principal, el shadow DOM abierto
  y los iframes visibles (hasta 8 marcos, 3 niveles de profundidad). Un
  localizador dentro de un marco lleva una lista `frame:` de selectores de
  iframe. Los análisis de accesibilidad siguen cubriendo solo el documento
  principal.
- Safari se prueba a través de WebKit, su motor. La propia app Safari, e
  Internet Explorer, no se pueden controlar.
- La versión de un navegador no se puede elegir de una lista: consulta
  "Versión del navegador".
