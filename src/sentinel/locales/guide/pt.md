## Comece aqui {#start-here}

Um **cartão** é um caso de teste: uma lista de passos que um navegador executa em
ordem. Um cartão passa quando cada passo fez o que devia.

Há três maneiras de criar um cartão. As três chegam à mesma coisa, uma lista de
passos que você pode ler, editar e executar.

| Maneira | O que você faz | Bom para |
|---|---|---|
| Escrever passos | Adiciona os passos um a um e diz em palavras simples o que cada um faz | Controle total |
| Descrever | Escreve o teste inteiro como um texto curto; o Claude descobre os passos | Uma primeira versão rápida |
| Gravar | Faz o fluxo você mesmo num navegador ou num dispositivo; cada clique ou toque vira um passo | Fluxos longos, sem IA |

Crie um cartão com **Novo cartão** ou **Gravar um fluxo** na página Cartões.

O Claude só é usado quando um passo é novo ou foi editado. Ele olha a página uma
vez, encontra o elemento a que o passo se refere e guarda isso no cartão. Depois
disso o cartão é reproduzido sem o Claude, então as execuções são rápidas e não
custam nada.

### Plataformas

A página Cartões tem uma seção por plataforma: **Web**, **API**, **Android** e
**iOS**. Os cartões Web testam páginas num navegador. Os cartões API chamam o
servidor por trás do app: veja **Cartões API** abaixo. Os cartões Android testam
um app num telefone ou num emulador, e os cartões iOS num simulador de iPhone:
veja **Cartões Android** e **Cartões iOS** abaixo. **Novo cartão** pergunta de
que plataforma é o novo cartão.

## Passos {#steps}

Cada passo tem um tipo. O tipo decide o que o passo pode fazer e se ele precisa
do Claude.

| Tipo | O que faz | Exemplo | Usa o Claude |
|---|---|---|---|
| Navegar | Abre um endereço | `open example.com/login` | Nunca |
| Ação | Clica, digita, escolhe, marca, pressiona uma tecla, espera | `click Sign in` | Uma vez |
| Verificação | Verifica algo na página | `the title contains Welcome` | Uma vez |
| Acessibilidade | Analisa a página em busca de problemas de acessibilidade | `page meets WCAG 2.2 AA` | Nunca |
| Extrair | Salva uma tabela, lista ou formulário num arquivo | `save every order to orders.csv` | Uma vez |
| Requisição | Chama a API de um servidor | `GET /api/orders` | Nunca |

Um passo é uma instrução. "Entrar como admin" são três passos: digitar o nome,
digitar a senha, clicar no botão.

Um passo que diz **Precisa compilar** é novo ou foi editado: pressione
**Compile & run** e o Claude o compila. Um passo que diz **Compilado** é
reproduzido como está.

Em **Detalhes** você pode dar a um passo o localizador dele, como opções. Um
passo assim nunca usa o Claude. Os cartões gravados são escritos dessa forma.

### Elementos salvos

Um localizador que muitos passos compartilham é guardado uma vez, com um nome.
**Localizadores › Elementos salvos** é a biblioteca: um elemento tem um
localizador para **Web**, **Android** e **iOS**, ou um **Comum** para cada
plataforma que não tem um próprio. Adicione um lá, ou com **Salvar como
elemento** num elemento escolhido no Inspector. Um passo o usa nas opções dele
como `element: its_name`, e nunca usa o Claude. Os mesmos passos rodam então em
cada plataforma, e quando o elemento muda na biblioteca todo passo que o nomeia
acompanha.

**Localizadores › Velocidade** mostra quanto tempo cada passo levou para
encontrar o elemento dele nas execuções passadas: o tempo habitual, o mais lento
e o localizador que o encontrou, o passo mais lento primeiro. O tempo inclui a
espera por uma página que ainda está carregando.

### Inspector

Para encontrar um localizador sem escrevê-lo, pressione **Inspector** na página
Cartões. Escolha **Um navegador**, digite um endereço e pressione **Abrir**: a
página aparece como uma imagem. Pressione um elemento nela para ver o que ele é
e os localizadores que encontram ele e nada mais. Pressionar uma parte de um
botão, de um link ou de um campo escolhe esse controle, que é o que tem o test
id. **Adicionar a um cartão** faz dele um passo (um clique, um texto digitado ou
uma verificação) num cartão que você escolhe ou num novo que abre a página
primeiro.
**Clicar na página**, as setas e a digitação navegam pelo site a partir da
imagem; **Sessão do navegador** abre a página com um perfil salvo, já com login.
**Cronometrar** testa cada localizador do elemento escolhido e mostra quanto
tempo a busca levou.
A mesma página olha a tela de um dispositivo Android ou de um simulador iOS.
**Fazer uma captura de tela** e **Começar a gravar** guardam a página ou a
tela na biblioteca de Capturas; um iPhone de verdade só é capturado assim.

### Ações no próprio navegador

Algumas ações não são sobre um elemento: recarregar a página, uma recarga
forçada (sem o cache do navegador), limpar os cookies, mudar a conexão com a
internet, rolar até o início ou o fim da página. Adicione um passo Ação, abra os
**Detalhes** dele e escolha uma em **Ação pronta**. Elas nunca usam o Claude.

### Cartões API

Um cartão API chama o servidor por trás do app e verifica o que ele responde.
Nenhum navegador é aberto e o Claude nunca é usado. Escolha **API** na página
Cartões e pressione **Novo cartão**; dê a ele o endereço da API, para que um
passo possa indicar um caminho.

- **Um passo Requisição** envia uma requisição. Escreva o método e o endereço
  como texto do passo, como `POST /api/login`. Em **Detalhes** estão os
  cabeçalhos, o corpo, o status que a resposta deve ter (vazio: qualquer status
  abaixo de 400 passa) e o que guardar da resposta.
- **Os parâmetros de consulta** vão em *Valores de consulta*, um por linha, como
  `genre = Jazz`. Eles são adicionados ao endereço depois do ponto de
  interrogação.
- **Um passo Verificação** verifica a resposta da requisição anterior: o status
  dela, um cabeçalho, o corpo ou um campo dele, a forma, o tempo que levou ou o
  tamanho. Um campo é indicado pela posição dele, como `user.name`,
  `items[0].id`, `items.length` (quantos itens) ou `title.length` (quantos
  caracteres).
- **O schema de uma resposta.** Escolha *Schema (JSON Schema)* e cole um JSON
  Schema: ele diz quais campos devem existir e de que tipo. Uma execução indica
  cada lugar em que a resposta difere dele.
- **Um conjunto de dados.** Um cartão API tem linhas de dados como qualquer outro
  cartão. Use `{{column}}` num endereço, num valor de consulta, num corpo ou num
  valor esperado, e o cartão roda uma vez por linha.
- **Guardar um valor.** Em *Guardar da resposta*, escreva um nome e a posição do
  valor dele, como `token = body.token`. Todo passo seguinte o usa como
  `{{token}}`. Uma posição é `status`, `time`, `url`, `header.<name>`,
  `cookie.<name>`, `body` ou `body.<field>`.

A página da execução mostra cada requisição com a resposta dela. Os segredos do
cartão, um valor guardado com nome de segredo (como `token`) e cabeçalhos como
`Authorization` aparecem como pontos.

**A API e o navegador num só cartão.** Adicione um passo Requisição a um cartão
web: ele roda na API. Para usar o que ele guardou nas páginas, adicione um passo
Ação e escolha uma destas em **Ação pronta**, depois coloque seu próprio nome e
valor nas opções dele:

| Ação | Opções |
|---|---|
| Dar um cookie ao site | `verb: set_cookie`, `value: session={{token}}` |
| Colocar uma entrada no armazenamento do site | `verb: set_storage` (ou `set_session_storage`), `value: token={{token}}` |
| Enviar um cabeçalho com cada requisição do navegador | `verb: set_header`, `value: Authorization=Bearer {{token}}` |

Um passo Verificação num cartão web tem um interruptor, **Verificar a resposta
da requisição anterior, não a página**. Num cartão API, um passo no navegador
diz isso em **Roda em**. As configurações de um cartão API não têm nada sobre um
navegador, até que um dos passos dele rode em um.

Seis cartões de exemplo mostram tudo isso. Os nomes deles começam com
**Example: Record shop API**: o login e um pedido, o schema da resposta, o tempo
e o tamanho da resposta, parâmetros de consulta, um conjunto de dados, e a API
junto com a web.

### Testes de carga

Um cartão API pode ser executado por muitos usuários virtuais ao mesmo tempo,
para ver com que rapidez o servidor dele responde sob carga e onde ele rompe.
Pressione **Configurar** em **Teste de carga**, no fim da página do cartão, e
depois **Executar carga**.

- **A forma** diz como os usuários chegam e saem: mantidos no que você espera
  (*Carga*), um usuário para ver se funciona (*Smoke*), além do habitual
  (*Estresse*), uma rajada repentina (*Spike*), por horas (*Resistência*), cada
  vez mais até algo romper (*Ponto de ruptura*), ou fases suas
  (*Personalizado*). O gráfico mostra a execução antes de ela começar.
- **Os limites** decidem se a execução passa: o tempo abaixo do qual 95% das
  requisições devem ficar, a parcela que pode falhar ou as requisições por
  segundo que devem ser alcançadas. Escolha uma requisição em **Limites de**
  para dar a ela os seus próprios.
- **Durante a execução**, a página mostra os usuários, a taxa, os tempos e as
  falhas. **Parar** encerra a execução e guarda o relatório dela. Só uma
  execução de carga roda por vez.
- **O relatório** tem os tempos ao longo da execução, cada requisição em
  separado e o que deu errado. Os últimos são listados abaixo das configurações.
- **Desempenho**, no menu, lista todas as execuções de carga. Escolha ali um
  cartão para ver como os tempos, as falhas e a taxa dele mudaram de uma
  execução para outra. Num relatório, **Definir como referência** marca a
  execução com a qual as próximas são comparadas, e **Comparar com** coloca
  outra execução ao lado dela.

Uma execução de carga lê as variáveis do ambiente escolhido na barra superior.
Ela pergunta antes quando ele se chama `Production`, `prod` ou `live`: um teste
de carga deixa um serviço lento para quem o está usando. A mesma execução a
partir de um terminal ou em CI é `uv run sentinel load my-card`.

### Cartões Android

Um cartão Android testa um app num telefone, num tablet ou num emulador. Você o
escreve como um cartão web: passos Ação e Verificação em palavras simples, que o
Claude compila uma vez a partir da tela, ou com um localizador seu em
**Detalhes**.

**Antes da primeira execução** (cada passo da instalação está em **Preparar um
Mac para Android e iOS**):

1. Instale o Appium e o driver Android dele: `npm install -g appium`, depois
   `appium driver install uiautomator2`.
2. Inicie um emulador (Android Studio › Device Manager), ou conecte um telefone
   com a depuração USB ativada. `adb devices` deve listá-lo.

Uma execução inicia o Appium sozinha quando ele não está rodando.
**Configurações › Telefones, tablets e emuladores** tem o endereço dele e o
dispositivo a usar.

**O app do cartão.** Escolha **Android** na página Cartões, pressione **Novo
cartão** e informe o nome do pacote do app, como `com.example.shop`. Em
**Configurações do cartão** você também pode indicar um arquivo `.apk` para
instalar antes, e mandar apagar os dados do app antes de cada execução. A
execução abre o app antes do primeiro passo.

**O que é igual.** Clicar (um toque), digitar, limpar, marcar, escolher,
esperar, e as verificações: visível, habilitado, marcado, texto, contagem,
valor. Verificações flexíveis, linhas de dados, segredos e passos que podem não
ter nada a fazer funcionam como numa página.

**O que um app acrescenta.** Em **Ação pronta**: pressionar a tecla Voltar,
deslizar para cima ou para baixo. Um passo Navegar que diz `open the app` abre o
app do zero. Um elemento mais abaixo numa lista longa é alcançado rolando
sozinho.

**Como um elemento é encontrado.** Pelo id dele (`test_id`), pela descrição para
leitores de tela (`label`), pelo que ele é e diz (`role`), pelo texto, pela dica
de um campo vazio (`placeholder`) ou por um XPath. O CSS não encontra nada num
app.

**Com a API.** Adicione um passo Requisição a um cartão Android: ele roda na
API, e o que ele guarda pode ser usado nos passos do app como `{{name}}`.

Análises de acessibilidade, verificações de localização, passos Extrair e
cartões livres são só para cartões web. **Example: Record shop app (Android)**
instala o app de demonstração que vem com o Sentinel e roda nele.

### Cartões iOS

Um cartão iOS testa um app num simulador de iPhone. Ele é escrito e executado
como um cartão Android.

**Antes da primeira execução:** um Mac com Xcode; o Appium com o driver iOS dele
(`appium driver install xcuitest`); e um simulador rodando (Xcode ›
Open Developer Tool › Simulator). A primeira execução num simulador leva alguns
minutos, enquanto o Appium constrói o auxiliar que o controla.

**O app do cartão** é indicado pelo bundle id. Em **Configurações do cartão**
você pode indicar uma pasta `.app` (ou um `.zip` dela) para instalar antes.

**O que muda.** Um iPhone não tem tecla Voltar: *Pressionar a tecla Voltar* toca
o botão voltar da tela. Um elemento é encontrado pelo identificador de
acessibilidade (`test_id`), pelo rótulo de acessibilidade (`label`), pelo que
ele é e diz (`role`), pelo texto, pelo placeholder de um campo ou por um XPath.

**Example: Record shop app (iOS)** instala o app de demonstração no simulador
que está rodando e executa os mesmos passos do exemplo Android.

### Dispositivos

A página **Dispositivos** lista cada emulador Android e simulador iOS deste
computador, e os telefones Android conectados, os que estão rodando primeiro.

Android e iOS têm cada um a sua aba, e a página abre a que estava aberta por
último.

- **Iniciar** liga um dispositivo. A seta ao lado o inicia sem a janela dele.
  **Parar** o desliga.
  Até desligar, ele aparece como **Parando**.
- **Usar para execuções** faz as execuções daquela plataforma usarem o
  dispositivo. Uma execução inicia o dispositivo que indica quando ele está
  desligado, e o deixa rodando.
- Sem nenhum dispositivo escolhido, uma execução usa o que está rodando.

**Distribuição de testes**, no menu, executa cartões nos dispositivos e
navegadores que você escolher, ao mesmo tempo. **Sequencial** executa cada
cartão em cada um, um depois do outro; **Paralelo** executa cada cartão em
cada um, todos de uma vez; **Distribuído** reparte os cartões entre eles, para
que cada cartão rode uma vez e a execução termine antes. **Mostrar o plano**
diz qual dispositivo executaria qual cartão. Só rodam os cartões das
plataformas escolhidas; escolha **API** para os cartões de API. A página de um
cartão faz o mesmo para esse cartão: a seta ao lado de **Executar** oferece
**Em vários dispositivos ou navegadores…**.

Pela linha de comando: `sentinel devices`, `sentinel devices start <name>` e
`sentinel devices stop <name>`.

**O log de um dispositivo.** O botão de log na linha de um dispositivo rodando
mostra o que o dispositivo e os apps dele escrevem, ao vivo: filtre por app,
pela gravidade da linha e por palavras, pause e salve num arquivo o que está
sendo mostrado. Uma execução num dispositivo guarda o log do app dela, e a
página da execução leva até ele.

**O log de rede.** **Log de rede** na página Dispositivos mostra o que um
dispositivo pede à internet e o que volta, lido por um proxy neste computador.
Precisa do mitmproxy: `uv add "shirdal-sentinel[network]"` ou
`brew install mitmproxy`. **Ler a rede dele** aponta um dispositivo Android para
o proxy, e **Confiar no certificado** permite ler as requisições seguras: na
hora num simulador iOS e num emulador sem Play Store, à mão em qualquer outro
dispositivo Android, onde a página lista o que tocar. O Chrome só lê um
certificado instalado à mão: o menu ao lado do botão o instala dessa forma em
qualquer dispositivo Android. As requisições de um app que não confia no
certificado aparecem como "não lidas". Filtre por servidor,
método, resposta e palavras; pressione uma linha para ver a troca inteira;
**Salvar** entrega um arquivo HAR. Parar o proxy libera todos os dispositivos.
Um simulador iOS usa a configuração de proxy do próprio Mac, que o Sentinel não
muda, e um iPhone é configurado à mão: **Como ler** lista os passos. Num
terminal: `sentinel network <device>`. Uma execução num dispositivo Android
guarda o log de rede dela quando **Configurações › Evidências** diz isso.

**Dados do app.** O botão de dados na linha de um dispositivo rodando mostra o
que um app guarda nele. Escolha o app: primeiro vêm os bancos de dados dele,
depois as preferências, depois os outros arquivos. Um banco de dados mostra as
tabelas; pressione uma, ou escreva uma consulta em SQL e pressione **Executar**
(Ctrl+Enter). **Continuar olhando** copia o arquivo de novo a cada cinco
segundos e roda a mesma consulta, para você ver o que o app escreve enquanto o
usa. Só uma cópia é lida, e uma consulta que mudaria o banco de dados é
recusada. Qualquer app pode ser lido num emulador Android sem Play Store e num
simulador iOS; em qualquer outro dispositivo Android, os apps compilados para
depuração. Num terminal: `sentinel appdata --app <id>`.

**Inspector.** O botão Inspector na linha de um dispositivo rodando mostra a
tela dele como uma imagem. Pressione um elemento: a página mostra o que o
dispositivo diz sobre ele, e os localizadores que encontram ele e nada mais, na
ordem em que um cartão os tenta. **Adicionar a um cartão** faz dele um passo (um
toque, um texto digitado ou uma verificação) que nunca usa o Claude; o botão de
copiar copia um localizador para as opções de um passo. **Tocar na tela**, as
setas, e Voltar, Início e Enter navegam pelo app a partir da página. Um cartão
que roda no dispositivo assume o controle dele: pressione **Olhar de novo**
depois. A mesma página olha uma página num navegador: veja **Inspector** em
**Passos**.

**Os dispositivos reais** aparecem primeiro, com a forma como cada um é
alcançado e o que ainda falta para ele.

- **Um telefone Android por cabo:** ative a depuração USB, conecte-o e diga sim
  no telefone quando ele perguntar sobre este computador.
- **Um telefone Android pela rede:** abra **Conectar um telefone Android pela
  rede**. Ative a depuração por Wi-Fi no telefone, pareie com o endereço e os
  seis dígitos que o telefone mostra, depois conecte ao endereço no topo daquela
  tela. Um telefone no cabo também pode passar para o Wi-Fi com **Usar por
  Wi-Fi**.
- **Um iPhone real** aparece assim que é conectado e confia neste computador.
  Para executar um cartão nele, ative o modo desenvolvedor no telefone e informe
  sua equipe de desenvolvedor da Apple em **Configurações › Telefones, tablets e
  emuladores**.

### Esperas

| Tipo | O que é | Onde |
|---|---|---|
| Espera implícita | Quanto tempo cada passo espera pelo elemento dele, e cada verificação espera até valer | Configurações, ou um tempo próprio do cartão em Configurações do cartão |
| Espera explícita | Um tempo só para um passo, mais longo ou mais curto | Os Detalhes do passo |
| Esperar até | Uma ação que espera um elemento ficar visível, oculto, habilitado ou desabilitado | Escreva como um passo: `wait until the spinner is gone` |
| Espera fixa | Uma pausa de tantos segundos | Uma ação pronta. Use por último: ou é curta demais ou desperdiça tempo |

Uma verificação já espera até valer, então "esperar até a página dizer Salvo" é
simplesmente um passo Verificação.

### Verificações rígidas e flexíveis

Um passo Verificação ou Acessibilidade é uma verificação. Quando uma verificação
falha, a execução pode fazer duas coisas:

| Tipo | Quando falha | Use para |
|---|---|---|
| Verificação rígida (o padrão) | Os passos seguintes são pulados | Algo de que o resto depende: a página certa abriu, o login funcionou |
| Verificação flexível | A falha é registrada e a execução continua | Coisas que podem estar erradas por si só: um rótulo, um título, um preço |

O cartão falha de qualquer jeito. A diferença é quanto uma execução lhe diz: com
verificações flexíveis você vê todos os textos errados de uma vez, não só o
primeiro.

Torne uma verificação flexível nos **Detalhes** dela. Só uma verificação pode ser
flexível: quando uma Ação falha, a página não está onde o passo seguinte espera.
Uma verificação que não pôde rodar de jeito nenhum, por exemplo porque nunca foi
compilada, para a execução mesmo quando é flexível.

## Gravar um fluxo {#record-a-flow}

A gravação transforma o que você faz num navegador em um cartão.

1. Na página Cartões pressione **Gravar um fluxo**.
2. Dê ao cartão um nome e o endereço de partida. Escolha um perfil salvo se o
   site exige que você esteja logado.
3. Abre-se uma janela do navegador, com a janela do gravador ao lado. Faça o
   fluxo.
4. Para verificar algo, use a pequena barra de ferramentas no topo da página: ela
   pode verificar que um elemento está visível, que texto ele mostra ou que valor
   ele tem. Escolha a ferramenta e depois clique no elemento.
5. Feche a janela do navegador. O novo cartão abre aqui com um passo por ação.

O que você deve saber:

- **Nenhuma IA é usada.** Cada passo gravado leva o próprio localizador, então o
  cartão roda na hora com **Executar**.
- **O texto digitado é salvo como você digitou.** Uma senha digitada num campo
  chamado "password" não é salva: o passo recebe `{{password}}`, e o cartão um
  segredo com esse nome. Defina a variável dele antes de executar o cartão: veja
  **Segredos** abaixo.
- **Uma aba só.** O que você faz numa segunda aba ou janela fica de fora, e a
  descrição do cartão diz isso.
- **Leia os passos uma vez.** Um localizador gravado é o que o gravador viu. Se
  um passo indica algo que muda, como uma linha com a data de hoje, edite esse
  passo ou deixe o Claude compilá-lo no lugar.

Pela linha de comando: `uv run sentinel record "My flow" --url example.com`.

**Num app.** Um fluxo num app Android ou iOS é gravado no Inspector. Abra o app
no dispositivo, abra o Inspector dele e pressione **Gravar um fluxo**: o app é
aberto do zero, e cada toque na imagem, texto digitado, deslize e tecla vira um
passo, mostrado ao lado da imagem. Escolha um elemento e pressione **Adicionar à
gravação** para uma verificação. **Parar e salvar** faz deles um novo cartão. Só
é registrado o que você faz pela página, não o que faz no próprio dispositivo.

## Linhas de dados {#data-rows}

Escreva um nome entre chaves duplas num passo, como `search for {{product}}`, e
uma tabela aparece no cartão. O cartão então roda uma vez por linha, com o valor
daquela linha no lugar do nome.

- Uma linha que falha não para as linhas seguintes.
- **Executar as linhas que falharam da última vez** repete só essas linhas.
- Um passo cujo valor está vazio numa linha fica de fora naquela linha.
- Uma verificação marcada com `skip_rest: true` pula o resto de uma linha quando
  vale. Use para "isso já está feito", para que a linha seja pulada e não
  falhe.

## Segredos {#secrets}

O que muda de um ambiente para outro não é escrito num cartão: o endereço do app,
uma conta, uma senha. O cartão só o nomeia, e o valor é lido quando o cartão
roda.

1. Abra **Configurações do cartão** e encontre **Segredos e variáveis**.
2. Dê a ele um nome, como `password`, e diga qual variável o guarda, como
   `SHOP_PASSWORD`. Deixe a variável vazia e ela recebe o nome do cartão.
3. Ative **Segredo** para uma senha ou uma chave: as execuções passam a mostrar
   pontos no lugar dele. Começa desativado, e se ativa sozinho para um nome como
   `password`.
4. Use o nome num passo: `type {{password}} into Password`.

### Um cartão, vários ambientes

O mesmo cartão roda contra qualquer ambiente. A barra superior mostra o ambiente
em uso; escolha outro ali e a próxima execução lê os valores dele. Na linha de
comando é `uv run sentinel run --env UAT`.

Um valor é procurado nestes lugares, e vence o primeiro que o tem:

| Ordem | Onde | Bom para |
|---|---|---|
| 1 | O shell: `UAT__SHOP_URL`, depois `SHOP_URL` | CI, e uma execução com outro valor |
| 2 | O arquivo `.env` com o prefixo do ambiente: `UAT__SHOP_URL=...` | Valores por ambiente, guardados num arquivo |
| 3 | **Dados de teste**, aba **Variáveis**, o ambiente em uso: o seu valor, depois o permanente | Valores guardados neste web app |
| 4 | O arquivo `.env` sem prefixo: `SHOP_URL=...` | O que é igual em todos os ambientes |

O prefixo é o nome do ambiente em maiúsculas, com `_` para tudo o que não é
letra nem dígito, e dois `_` depois: `UAT__`, `PRE_PROD__`. A lista em
**Segredos e variáveis** diz para cada nome onde o valor dele foi encontrado.
Cada execução registra o ambiente dela, e a página da execução o mostra.

O que acontece com o valor:

- Ele é colocado no passo só no momento em que o passo é executado. Não é salvo
  no cartão nem enviado ao Claude.
- Os resultados, o terminal e o histórico de execuções mostram `••••••` no lugar
  dele.
- Um cartão cujo segredo não tem valor não começa. A execução diz qual variável
  está faltando. A lista **Segredos** mostra **Definida** ou **Não definida** para
  cada um, e onde o valor foi encontrado.
- Capturas de tela e vídeos mostram o que a página mostra. Um campo de senha
  mostra pontos, mas um segredo digitado num campo comum pode ser lido neles.

Se um cartão guardava antes uma senha nas linhas de dados, adicione o segredo e
pressione **Remover a coluna de dados**. `sentinel check` aponta um cartão que
ainda tem os dois.

### Variáveis por ambiente

**Dados de teste › Variáveis** guarda os valores de que seus cartões precisam, um
conjunto por ambiente.

- **Ambientes.** Escolha um da lista ou digite um nome seu. Cada nome da lista é
  um ambiente próprio: Staging não é Pre-prod, e UAT não é Validation. A lista é
  uma configuração: **Configurações › Ambientes** a guarda, um nome por linha, e
  começa com uma lista padrão de 21. Troque pelos ambientes do seu projeto.
- **O ambiente padrão** é o que as execuções leem. **Usar como padrão** o muda.
  Uma execução pode ler outro: `uv run sentinel run --env UAT`, ou defina
  `SENTINEL_ENV=UAT`.
- **Variáveis.** Cada uma tem um nome, um valor e um interruptor **Segredo**. Um
  segredo é salvo criptografado, nunca mais é mostrado e fica oculto nas
  execuções. Desative para um valor que pode ser visto, como um endereço: as
  execuções passam a mostrá-lo.
- **Pessoal ou permanente.** Uma variável é salva só neste computador, até você
  ativar **Permanente**. Uma variável permanente é salva em
  `cards/variables.yaml`, que você coloca no commit, então todos que têm o
  projeto a têm. Use para o que a equipe toda precisa e pode ver, como o endereço
  de cada ambiente. Um segredo nunca pode ser permanente. O seu valor com o mesmo
  nome é usado no seu computador no lugar do permanente.
- **Importar e exportar.** **Importar CSV** recebe um arquivo com as colunas
  `environment`, `name`, `value`, `secret` e `permanent`; **Arquivo de exemplo**
  baixa um para começar. **Exportar CSV** escreve todos os ambientes num arquivo
  assim. Os valores dos segredos ficam de fora a não ser que você escolha **Com
  os valores secretos**; esse arquivo os contém em texto puro, então entregue-o
  de forma segura e apague-o.
- **Onde as variáveis pessoais são salvas.** Em `.sentinel/variables.json`, só
  neste computador.
  A chave que abre os segredos fica em `~/.sentinel/keys/`, fora do projeto,
  então uma cópia da pasta do projeto não a leva junto. Sem a chave um segredo
  não pode ser lido e precisa ser salvo de novo. `SENTINEL_KEY` pode guardar a
  chave no lugar do arquivo.

## Acessibilidade {#accessibility}

O Sentinel verifica a acessibilidade com o axe-core, um motor de regras que roda
dentro da página. Não precisa de IA.

### Os três níveis

As regras vêm da WCAG, a norma para páginas web acessíveis. A WCAG tem três
níveis. Cada nível inclui os de baixo.

| Nível | O que significa | Exemplos do que pede |
|---|---|---|
| A | O mínimo. Sem ele algumas pessoas não conseguem usar a página de jeito nenhum | Imagens têm uma alternativa em texto; tudo funciona com o teclado; campos de formulário têm um rótulo |
| AA | O que a maioria das leis e contratos pede. O objetivo habitual | O texto tem contraste suficiente (4,5 para 1); o foco é visível; a página funciona com zoom de 200% |
| AAA | O nível mais rigoroso. Raramente exigido para um site inteiro | Contraste maior (7 para 1); o propósito de um link fica claro pelo próprio texto |

A WCAG também tem versões: 2.0, 2.1 e 2.2. Uma versão mais nova mantém as regras
antigas e acrescenta algumas. Então "WCAG 2.1 AA" significa todas as regras A e
AA da 2.0 e da 2.1.

Se você não sabe qual escolher, use **WCAG 2.1 AA** ou **WCAG 2.2 AA**.

### Duas maneiras de verificar

**1. Um passo Acessibilidade.** Adicione-o onde a página deve ser analisada, por
exemplo logo depois que o formulário de pagamento abriu. Escolha a norma e o
nível nos **Detalhes** do passo, ou diga no texto do passo:
`page meets WCAG 2.2 AAA`. Você também pode limitar a análise a uma parte da
página com uma opção `scope`.

**2. Enquanto o cartão roda.** Abra **Configurações do cartão** e ative
**Verificar a acessibilidade enquanto o cartão roda**. Cada execução então
também analisa as páginas que o cartão visita, sem passos extras. Você escolhe:

- **Norma e nível**: A, AA ou AAA da WCAG 2.0, 2.1 ou 2.2.
- **O cartão falha em**: qualquer problema, ou só problemas de certa gravidade,
  ou nunca (os problemas são então só relatados).
- **Verificar**: cada página ou tela nova, ou depois de cada passo que age. Uma
  página conta como nova quando o endereço, o título ou os cabeçalhos dela
  mudaram, então as telas de um app que mantém um só endereço também são
  encontradas. A segunda opção também encontra problemas em diálogos e menus, e
  demora mais.

Um problema encontrado assim faz o cartão falhar, mas os passos dele continuam
até o fim. Cada problema é relatado uma vez por execução, mesmo quando a página é
visitada de novo para cada linha de dados. No relatório essas análises são
marcadas com um sinal de mais.

Para analisar com qualquer cartão sem mudá-lo, pela linha de comando:
`uv run sentinel run my-card --accessibility wcag22aa`.

### Examinar uma página

Para verificar uma página sem escrever um cartão, abra **Acessibilidade** em
**Verificações** no menu. Digite o endereço da página, escolha uma
**Sessão do navegador** e uma **Norma e nível** e pressione
**Verificar a página**. Um perfil salvo alcança uma página atrás de um login.
Os problemas aparecem como no relatório de uma execução, e
**Manter como cartão** salva a verificação como um cartão, para executá-la de
novo ou na CI.

### Gravidade

Todo problema tem uma gravidade: menor, moderada, séria ou crítica. O nível diz
quais regras são verificadas; a gravidade diz quão ruim é uma regra quebrada.
"Falha em: séria ou pior" ainda relata problemas menores, mas não falha por
eles.

### O que uma análise não pode dizer

- **Uma análise aprovada não é um certificado.** Uma ferramenta pode encontrar
  um rótulo faltando ou contraste baixo. Ela não pode julgar se o texto de uma
  imagem é uma boa descrição, se a ordem das coisas faz sentido ou se um vídeo
  tem legendas. Isso precisa de uma pessoa.
- **A maioria das regras é de nível A.** O analisador que vem com o Sentinel tem
  cerca de 60 regras para o nível A, 7 para AA e 3 para AAA. Então uma análise
  AAA verifica só uma pequena parte do que o AAA pede.
- **Só o que está na tela é analisado.** Um diálogo fechado ou um menu que não
  está aberto não é verificado. Abra-o antes com um passo.

## Localização {#localization}

Um cartão pode rodar uma vez por idioma, com cada página verificada em cada um.
Como as análises de acessibilidade, não precisa de passos próprios nem de IA.

### Como configurar

Abra **Configurações do cartão** e ative **Verificar a localização**. Depois
informe:

- **Idiomas.** Adicione cada um da lista. Um idioma tem duas partes:

  | Parte | Exemplo | Para que serve |
  |---|---|---|
  | Código | `de-DE` | Como os navegadores conhecem o idioma. Vira o idioma do próprio navegador naquela execução e diz como datas e números devem aparecer |
  | Valor no app | `de_DE` | O que o próprio app em teste escreve para aquele idioma. É o que vai na configuração de idioma do app |

  **Formato do valor** escreve o valor de cada idioma de um jeito só: `de_DE`,
  `de` ou `de-DE`. Um único valor diferente, como `no_NO`, pode ser corrigido na
  caixa dele. Um idioma que não está na lista pode ser adicionado digitando o
  código dele.

  O **primeiro idioma é a referência**: os outros são comparados com ele, então
  coloque primeiro o idioma em que o app foi escrito. A seta move um idioma para
  cima.

  Um passo pode usar o código como `{{language}}` e o valor como
  `{{language_key}}`, por exemplo para escolher o idioma num menu.

- **Onde o app guarda o idioma dele**, e com qual nome:

  | Onde | Nome de exemplo | Observação |
  |---|---|---|
  | Armazenamento do navegador | `i18nextLng` | Marque "salvo entre aspas" se o valor aparece com aspas nas ferramentas de desenvolvedor do navegador |
  | Um cookie | `django_language` | Enviado já com a primeira requisição, então um site que escolhe o idioma no servidor o vê |
  | Um parâmetro no endereço | `lang` | Adicionado ao endereço de cada passo Navegar |
  | Nada mais | | O app segue o idioma do navegador |

  Para descobrir qual um app usa, mude o idioma dele à mão e olhe nas ferramentas
  de desenvolvedor do navegador, em Application: Local storage e Cookies.

- **Textos que não precisam de tradução**, um por linha: nomes de marcas e de
  produtos.

Cada idioma roda num navegador novo, então nada do idioma anterior fica, como um
login.

### Verificar uma página

Para verificar uma página sem escrever um cartão, abra **Localização** em
**Verificações** no menu. Digite o endereço da página, escolha o
**Idioma principal**, aquele em que a página foi escrita, e um ou mais
**Idiomas de destino**, e diga **Onde o app guarda o idioma dele** como acima.
**Verificar a página** abre a página em cada idioma, cada vez em um navegador
novo, e lista os problemas idioma por idioma. **Manter como cartão** salva a
verificação como um cartão.

### Os três níveis

| Nível | O que é relatado |
|---|---|
| Não traduzido | Um texto que se lê igual ao do primeiro idioma. Uma chave de tradução mostrada no lugar de um texto, como `order.state.label` |
| Conteúdo | Um placeholder que não foi preenchido, como `{{name}}`. Caracteres quebrados. HTML mostrado como texto. Um botão, rótulo ou título cortado. Uma página que declara outro idioma que não o dela |
| Formato | Uma data, uma hora ou um número que não está escrito do jeito do idioma: `03/07/2026` ou `1,234.50` numa página alemã, `2:05 PM` onde se usa o relógio de 24 horas |

Você escolhe quais níveis são verificados, e se um problema faz o cartão falhar
ou só é relatado. Cada problema é relatado uma vez por idioma. No relatório
essas verificações são marcadas com um sinal de mais, sob um título para cada
idioma.

Como um idioma escreve datas e números vem dos dados de idioma do próprio
navegador, não de uma lista no Sentinel.

### Passos que comparam o texto

Uma verificação como "a página diz Sign in to your account" tem o texto esperado
escrito no primeiro idioma. Nos outros idiomas ela falharia, porque a página
então diz outra coisa. Então, em outro idioma:

- **Uma verificação de texto só pede que haja algum texto.** Isso vale para
  verificações do texto de um elemento, de cada texto numa lista e do título da
  página. O passo passa e diz o que leu: `In de-DE this reads "Melden Sie
  sich bei Ihrem Konto an"`. Se esse texto foi traduzido é o que a verificação
  de localização relata.
- **Todo o resto é comparado como sempre:** valores de campos, contagens,
  atributos, endereços, se algo está visível ou habilitado, códigos e números, e
  qualquer texto esperado que venha de uma linha de dados.
- **Para comparar o texto também**, dê ao passo o texto de um idioma em
  `expected_in` nas opções dele. `de` vale para todo alemão, `de-CH` só para o
  alemão suíço:

  ```yaml
  check: text
  expected: Sign in to your account
  expected_in:
    de: Melden Sie sich bei Ihrem Konto an
    es: Inicia sesión en tu cuenta
  ```

Torne essas verificações de texto **flexíveis**, para que um texto errado num
idioma não pule as verificações seguintes.

Um passo que **encontra** o elemento dele pelo texto, como "o botão chamado
Login", não consegue encontrá-lo em outro idioma. Dê a esses passos um
localizador que não dependa do idioma, como um test id.

### O que uma verificação não pode dizer

- **Se uma tradução é boa.** Ela encontra texto que não foi traduzido e texto
  quebrado. Não consegue distinguir uma tradução errada ou desajeitada de uma
  certa: isso precisa de uma pessoa que leia o idioma.
- **Palavras que estão certas em ficar.** "Email" ou "Status" podem ser iguais
  em dois idiomas e então são relatadas como não traduzidas. Adicione essas
  palavras aos textos que não precisam de tradução.
- **Dados.** O texto nas células de uma tabela conta como dado, como um nome, e
  não é relatado como não traduzido. Datas e números nele ainda são verificados.
- **Números que podem ser lidos de dois jeitos.** `1.234` é mil em alemão e uma
  fração em inglês, então é deixado de lado.
- **Só o que está na tela.** Um diálogo ou menu fechado não é verificado.

Experimente no cartão **Example: Localization demo**: a página alemã dele tem um
defeito de cada tipo.

## Executar um cartão {#running-a-card}

- **Executar** reproduz os passos compilados. Nunca usa o Claude.
- **Compile & run** deixa o Claude compilar os passos novos ou editados, depois
  executa o cartão.
- **Pausar** espera antes do próximo passo e mantém o navegador aberto.
  **Parar** termina a execução depois do passo atual e guarda o relatório dela.
- O menu ao lado dos botões pode deixar o Claude consertar localizadores
  quebrados, começar numa linha escolhida ou repetir as linhas que falharam.

Quando uma página mudou e o elemento de um passo é encontrado por um localizador
reserva, a execução ainda passa e os localizadores corrigidos esperam sua
aprovação na página Localizadores.

## Resultados {#results}

- **Execuções** lista todas as execuções. Abra uma para ver cada passo, a
  mensagem dele, uma captura de tela de uma falha e, se ativado, um vídeo do
  navegador ou da tela do dispositivo.
- **Logs.** Uma execução pode guardar o log de rede do navegador dela (um
  arquivo HAR), o que as páginas dela escreveram no console, o log de rede de um
  dispositivo Android e o log do app. Ative-os em **Configurações ›
  Evidências**, ou escolha para uma execução com **Guardar** ao lado dos botões
  de execução de um cartão. Eles ficam ligados à página da execução, com os
  segredos do cartão escritos como pontos.
- **Painel** mostra as taxas de aprovação, os cartões lentos ou instáveis, os
  passos que mais falham e as regras de acessibilidade mais quebradas.
- Os arquivos salvos por passos Extrair ficam ligados ao passo que os salvou.

## Capturas de tela {#screen-captures}

**Capturas**, em **Resultados** no menu, faz capturas de tela e gravações da
tela e as guarda em uma biblioteca.

- **Tela** captura a tela inteira, uma janela ou uma aba: o navegador pergunta
  qual. Funciona quando o Sentinel está aberto em `http://127.0.0.1` ou
  `http://localhost`. **Gravar também o som** inclui o som da aba ou do
  computador.
- **Página web** abre um endereço em uma janela de navegador própria, o
  navegador em que um card roda. Use a página lá e depois faça uma captura de
  tela ou grave.
- **Android** e **Simulador iOS** capturam um dispositivo ligado: inicie-o
  primeiro na página Dispositivos. Um iPhone de verdade é capturado no
  Inspector.
- Uma captura se chama `image` ou `video`, a hora até o segundo e depois o
  dispositivo e seu sistema, o navegador e sua versão, ou o sistema do
  computador para a tela: `image-2026-12-06_15-30-45-Pixel-9-Android-16.png`.
- **Biblioteca** mostra cada captura, a mais recente primeiro, para abrir,
  baixar ou excluir.
- **Editar**, em uma imagem da biblioteca, desenha nela setas, caixas,
  círculos, traços de caneta, marca-texto, notas, passos numerados e ícones, e
  caixas pretas sobre dados privados. **Salvar** guarda uma imagem nova com
  `-edited` no nome; a original fica como estava, e as formas podem ser
  movidas de novo depois.
- **Cortar**, em um vídeo da biblioteca, encurta o começo e o fim e tira
  partes dele, com ou sem som. **Salvar** guarda um vídeo novo com `-edited`
  no nome; o original fica como estava.
- Um atalho de teclado faz uma captura de tela a partir de qualquer página do
  Sentinel: defina-o em **Configurações › Capturas de tela**, pressione-o e
  depois arraste sobre a área que quer manter, ou pressione `Enter` para manter
  a imagem inteira.
- **Configurações › Capturas de tela** escolhe a pasta, `.sentinel/captures`
  no início, e os formatos: PNG, JPEG ou WebP para imagens, e MP4, WebM ou GIF
  para vídeos.

## Navegadores, dispositivos e sessões {#browsers-devices-and-sessions}

**Navegador.** Chrome, Edge, Firefox, Chromium e o motor do Safari (WebKit). O
navegador do projeto é escolhido na página Configurações; um cartão pode ter o
seu nas Configurações do cartão. Chrome e Edge são os instalados no seu
computador, na versão instalada. As versões Beta, Dev e Canary deles também
podem ser escolhidas quando instaladas. A página Sistema mostra cada versão, sob
**Web** na Verificação de saúde das plataformas dela.

**Dispositivo.** Três tamanhos de desktop, 41 telefones e 6 tablets. Um telefone
ou tablet também recebe o user agent, a densidade de pixels e a entrada por
toque dele. De novo, por projeto nas Configurações ou por cartão.

**Conexão.** Forte, média, fraca ou offline, para o projeto, para um cartão, ou
mudada por um passo no meio de um cartão. Deixar a conexão mais lenta só funciona
no Chrome, no Edge e no Chromium; offline funciona em todos.

**User agent.** O que o navegador diz a um site que ele é pode ser substituído,
para o projeto ou para um cartão.

**Sessão.** Um cartão roda numa **sessão limpa** (nada é lembrado) ou num
**perfil salvo**. Um perfil guarda cookies e logins entre execuções: crie-o na
página Perfis, faça login à mão uma vez, feche a janela e depois escolha o
perfil nas configurações do cartão.

Cada cartão também decide se a janela dele fica visível e se um vídeo é
guardado. Um cartão verificado em vários idiomas guarda um vídeo por idioma. Um
cartão Android ou iOS guarda um vídeo da tela do dispositivo: de uma execução de
mais de três minutos no Android, em partes.

## Preparar um Mac para Android e iOS {#setting-up-a-mac-for-android-and-ios}

Os cartões Web e API não precisam de nada além do Sentinel e de um navegador. Os
cartões Android e iOS controlam um dispositivo pelo Appium, que precisa das
ferramentas abaixo. Instale-as uma vez. Os comandos usam o Homebrew (brew.sh):
instale-o primeiro se `brew` não estiver lá.

Depois de qualquer passo, a **Verificação de saúde das plataformas** na página
Sistema, ou `uv run sentinel health`, diz o que está no lugar e o que ainda
falta.

### Para os dois: Node.js e Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

Uma execução inicia o Appium sozinha, e o para de novo, então não há nada para
manter rodando.

### Android

1. **Android Studio**, que traz o Android SDK, o `adb` e o emulador:

   ```bash
   brew install --cask android-studio
   ```

   Abra-o uma vez e deixe o assistente de configuração terminar: ele coloca o
   SDK em `~/Library/Android/sdk`.
2. **As ferramentas do SDK.** No Android Studio: Settings, Languages &
   Frameworks, Android SDK, SDK Tools. Marque **Android SDK Build-Tools**,
   **Android SDK Platform-Tools** e **Android Emulator**, e aplique.
3. **Diga onde está o SDK.** O Appium o procura em `ANDROID_HOME`. Adicione
   estas linhas ao `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   A segunda linha é para você: com ela `adb devices` funciona num terminal.
4. **Java.** O Appium precisa de um Java em `JAVA_HOME`. O Android Studio traz
   um; a verificação de saúde o encontra e dá a linha `export JAVA_HOME=...`
   para copiar no `~/.zshrc`. Sem o do Android Studio:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **O driver Android do Appium:**

   ```bash
   appium driver install uiautomator2
   ```
6. **Um dispositivo.** Um emulador: Android Studio, Device Manager, o sinal de
   mais. Uma imagem de sistema sem Play Store ("Google APIs") permite ao
   Sentinel ler os dados e a rede de qualquer app. Ou um telefone: ative a
   depuração USB nas Opções do desenvolvedor dele e conecte-o.

### iOS

Apps iOS só são testados num Mac: o Xcode não roda em nenhum outro lugar.

1. **Xcode**, da App Store. Abra-o uma vez, depois deixe-o terminar por um
   terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **Um runtime de simulador iOS:** Xcode, Settings, Components, ou

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **O driver iOS do Appium:**

   ```bash
   appium driver install xcuitest
   ```
4. **Um dispositivo.** O runtime traz simuladores: inicie um na página
   Dispositivos. A primeira execução num simulador leva alguns minutos, enquanto
   o Appium constrói o app auxiliar que o controla. Um iPhone real também precisa
   da sua equipe de desenvolvedor da Apple: veja **Dispositivos** acima.

### Para os logs

| Para | Instalar |
|---|---|
| O log de rede de um dispositivo | `brew install mitmproxy`, ou `uv add "shirdal-sentinel[network]"` junto ao Sentinel |
| O log de um iPhone real | `brew install libimobiledevice` |

O log de um dispositivo Android e de um simulador, um vídeo da tela do
dispositivo, e o log de rede e o console de um navegador não precisam de mais
nada.

### Confira

Inicie o Sentinel a partir de um terminal novo, para que ele veja as linhas
adicionadas ao `~/.zshrc`, e olhe a verificação de saúde:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Cada plataforma deve dizer **Pronto**. Depois inicie um dispositivo na página
Dispositivos e execute **Example: Record shop app (Android)** ou **(iOS)**: ele
instala o app de demonstração que vem com o Sentinel e roda nele.

## Ferramentas {#tools}

- **Menu**, ao lado de cada página, reúne as páginas em grupos: **Criar** para
  os cartões e o que eles usam, **Executar** para os dispositivos e a
  **Distribuição de testes**, **Verificações** para a acessibilidade e a
  localização de uma página e **Resultados** para as execuções, o painel e as
  capturas. **Guia**, **Configurações** e **Sistema** ficam no pé dele. Numa
  janela estreita ele se recolhe, e o botão de menu na barra de cima o abre.
- **Dados de teste** tem duas abas. **Variáveis** guarda valores por ambiente,
  com os segredos criptografados: veja **Segredos**. **Pessoa inventada** inventa
  uma pessoa para preencher formulários: nome, telefone, endereço, CEP ou código
  postal, e-mail, data de nascimento e mais, como o país escolhido os escreve,
  cada um com um botão Copiar.
- **Pesquisar**, na barra superior, procura nos cartões, neste guia, nas páginas
  do app e nos perfis.
- **Configurações › Aparência** escolhe o idioma do web app e deste guia, entre
  treze. Também escolhe um tema: **Shirdal**, dourado sobre preto como o logo, ou
  Indigo, Ocean, Plum ou Slate. Cada um tem um lado claro e um escuro, trocados
  com o interruptor na barra superior. A escolha fica guardada para o seu
  navegador. **Cores para pessoas com daltonismo**, no mesmo lugar, mostra o
  aprovado em azul e o falho em laranja onde por hábito são verde e vermelho.
- **Teclado.** Toda página funciona sem mouse: Tab avança, e o primeiro toque
  nele mostra **Ir para o conteúdo**. Um cartão e uma execução abrem pelo nome.
  No Inspector, **Todos os elementos** lista o que está na imagem, para escolher
  com Tab e Enter.
- **Sistema** mostra a versão do Sentinel e de tudo em que ele roda, e pode
  verificar se existem versões mais novas. A **Verificação de saúde das
  plataformas** dele diz, para web, Android e iOS, se está instalado tudo de que
  a plataforma precisa: cada item com a versão dele e, quando falta, como
  resolver, com o comando para copiar. Uma plataforma que você nunca configurou
  aparece como **Não configurado**, o que não é um defeito. A verificação só
  olha: não instala nada. Ela olha a partir de onde o Sentinel foi iniciado,
  então vê o que uma execução vê.
- As páginas Cartões, Execuções, Localizadores, Painel e Perfis têm cada uma uma
  caixa de pesquisa e filtros acima da lista.

## Linha de comando {#command-line}

| Comando | O que faz |
|---|---|
| `uv run sentinel init` | Prepara uma pasta: cartões de exemplo, e o que o git deve ignorar |
| `uv run sentinel ui` | Inicia este web app |
| `uv run sentinel run` | Executa todos os cartões, ou os que você indicar |
| `uv run sentinel run my-card --accessibility wcag21aa` | Executa com análises de acessibilidade |
| `uv run sentinel run --env UAT` | Executa com as variáveis do ambiente UAT |
| `uv run sentinel run my-card --keep video,network,console` | Executa e guarda um vídeo, o log de rede e o console |
| `uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread` | Executa os cartões em dois dispositivos ao mesmo tempo, cada cartão uma vez |
| `uv run sentinel load my-card` | Executa um cartão API como teste de carga, com muitos usuários virtuais ao mesmo tempo |
| `uv run sentinel ci` | Escreve workflows do GitHub Actions que executam os cartões na CI |
| `uv run sentinel record "Name" --url example.com` | Grava um fluxo como um novo cartão |
| `uv run sentinel check` | Verifica os arquivos dos cartões sem executá-los |
| `uv run sentinel health` | Diz o que cada plataforma precisa neste computador, e o que falta |
| `uv run sentinel --version` | Diz qual versão do Sentinel é esta |
| `uv run pytest cards/` | As mesmas execuções pelo pytest, para CI |
