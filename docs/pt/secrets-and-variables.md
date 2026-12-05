# Segredos, variáveis e dados de teste

Faz parte da [documentação do Sentinel em português](README.md).

<a id="secrets-and-variables"></a>

## Segredos e variáveis

O que muda de um ambiente para outro não pertence a um arquivo de cartão: o
endereço do app, uma conta, uma senha. Um cartão os nomeia, diz de qual chave
cada um é lido, e mais nada:

```yaml
name: Shop sign in
variables:
  address: SHOP_URL         # {{address}} in a step; shown in reports
secrets:
  password: SHOP_PASSWORD   # {{password}} in a step; shown as dots
steps:
  - type: navigate
    text: open {{address}}
    options: {url: "{{address}}"}
  - type: action
    text: type {{password}} into Password
```

No app web isso fica em **Configurações do cartão › Segredos e variáveis**: um
nome, a chave, um interruptor **Segredo**, e onde o valor está neste
computador (nunca o próprio valor). Um nome novo é uma variável a menos que o
interruptor esteja ligado; ele se liga sozinho para um nome como `password` ou
`API_KEY`. O mesmo vale para uma variável nova em Dados de teste.

### Um cartão, vários ambientes

O mesmo cartão roda contra qualquer ambiente. Cada ambiente dá às mesmas
chaves os seus próprios valores, e uma execução lê o ambiente em uso. A barra
de cima do app web mostra esse ambiente e o troca; na linha de comando é
`--env`:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Um valor pode ser dado em três lugares. No `.env` e no shell, uma chave com o
prefixo de um ambiente pertence só a esse ambiente. O prefixo é o nome do
ambiente em maiúsculas, com `_` para tudo o que não é letra nem dígito, e dois
`_` depois: `UAT__` para UAT, `PRE_PROD__` para Pre-prod.

```bash
# .env
SHOP_PASSWORD=...                              # the same in every environment
STAGING__SHOP_URL=https://staging.example.org  # in Staging only
UAT__SHOP_URL=https://uat.example.org          # in UAT only
```

O primeiro destes que tiver um valor vence:

| Ordem | Onde | Bom para |
|---|---|---|
| 1 | O shell: `UAT__SHOP_URL`, depois `SHOP_URL` | CI, e uma execução com outro valor |
| 2 | `.env` com o prefixo: `UAT__SHOP_URL` | Valores por ambiente, guardados num arquivo. O Git ignora o arquivo. |
| 3 | **Dados de teste › Variáveis**, o ambiente em uso: o seu próprio valor, depois o permanente | Valores guardados no app web |
| 4 | `.env` sem prefixo: `SHOP_URL` | O que é igual em todos os ambientes |

Então o shell vence os arquivos e o app web, e um valor para um ambiente
vence um valor para todos. Cada execução registra o seu ambiente: a página da
execução e o relatório do terminal dizem onde ela rodou.

- O valor só é colocado num passo no momento em que o passo é executado. Ele
  nunca é salvo no cartão, e o Claude nunca o recebe: um passo é compilado com
  `{{password}}` dentro, e cada valor é tirado do que se pergunta ao Claude.
- Os textos dos passos, as mensagens, o terminal, o arquivo de eventos e o
  histórico de execuções mostram `••••••` no lugar dele.
- Um cartão cujo segredo não tem valor não começa: a execução falha na hora e
  nomeia a variável.
- Uma variável é mostrada como é. Um segredo é escondido, e também uma
  variável que Dados de teste marca como segredo, seja qual for o nome que o
  cartão lhe dá.
- `uv run sentinel check` relata um cartão cujas linhas de dados ainda têm uma
  coluna com o nome de um segredo ou de uma variável, e avisa sobre um que
  nenhum passo usa.
- Capturas de tela e vídeos mostram o que a página mostra. Um campo de senha
  mostra pontos; um segredo digitado num campo comum pode ser lido neles.

### Variáveis por ambiente

**Dados de teste › Variáveis** guarda valores no app web, um conjunto por
ambiente. Escolha um ambiente da lista ou digite um nome seu.

A lista é uma configuração. Ela começa com 21 ambientes comuns: Development,
Integration, QA, Regression, Staging, UAT, Acceptance, Validation, Pre-prod,
Release Candidate, Training, Demo, Sandbox, Performance, Chaos, Security,
Beta, Canary, Blue / Green, Mirror / Shadow e Production. Cada nome é um
ambiente próprio; nenhum substitui outro. Troque a lista pelos ambientes do
seu projeto em **Configurações › Ambientes**, ou no `pyproject.toml`, que a
equipe toda então compartilha:

```toml
[tool.sentinel.variables]
environments = ["Development", "UAT", "Validation", "Production"]
```

A lista só diz o que é oferecido. Os ambientes já adicionados, e as suas
variáveis, não são mudados por ela.

**Variáveis pessoais e permanentes.** Uma variável é pessoal até você torná-la
permanente, do mesmo jeito que um cartão.

| | Salva em | No repositório | Quem tem |
|---|---|---|---|
| Variável pessoal (padrão) | `.sentinel/variables.json` | Não | Você |
| Variável permanente | `cards/variables.yaml` | Sim | Todos com o projeto |

Ligue **Permanente** para o que a equipe toda precisa e pode ver, como o
endereço de cada ambiente. Um segredo nunca pode ser permanente: ficaria num
arquivo que vai para o repositório. O seu próprio valor com o mesmo nome toma
o lugar de um permanente no seu computador, sem mudá-lo para mais ninguém.

**Importar e exportar.** A aba Variáveis importa um arquivo CSV e exporta um,
para que um conjunto de variáveis possa ser passado a um colega ou guardado
como ponto de partida. As colunas são `environment`, `name`, `value`, `secret`
e `permanent`; as duas últimas podem ser omitidas:

```csv
environment,name,value,secret,permanent
Staging,SHOP_URL,https://staging.example.org,no,yes
Staging,SHOP_PASSWORD,change-me,yes,no
```

Uma importação adiciona os ambientes novos, substitui uma variável com o mesmo
nome e diz quais linhas deixou de fora e por quê. Uma linha que não diz nem
yes nem no em `secret` só é um segredo quando o nome dela diz isso, como
`SHOP_PASSWORD`. Uma exportação deixa vazios os valores dos segredos a menos
que você peça; um arquivo com eles tem cada senha em texto puro.
**Arquivo de exemplo** baixa um arquivo pequeno neste formato.

Um ambiente é o padrão: as execuções o leem. Outro pode ser nomeado para uma
execução:

```bash
uv run sentinel run --env UAT            # or: uv run pytest cards/ --sentinel-env UAT
SENTINEL_ENV=UAT uv run pytest cards/
```

Cada variável tem um nome, um valor e um interruptor **Segredo**. Um segredo é
salvo criptografado (Fernet: AES com um HMAC), nunca é mostrado de novo e fica
escondido nas execuções. Uma variável que não é segredo, como um endereço, é
mostrada como é.

As variáveis pessoais são salvas em `.sentinel/variables.json`, que o Git
ignora, então ficam no seu computador. A chave que abre os segredos fica em
`~/.sentinel/keys/`, fora do projeto: uma cópia da pasta do projeto não a
leva, e sem ela um segredo precisa ser salvo de novo. `SENTINEL_KEY` pode
guardar a chave no lugar do arquivo. Na CI, defina variáveis de ambiente com
os mesmos nomes: elas vencem o que está salvo no app web.

## Dados de teste

A página **Dados de teste** tem duas abas. **Variáveis** guarda valores por
ambiente: veja «Segredos e variáveis». **Pessoa inventada** inventa uma pessoa
para preencher formulários: nome e sobrenome, número de telefone (com e sem o
código do país), endereço, cidade, código postal, região, e-mail, data de
nascimento, um UUID e um número aleatório do tamanho que você escolher, cada
um com um botão Copiar. Nomes e endereços vêm da biblioteca Faker e têm a cara
dos do país escolhido; 35 países são oferecidos, aqueles para os quais o Faker
tem endereços e telefones próprios. Os e-mails usam `example.com`, um domínio
reservado para exemplos, a menos que você dê o seu. Os números de telefone
seguem o padrão do país, mas não são conferidos contra um plano de numeração
real.
