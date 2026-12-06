# Dispositivos

Faz parte da [documentação do Sentinel em português](README.md).

A página **Dispositivos** lista onde os cartões Android e iOS podem rodar: cada
emulador Android e simulador iOS deste computador, e os telefones Android
conectados. Cada um mostra a versão do sistema e se está ligado, os ligados
primeiro.

Android e iOS têm cada um a sua aba, e a página abre a que estava aberta por
último.

- **Iniciar** liga um dispositivo, com a janela dele; a seta ao lado o liga sem
  janela. **Parar** o desliga. A página acompanha um dispositivo enquanto ele
  inicia.
- **Usar para execuções** faz as execuções daquela plataforma usarem o
  dispositivo. Isso é salvo como `device` (Android) ou `ios_device` (iOS) em
  `[tool.sentinel.mobile]`: um emulador pelo nome, um simulador pelo id. Um
  cartão pode citar o próprio dispositivo nas **Configurações do cartão**, do
  mesmo jeito.
- **Uma execução inicia o dispositivo que cita** quando ele está desligado,
  espera até que ele possa receber um app e o deixa ligado. Sem dispositivo
  citado, uma execução usa o que estiver ligado.

O mesmo pela linha de comando:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Vários dispositivos ao mesmo tempo

Uma execução pode usar vários dispositivos, ou vários navegadores, ao mesmo tempo. A página **Distribuição de testes**, em **Executar** no menu, recebe os dispositivos e navegadores, os cartões (nenhum escolhido: todos) e uma forma de executá-los:

| Forma | O que faz |
|---|---|
| **Sequencial** | Cada cartão em cada dispositivo, um dispositivo após o outro |
| **Paralelo** | Cada cartão em cada dispositivo, todos os dispositivos ao mesmo tempo |
| **Distribuído** | Os cartões divididos entre os dispositivos, para que cada cartão rode uma vez |

**Distribuído** dá o cartão mais longo ao dispositivo que ficar livre primeiro, depois o seguinte, até não restar nenhum. Quanto um cartão demora vem de **Pesar os cartões por**: seus **Últimas durações** (a mediana das cinco últimas execuções; um cartão que nunca rodou é pesado pelos passos), seus **Passos**, ou **Um cada**. Cinco cartões de 10, 10, 10, 9 e 9 minutos levam 28 minutos em dois dispositivos em vez de 48 em um. **Mostrar o plano** diz qual dispositivo executaria qual cartão e quanto a execução deve levar, sem executar nada.

Um cartão roda só nos dispositivos ou navegadores da sua plataforma. Os cartões de uma plataforma sem nenhum escolhido ficam de fora, e o plano os nomeia. Os cartões de API não precisam de dispositivo: escolha **API**, ou passe `--on api`, para rodá-los uma vez. Cada dispositivo mantém suas próprias portas do Appium e executa ele mesmo os cartões, mesmo quando um cartão nomeia outro dispositivo.

A página de um cartão executa esse cartão do mesmo jeito. A seta ao lado de **Executar** oferece **Em vários dispositivos ou navegadores…**: escolha os dispositivos ou navegadores da plataforma do cartão, depois **Sequencial** ou **Paralelo**. Ela executa o cartão como está salvo, então compile-o antes.

O mesmo pela linha de comando, com `--on` uma vez para cada dispositivo ou navegador:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` é o padrão.

<a id="real-devices"></a>

## Dispositivos reais

Telefones reais também ficam na página Dispositivos, antes dos emuladores e
simuladores, com a forma de alcançar cada um (por cabo ou pela rede) e, quando
não está pronto, o que ainda falta.

**Um telefone Android por cabo.** Ative as Opções do desenvolvedor e a Depuração
USB no telefone e conecte-o. O telefone pergunta se deve permitir este
computador: até você dizer sim, a página o mostra como *Precisa de um sim no
dispositivo*.

**Um telefone Android pela rede.** Abra **Conectar um telefone Android pela rede**
na página. Os dois precisam estar na mesma rede.

1. No telefone: Configurações › Opções do desenvolvedor › Depuração por Wi-Fi, ativada.
2. Um telefone que nunca se conectou a este computador é pareado primeiro: toque
   em *Parear o dispositivo com um código de pareamento* no telefone e informe à
   página o endereço e os seis dígitos que ele mostra.
3. Conecte ao endereço que o telefone mostra no topo de Depuração por Wi-Fi.

Telefones que se oferecem na rede aparecem com um botão **Conectar**. Um telefone
conectado por cabo também pode seguir por Wi-Fi sem pareamento: toque em **Usar
por Wi-Fi** na linha dele e depois desconecte o cabo. **Desconectar** libera um
telefone da rede.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**Um iPhone ou iPad real** aparece assim que está conectado e confia neste
computador; **Parear** responde a um telefone que pediu. Para rodar um cartão
nele, é preciso o Modo de Desenvolvedor ativado (Ajustes › Privacidade e
Segurança no telefone) e a sua equipe de desenvolvedores Apple, para assinar o
app auxiliar que o controla:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

Sem dispositivo citado, uma execução iOS usa o simulador ligado e, se nenhum
estiver ligado, um iPhone que esteja pronto.

Um dispositivo real não é iniciado nem parado pela página. Uma execução que cita
um que não está pronto termina dizendo o que ainda falta.

## Logs dos dispositivos

Um dispositivo anota o que ele e seus apps fazem: logcat no Android, o log do
sistema no iOS. Toque no botão de log na linha de um dispositivo ligado na
página Dispositivos para lê-lo ao vivo.

- **App** mostra só o que um app escreveu: o pacote dele no Android, o nome no
  iOS. A lista oferece os apps instalados no dispositivo.
- **Esta gravidade ou mais** esconde o que está abaixo de um nível: verbose,
  debug, info, warning, error, fatal.
- **Palavras** mantém as linhas que têm cada palavra que você digitar.
- **Pausar** deixa a página parada enquanto o log continua sendo lido;
  **Limpar** esvazia a página; **Salvar** entrega as linhas mostradas como
  arquivo.

O mesmo num terminal, até Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**Uma execução guarda o log do seu app.** Enquanto um cartão Android ou iOS roda,
o que o dispositivo escreveu sobre o app do cartão é guardado com a execução, e a
página da execução o liga como **Log do dispositivo do app**. Ele contém as
linhas do próprio app e os erros que citam o app, como uma falha. Dentro de um
app iOS, as partes da própria Apple escrevem milhares de linhas por minuto:
dessas, só avisos e erros são guardados. Os valores dos segredos do cartão são
escritos como pontos. Desative em **Configurações › Evidências**, ou:

```toml
[tool.sentinel.capture]
device_log = false
```

O log de um simulador é lido com o Xcode e o de um dispositivo Android com
`adb`. O log de um iPhone real é lido com `idevicesyslog`
(`brew install libimobiledevice`), que não pôde ser testado por falta de um
iPhone real à mão.

<a id="network-log"></a>

## Log de rede

O que um dispositivo pede à internet, e o que volta: cada requisição com
endereço, cabeçalhos e corpo, e a resposta. Toque em **Log de rede** na página
Dispositivos.

Um proxy neste computador fica entre o dispositivo e a internet e lê o que passa.
O proxy é o [mitmproxy](https://mitmproxy.org), que o Sentinel roda como um
programa à parte. Instale-o uma vez, de um destes jeitos:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Duas coisas são alteradas num dispositivo, e a página retira as duas depois:

1. **A configuração de proxy dele**, para que as requisições passem pelo proxy.
2. **Um certificado em que ele confia**, para que requisições seguras (HTTPS)
   também possam ser lidas. Sem ele, as requisições aparecem mesmo assim, como
   «não lidas», com o servidor para onde foram. O certificado é o do próprio
   Sentinel, criado uma vez por pessoa em `~/.sentinel/proxy`; a chave privada
   dele nunca sai deste computador.

| Dispositivo | Configuração de proxy | Certificado |
| --- | --- | --- |
| Emulador Android sem Play Store | **Ler a rede dele** | **Confiar no certificado**: para todos os apps, até ele reiniciar |
| Emulador Android com Play Store | **Ler a rede dele** | Instalado à mão na tela dele; a página abre o lugar certo |
| Telefone Android, por cabo ou Wi-Fi | **Ler a rede dele** | Instalado à mão na tela dele |
| Simulador iOS | À mão: ele usa a configuração de proxy do Mac | **Confiar no certificado** |
| iPhone | À mão, nos ajustes de Wi-Fi dele | À mão, a partir de `http://mitm.it` |

Onde um passo é feito à mão, a página lista o que tocar. Quatro coisas boas de
saber:

- **Um certificado instalado à mão no Android** só é lido por apps feitos para
  confiar nesse tipo de certificado. Versões de depuração em geral são, e o
  Chrome é. Um emulador sem Play Store não tem esse limite, pois o certificado
  vai junto com os do próprio sistema.
- **O Chrome só lê um certificado instalado à mão**, em qualquer dispositivo: ele
  traz a própria lista de autoridades e não olha a do sistema. Para ler o Chrome
  num emulador sem Play Store, escolha também **Instalar à mão** no menu ao lado
  do botão do certificado. Os dois podem estar lá ao mesmo tempo.
- **Um app que fixa o próprio certificado** recusa o do proxy, não importa em que
  o dispositivo confie. As requisições dele continuam «não lidas».
- **Um simulador iOS não tem rede própria.** Ele usa a do Mac, então lê-lo
  significa configurar o proxy do Mac, e aí tudo o que o Mac pede também passa
  pelo proxy. O Sentinel não altera as configurações do Mac.

Parar o proxy, ou o Sentinel, libera todo dispositivo que apontava para ele. Um
dispositivo que ainda cita um proxy que já não existe fica sem internet: a
página o mostra com **Tirar o proxy**.

Na página:

- **Servidor**, **Método**, **Resposta** e **Palavras** restringem a lista. As
  palavras são procuradas no endereço e no que foi enviado e respondido.
- Toque numa linha para ver a troca inteira: cabeçalhos e corpos, JSON formatado.
- **Pausar**, **Limpar** e **Salvar**, que entrega um arquivo HAR: navegadores e
  ferramentas de API o abrem.
- **Outros dispositivos nesta rede** deixa qualquer dispositivo da rede usar o
  proxy, o que um iPhone precisa. Desativado, só este computador e os
  dispositivos que ele roda podem.

O mesmo num terminal, até Ctrl-C. No fim o dispositivo é liberado:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**Uma execução pode guardar o log de rede do seu dispositivo.** Ative em
**Configurações › Evidências**, escolha para uma execução com **Manter** ao lado
dos botões de Executar (veja [Logs de uma execução](evidence.md#logs-of-a-run)),
ou:

```toml
[tool.sentinel.capture]
network_log = true
```

Enquanto um cartão Android roda, o dispositivo é apontado para um proxy próprio
da execução e desligado dele depois, e a página da execução liga o **Log de
rede** como arquivo HAR. Os valores dos segredos do cartão são escritos como
pontos. Um dispositivo que já usa um proxy fica como está, e quando o log não
pode ser guardado a execução continua e as linhas finais dizem por quê.
Requisições seguras são lidas quando o dispositivo confia no certificado, o que a
página Log de rede prepara. Os corpos são guardados até 64.000 caracteres;
imagens e outros conteúdos que não são texto são anotados, não guardados.

O proxy escuta na porta 8899. Outra porta:

```toml
[tool.sentinel.proxy]
port = 8900
```

Testado aqui em emuladores Android 12 e Android 15 sem Play Store (proxy,
certificado entre os do sistema, HTTPS de um app lido, os dois retirados; no
Android 15 também o certificado instalado à mão, e o Chrome lido com ele), e num
simulador iOS 26.5 (certificado adicionado e removido, verificado com uma
requisição segura pelo proxy). Não testado: um telefone real; um iPhone real.

## Dados dos apps

O que um app guarda no dispositivo: seus bancos de dados, suas preferências e
seus outros arquivos. Toque no botão de dados na linha de um dispositivo ligado
na página Dispositivos, escolha o app, e os arquivos dele são listados: primeiro
os bancos de dados, depois as preferências, depois o resto.

- **Um banco de dados** (SQLite, que o Room e o Core Data também usam) mostra
  suas tabelas, cada uma com o número de linhas. Toque numa tabela para ver o que
  ela tem, ou escreva sua própria consulta em SQL e toque em **Executar**
  (Ctrl+Enter). **Salvar linhas** entrega a resposta em CSV.
- **As preferências** aparecem como nomes e valores: SharedPreferences no
  Android, os padrões do app no iOS.
- **Qualquer outro arquivo** aparece como texto quando é texto. **Baixar**
  entrega uma cópia de qualquer arquivo.
- **Olhar de novo** copia de novo o arquivo aberto e roda a mesma consulta;
  **Continuar olhando** faz isso a cada cinco segundos, para você ver o que o app
  escreve enquanto o usa.

Só uma cópia é lida. Um arquivo é copiado para este computador, com o que um
banco de dados escreveu e ainda não passou para o próprio arquivo, e a cópia é
descartada quando a página fecha. Nada no dispositivo é alterado daqui: uma
consulta que alteraria o banco é recusada. As primeiras 500 linhas de uma
resposta são buscadas, e uma consulta que demora mais de oito segundos é
encerrada.

Quais apps podem ser lidos depende do dispositivo:

| Dispositivo | Quais apps |
| --- | --- |
| Emulador Android sem Play Store | Todos os apps: o dispositivo dá root |
| Qualquer outro dispositivo Android | Apps feitos para depuração (versões de depuração), lidos como o próprio app |
| Simulador iOS | Todos os apps: a pasta deles fica neste computador |
| iPhone | Nenhum por enquanto |

O mesmo num terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

Os apps de demonstração Record Shop guardam algo para olhar: seus discos e a
cesta num banco de dados (`shop.db` no Android, `shop.sqlite` no iOS), e a última
pesquisa nas preferências. O do Android é uma versão de depuração.

Testado aqui em emuladores Android 12 e Android 15 (o app de demonstração lido
como o próprio app, os dados do Chrome lidos como root) e num simulador iOS
26.5. Não testado: um telefone real. O que não é lido: um banco de dados
criptografado, como um guardado com SQLCipher, e o armazenamento de uma web view
no Android, que não é SQLite.

## Inspector

O botão Inspector na linha de um dispositivo ligado mostra a tela dele como
imagem: toque num elemento para obter seus localizadores, adicioná-lo a um
cartão como passo ou gravar um fluxo. Ele tem uma página própria:
[Inspector](inspector.md).

## O que a página precisa

A página lê as ferramentas que os próprios sistemas trazem: `adb` e `emulator`
do Android SDK (encontrados por `ANDROID_HOME`, ou no lugar de costume), e
`xcrun simctl` do Xcode. Sem uma delas, essa metade da página diz o que instalar,
e a [verificação de saúde das plataformas](setup-mac.md#platform-health-check)
na página Sistema confere tudo de que uma plataforma precisa. Os emuladores são
criados no Android Studio (Device Manager), e os simuladores instalados no Xcode
(Settings › Components).

Um emulador que acabou de iniciar pode mostrar sobre o app a caixa do próprio
Android «System UI isn't responding». Uma execução toca em **Wait** nela. Uma
caixa que diz que o app testado não responde é deixada como está: isso é um
achado.
