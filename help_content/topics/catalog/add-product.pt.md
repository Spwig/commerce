---
title: Adicionando um Produto
---

Este guia orienta você na criação de um novo produto na sua loja. O formulário de produto é organizado em seções que abrangem informações básicas, mídia, preços, inventário, SEO e mais — permitindo que você preencha tudo de uma vez ou volte mais tarde para completar seções.

## Começando

Na barra lateral, navegue até **Produtos > Todos os Produtos** para ver seu catálogo de produtos. Clique no botão **+ Adicionar Produto** no canto superior direito para abrir o formulário de criação de produto.

![Página da lista de produtos](/static/core/admin/img/help/add-product/product-list-page.webp)

## Informações básicas

A seção **Informações Básicas** é onde você define a identidade central do seu produto.

![Formulário de adição de produto](/static/core/admin/img/help/add-product/add-product-form.webp)

### Campos obrigatórios

- **Nome** — O nome do produto exibido aos clientes. Clique no ícone do globo para adicionar traduções para outros idiomas.
- **Slug** — Versão do nome compatível com URL (gerada automaticamente). Personalize se necessário.
- **SKU** — Seu código interno de unidade de manutenção de estoque.
- **Tipo de Produto** — Escolha entre: Simples, Variável, Digital, Pacote, Cartão Presente, Personalizável, Configurável ou Reserva.
- **Categoria** — Atribua o produto a uma categoria para organização e navegação na loja.

### Status e visibilidade

Encontrado na seção **Status** na parte inferior do formulário:

- **Status** — Defina como **Rascunho** enquanto trabalha, **Publicado** quando estiver pronto para venda, ou **Descontinuado** para produtos que você não oferece mais.
- **É Destaque** — Marque para destacar este produto na sua loja.
- **É Produto Digital** — Marque se este produto inclui downloads digitais (arquivos, licenças). Pode ser combinado com qualquer tipo de produto.
- **Ocultar da Loja** — Oculta o produto das listagens do catálogo, mantendo-o disponível como opção de configurador ou componente de pacote.

### Campos opcionais

- **Marca** — Associe a uma marca, se aplicável.
- **Tags** — Atribua uma ou mais tags no cartão **Tags** mais abaixo nesta aba. As tags são separadas das Coleções — são rótulos rápidos e livres para organizar e filtrar produtos, em vez de um agrupamento de merchandising. Comece a digitar para buscar uma tag existente ou digite um novo nome para criar uma na hora. Veja o tópico de ajuda **Tags de Produto** para criar, renomear e excluir tags em massa diretamente.

![O cartão de Tags na aba de Informações Básicas, com duas tags aplicadas no seletor de tags](/static/core/admin/img/help/add-product/tags-card.webp)

### Descrições do produto

- **Descrição Curta** — Aparece nas listagens e cartões de produto. Mantenha-a breve e atraente.
- **Descrição Completa** — Descrição detalhada do produto exibida na página de detalhes do produto. Use o editor de texto rico para adicionar formatação, imagens, vídeos e tabelas.

Ambos os campos de descrição suportam o recurso de tradução — clique no ícone do globo para fornecer conteúdo em outros idiomas.

### Recursos e especificações

A seção **Detalhes do Produto** contém dois campos de dados estruturados:

- **Recursos** — Pares de chave-valor para destaques do produto (ex.: "Vida da Bateria: 20 horas").
- **Especificações** — Detalhes técnicos para a aba de especificações na página do produto (ex.: "Processador: Intel i7").

## Mídia

A seção **Mídia** permite gerenciar imagens de produtos usando a Biblioteca de Mídia integrada.

![Aba de Mídia](/static/core/admin/img/help/add-product/media-tab.webp)

1. Clique em **+ Adicionar Imagens da Biblioteca de Mídia** para abrir o seletor de mídia.
2. Selecione imagens existentes ou faça upload de novas diretamente.
3. Arraste as imagens para reordená-las — a **primeira imagem** se torna a imagem principal do produto exibida nas listagens e cartões.

O campo **Tipo de Galeria**, no cartão **Configurações da Galeria** abaixo da lista de imagens, controla como as imagens são exibidas na loja: Galeria Padrão, Carrossel, Layout em Grade, Galeria com Zoom ou Visão 360°.

## Preços

Defina os preços do seu produto e configure as vendas.

![Aba de Preços](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Preço regular

- **Preço Regular** — O preço de varejo padrão que os clientes verão.

A moeda é definida junto com o valor do preço.
- **Custo** — Seu custo dos produtos, usado para cálculos de lucro.

Isso nunca é mostrado aos clientes.

### Configurações de promoção

Configure descontos temporários:

- **Tipo de Promoção** — Escolha entre: Sem Promoção, Preço de Promoção Fixo, Desconto em Valor ou Desconto Percentual.
- **Valor da Promoção** — O valor ou percentual do desconto.
- **Data de Início da Promoção / Data de Fim da Promoção** — Agende quando a promoção será ativada e expirada. Deixe em branco para início imediato ou sem data de término.

### Preços em múltiplas moedas

Se a multi-moeda estiver habilitada na sua loja, um campo **Estratégia de Precificação** aparecerá:

- **Precificação Dinâmica** — Os preços em outras moedas são calculados automaticamente usando suas taxas de câmbio configuradas.
- **Precificação Fixa** — Defina um preço específico para cada moeda de forma independente usando a seção **Preços em Múltiplas Moedas** que aparece abaixo.

## Estoque

Gerencie níveis de estoque, comportamento de envio e atributos de produtos físicos.

![Aba de Estoque](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Gerenciamento de estoque

- **Rastrear Estoque** — Ative para rastrear quantidades de estoque (habilitado por padrão).
- **Limite de Estoque Baixo** — Receba alertas quando o estoque cair abaixo deste número (padrão: 5).
- **Permitir Pedidos de Estoque** — Ative para aceitar pedidos mesmo quando estiver sem estoque. Novos produtos começam com o valor **Permitir Pedidos de Estoque por Padrão** de **Configurações > Configurações da Loja > Comércio**, mas você pode sobrescrevê-lo por produto aqui a qualquer momento.
- **Ação para Sem Estoque** — Sobrescreva o comportamento do site ou da categoria quando este produto ficar sem estoque: ocultá-lo, exibi-lo como indisponível, exibir um botão "Avise-me" ou permitir pedidos de estoque.

As quantidades de estoque são gerenciadas por armazém. Após salvar o produto, use a seção **Itens de Estoque** na parte inferior do formulário (ou navegue para **Produtos > Itens de Estoque**) para definir as quantidades em cada local de armazém.

### Atributos físicos

Insira o peso (kg) e as dimensões (comprimento, largura, altura em cm) do produto para cálculos precisos de envio.

### Envio

- **Requer Envio** — Se este produto precisa ser enviado ao cliente. Habilitado por padrão para produtos físicos; sua vitrine e checkout usam isso para decidir se devem coletar um endereço de envio e cotar o frete para o pedido. O Spwig desativa automaticamente para produtos Digitais, de Reserva e Cartões Presente, pois esses nunca são enviados — você não precisa (e não pode) reativá-lo para esses tipos de produto. Deixe marcado para um produto físico que pareça próximo ao digital, como um cartão presente impresso que é enviado em uma caixa.
- **Pacote de Envio Preferido** — Opcionalmente, escolha um dos seus pacotes de envio configurados. Quando definido, as dimensões do próprio pacote são usadas para os cálculos de taxa de envio em vez do peso e das dimensões deste produto acima — útil quando um produto é sempre enviado na mesma caixa ou envelope padrão. Deixe em branco para usar os próprios atributos físicos do produto. Gerencie os pacotes disponíveis em **Envio > Pacotes**.

### Pré-venda

Use o cartão **Pré-venda** para vender um produto antes que ele tenha estoque — útil para lançamentos futuros para os quais você deseja começar a aceitar pedidos antes do lançamento:

- **É Pré-venda** — Ative para permitir que os clientes comprem este produto mesmo quando estiver sem estoque.
- **Data de Liberação da Pré-venda** — A data de disponibilidade esperada, mostrada aos clientes.
- **Mensagem de Pré-venda** — Uma mensagem personalizada curta mostrada aos clientes, com até 200 caracteres (ex.: "Envio em março de 2026").

### Identificadores de produto

Códigos de produto padrão para listagens em marketplaces e sistemas de inventário:

- **GTIN** — Número Global de Item Comercial
- **EAN** — Número de Artigo Europeu
- **UPC** — Código Universal de Produto (EUA)
- **ISBN** — Para livros
- **ASIN** — Identificador da Amazon
- **MPN** — Número de Peça do Fabricante

### Envio internacional / alfândega

Obrigatório para envios internacionais (expanda a seção **Envio Internacional / Alfândega**):

- **Código HS** — Código de classificação do Sistema Harmonizado
- **País de Origem** — Local onde o produto é fabricado
- **Preço Unitário Aduaneiro** — Valor declarado por unidade para fins aduaneiros
- **Número da Licença de Exportação** — Obrigatório apenas para itens controlados ou restritos
- **Validade da Licença de Exportação** — Data de expiração da licença de exportação

## SEO

Otimize a visibilidade do seu produto nos mecanismos de busca.

![Aba SEO](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Meta Title** — O título exibido nos resultados do mecanismo de busca. Clique no ícone do globo para traduzir.
- **Meta Description** — Uma breve descrição para os resultados de busca (máx. 160 caracteres). Clique no ícone do globo para traduzir.
- **Gerar SEO automaticamente** — Marque para gerar automaticamente o conteúdo de SEO quando o produto for salvo.

Uma **Pré-visualização do Resultado de Busca** ao vivo mostra exatamente como o seu produto aparecerá nos resultados de busca do Google.

## Configurações da página do produto

Na aba **Avançado**, o cartão **Configurações da Página do Produto** permite controlar como a página da vitrine deste produto é exibida:

- **Modelo de Página** — Substitua o layout padrão da página do produto do site para este produto específico: Clássico, Largura Total, Foco na Galeria ou Digital. Deixe definido como **Usar Padrão do Site** para herdar o layout especificado nas suas configurações de Design — a maioria dos produtos deve permanecer no padrão para que as alterações de modelo lá aplicadas sejam feitas automaticamente.
- **Mostrar Produtos Relacionados** — Exibir produtos relacionados na parte inferior da página.
- **Mostrar Avaliações** — Exibir avaliações de clientes.
- **Mostrar Especificações** — Exibir a aba de especificações.

O campo **Tipo de Galeria** — que controla como as imagens do produto são exibidas (Galeria Padrão, Carrossel, Layout em Grade, Galeria com Zoom ou Visão 360°) — é configurado separadamente, na aba **Mídia**.

![Aba Avançado mostrando o cartão Configurações da Página do Produto com um menu suspenso de Modelo de Página, e o cartão Detalhes Técnicos abaixo](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Canal de vendas

O campo **Canal de Vendas** (na seção Status) controla onde o produto pode ser vendido:

- **Todos os Canais** — Disponível online e na loja física (PDV).
- **Apenas Online** — Não disponível através de terminais PDV.
- **Apenas na Loja Física** — Não listado online; disponível apenas na sua loja física.

Um campo **Código de Barras** também está disponível para leitura de código de barras no PDV.

## Salvando seu produto

Quando estiver pronto, use os botões de salvar no canto superior direito. Seu produto ficará visível na vitrine assim que seu status for definido como **Publicado**.

## Dicas

- Comece com o status **Rascunho** para que você possa aperfeiçoar o produto antes que os clientes o vejam.
- Envie várias imagens — produtos com várias fotos têm melhor taxa de conversão.
- Preencha os campos de **SEO** para melhorar a descoberta nos mecanismos de busca.
- Use **Categorias**, **Marcas** e **Tags** para ajudar os clientes a navegar pelo seu catálogo.
- Para produtos variáveis (por exemplo, tamanhos ou cores diferentes), escolha o tipo **Produto Variável** e adicione variantes após salvar.
- Use **Recursos** e **Especificações** para adicionar dados estruturados do produto que são exibidos em abas dedicadas na página do produto.
- Se **Requer Envio** não permanecer marcado, verifique o **Tipo de Produto** — o Spwig desativa o envio automaticamente para produtos Digitais, de Reserva e de Cartão Presente, já que nenhum desses é enviado fisicamente.
- Defina um **Pacote de Envio Preferido** para produtos que são sempre enviados na mesma caixa — isso evita que você precise manter o peso e as dimensões do próprio produto sincronizados com a caixa que você realmente usa.