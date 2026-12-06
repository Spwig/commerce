---
title: Preços Exclusivos para Membros
---

Preços exclusivos para membros significam que um membro conectado de uma categoria elegível vê — e paga — um preço mais baixo do que todos os outros em um produto elegível. A forma como esse preço mais baixo é calculado depende do **Modo de precificação** da categoria, definido na própria [categoria de membro](membership-tiers).

## Os Dois Modos de Precificação

**Percentual sobre o preço regular** — definido uma vez na categoria (por exemplo, `15` para 15% de desconto) e aplicado automaticamente ao preço regular de todos os produtos elegíveis. Esta é a opção mais simples: não requer configuração por produto.

**Lista de preços por produto** — você define um preço de membro explícito para cada produto (ou até mesmo para cada variante) individualmente, em **Membros > Preços de Membros**. Use isso quando um percentual fixo não se encaixa — por exemplo, preços de atacado/revenda que variam pela margem do produto em vez de por uma única taxa de desconto.

## Configurando uma Lista de Preços

Se o modo de precificação de uma categoria for **Lista de preços por produto**, navegue para **Membros > Preços de Membros** e adicione uma linha para cada produto que você deseja precificar para essa categoria:

| Campo | Descrição |
|---|---|
| **Categoria** | A categoria à qual este preço se aplica |
| **Produto** | O produto sendo precificado |
| **Variante** | Deixe em branco para precificar o produto inteiro; defina para precificar uma variante específica |
| **Preço de membro** | O preço que um membro desta categoria paga |
| **Ativo** | Desmarque para desativar esta linha sem excluí-la |

Um produto pode ter no máximo uma linha de lista de preços por categoria (além, opcionalmente, de linhas adicionais para variantes específicas) — o Spwig impede duplicatas para a mesma combinação de categoria/produto/variante. O **Preço de membro** deve ser inserido na moeda base da sua loja (definida em Configurações do Site); o Spwig o converte automaticamente quando um membro está comprando em uma moeda diferente.

Se uma categoria com lista de preços não tiver uma linha para um produto, esse produto simplesmente não terá desconto para essa categoria — não há desconto de fallback.

## A Regra que Protege Suas Margens e Suas Vendas

Independentemente do modo de precificação usado pela categoria, um membro sempre paga **o menor entre o preço de venda regular e o preço de membro** — o desconto de membro nunca se acumula sobre uma promoção ativa, e um membro nunca fica em situação pior do que um não membro. Concretamente:

- Se um produto não está em promoção, o membro vê e paga seu preço com desconto.
- Se um produto está em uma promoção mais profunda do que o desconto de membro lhe daria, o membro simplesmente obtém o preço promocional — igual a todos os outros.
- Se a promoção de um produto é menos profunda do que o desconto de membro, o membro ainda obtém seu preço de membro.

Esta comparação — e o preço que um membro é efetivamente cobrado no checkout — é resolvida da mesma forma em todos os lugares onde é exibida: páginas de produto, carrinho, checkout e confirmações de pedido sempre estão de acordo.

## Quais Produtos Recebem Preços de Membro

Preços de membro se aplicam a produtos **Simples**, **Variáveis** e **Digitais**. Não se aplicam a Pacotes de Produtos, Cartões Presente, Produtos Personalizáveis, Produtos Configuráveis ou Produtos de Reserva — esses tipos de produto são cobrados por meio de seus próprios caminhos de precificação que atualmente não suportam desconto de membro. Se você precisar de um benefício exclusivo para membros em um desses tipos de produto, considere restringir o acesso a ele em vez disso (veja [Restrições Exclusivas para Membros](membership-gates)) em vez de depender de um preço com desconto.

## Exemplo: Uma Categoria de Revenda com Precificação por Lista de Preços

**Cenário:** Sua categoria "Revenda" recebe preços de atacado que variam por produto, não um percentual fixo.

1. Na categoria Revenda, defina o **Modo de precificação** como **Lista de preços por produto**.
2. Vá para **Membros > Preços de Membros** e adicione uma linha: Categoria = `Revenda`, Produto = `Vaso de Cerâmica — Grande`, Preço de membro = `18.00`.
3. Repita para cada produto que você deseja vender no atacado. Produtos para os quais você não adicionar uma linha mantêm seu preço regular para membros de Revenda.

## Exemplo: Uma Categoria VIP com Desconto Fixo

**Cenário:** Sua categoria "VIP" recebe 15% de desconto em tudo, sem configuração por produto.

1.

Na categoria VIP, defina o **Modo de precificação** como **Percentual sobre o preço regular**.
2.

Defina o **Percentual de desconto** como `15`.
3.

Todo produto simples, variável e digital do seu catálogo agora está com 15% de desconto para membros VIP, a menos que uma venda ao vivo já tenha um desconto maior.

## Dicas

- Use uma lista de preços para um pequeno conjunto de produtos que você gerencie ativamente (como um catálogo de atacado); use uma porcentagem para um benefício amplo, válido para toda a loja, que seja fácil de compreender.
- Preços para membros para variantes permitem que você defina, por exemplo, o tamanho pequeno de forma diferente do tamanho grande — defina a linha do nível do produto como um valor padrão e adicione linhas de variação somente onde o preço realmente difira.
- Lembre-se de que preços para membros e uma venda ao vivo não se acumulam — se você não estiver vendo o desconto esperado para membros, verifique se um preço de venda ativa já está mais baixo.
- Teste um preço para membros fazendo login como (ou se passando por) um membro real e visualizando a página do produto — é a maneira mais rápida de confirmar se uma linha da lista de preços está corretamente configurada.
- Produtos de conjunto, cartões-presente, personalizáveis, configuráveis e de reserva não exibirão um preço para membros — não gaste tempo tentando resolver uma entrada da lista de preços com um desses; adicione uma Porta Exclusiva para Membros, se quiser restringir quem pode comprá-lo.

