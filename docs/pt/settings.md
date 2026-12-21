# Configurações, custo e limites

Parte da [documentação do Sentinel em português](README.md).

## Configurações

Todas as configurações ficam em `[tool.sentinel]` no `pyproject.toml`, para que
o aplicativo web, o pytest e a CI as compartilhem. A página Configurações edita
as mais comuns (o navegador e seu programa, o dispositivo e o tamanho da
janela, a espera implícita, a conexão com a internet, o user agent, as capturas
de tela, o vídeo, o modelo do Claude, o esforço, o limite de gastos, o tamanho
do esquema, os ambientes oferecidos) e as grava de volta nesse arquivo, sem
mexer no resto. Um cartão pode definir por conta própria o navegador, o
dispositivo, a conexão, a espera e o user agent.

<a id="appearance"></a>

## Aparência

A aba **Aparência** da página Configurações escolhe a aparência do aplicativo web e o idioma
que ele fala. Isso fica guardado para o navegador em que você está, não no
`pyproject.toml`, e vale na hora.

**Idioma** oferece inglês, persa, árabe, português, holandês, alemão,
italiano, francês, espanhol, norueguês, sueco, finlandês e tcheco, cada um
listado com suas próprias palavras. Persa e árabe são dispostos da direita para
a esquerda.

- Todas as páginas estão traduzidas, e o guia também. A documentação é
  traduzida página por página: cada idioma tem suas páginas em `docs/<code>/`,
  e uma página ainda não traduzida é ligada em inglês. O que uma execução
  registra continua em inglês: o que um passo fez e por que falhou ficam no
  histórico e são lidos na CI.
- As traduções foram escritas com o Claude e ainda não foram lidas por pessoas
  que falam cada idioma. Uma redação melhor é bem-vinda como issue.

| Tema | Suas cores |
|---|---|
| **Shirdal** | Dourado sobre preto, as cores do logotipo. O tema principal |
| **Indigo** | A aparência que o Sentinel tinha antes do logotipo |
| **Ocean** | Um azul-esverdeado calmo |
| **Plum** | Um roxo profundo |
| **Slate** | Cinza, sem cor própria |

Cada tema tem um lado claro e um escuro; o botão na barra superior alterna
entre eles. O texto de cada tema mantém um contraste de 4,5 para 1 ou mais com
o que está por baixo, o nível AA da WCAG, no claro e no escuro. É por isso que
o dourado do logotipo preenche os botões, com texto escuro por cima, e que um
dourado mais escuro é usado para o texto numa página clara.

**Cores para pessoas com daltonismo** muda as cores dos resultados. Por
hábito, aprovado é verde e reprovado é vermelho, e cerca de um homem em cada
doze não distingue esse verde desse vermelho. Com o botão ligado:

| Resultado | Por hábito | Para pessoas com daltonismo |
|---|---|---|
| Aprovado, pronto | Verde | Azul |
| Reprovado, faltando | Vermelho | Laranja |
| Não pôde ser executado, precisa de atenção | Âmbar | Roxo numa página clara, amarelo numa escura |

Estas continuam distintas para os três tipos de daltonismo (sem cones para o
vermelho, para o verde ou para o azul), o que um teste verifica calculando como
cada tipo as vê. Isso chega a todas as páginas: as etiquetas de um resultado,
a borda de um passo, a verificação de saúde, os dispositivos, um localizador
alterado. Um resultado nunca é indicado só pela cor: cada um tem também um
ícone e uma palavra. Os gráficos do painel já usam cores que continuam
distintas, e não mudam.

## Custo

Medido no cartão de demonstração com o modelo padrão da CLI do Claude na época
(Opus 5.5): cerca de 2.300–3.000 tokens de entrada e 170–300 de saída por passo
compilado, aproximadamente US$ 0,015–0,02. As reproduções não custam nada. Para
gastar menos, defina um modelo menor:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Limites

- Sites com proteção contra robôs podem bloquear navegadores automatizados. O
  DuckDuckGo recusa um navegador headless (erro 418), mas funciona num visível,
  então mantenha com janela o cartão do DuckDuckGo incluído. O Google mostra um
  CAPTCHA de qualquer jeito.
- O esquema da página enviado ao Claude cresce com a página. Uma página pesada,
  como uma página de resultados de busca, pode atingir o limite
  `snapshot_max_chars` (cerca de 12.000 tokens de entrada por passo compilado).
  Para mantê-lo pequeno, os invólucros sem significado são deixados de fora, e
  uma tabela longa mostra suas 5 primeiras linhas célula por célula, as 40
  seguintes como uma linha cada e o resto como uma contagem. Um passo que
  precise agir numa linha mais abaixo precisa que a tabela seja filtrada ou
  pesquisada antes.
- O esquema da página cobre o documento principal, o shadow DOM aberto e os
  iframes visíveis (até 8 quadros, 3 níveis de profundidade). Um localizador
  dentro de um quadro traz uma lista `frame:` de seletores de iframe. As
  verificações de acessibilidade continuam cobrindo só o documento principal.
- O Safari é testado pelo WebKit, seu motor. O próprio aplicativo Safari, e o
  Internet Explorer, não podem ser controlados.
- A versão de um navegador não pode ser escolhida numa lista: veja "Versão do
  navegador".
