# Localização

Faz parte da [documentação do Sentinel em português](README.md).

Um cartão pode rodar uma vez por idioma, com cada página verificada em cada
um. Funciona como as varreduras de acessibilidade: sem passo para isso, sem
IA. Ligue **Localização** nas configurações do cartão, ou escreva no arquivo
do cartão:

```yaml
localization:
  languages:            # the first one is what the others are compared with
    - code: en-GB       # how browsers know the language; sets dates and numbers
      key: en           # what the app itself calls it (default: the code)
    - code: de-DE
      key: de
    - code: fr-FR
      key: fr
  switch: storage       # browser (default), storage, cookie or query
  name: i18nextLng      # the storage key, cookie or query parameter
  quoted: false         # storage only. true: the value is kept in quotes ("de")
  check: [untranslated, content, format]   # default: all three
  report_only: false    # true: list the problems, never fail
  ignore: [Acme]        # texts that need no translation
```

Cada idioma roda num navegador novo cujo idioma próprio é o código, então nada
do idioma anterior fica. Além disso, `switch` diz onde o app guarda o seu
idioma:

- `storage`: um valor no localStorage do navegador, colocado lá antes que
  qualquer script da página rode. Alguns apps o guardam como texto JSON, entre
  aspas (`"de_DE"`), e ignoram um valor sem elas: defina `quoted: true` para
  esses.
- `cookie`: um cookie para o site de cada passo Navegar, definido antes de a
  página ser pedida. Um site que escolhe o idioma no servidor, como o Django
  com `django_language`, precisa dele desde a primeiríssima requisição.
- `query`: um parâmetro adicionado ao endereço de cada passo Navegar.

Um passo também pode usar `{{language}}` (o código) e `{{language_key}}` (o
nome que o app dá a ele), por exemplo para escolher o idioma num menu.

No app web, os idiomas são adicionados a partir de uma lista
(`sentinel/languages.py`), ou digitando qualquer outro código que um navegador
conheça. **Formato do valor** escreve o valor do app para todos de um só jeito
(`de_DE`, `de` ou `de-DE`), e um valor avulso pode ser corrigido na sua caixa.
O primeiro idioma da lista é a referência.

Uma verificação cujo texto esperado é uma redação, como `the page says Sign in to your
account`, é escrita no primeiro idioma. Nos outros idiomas, uma verificação do
texto de um elemento, de cada texto de uma lista ou do título da página só
pede que haja texto, e o seu resultado diz o que ela leu. Valores, números,
atributos, endereços, códigos e textos que vêm de uma linha de dados são
comparados como sempre. Para comparar também a redação num idioma, dê esse
texto ao passo:

```yaml
- type: assert
  text: the page says Sign in to your account
  options:
    check: text
    expected: Sign in to your account
    expected_in:          # by language code; "de" stands for every German
      de: Melden Sie sich bei Ihrem Konto an
      es: Inicia sesión en tu cuenta
    locator: {strategy: css, value: h1}
```

Marque essas verificações de redação `soft: true`, para que um texto errado
num idioma não pule as verificações seguintes.

Um passo que encontra o seu elemento pela redação (um papel com um nome, um
rótulo, um texto) não consegue encontrá-lo em outro idioma: esses passos
precisam de um localizador que não dependa do idioma, como um test id.

Depois de cada passo aprovado, os textos da página são lidos: o texto visível,
e os textos de exemplo, as dicas, as descrições de imagens e os rótulos para
leitores de tela escritos em atributos. Três níveis de problemas são
relatados:

| Nível | Regra | O que encontra |
|---|---|---|
| `untranslated` | `same-as-source` | um texto que se lê igual ao do primeiro idioma |
| | `translation-key` | uma chave mostrada no lugar de um texto: `order.state.label`, `LOGIN_TITLE` |
| `content` | `placeholder` | um marcador que não foi preenchido: `{{name}}`, `{0}`, `%s` |
| | `broken-characters` | uma codificação errada do texto: `GrÃ¶ÃŸe`, `�` |
| | `html-as-text` | `&amp;` ou `<b>` mostrado como texto |
| | `cut-off` | um botão, um link, um rótulo, um título ou um cabeçalho de coluna que não cabe |
| | `page-language` | o atributo `lang` da página nomeia outro idioma |
| `format` | `date-format` | uma data em algarismos com o separador ou a ordem errados |
| | `time-format` | AM ou PM onde se usa o relógio de 24 horas |
| | `number-format` | o separador decimal ou de milhares errado |

Como um idioma escreve datas e números é perguntado ao navegador (`Intl`, que
traz os dados Unicode CLDR), e não guardado aqui numa tabela.

- Cada problema é relatado uma vez por idioma. Nos relatórios, as
  verificações aparecem sob um título por idioma, ao lado do passo depois do
  qual vieram.
- O texto nas células de uma tabela conta como dados e não é comparado com o
  primeiro idioma. Elementos marcados `translate="no"` ficam totalmente de
  fora.
- Ícones desenhados por uma fonte de ícones (Material Symbols, Font Awesome)
  são escritos pelo seu nome, como `expand_more`: ficam de fora. Um rótulo
  mantido só para leitores de tela é lido, mas nunca relatado como cortado.
- Um texto feito só de termos `ignore`, números, endereços ou palavras com
  menos de três letras nunca é «não traduzido».
- Um número que pode ser lido de dois jeitos (`1.234`) e a forma internacional
  de data (`2026-03-07`) nunca são relatados.
- A verificação encontra texto faltando e quebrado. Ela não consegue julgar se
  uma tradução é boa.
- Com a gravação de vídeo ligada, o vídeo guardado é o do último idioma.

`cards/localization-demo.card.yaml` roda numa página de demonstração cuja
versão alemã tem uma falha de cada tipo.

## Uma página, sem cartão

**Localização**, em **Verificações** no menu, verifica uma página da web sem
cartão. Escolha o **Idioma principal** dela, aquele em que a página foi
escrita, e um ou mais **Idiomas de destino**.
**Onde o app guarda o idioma dele** e **Formato do valor** funcionam como nas
configurações de um cartão. **Verificar a página** abre a página no idioma
principal e depois em cada idioma de destino, cada um em um navegador novo, e
lista os problemas idioma por idioma. **Manter como cartão** salva a
verificação como um cartão com esses idiomas, para executá-la de novo ou na
CI.
