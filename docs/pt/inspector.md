# Inspector

Faz parte da [documentação do Sentinel em português](README.md).

Qual localizador encontra um elemento? O Inspector mostra uma página num
navegador, ou a tela de um dispositivo, como uma imagem. Pressione um elemento
e você recebe os seus localizadores. Abra-o com **Inspector** na página
Cartões, ou com o botão Inspector na linha de um dispositivo ligado na página
Dispositivos, e escolha um navegador ou um dispositivo no topo.

- **Escolher um elemento.** Pressione um elemento na imagem. A página o marca
  e mostra o que ele é: o seu tipo, o seu id, o seu texto, o seu rótulo, a sua
  dica e o seu estado. Embaixo estão os localizadores que encontram ele e mais
  nada, na ordem em que um cartão os tenta: o primeiro é o localizador
  principal, os outros as suas alternativas.
- **Um toque numa parte de um controle escolhe o controle.** Um botão costuma
  ser feito de peças menores, como um span que desenha as suas palavras. O id,
  o nome e o test id (`data-testid`) ficam no botão, então um toque em
  qualquer lugar dentro de um botão, um link ou um campo escolhe esse, e um
  toque num rótulo escolhe o seu campo. **Escolher só essa parte** dá então a
  própria peça. Uma peça com o seu próprio test id é escolhida como está.
- **O que o contém** escolhe o elemento em que o escolhido está, como a linha
  de um texto. **Todos os elementos** lista todos, para um elemento difícil de
  alcançar.
- **Adicionar a um cartão** faz dele um passo: um clique ou um toque, um texto
  digitado, uma verificação de que está visível, ou uma verificação do que ele
  mostra. O passo vai para o fim de um cartão dessa plataforma, ou para um
  cartão novo: para o app na tela, ou um que primeiro abre a página.
- O botão de copiar ao lado de um localizador o copia na forma
  `locator: {...}`, para colar nas opções de um passo em **Detalhes**.
- **Salvar como elemento** guarda o elemento escolhido com um nome na
  biblioteca de [elementos salvos](saved-elements.md), para esta plataforma ou
  como comum, para que os passos o usem por esse nome.
- **Clicar na página** (num dispositivo: **Tocar na tela**) faz de um toque na
  imagem um clique ou um toque. As setas rolam ou deslizam, e os botões ao
  lado voltam, pressionam Enter, recarregam a página ou pressionam Início. Um
  texto digitado embaixo vai para o campo que tem o cursor. Depois de cada uma
  dessas ações, a imagem é lida de novo. **Olhar de novo** a lê de novo depois
  de uma mudança que aconteceu sozinha.

**Cronometrar**, acima dos localizadores de um elemento escolhido, tenta cada
um agora e escreve ao lado quanto tempo a busca levou: o valor do meio de
cinco tentativas, e quantos elementos ele encontra quando não é só um.

- **Num navegador**, a página é consultada para cada localizador, então cada
  um tem o seu próprio tempo, e um lento aparece.
- **Num dispositivo**, o Sentinel lê a tela uma vez e busca no que leu. A
  leitura leva quase todo o tempo e é a mesma qualquer que seja o localizador:
  a página diz quanto ela levou, e o tempo ao lado de cada localizador é só a
  busca. Num dispositivo, então, nenhum localizador é o lento, e o que deve
  ser escolhido é o que continua encontrando o elemento quando o app muda: um
  id antes de um texto, um texto antes de um caminho.

Um passo adicionado aqui leva os seus localizadores como opções, então nunca
usa o Claude:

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

Cada localizador é testado na página ou na tela antes de ser listado, como os
de um passo compilado: um id ou um nome que vários elementos compartilham fica
de fora. Um elemento sem id, texto ou rótulo próprios só é encontrado pelo seu
lugar na árvore, que quebra quando o layout muda.

**Um navegador.** Digite um endereço e pressione **Abrir**. O navegador é
aquele em que um cartão roda, segundo as configurações, e **Sessão do
navegador** o abre com um perfil salvo, já com login feito. Ele não tem
janela: a imagem na página é o navegador. **Mostrar a janela** o abre com a
sua própria janela, para usar a página lá também; depois pressione **Olhar de
novo**. O que é listado é o que está visível na janela: role para chegar ao
resto. O que está numa página incorporada (um iframe) não é listado: o quadro
é um único elemento.

**Um dispositivo.** A página precisa do Appium, como os cartões, e segura o
dispositivo enquanto está aberta. Olhar não muda nada no dispositivo. Um
cartão que roda nesse dispositivo assume o controle; **Olhar de novo** volta a
se conectar ao dispositivo.

**Capturas de tela e gravações.** **Fazer uma captura de tela** e
**Começar a gravar**, no alto, capturam a página ou a tela que o Inspector
mostra; **Parar de gravar** termina a gravação. As duas ficam guardadas na
biblioteca de [Capturas](captures.md), com os nomes que a página Capturas dá
às suas. Um iPhone de verdade só é capturado aqui: o Appium o grava, por meia
hora no máximo, com um programa chamado `ffmpeg`. Um Appium que o Sentinel
inicia recebe emprestado o FFmpeg que vem com o Sentinel; um que você mesmo
inicie precisa do FFmpeg no PATH (`brew install ffmpeg`). Um dispositivo
Android e um simulador de iOS são gravados como a página Capturas os grava.

Testado aqui no Chrome com o site de demonstração, e num emulador Android 16 e
num simulador iOS 26.5 com o app de demonstração Record Shop: em cada um, um
cartão montado só com o Inspector passou sem IA. Não testado: um telefone
real; um iPhone real.
