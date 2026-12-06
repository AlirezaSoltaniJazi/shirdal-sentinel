# Passos, localizadores e verificações

Faz parte da [documentação do Sentinel em português](README.md).

## Estratégias de localizador

O Claude só aponta para um elemento no esquema. Depois o Sentinel monta os
localizadores sozinho, tentando estratégias nesta ordem e mantendo só as que a
página real confirma que correspondem exatamente àquele elemento:

`role` + name → `label` → `placeholder` → `alt` → `title` → `text` → `test_id` → `css` → `xpath`

O primeiro sobrevivente é o localizador principal; até outros nove são guardados
como alternativas, dez ao todo. CSS e XPath podem contribuir com vários cada um:
um id, um atributo `name`, um `href`, nomes de classe escritos à mão, o próprio
texto do elemento e sua posição são todos pontos de apoio diferentes para o
mesmo elemento. Você pode:

- mudar a ordem para o projeto: `locator_order` em `[tool.sentinel]`;
- fixar uma estratégia para um passo: **Detalhes → Estratégia de localizador** no
  aplicativo web, ou `options: {strategy: css}` no arquivo do cartão;
- escrever o localizador você mesmo e dispensar o Claude por completo:

```yaml
- type: assert
  text: the logo is shown
  options:
    check: visible
    locator: {strategy: css, value: "#logo"}
```

Um localizador que muitos passos compartilham é guardado uma vez, com um nome:
veja [Elementos salvos](saved-elements.md). Um passo então diz
`element: its_name`.

Ao lado de `locator`, `fallbacks` recebe uma lista de localizadores que são
tentados quando o primeiro não encontra nada. O [Inspector](inspector.md)
encontra os localizadores de um elemento para você: toque no elemento numa
imagem da página ou da tela.

## Quão rápido um passo encontra seu elemento

Uma execução anota, para cada passo que procura um elemento, quanto tempo levou
até o elemento estar lá e qual localizador o encontrou. **Localizadores ›
Velocidade** mostra isso para as últimas 300 execuções: cada passo com seu tempo
habitual (o mediano das suas execuções), o mais lento e de quantas execuções vêm
os tempos, o passo mais lento primeiro. **Web**, **Android** e **iOS** mostram os
passos de uma plataforma, e a pesquisa olha no cartão, no passo, no localizador e
no elemento salvo que um passo cita.

- O tempo conta a partir de quando o passo começou a procurar. Numa página que
  ainda está carregando, inclui a espera pela página, então diz quanto o passo
  custou à execução, e um passo lento muitas vezes é uma página lenta e não um
  localizador lento.
- Um passo que só encontrou seu elemento por uma alternativa levou pelo menos os
  dois segundos dados ao primeiro localizador: esse passo aparece também na aba
  Reparos.
- Só contam as execuções em que o passo passou. Um passo que não procura nenhum
  elemento, como uma tecla ou uma requisição, não tem tempo.

Para comparar entre si os localizadores de um elemento, escolha-o no
[Inspector](inspector.md) e toque em **Cronometrar**.

## Asserções

`visible` `hidden` `enabled` `disabled` `checked` `unchecked` `focused` `text`
`each_text` `count` `attribute` `css` `background_image` `value` `url` `title`

Os valores são comparados com `contains` (padrão), `equals`, `regex`,
`starts_with`, `ends_with`, `at_least` ou `at_most`; `negate` inverte qualquer
verificação. Toda asserção tenta de novo até se cumprir ou o tempo esgotar, e uma
falha informa o que era esperado e o que realmente estava na página.

### Verificações rígidas e flexíveis

Uma verificação (um passo de asserção ou de acessibilidade) é **rígida** por
padrão: quando falha, os passos seguintes são pulados. Marcada com `soft: true`,
a falha é registrada e a execução continua, então uma execução relata toda
verificação flexível que falhar e não só a primeira. O cartão falha de qualquer
jeito.

```yaml
- type: assert
  text: the heading says Orders
  soft: true
  options:
    check: text
    expected: Orders
    locator: {strategy: css, value: h1}
```

No aplicativo web a chave fica nos **Detalhes** do passo. Mantenha uma
verificação rígida quando o resto depende dela (a página certa abriu, o login
funcionou) e torne-a flexível quando ela pode estar errada sozinha (um rótulo, um
título, um preço). `soft` não faz parte do que o Claude compilou, então mudá-lo
nunca recompila um passo. Só verificações podem ser flexíveis, e uma verificação
que nem pôde rodar (porque nunca foi compilada, por exemplo) para a execução
mesmo sendo flexível.

## Extração: salvar uma tabela num arquivo

Um passo de extração lê cada linha de uma tabela, de uma grade ARIA ou de uma
lista e escreve num arquivo as colunas que você citar. O Claude só escolhe a
tabela e as colunas uma vez; a leitura em si é código simples, então as
repetições não custam nada.

- **Linhas:** linhas que só aparecem ao rolar são lidas rolando a tabela, e um
  botão de «próxima página» é seguido até ficar desativado ou não acrescentar
  linhas.
- **Colunas:** um nome corresponde a um cabeçalho que é igual a ele, começa com
  ele ou o contém, então `Product ID` encontra `Product ID (Product)`.
- **Formato:** a extensão do arquivo decide: `.txt` (linhas separadas por
  vírgula, o padrão), `.csv`, `.tsv`, `.json` ou `.xlsx`. Um arquivo Excel ganha
  uma linha de cabeçalho em negrito que fica à vista, um filtro em cada coluna,
  números como números e endereços web como links.
- **Onde:** `.sentinel/runs/<run>/<file>` (com link na execução), e a cópia mais
  recente em `.sentinel/exports/<card>/<file>`.

```yaml
- type: extract
  text: save the stock list
  options:
    locator: {strategy: css, value: '#stock'}
    columns: [Code, Title, Price]
    file: stock.csv
```

Um passo falha quando falta uma coluna citada, ou quando a tabela não tem linhas
(defina `allow_empty: true` para aceitar isso).

Uma extração também pode salvar **os campos de um formulário**: uma linha por
campo, com o rótulo e o valor atual («salve todos os campos do registro como
`{{product}}.record.json`»). Ela lê caixas de texto, listas suspensas, caixas de
seleção e chaves, e nos formulários do Power Apps baseados em modelo (Dynamics
365) também pesquisas e valores somente leitura. Num arquivo de cartão isso é
`what: fields`.

### Resultados de pesquisa e outros blocos repetidos

Resultados de pesquisa em geral não são uma tabela: cada resultado é um bloco
próprio. Com `what: records` você diz qual bloco é um registro e onde fica dentro
dele o valor de cada coluna. Isso é escrito à mão; o Claude não participa.

```yaml
- type: extract
  text: save the flats
  options:
    what: records
    locator: {strategy: css, value: '#results'}   # the element around all results
    row: article.result                            # one result
    cells:
      Site: =Demo lets                 # always this text
      Title: a.title                   # text of the first match in the result
      Link: a.title@href               # an attribute; a link comes out in full
      Id: '@data-id'                   # an attribute of the result itself
      Rent: .price || .cost | number   # first place that holds something; the number only
    file: flats.xlsx
```

Uma lista que carrega mais resultados ao rolar é rolada até o fim, e um botão
`next_page` é seguido como numa tabela. Se um pop-up abrir sobre os resultados e
cobrir esse botão, Esc é pressionado e o clique tentado mais uma vez.

Uma extração de registros aceita mais quatro opções:

| Opção | O que faz |
|---|---|
| `key: Id` | A coluna que distingue os resultados. Um resultado que aparece de novo, por exemplo como cópia em destaque, é salvo uma vez. Sem chave, resultados exatamente iguais são salvos uma vez. |
| `drop_if: {Description: 'room to rent'}` | Deixa de fora os resultados cuja coluna corresponde ao padrão (uma expressão regular, sem diferenciar maiúsculas). |
| `at_most: {Rent: 1600}` | Deixa de fora os resultados cuja coluna tem um número maior. Um valor que não é número passa. |
| `append: true` | Acrescenta ao arquivo que esta execução já salvou, para um cartão que pesquisa mais de uma vez, por exemplo uma vez por linha de dados. Uma execução nova começa um arquivo novo. Precisa de `.xlsx`, `.csv`, `.tsv` ou `.json`. |

### Digitando tecla por tecla

`verb: type` pressiona as teclas de um valor uma a uma, começando no campo que
você citar. Use-o para um valor dividido em várias caixas de um caractere, como
um código de verificação de seis dígitos: a página passa para a próxima caixa
depois de cada tecla, o que um `fill` normal não provoca.

```yaml
- type: action
  text: type the code {{code}} into the code boxes
  options:
    verb: type
    locator: {strategy: css, value: '#otp-box-0'}
    value: '{{code}}'
```

<a id="actions-on-the-browser-itself"></a>

### Ações no próprio navegador

Algumas ações não tratam de um elemento. Elas não precisam de localizador nem de
IA, e o editor de cartões as oferece como **Ação pronta** nos Detalhes de um
passo:

| Opções | O que faz |
|---|---|
| `verb: reload` | Recarrega a página (uma recarga simples, como o F5) |
| `verb: hard_reload` | Recarrega sem o cache do navegador (uma recarga forçada) |
| `verb: clear_cookies` | Esquece todos os cookies; com `value: name`, só esse |
| `verb: network`, `value: offline` | Muda a conexão: `strong`, `medium`, `weak` ou `offline` |
| `verb: scroll_to`, `value: bottom` | Rola até o início (`top`) ou o fim (`bottom`) da página; com um localizador, até esse elemento |
| `verb: wait`, `value: 5` | Espera esse número de segundos |
| `verb: set_cookie`, `set_storage`, `set_session_storage`, `set_header` | Entrega ao navegador um valor que um passo de API guardou: veja [Cartões de API](api-cards.md#one-card-on-the-api-and-in-the-browser) |

### Esperando

- **Espera implícita.** Todo passo espera pelo seu elemento, e toda verificação
  espera se cumprir, até o tempo limite do passo:
  `[tool.sentinel.browser] timeout_ms` (10 segundos), ou o
  `session: {wait: 30}` próprio de um cartão, em segundos.
- **Espera explícita.** Um passo pode ter seu próprio tempo: `timeout: 60` no
  passo, em segundos. Use-o para o único passo lento, ou para que uma verificação
  desista mais cedo. Não recompila o passo.
- **Esperar até.** Uma ação que espera um elemento ficar `visible`, `hidden`,
  `enabled` ou `disabled`:

  ```yaml
  - type: action
    text: wait until the spinner is gone
    timeout: 45
    options:
      verb: wait_until
      value: hidden
      locator: {strategy: css, value: .spinner}
  ```

  Para esperar um texto, um número de linhas ou um endereço, use um passo de
  asserção: ele já espera até se cumprir.
- **Espera fixa.** `verb: wait` pausa por um número de segundos. Prefira as
  outras: uma espera fixa ou é curta demais ou desperdiça tempo.

### Passos que talvez não tenham nada a fazer

Uma ação escrita à mão pode ser marcada com `optional: true`. Quando o elemento
dela não está na página depois de cinco segundos, o passo é omitido e a execução
continua. Use-a para coisas que só às vezes aparecem, como uma pergunta sobre
cookies:

```yaml
- type: action
  text: choose Reject all if the cookie question shows
  options:
    verb: click
    locator: {strategy: css, value: '#reject-all'}
    optional: true
```

### Pulando trabalho que já está feito

Uma verificação escrita à mão pode ser marcada com `skip_rest: true`. Ela então
pergunta se o trabalho desta linha já está feito. Quando a verificação se cumpre
em até cinco segundos, os passos seguintes são pulados nessa linha e a linha
conta como pulada, não como falha; o cartão passa mesmo assim. Quando não se
cumpre, a execução continua. Use-a em cartões que adicionam dados, para que uma
segunda execução deixe em paz o que a primeira adicionou:

```yaml
- type: assert
  text: skip the row when the list already has product {{product}}
  options:
    check: visible
    locator: {strategy: css, value: '[role="row"]:has-text("{{product}}")'}
    skip_rest: true
```

Faça a verificação procurar a coisa em si, não um sinal de que ela falta. Uma
página lenta ou quebrada então segue para o próximo passo e falha lá, em vez de
ser tomada por trabalho feito. A página do cartão e a da execução dizem quantas
linhas foram puladas, e «Executar as linhas que falharam da última vez» as deixa
de fora.

## Autocorreção

Quando um localizador principal deixa de corresponder, as alternativas são
tentadas e o passo é relatado como *corrigido* em vez de passar em silêncio.
Nenhuma IA participa: o elemento está na página, então o Sentinel calcula um novo
conjunto de localizadores para ele e o salva como mudança **proposta**. O cartão
não é tocado.

As mudanças propostas aparecem na página **Localizadores** (e em
`uv run sentinel locators`) como um diff: localizadores adicionados, mantidos e
removidos, mais o que mudou no próprio elemento, como o texto ou o id.
**Aprovar** grava os novos localizadores no cartão; **Rejeitar** mantém os
antigos e a mesma mudança não é proposta de novo.

```bash
uv run sentinel locators                # what is waiting
uv run sentinel locators approve 3      # or: approve all
uv run sentinel locators reject 3
```

Cada versão de cada elemento é guardada em `.sentinel/locators.db`, um pequeno
banco de documentos: a página (origem e caminho), o elemento (tag, texto, id, id
de teste, classes e assim por diante) e seus localizadores em ordem. O arquivo do
cartão continua sendo a fonte da verdade para as repetições, então a CI e os
colegas não precisam de nada além dos cartões.

Se todos os localizadores estiverem mortos, o passo falha; com `--sentinel-heal`
o Claude encontra o elemento de novo, o passo é tentado outra vez e marcado como
**Revisar** até alguém aprovar o novo localizador.

## Comparando dois sistemas

Para verificar que um sistema tem os mesmos dados que outro, e alinhá-lo onde
não tem:

1. **Ler os dois.** Crie dois cartões livres com as mesmas linhas de dados, um
   por sistema, que abram um registro e salvem os campos dele como
   `{{product}}.<form>.json`. Uma linha cujo registro não existe falha.
2. **Comparar.** `uv run sentinel compare <trusted-card> <other-card>` compara os
   arquivos de mesmo nome e mostra quais campos diferem e quais registros faltam
   no outro sistema. Ele grava `differences.csv`, e em `by-field` uma pequena
   tabela por campo com as colunas `product`, `value` (o que o sistema confiável
   tem) e `current`. `--ignore "Created On" Owner` deixa campos de fora.
3. **Aplicar.** Para cada campo que deve ser corrigido, crie um cartão que o
   defina, com `{{product}}` e `{{value}}` na descrição, e importe a tabela desse
   campo como linhas de dados dele. Nada muda até você executar um cartão assim,
   então as diferenças podem ser revisadas antes.

A comparação é simples leitura de arquivos: sem navegador, sem IA.
