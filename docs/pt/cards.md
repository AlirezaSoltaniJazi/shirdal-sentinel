# Cartões

Faz parte da [documentação do Sentinel em português](README.md).

## Tipos de cartão

Ao criar um cartão você escolhe como escrevê-lo.

**Passos.** O cartão descrito acima: você escreve um passo por linha e escolhe o
tipo dele. É o que dá mais controle e gasta menos tokens.

**Descrição livre.** Você escreve o teste com suas próprias palavras:

```yaml
name: 'Example: Record shop, free description'
kind: free
start_url: http://127.0.0.1:8765
description: |
  Search for Box. The top 5 record titles should contain "box".
  Then show only records that are in stock and check that 5 records are listed.
```

Em **Compile & run**, o Claude percorre a descrição na página real, uma
instrução de cada vez. Cada instrução é verificada, executada e salva como um
passo compilado comum, de modo que as execuções seguintes a repetem sem IA. Bom
saber:

- Compilar custa mais do que num cartão de passos: uma chamada ao Claude por
  passo gerado, cada uma levando a descrição inteira. O cartão de demonstração
  acima levou sete passos e cerca de US$ 0,20 uma única vez.
- Uma verificação que falha é registrada e o resto da descrição continua a
  rodar, de modo que os passos salvos cobrem a descrição inteira.
- Se uma ação falhar, ou se o Claude não conseguir continuar, o cartão fica sem
  compilar e a próxima compilação recomeça a partir da descrição.
- Editar a descrição (ou a URL inicial) deixa os passos desatualizados; eles são
  refeitos na próxima compilação.
- Os passos são somente leitura. **Converter em cartão de passos** no menu do
  cartão entrega-os a você para editar à mão.
- Seja exato quanto a valores e elementos. «Verifique se os resultados parecem
  certos» não dá ao Claude nada para verificar.

## Cartões permanentes e pessoais, grupos e favoritos

**Um cartão novo é pessoal.** Ele é salvo em `cards/local/`, uma pasta que o git
nunca vê, então só existe no seu computador. Cada pessoa pode ter os próprios
cartões sem fazer commit deles.

**Um cartão permanente é para todos.** Ative **Cartão permanente** ao criar um
cartão, ou depois nas **Configurações do cartão**. O Sentinel move o arquivo para
`cards/`, a pasta da qual você faz commit. Desative a chave e o arquivo volta
para `cards/local/`. O cartão mantém o id, então o endereço e o histórico de
execuções continuam os mesmos. Os cartões de exemplo que vêm com o Sentinel são
permanentes.

| | Pasta | No commit |
|---|---|---|
| Cartão pessoal (padrão) | `cards/local/` | Não |
| Cartão permanente | `cards/` | Sim |

Um cartão permanente faz parte do seu próximo commit. Verifique antes que ele não
contém senha nem dados privados: `uv run sentinel check` avisa sobre passos que
possam digitar um segredo. Mantenha senhas fora do arquivo com os **Segredos** do
cartão: veja [Segredos e variáveis](secrets-and-variables.md#secrets-and-variables).

**Grupos.** Dê a um cartão um **Grupo** nas configurações dele. O quadro passa a
mostrar uma aba para esse grupo depois de **Todos**. Uma aba existe enquanto
houver um cartão no grupo. O grupo é salvo no arquivo do cartão, então um cartão
permanente leva o grupo consigo.

**O menu de três pontos.** Cada cartão do quadro tem um. Por ele você pode
adicionar o cartão a um grupo, tirá-lo do grupo, adicionar ou remover tags e
excluir o cartão, sem abri-lo.

**Favoritos.** Clique na estrela de um cartão. Seus favoritos ganham uma aba
própria. Eles são salvos em `.sentinel/favorites.json`, então são só seus.

**Pesquisar, ordenar e filtrar.** Acima dos cartões de uma aba há uma caixa de
pesquisa, uma ordenação e fileiras de chips. Os cartões podem ser ordenados por
nome, data de criação, última execução, resultado, duração ou número de passos.
O botão ao lado diz em que sentido vão, por exemplo «Mais recentes primeiro», e
um clique inverte a ordem. Os chips filtram pelo resultado da última execução,
por tag e pelo que um cartão é: permanente ou pessoal, uma descrição livre,
precisando de compilação, com linhas de dados ou verificando acessibilidade. Os
chips de resultado e de tag ampliam a escolha (com falha ou interrompido); os
outros chips a restringem. Cada chip mostra quantos cartões da aba estão por
trás dele. Sua escolha fica guardada no navegador. «Data de criação» segue o
momento em que o arquivo do cartão foi criado.

As duas pastas podem ser alteradas em `pyproject.toml`:

```toml
[tool.sentinel]
cards_dir = "cards"              # permanent cards
local_cards_dir = "cards/local"  # personal cards
```

`uv run pytest cards` e `uv run sentinel run` executam os cartões das duas
pastas. Na CI só existem os cartões permanentes.

<a id="data-rows-one-card-many-values"></a>

## Linhas de dados: um cartão, muitos valores

Dê a um cartão uma pequena tabela e ele roda uma vez para cada linha. Escreva os
nomes das colunas como marcadores `{{column}}` onde ficam os valores, na
descrição de um cartão livre ou nos passos de um cartão de passos. Assim que um
cartão usa um marcador, aparece na página dele uma tabela **Linhas de dados** com
uma coluna por marcador. Digite as linhas, ou use **Importar CSV**: o arquivo
precisa dos nomes das colunas na primeira linha (vírgulas, ponto e vírgula ou
tabulações entre os valores), e uma coluna corresponde a um marcador quando os
nomes coincidem, ignorando maiúsculas, espaços e pontuação, de modo que
`Music Genre` preenche `{{music_genre}}`. Colunas que o cartão não usa ficam de
fora, e linhas totalmente vazias são descartadas quando o cartão é salvo.

```yaml
description: |-
  Open https://shop.example/window
  Click "New window item", type {{code}} into the Product field,
  select the record with the same code and click Save.
  Check that the message says: Saved {{code}}
data:
- {code: R-1002}
- {code: R-1005}
```

- **Custo:** o Claude compila o cartão só com a primeira linha. Os valores da
  linha são depois trocados de volta pelos marcadores, então todas as outras
  linhas são repetidas sem IA.
- **As linhas são independentes:** uma linha que falha não interrompe as linhas
  seguintes. A página da execução e o relatório do pytest agrupam os passos por
  linha.
- **Sem adivinhação:** um elemento identificado só pelo valor de uma linha, como
  a entrada correspondente de uma lista de pesquisa, é encontrado apenas por
  esse valor. Se o valor não corresponder a nada, ou a várias entradas, o passo
  falha em vez de agir sobre outra entrada.
- **Limites:** valores com menos de 3 caracteres não são trocados de volta, e
  cartões com linhas de dados não propõem reparos de localizadores.

### Preenchendo formulários a partir de linhas de dados

Um cartão que preenche um formulário costuma ter uma coluna por campo, e nem toda
linha tem algo para cada campo.

- **Uma célula vazia deixa o campo como está.** Todo passo que usa essa coluna é
  omitido nessa linha e relatado como «Omitido». Um passo pode citar uma coluna
  só no texto («abra a linha de {{country}}») para se ligar a essa célula.
- **`<empty>` limpa o campo.** Use numa célula quando o valor deve ser removido,
  não pulado. Funciona em campos de texto.
- **Listas suspensas** são definidas com um único passo `select`, seja a página
  um select de verdade ou um botão que abre uma lista de opções. A opção precisa
  ter exatamente o rótulo dado; se não for oferecida, o passo falha.
- **Caixas de seleção e chaves** são definidas com `check` e um valor: `Yes`
  marca, `No` desmarca, seja qual for o estado anterior.
- **Muitas colunas:** escreva um cartão de passos com um passo por campo. Cada
  passo é compilado só com a própria coluna, então «Box» como unidade nunca
  reescreve o nome do campo «Pieces per Box».

```yaml
- type: action
  text: choose {{unit}} in the Units of Measure dropdown
  options:
    verb: select
    value: '{{unit}}'
    locator: {strategy: role, value: combobox, name: Units of Measure}
- type: action
  text: set the Open for Orders switch to {{orders}}
  options:
    verb: check
    value: '{{orders}}'
    locator: {strategy: role, value: switch, name: Open for Orders}
```

Passos escritos com um localizador como estes não precisam de IA nenhuma.

## Executando cartões

```bash
uv run pytest cards                         # replay everything, no AI
uv run pytest cards -m "smoke and not external"   # card tags are pytest markers
uv run pytest cards -m "not android and not ios"   # leave out the cards that need a device
uv run pytest cards --sentinel-compile      # let Claude compile new or edited steps
uv run pytest cards --sentinel-heal         # let Claude repair broken locators
uv run pytest cards --sentinel-headless     # hide the browser for every card
uv run pytest cards --sentinel-headed       # show it for every card
uv run pytest cards --sentinel-browser firefox    # another browser for this session
uv run pytest cards --sentinel-device iphone-15   # another device for this session
uv run pytest cards/prices.card.yaml --sentinel-from-row 61   # start at data row 61
uv run pytest cards/prices.card.yaml --sentinel-rows 13,130   # only these data rows
uv run pytest cards --sentinel-accessibility wcag22aa   # also scan every page
uv run sentinel run record-shop-demo        # same thing, by card id
```

Um passo novo ou editado falha com «needs compiling» a menos que
`--sentinel-compile` seja informado, então uma execução na CI nunca gasta tokens
por acidente. O resumo do terminal mostra os tokens e o custo de cada sessão.

### Pausando e parando uma execução

Enquanto um cartão roda no aplicativo web, a linha de status dele tem **Pausar**
e **Parar**. Os dois fazem efeito antes do próximo passo, então o passo em
andamento sempre termina primeiro.

- **Pausar** segura a execução com o navegador aberto; **Continuar** segue com o
  próximo passo.
- **Parar** encerra a execução. A execução recebe mesmo assim o relatório,
  marcado como *Interrompido*, e o navegador fecha do jeito normal, então um
  perfil salvo mantém o login.
- Depois de parar um cartão com linhas de dados, **Continuar da linha N** inicia
  uma nova execução na linha que foi interrompida. O menu ⋮ tem **Executar a
  partir de uma linha escolhida…** para começar em qualquer ponto.
- Quando há linhas com falha, **Executar de novo as N linhas com falha** repete
  só essas linhas. O menu ⋮ tem a mesma ação, tirada da última execução do
  cartão.

O que uma execução salva, e quando:

| O quê | Quando |
|---|---|
| Arquivos escritos por passos de extração | na hora, passo a passo, em `.sentinel/exports/<card-id>/` e na pasta da execução |
| Passos que o Claude compilou | quando termina a linha em que foram compilados |
| Capturas de tela | na hora |
| O relatório da execução (página Execuções) | quando a execução termina ou é parada |

Então parar nunca perde arquivos que já foram salvos. Só uma execução encerrada
de fora (o processo termina, o computador entra em repouso) perde o relatório;
os arquivos ficam.

## Pesquisa e filtros

**Pesquisar** na barra superior procura nos cartões (nome, grupo, tags,
descrição, textos dos passos), nas seções do guia, nas páginas do aplicativo e
nos perfis salvos. Enter abre o primeiro resultado.

A página Execuções filtra por cartão, resultado, período, e por execuções que
foram reparadas, usaram o Claude, têm vídeo ou rodaram em vários idiomas. A
página Localizadores filtra por cartão, passo, página ou localizador, e por
status. O Painel pode ser restringido a um grupo, a tags ou a cartões pelo nome.
A página Perfis filtra por nome, página inicial, e se algum cartão usa o perfil.

## Painel

A página Painel resume os últimos 7, 30 ou 90 dias: número de execuções, taxa de
aprovação comparada ao período anterior, duração média, gasto com o Claude,
execuções por dia por resultado, uma tabela de saúde por cartão (taxa de
aprovação, gasto com o Claude, resultados recentes, uma marca *Instável* quando
os resultados ficam alternando), os passos que mais param execuções e as regras
de acessibilidade mais violadas.

A tabela de cartões começa com o cartão que rodou por último no topo. Clique no
título de uma coluna para ordenar por ela, e clique de novo para inverter a
ordem; a escolha é lembrada.

O uso de tokens e o custo são registrados em cada execução: na lista de
execuções, na página da execução (por passo compilado), na barra de status do
cartão depois de uma execução e no resumo de terminal do pytest. Uma repetição
não mostra custo porque não chama IA nenhuma.
