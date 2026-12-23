# Testes de carga

Faz parte da [documentação do Sentinel em português](README.md).

Um teste de carga executa um [cartão de API](api-cards.md) com muitos usuários
virtuais ao mesmo tempo e mede como o servidor aguenta: com que rapidez
responde, com que frequência falha e quantas requisições por segundo suporta.
Os limites do cartão dizem o que é bom o bastante, então uma execução passa ou
falha como qualquer outro teste, no seu computador ou em CI.

```bash
uv run sentinel load record-shop-api-load
```

```
PASSED  Example: Record shop API, load test  (load, up to 5 users, 25 s, ran to the end)
Requests: 412  failed: 0 (0%)  rate: 16.48/s
Times: avg 6 ms  p50 5 ms  p95 10 ms  p99 16 ms  max 31 ms

Request                      count  errors   rps   p50    p90    p95    p99    max
---------------------------  -----  ------  ----  ----  -----  -----  -----  -----
POST /api/login                137      0%  5.48  7 ms  14 ms  16 ms  18 ms  31 ms
GET /api/records?genre=Jazz    138      0%  5.52  5 ms   7 ms   8 ms  12 ms  20 ms
GET /api/me                    137      0%  5.48  5 ms   6 ms   8 ms   8 ms  14 ms

Thresholds:
  ok   p95: 10 ms (limit 500 ms)
  ok   errors: 0% (limit 1%)
  ok   p95 of POST /api/login: 16 ms (limit 800 ms)
```

## Como um usuário virtual executa um cartão

Cada usuário virtual é um cliente à parte. Ele executa os passos do cartão do
primeiro ao último, faz a pausa entre as voltas e começa de novo, até a
execução terminar:

- Ele tem a sua própria sessão, então os cookies que um servidor define ficam
  com aquele usuário.
- Ele mantém aberta a conexão com o servidor entre as requisições, como faz um
  navegador ou um app, então só a primeira requisição gasta o tempo de
  conectar. Quando o servidor fecha a conexão, a requisição seguinte abre uma
  nova. Uma requisição perdida porque o servidor fechou a conexão bem quando
  ela chegava é enviada mais uma vez quando isso é seguro (`GET`, `HEAD`,
  `PUT`, `DELETE`, `OPTIONS`), e o relatório diz quantas foram; qualquer outra
  conta como falha. Uma execução comum do cartão abre uma conexão para cada
  requisição.
- Um valor guardado com `save` é usado pelos passos seguintes, como numa
  execução única. Cada volta começa sem nada guardado.
- Uma verificação de resposta que falha marca a requisição anterior como
  falha. Uma verificação rígida encerra a volta do usuário; uma branda deixa
  que ela continue.
- As linhas de dados são divididas entre os usuários, uma linha por volta.

Só requisições, verificações de uma resposta e ações `wait` podem fazer parte
de uma execução de carga: nenhum navegador abre e nenhuma IA é usada. Uma
execução de carga envia muito mais requisições do que uma execução única,
então um cartão que altera dados, como um que faz pedidos, altera-os muitas
vezes.

## As configurações de carga de um cartão

A parte `load:` de um cartão diz como ele é executado sob carga. Sem ela,
qualquer cartão de API ainda pode ser executado sob carga com as configurações
habituais, e o comando pode mudar cada uma delas.

```yaml
name: Records under load
platform: api
start_url: https://shop.example
load:
  shape: load
  users: 50
  duration: 5m
  ramp_up: 30s
  think: 1s-3s
  thresholds: {p95: 800ms, p99: 1500ms, errors: 1%, rps: 20}
  requests:
    POST /api/login: {p95: 1s}
steps:
- type: request
  text: GET /api/records
```

| Configuração | O que é | Padrão |
|---|---|---|
| `shape` | Como o número de usuários muda durante a execução: veja a tabela abaixo | `load` |
| `users` | Quantos usuários virtuais | `10` |
| `duration` | Por quanto tempo os usuários são mantidos: `30s`, `5m`, `1h` ou `1h30m` | o tempo que a forma costuma levar |
| `ramp_up` | Quanto tempo os usuários levam para iniciar, um após o outro em intervalos iguais | `10s` |
| `ramp_down` | Quanto tempo levam para parar no fim | `0s` |
| `think` | Uma pausa entre as voltas de um usuário: `1s`, ou `1s-3s` para uma pausa aleatória | `0s` |
| `rows` | `turn` distribui as linhas de dados em ordem, `random` escolhe uma a cada volta | `turn` |
| `thresholds` | O que a execução inteira precisa respeitar para passar | nenhum |
| `requests` | Limites para uma única requisição, pela linha dela como o cartão a escreve | nenhum |
| `max_errors` | A execução para depois deste número de requisições com falha | nunca |
| `stages` | Para a forma `custom`: as partes da execução, uma após a outra | nenhuma |

## Formas de uma execução

| Forma | O que os usuários fazem | A que ela responde | Duração habitual |
|---|---|---|---|
| `smoke` | Um usuário por pouco tempo | O cartão funciona, antes de uma execução maior? Um só erro a reprova | 30 s |
| `load` | Sobem até o número de usuários, ficam nele e descem de novo | O servidor se sai bem com o tráfego que espera? | 5 min |
| `stress` | Sobem até o número de usuários, depois 1,5, 2 e 3 vezes esse número, e voltam a ele | Onde ele rompe, e se recupera depois? | 10 min |
| `spike` | Um décimo dos usuários, depois todos de uma vez, depois um décimo de novo | Ele sobrevive a uma rajada repentina? | 5 min |
| `soak` | Os usuários mantidos por muito tempo | Ele fica lento ou tem vazamentos ao longo de horas? | 1 h |
| `breakpoint` | Cada vez mais usuários, até `users`, até que um limite seja violado | Quanto ele aguenta? | 10 min, ou até romper |
| `custom` | As fases que o cartão lista | Qualquer outra coisa | a das próprias fases |

Uma execução de estresse relata cada parte em separado, para que se possam
comparar os tempos de quando o servidor foi mais exigido com os tempos de
quando voltou ao número habitual de usuários. Uma execução de ponto de ruptura
olha os últimos cinco segundos, uma vez por segundo, e para no primeiro limite
violado neles. Ela relata quantos usuários estavam ativos naquele momento e
quantas requisições por segundo o servidor suportou. Ela passa quando nada
rompe até `users`, então precisa de um limite de tempo ou de erros: `rps` não
conta durante a subida, já que ela começa com um usuário.

Numa execução personalizada, cada fase leva os usuários de forma gradual até o
número dela, no tempo dela. Uma fase sem duração salta para lá de uma vez:

```yaml
load:
  shape: custom
  stages:
  - {duration: 0, users: 10}
  - {duration: 2m, users: 10}
  - {duration: 1m, users: 40}
  - {duration: 2m, users: 40}
```

## Limites

| Limite | O que mede | Passa quando |
|---|---|---|
| `avg`, `p50`, `p90`, `p95`, `p99`, `max` | O tempo de uma resposta: `800ms`, `1.5s`, ou só um número, em milissegundos | é no máximo este |
| `errors` | A parcela de requisições que falharam, como `1%` | é no máximo esta |
| `rps` | Requisições por segundo na execução inteira | é no mínimo este |

`p95: 800ms` significa que 95 de cada 100 respostas chegaram em até 800 ms.
Uma requisição falha quando nenhuma resposta chega, quando o status não é o
que o passo espera, quando um valor não pôde ser guardado ou quando uma
verificação da resposta falha.

Sem nenhum limite, uma execução não pode falhar por velocidade nem por erros,
e o relatório diz isso. O `sentinel check` também avisa, e aponta um limite em
`requests` que não nomeia nenhuma requisição do cartão.

## O comando

Ele recebe um cartão ou vários, por id ou arquivo, ou uma pasta: todo cartão
nela que tenha configurações de carga. Vários rodam um após o outro, e o pior
deles decide como o comando termina. Um cartão da pasta que não pode ser lido
interrompe o comando antes da primeira execução, e o mesmo vale para dois
cartões com o mesmo id, já que o relatório de um substituiria o do outro.
`Ctrl+C` deixa de fora os cartões depois do que está rodando.

| Opção | O que faz |
|---|---|
| `--shape` | Usa esta forma no lugar da do cartão |
| `--users`, `--duration`, `--ramp-up`, `--think` | Muda uma das configurações de carga do cartão nesta execução |
| `--env ENVIRONMENT` | O ambiente em Dados de teste cujos valores o cartão lê |
| `--allow-production` | Executa mesmo quando o ambiente se chama `Production`, `prod` ou `live` |
| `--max-users N` | O máximo de usuários permitidos ao mesmo tempo, no lugar da configuração |
| `--export FORMATS` | Também escreve o relatório como `html`, `json`, `csv` ou `junit`: um, ou vários separados por vírgulas |
| `--export-to FOLDER` | Onde o `--export` escreve. Sem ela: `load-report` |
| `--json FILE` | Também escreve o relatório neste arquivo |
| `--compare RUN` | Falha quando a execução é pior que uma anterior: `baseline`, o id de uma execução guardada, o arquivo JSON de um relatório ou uma pasta deles |
| `--tolerance SHARE` | Quanto o `--compare` deixa o p95 e a taxa piorarem. Sem ela: `20%` |
| `--set-baseline` | Compara as próximas execuções do cartão com esta, se ela passar |
| `--quiet` | Omite a linha impressa a cada segundo durante a execução |

Durante a execução, uma linha a cada segundo diz até onde ela chegou, quantos
usuários estão ativos, quantas requisições por segundo são respondidas e o p95
dos últimos cinco segundos. `Ctrl+C` interrompe a execução, e o relatório
mostra o que foi feito até então.

O comando termina com `0` quando a execução passou, `1` quando falhou e `2`
quando não pôde começar, por exemplo por causa de um cartão que roda num
navegador ou de um segredo que não está definido.

## O relatório

Cada execução é guardada como um arquivo em `.sentinel/load/`, e o comando
imprime onde. O relatório tem:

- o resultado, a forma, o máximo de usuários, quanto tempo a execução durou e
  por que terminou;
- as requisições, as falhas, a taxa e os tempos da execução inteira;
- o mesmo para cada requisição do cartão;
- cada limite, com o valor definido, o que foi medido e se foi respeitado;
- os erros, por tipo e requisição, com quantas vezes ocorreram, quando foi a
  primeira e uma mensagem de cada, com os segredos ocultos como em qualquer
  relatório;
- cada segundo da execução: usuários, requisições, falhas, p50, p95 e p99;
- cada parte da execução, para uma forma de várias partes;
- para uma execução de ponto de ruptura, onde ela rompeu;
- quão ocupado estava o computador que enviou a carga.

Todos os usuários rodam num único processo Python, que trabalha num núcleo por
vez. Quando esse núcleo ficou ocupado durante a maior parte da execução, o
relatório avisa: os tempos podem então mostrar os limites do computador que
enviou a carga, e não os do servidor. Rode menos usuários a partir dele, ou
adicione uma pausa entre as voltas. Quando ele ficou sem conexões, de modo que
algumas requisições nem saíram dele, esses erros são nomeados à parte e o
relatório avisa: rode menos usuários, ou deixe-o abrir mais arquivos ao mesmo
tempo (`ulimit -n`).

## As execuções ao longo do tempo

A página **Desempenho** do app web lista todas as execuções de carga
guardadas: as do app web, as do comando e os relatórios trazidos com
**Importar um relatório**, como o arquivo JSON de um job de CI. Filtre-as por
cartão, forma, ambiente e resultado. Para um cartão, ela desenha como o p95,
as falhas e a taxa mudaram de uma execução para outra, cada um com o seu
limite.

**Execuções a manter**, nas configurações, também vale para as execuções de
carga: depois de uma execução, os relatórios mais antigos além desse número
são removidos. Uma referência permanece.

## Ficou mais lento do que antes?

Um limite diz o que é bom o bastante. Para notar que o servidor ficou mais
lento enquanto ainda é bom o bastante, compare uma execução com uma anterior:

```bash
uv run sentinel load record-shop-api-load --set-baseline
uv run sentinel load record-shop-api-load --compare baseline
```

O primeiro comando torna a sua execução a referência do cartão, se ela passar.
No app web, **Definir como referência** num relatório faz o mesmo. O segundo
falha quando a sua execução é pior que a referência:

| Métrica | É pior quando |
|---|---|
| O p95, da execução inteira e de cada requisição | é mais de 20% maior, e a diferença é de pelo menos 10 ms |
| As requisições por segundo | são mais de 20% menos |
| As falhas | a parcela delas é mais de 1 ponto percentual maior |
| O máximo de usuários, para duas execuções `breakpoint` | é mais de 20% menor. Nesse caso, nada mais decide |

Uma execução `breakpoint` que violou um limite também pode ser a referência.
Comparada com outra do mesmo tipo, ela só falha quando o servidor suportou
menos usuários do que antes.

`--tolerance 10%` muda os 20%. Os outros tempos são mostrados ao lado destes e
não decidem. Duas execuções com forma, ambiente ou número de usuários
diferentes também podem ser comparadas, e o relatório diz que elas não são
equivalentes.

No app web, **Comparar com** num relatório coloca duas execuções quaisquer de
um cartão lado a lado, com os gráficos de uma desenhados sobre os da outra.

Um job de CI começa sem as execuções do anterior. Guarde no repositório o
relatório de uma boa execução e compare com ele. Quando se indica uma pasta,
cada cartão é comparado com o arquivo que leva o nome dele:

```bash
uv run sentinel load cards --quiet --export json --export-to load-baseline
uv run sentinel load cards --quiet --compare load-baseline
```

Gere-o no mesmo tipo de computador que vai fazer a comparação: um notebook e
um runner de CI não enviam a mesma carga.

## Proteções que mantêm uma execução segura

- Uma execução recusa um ambiente chamado `Production`, `prod` ou `live`, a
  menos que `--allow-production` diga que é intencional: um teste de carga
  deixa um serviço lento para os seus usuários reais.
- Uma execução inicia no máximo 500 usuários ao mesmo tempo. Mude isso para o
  projeto em `pyproject.toml`, ou para uma execução com `--max-users`:

```toml
[tool.sentinel.load]
max_users = 1000
```

## O relatório como arquivo

`--export` escreve o relatório para que outros o leiam ou trabalhem com ele.
No app web, **Salvar como** na página de um relatório dá os mesmos arquivos.

```bash
uv run sentinel load record-shop-api-load --export html,csv --export-to reports
```

| Formato | Arquivos | O que contém |
|---|---|---|
| `html` | `<card>.html` | Uma página com os limites, os gráficos e as tabelas. Não precisa de rede, e pode ser impressa em PDF a partir de um navegador |
| `json` | `<card>.json` | O relatório inteiro. `format` aumenta quando uma parte dele muda de significado |
| `csv` | `<card>-requests.csv`, `<card>-timeline.csv` | Os números de cada requisição, e a execução segundo a segundo |
| `junit` | `<card>.junit.xml` | Um teste para a execução e um para cada limite, para um servidor de CI que mostra resultados de testes |

Os segredos ficam ocultos neles, como no próprio relatório.

## Em CI

O comando termina com `1` quando um limite é violado, então o job falha junto.
Quando recebe uma pasta, ele executa todos os cartões dela que têm
configurações de carga, um após o outro:

```bash
uv run sentinel load cards --env Staging --quiet --export html,json,junit
```

Para o GitHub Actions, `sentinel ci` escreve um workflow que faz isso:

```bash
uv run sentinel ci load
```

`sentinel-load.yml` é iniciado à mão e uma vez por semana, não a cada push:
uma execução de carga leva minutos e deixa lento o servidor que ela chama. Ele
mostra os números na página do job e guarda os relatórios como artefato. A
action que ele usa aceita `load: true`, `cards`, `environment` e mais opções
do comando em `args`, como `--users 50 --duration 2m`. Para exigir os limites
nos pull requests, adicione `pull_request:` ao `on:` do workflow, com uma
`--duration` curta, ou `--shape smoke`.

## Cartão de exemplo

**Example: Record shop API, load test** entra, busca os discos e lê a conta
como cinco compradores ao mesmo tempo durante vinte segundos, contra o site de
demonstração. Inicie o site de demonstração com `uv run sentinel demo`, ou o
app web, que já o serve. Numa execução comum, o cartão percorre os seus passos
uma vez.

## O que os testes de carga ainda não fazem

- Distribuir os usuários: todos rodam num só computador.
