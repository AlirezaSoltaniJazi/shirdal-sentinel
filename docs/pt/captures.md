# Capturas de tela

Faz parte da [documentação do Sentinel em português](README.md).

A página **Capturas**, em **Resultados** no menu, faz capturas de tela e
gravações da tela e as guarda em uma biblioteca. Escolha o que capturar e
pressione **Fazer uma captura de tela** ou **Começar a gravar**, e
**Parar de gravar** para encerrar uma gravação. Cada captura é salva na pasta
e no formato escolhidos nas configurações, com um nome que diz o que ela
mostra.

<a id="what-it-captures"></a>

## O que ela captura

| Escolha | O que captura | Como |
|---|---|---|
| **Tela** | A tela inteira, uma janela ou uma aba | O navegador em que o aplicativo web está aberto pergunta qual |
| **Página web** | Uma página web, em uma janela de navegador própria | O navegador em que um card roda, em uma sessão limpa ou em um perfil salvo |
| **Android** | Um emulador ou um telefone ligado | As ferramentas do próprio dispositivo, por meio do `adb` |
| **Simulador iOS** | Um simulador ligado | O `simctl` do Xcode |

**Tela.** Os navegadores só deixam uma página capturar a tela quando ela está
aberta em um endereço seguro, então abra o Sentinel em `http://127.0.0.1` ou
`http://localhost`. Chrome, Edge, Firefox e Safari conseguem.
**Gravar também o som** inclui o som da aba ou do computador, quando o
navegador oferece. Uma gravação termina com **Parar de gravar**, ou quando
você para de compartilhar na barra do próprio navegador.

**Página web.** Digite o endereço e pressione **Abrir a página**. A página
abre em uma janela visível, onde você a usa como de costume: fazer login,
rolar, abrir um menu. A captura de tela e a gravação são dessa janela.
**Fechar o navegador** a fecha.

**Android e simulador iOS.** Inicie primeiro o dispositivo na página
Dispositivos; a lista mostra os dispositivos ligados, e **Olhar de novo** a lê
outra vez. O Android grava em partes de três minutos, que são unidas em um só
vídeo. Um iPhone de verdade é capturado no [Inspector](inspector.md), que
chega a ele pelo Appium.

<a id="a-shortcut-for-a-screenshot"></a>

## Um atalho para a captura de tela

Um atalho de teclado faz uma captura de tela a partir de qualquer página do
Sentinel. Defina-o na página Configurações, em **Capturas de tela**: clique na
caixa abaixo de **Atalho da captura de tela** e pressione as teclas; a caixa
mostra as teclas enquanto você as segura. Um atalho é `Ctrl`, `Alt` ou
`Command` com outra tecla, ou uma tecla de função. Ele vale para o navegador em
que você está, e **Remover o atalho** o retira.

Pressione as teclas, e o navegador pergunta qual tela, janela ou aba capturar.
A imagem feita aparece então sobre a página: arraste sobre a área que quer
manter, ou pressione `Enter` para manter a imagem inteira. `Esc` não faz
captura nenhuma. A imagem é salva na biblioteca como qualquer outra. As teclas
são ouvidas enquanto uma página do Sentinel está na frente: o navegador não
entrega a uma página as teclas pressionadas em outro lugar.

<a id="file-names"></a>

## Nomes dos arquivos

Uma captura se chama `image` ou `video`, seguido da hora em que foi feita, até
o segundo, e depois do que ela mostra:

- um dispositivo: o modelo e o sistema, como `Pixel-9-Android-16`;
- uma página web: o navegador e sua versão, depois do telefone ou tablet que o
  navegador imita, quando as configurações escolhem um;
- a tela: o sistema do computador e sua versão, como `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

Um nome que já existe ganha `-2`, `-3` e assim por diante.

<a id="formats-and-folder"></a>

## Formatos e pasta

Definidos na página Configurações, em **Capturas de tela** (ou em
`[tool.sentinel.screen_captures]`):

| Ajuste | Escolhas | No início |
|---|---|---|
| **Pasta** | Dentro do projeto, ou um caminho completo | `.sentinel/captures` |
| **Imagens** | PNG, JPEG ou WebP | PNG |
| **Qualidade de JPEG e WebP** | De 1 a 100 | 90 |
| **Vídeos** | MP4 (H.264), WebM (VP9) ou GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG mantém o texto nítido. MP4 abre em qualquer lugar. GIF não tem som e cabe
em um relatório de bug. O Sentinel converte com o FFmpeg, que vem com ele no
pacote `imageio-ffmpeg`: nada é instalado para isso. O vídeo de um dispositivo
já é MP4, então ele fica como está quando MP4 é escolhido.

<a id="the-library"></a>

## A biblioteca

Abaixo do painel, **Biblioteca** mostra cada captura da pasta, a mais recente
primeiro. **Imagens** e **Vídeos** mostram só um tipo, e a caixa de busca
encontra uma captura pelo nome. Pressione uma captura para vê-la grande ou
para tocar um vídeo; ali ela pode ser baixada ou excluída. Antes de excluir,
há uma pergunta. Um arquivo que você mesmo coloca na pasta também aparece.

<a id="drawing-on-a-picture"></a>

## Desenhar em uma imagem

Pressione **Editar** em uma imagem da biblioteca para desenhar nela. As
ferramentas ficam no alto:

| Ferramenta | O que desenha |
|---|---|
| **Seta**, **Caixa**, **Círculo** | Arrastado sobre a imagem |
| **Caneta** | Uma linha por onde o mouse passa |
| **Marca-texto** | Uma faixa de cor transparente sobre o que importa |
| **Nota** | Texto digitado onde você clica, sobre uma faixa que o mantém legível |
| **Ocultar um dado privado** | Uma caixa preta sobre uma senha, um nome ou um endereço |
| **Passo numerado**, **Marca de verificação**, **Cruz**, **Ponto de exclamação**, **Ponto de interrogação** | Um ícone onde você clica; os passos se numeram sozinhos |

**Escolher e mover** pega uma forma para movê-la, redimensioná-la ou girá-la,
e uma cor ou espessura escolhida em seguida a muda. A tecla Delete remove as
formas escolhidas, `Ctrl+Z` desfaz e `Ctrl+Shift+Z` refaz (`Cmd` em um Mac).

**Salvar** guarda a imagem como uma nova captura ao lado da original, com
`-edited` acrescentado ao nome, no formato que as configurações indicam. As
formas também são guardadas, em `.edits` na pasta: abrir de novo a imagem
editada as mostra, ainda móveis, e salvar a substitui. A original nunca é
alterada. O editor é feito com o [Fabric.js](https://fabricjs.com/), que vem
com o Sentinel.

<a id="cutting-a-video"></a>

## Cortar um vídeo

Pressione **Cortar** em um vídeo da biblioteca para encurtar as pontas ou
tirar partes dele. Pause o vídeo onde uma parte começa ou termina; o botão ao
lado de cada tempo pega esse momento, ou digite o tempo em segundos.

| Área | O que faz |
|---|---|
| **Manter** | **Início (segundos)** e **Fim (segundos)** encurtam o começo e o fim |
| **Cortar uma parte** | **De (segundos)** e **Até (segundos)** escolhem uma parte, e **Cortar** a tira; o botão ao lado a devolve |
| **Manter o som** | Desligado, o vídeo é salvo sem som |

A barra abaixo do vídeo mostra as partes mantidas, e enquanto ele toca as
partes cortadas são puladas, então ele toca como será salvo.

**Salvar** guarda o vídeo cortado como uma nova captura ao lado do original,
com `-edited` acrescentado ao nome, no formato que as configurações indicam; o
FFmpeg o corta com precisão de um décimo de segundo. Os cortes também são
guardados, em `.edits`: abrir de novo o vídeo cortado mostra o original com os
mesmos cortes, e salvar o corta de novo.
