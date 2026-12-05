# Elementi salvati

Parte della [documentazione di Sentinel in italiano](README.md).

Un localizzatore vive dentro il passo che lo usa. Lo stesso pulsante in dieci
schede sono dieci copie del suo localizzatore. Un elemento salvato tiene il
localizzatore una volta sola, sotto un nome, e i passi lo usano con quel nome.
Quando l'app cambia, l'elemento si cambia in un posto e ogni passo che lo
nomina segue.

Un'app che esiste per il web, Android e iOS ha lo stesso elemento tre volte,
trovato in modo diverso su ciascuno. Un elemento salvato contiene un
localizzatore per ogni piattaforma, o uno comune a tutte.

## La libreria

**Localizzatori › Elementi salvati** elenca la libreria. **Tutti**,
**Comune**, **Web**, **Android** e **iOS** mostrano gli elementi che hanno lì
un localizzatore, e la ricerca guarda nei nomi, in ciò che un elemento è e nei
localizzatori.

- **Aggiungi un elemento** chiede un nome, cos'è l'elemento e i suoi
  localizzatori per ogni posto: uno per riga, scritto come
  `{strategy: test_id, value: search}`. Il primo viene provato per primo, gli
  altri quando non trova nulla.
- **Comune** serve ogni piattaforma che non ha un localizzatore suo. Il
  localizzatore proprio di una piattaforma viene prima di quello comune.
- I pulsanti di una riga copiano `element: its_name` per le opzioni di un
  passo, modificano l'elemento e lo rimuovono. Una riga dice quanti passi lo
  usano; il nome di un elemento in uso non si può cambiare.

Nell'[Inspector](../inspector.md), **Salva come elemento** salva un elemento
scelto con i localizzatori che l'Inspector ha trovato: per la piattaforma su
cui è stato scelto, o come comune. Comune tiene solo ciò che significa la
stessa cosa ovunque (un id, un'etichetta, un ruolo, un testo, un segnaposto),
perché un percorso attraverso lo schermo di una piattaforma non trova nulla su
un'altra. Salvare con un nome che esiste aggiunge quel posto all'elemento.

## In una scheda

Un passo nomina l'elemento nelle sue opzioni:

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

Un passo così non usa mai Claude. Gli stessi passi girano in una scheda web, in
una scheda Android e in una scheda iOS: ciascuna trova l'elemento con il
localizzatore della sua piattaforma.

- I localizzatori vengono letti dalla libreria **ogni volta che il passo
  gira**, quindi una modifica nella libreria non richiede di modificare o
  ricompilare nessuna scheda.
- Un passo che nomina un elemento non salvato, o uno senza localizzatore per la
  sua piattaforma e senza uno comune, fallisce con una riga che lo dice.
  `sentinel check` dice lo stesso prima di un'esecuzione.
- Un passo che nomina un elemento non viene riparato da solo quando i suoi
  localizzatori smettono di corrispondere: modifica l'elemento nella libreria.

## Il file

La libreria è un file tra le schede, `cards/elements.yaml`, quindi si fa il
commit e si condivide come le schede. Si può modificare a mano:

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

Un posto accetta un localizzatore o una lista. Una scheda personale sotto
`cards/local` legge lo stesso file.

Provato qui con il sito demo e l'app demo Record Shop: elementi aggiunti nella
pagina, una scheda web che li nomina eseguita senza IA, e una serie di passi
eseguita sui sostituti di un dispositivo Android e di un iPhone a partire da
una sola libreria.
