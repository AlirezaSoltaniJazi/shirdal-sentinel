# Elementos salvos

Parte da [documentação do Sentinel em português](README.md).

Um localizador vive dentro do passo que o usa. O mesmo botão em dez cartões são
dez cópias do seu localizador. Um elemento salvo guarda o localizador uma única
vez, com um nome, e os passos o usam por esse nome. Quando o aplicativo muda, o
elemento é alterado num só lugar e todos os passos que o citam acompanham.

Um aplicativo que existe para web, Android e iOS tem o mesmo elemento três
vezes, encontrado de um jeito diferente em cada um. Um elemento salvo guarda um
localizador para cada plataforma, ou um comum a todas.

## A biblioteca

**Localizadores › Elementos salvos** lista a biblioteca. **Todos**, **Comum**,
**Web**, **Android** e **iOS** mostram os elementos que têm um localizador ali,
e a busca olha nos nomes, no que um elemento é e nos localizadores.

- **Adicionar um elemento** pede um nome, o que é o elemento e seus
  localizadores para cada lugar: um por linha, escrito como
  `{strategy: test_id, value: search}`. O primeiro é tentado primeiro, os
  outros quando ele não encontra nada.
- **Comum** atende a toda plataforma que não tem localizador próprio. O
  localizador próprio de uma plataforma vem antes do comum.
- Os botões de uma linha copiam `element: its_name` para as opções de um
  passo, alteram o elemento e o removem. Uma linha diz quantos passos o usam; o
  nome de um elemento em uso não pode ser mudado.

No [Inspector](../inspector.md), **Salvar como elemento** salva um elemento
escolhido com os localizadores que o Inspector encontrou: para a plataforma em
que foi escolhido, ou como comum. Comum guarda só o que significa a mesma coisa
em todo lugar (um id, um rótulo, um papel, um texto, um texto de exemplo), já
que um caminho pela tela de uma plataforma não encontra nada em outra. Salvar
com um nome que já existe acrescenta esse lugar ao elemento.

## Num cartão

Um passo cita o elemento nas suas opções:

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

Um passo assim nunca usa o Claude. Os mesmos passos rodam num cartão web, num
cartão Android e num cartão iOS: cada um encontra o elemento pelo localizador
da sua plataforma.

- Os localizadores são lidos da biblioteca **toda vez que o passo roda**, então
  uma mudança na biblioteca não exige editar nem compilar de novo nenhum
  cartão.
- Um passo que cita um elemento não salvo, ou um sem localizador para a sua
  plataforma e sem um comum, falha com uma linha que diz isso.
  `sentinel check` diz o mesmo antes de uma execução.
- Um passo que cita um elemento não é reparado sozinho quando seus
  localizadores deixam de corresponder: altere o elemento na biblioteca.

## O arquivo

A biblioteca é um arquivo entre os cartões, `cards/elements.yaml`, então vai
nos commits e é compartilhada como os cartões. Pode ser editada à mão:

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

Um lugar aceita um localizador ou uma lista. Um cartão pessoal em
`cards/local` lê o mesmo arquivo.

Testado aqui com o site de demonstração e o aplicativo de demonstração Record
Shop: elementos adicionados na página, um cartão web que os cita executado sem
IA, e uma mesma série de passos executada nos substitutos de um dispositivo
Android e de um iPhone a partir de uma só biblioteca.
