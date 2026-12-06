# Executar os cartões em CI

Faz parte da [documentação do Sentinel em português](README.md).

`sentinel ci` escreve workflows do GitHub Actions que executam os cartões de um projeto, um para cada plataforma, em `.github/workflows/`:

```bash
uv run sentinel ci                  # all four
uv run sentinel ci web api          # only these
uv run sentinel ci android --force  # write over the one that is there
```

| Workflow | Roda em | O que faz |
|---|---|---|
| `sentinel-web.yml` | Linux | Os cartões web em um navegador, um job para cada navegador da sua lista |
| `sentinel-api.yml` | Linux | Os cartões de API, sem navegador |
| `sentinel-android.yml` | Linux com KVM | Os cartões Android em um emulador, um job para cada versão do Android da sua lista |
| `sentinel-ios.yml` | macOS | Os cartões iOS em um simulador: o iPhone mais recente, a menos que outro seja nomeado |

Um workflow que já existe fica como está. Os workflows são um começo: mude como quiser quando eles rodam, os navegadores e as versões do Android.

## A action

Cada workflow usa a action do repositório do Sentinel, na versão que o escreveu. A action instala o Sentinel e o que a plataforma precisa: o navegador, ou o Appium e seu driver. No macOS ela também inicia um simulador. Depois executa os cartões dessa plataforma:

```yaml
- uses: actions/checkout@v4
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: web            # web, api, android, ios or all
    browser: firefox
    markers: smoke           # only the cards tagged smoke
    environment: Staging     # the variables of Staging, under Test data
```

| Entrada | Padrão | O que é |
|---|---|---|
| `platform` | `web` | Os cartões a executar, pela plataforma: `web`, `api`, `android`, `ios` ou `all` |
| `cards` | `cards` | Os arquivos ou pastas de cartões |
| `browser` | `chromium` | O navegador dos cartões web |
| `simulator` | o iPhone mais recente | O simulador dos cartões iOS, pelo nome ou id |
| `markers` | nenhum | Só os cartões com estas tags, como `smoke and not slow` |
| `environment` | o padrão | O ambiente cujas variáveis os cartões leem |
| `args` | nenhum | Mais para o pytest, como `--sentinel-keep video` |
| `sentinel` | o do projeto | De onde vem o Sentinel: a versão do arquivo `uv.lock` do projeto, senão a da action; ou um requisito como `shirdal-sentinel==1.30.0` |
| `run` | `true` | `false` só instala, para cartões que rodam num passo seguinte |

Os cartões Android rodam dentro do passo do emulador. Por isso o workflow do Android chama a action com `run: "false"`, e depois executa o pytest em
`reactivecircus/android-emulator-runner`.

## Segredos

Um segredo que os cartões leem chega ao job como variável de ambiente com o mesmo nome. Adicione-o no repositório em **Settings**, **Secrets and variables**, **Actions**, e passe-o ao passo:

```yaml
- uses: AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0
  with:
    platform: api
  env:
    API_TOKEN: ${{ secrets.API_TOKEN }}
```

Mais sobre nomes e ambientes: [Segredos, variáveis e dados de teste](secrets-and-variables.md). Quando uma execução falha, o workflow guarda
`.sentinel/runs`, com suas capturas de tela e logs, como artefato do job.
