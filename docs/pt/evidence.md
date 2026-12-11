# Evidências: capturas de tela, vídeo e logs

Faz parte da [documentação do Sentinel em português](README.md).

Definidos na página Configurações (ou em `[tool.sentinel.capture]`):

- **Capturas de tela:** só quando um passo falha (padrão), ou depois de cada
  passo.
- **Vídeo:** gravar cada execução: o navegador de um cartão web como
  `video.webm`, a tela do dispositivo de um cartão Android ou iOS como
  `device.mp4`.

Um cartão pode decidir o vídeo por conta própria: **Gravação de vídeo** nas
suas configurações vale **Como nas Configurações**, **Sempre gravar** ou
**Nunca gravar** (`session: {video: true}` ou `false` no arquivo). Use isso
para gravar um cartão sem gravar todos, ou para deixar um cartão de fora das
gravações.

Os dois são mostrados na página da execução e guardados em
`.sentinel/runs/<run id>/`.

**O vídeo de um dispositivo** é feito com o que os sistemas oferecem: o
gravador de tela do dispositivo Android, acessado via `adb`, e o do Xcode para
um simulador. Nada é instalado para isso.

- O gravador do Android fecha um arquivo após três minutos, então uma
  execução mais longa chega em partes, `device.mp4`, `device-2.mp4` e assim
  por diante, cada uma mostrada na página da execução. Uma parte fica no
  dispositivo enquanto a execução continua, e depois é apagada dele.
- Um cartão que usa um navegador e um dispositivo recebe os dois vídeos.
- O gravador do Xcode só escreve uma imagem quando a tela muda. Por isso a
  última imagem do vídeo de um simulador é mantida até o fim da execução: uma
  execução numa tela que nunca muda fica com um vídeo tão longo quanto ela,
  feito dessa única imagem.
- A tela de um iPhone real ainda não é gravada. Quando um vídeo não pode ser
  feito, a execução continua, e as suas últimas linhas dizem por quê.
- Um vídeo mostra o que a tela mostrava: um segredo digitado num campo que não
  o esconde pode ser lido nele.

Testado aqui num emulador Android 16 e num simulador iOS 26.5 com os cartões
de exemplo: os dois vídeos foram guardados e tocam na página da execução. Não
testado: um telefone real, e uma execução de mais de três minutos, que só é
testada com um gravador substituto.

<a id="logs-of-a-run"></a>

## Logs de uma execução

Uma execução pode guardar o que foi pedido à internet e o que foi anotado
enquanto o seu cartão rodava. Cada um é um arquivo em
`.sentinel/runs/<run id>/`, com link na página da execução, com os valores dos
segredos do cartão escritos como pontos.

| O quê | Para | Arquivo | Configuração |
|---|---|---|---|
| Log de rede do navegador | Cartões web | `browser.har` | `network_log` |
| Console do navegador | Cartões web | `console.log` | `console_log` |
| Log de rede do dispositivo | Cartões Android | `network.har` | `network_log` |
| Log do app | Cartões Android e iOS | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **O log de rede de um navegador** contém cada requisição da sessão com o que
  foi enviado e respondido: um arquivo HAR, que navegadores e ferramentas de
  API abrem. O próprio navegador o escreve, então nada é instalado e nenhum
  proxy fica no meio. Um conteúdo que não é texto, como uma imagem, é anotado
  mas não guardado, e um conteúdo é guardado até 64.000 caracteres.
- **O console** contém o que as páginas escreveram nele, com a gravidade de
  cada linha e o lugar do script de onde veio, e os erros de scripts que
  ninguém capturou. Uma execução cujas páginas não escreveram nada não guarda
  nenhum arquivo.
- Um cartão verificado em vários idiomas abre um navegador para cada um:
  guarda um arquivo de cada tipo por idioma, como `browser-de-DE.har`.
- O log de rede de um dispositivo Android e o log de um app são descritos em
  [Dispositivos](devices.md).
- Uma execução iOS não guarda log de rede. Um simulador usa a rede do próprio
  Mac, então lê-la significaria configurar o proxy do Mac, e o Sentinel deixa
  as configurações do Mac em paz. A página
  [Log de rede](devices.md#network-log) explica como ler um simulador à
  mão.

**Escolher para uma execução.** **Guardar** ao lado dos botões de execução de
um cartão diz o que a próxima execução guarda: vídeo, log de rede, console,
log do app. Começa em **Como dizem as Configurações e o cartão**; desligue-o
para escolher. A escolha é sua, fica para as execuções seguintes e vale mais
do que dizem as Configurações e o cartão. Na linha de comando:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Testado aqui no Chrome e no Chromium com o site de demonstração: as
requisições com o seu conteúdo e uma linha do console foram guardadas, um
segredo foi escrito como pontos, e a escolha ao lado de **Executar** chegou à
execução.
