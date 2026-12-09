---
title: Visão Geral do Programa de Afiliados
---

O recurso de programa de afiliados do Spwig permite que você recruta parceiros que promovem seus produtos em troca de comissões. Este canal de marketing amplia seu alcance por meio de influenciadores, blogueiros, criadores de conteúdo e embaixadores da marca que compartilham links de rastreamento exclusivos com seu público. Quando alguém clica no link de um afiliado e faz uma compra, o afiliado ganha uma comissão e você ganha um cliente.

Esta visão geral explica o que é o programa de afiliados, para quem é e como os comerciantes o utilizam para construir uma rede de parceiros que impulsiona as vendas.

![Painel do Comerciante](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Conceitos Principais

Compreender estes termos fundamentais ajudará você a configurar e gerenciar seu programa de afiliados:

| Termo | Definição |
|------|------------|
| **Afiliado** | Um parceiro que promove seus produtos e ganha comissões sobre vendas referenciadas |
| **Programa** | Uma estrutura de comissões com taxas, regras e configurações (você pode criar vários programas) |
| **Link de Rastreamento** | Uma URL exclusiva contendo o código do afiliado (ex.: `yourstore.com/?ref=CODE`) |
| **Comissão** | O pagamento que um afiliado ganha por uma venda referenciada, calculado com base nas regras do programa |
| **Tempo de Vida do Cookie** | Por quanto tempo (em dias) o cookie de rastreamento permanece ativo após um cliente clicar em um link de afiliado |
| **Pagamento** | Um pagamento em lote que liquida várias comissões aprovadas de uma vez |
| **Painel do Comerciante** | Sua interface administrativa para gerenciar programas, afiliados, comissões e pagamentos |
| **Portal do Afiliado** | O painel público onde os afiliados visualizam ganhos, obtêm links de rastreamento e solicitam pagamentos |

## Como Funciona

O fluxo de trabalho de afiliados segue quatro etapas principais:

### 1. Aplicar
Os afiliados descobrem seu programa e enviam solicitações através do portal público de afiliados em `/affiliate/` na sua loja. Você pode habilitar **aprovação automática** para programas abertos ou **revisão manual** para parcerias apenas por convite.

### 2. Aprovar
Você revisa as solicitações pendentes em **Marketing > Afiliados**. Verifique o site, a presença nas redes sociais e a adequação do público de cada solicitante antes de aprovar. Uma vez aprovado, o afiliado recebe as credenciais de login e pode acessar seu painel.

### 3. Promover
Os afiliados aprovados recebem links de referência exclusivos de seu portal. Eles compartilham esses links em posts de blog, redes sociais, newsletters por e-mail ou onde quer que se conectem com seu público. O Spwig define um cookie de rastreamento quando alguém clica no link.

### 4. Ganhar
Quando um cliente faz um pedido dentro do tempo de vida do cookie, no navegador em que clicou no link, o Spwig associa o afiliado ao pedido. Se eles clicaram em links de vários afiliados, o último conta. O Spwig cria a comissão quando o pedido é entregue. Vendas no balcão, renovações de assinatura e pedidos que você mesmo cria não geram comissão. Você revisa e aprova comissões em **Marketing > Comissões** e, em seguida, processa os pagamentos quando os afiliados atingem o limite mínimo de pagamento.

## Visão Geral do Fluxo de Trabalho do Comerciante

Como comerciante, você gerencia todo o ciclo de vida do programa a partir do seu painel administrativo:

### Criando Programas
Comece criando um ou mais programas de afiliados em **Marketing > Programas de Afiliados**. Cada programa tem sua própria estrutura de comissões, tempo de vida do cookie e configurações de aprovação. Você pode criar programas separados para influenciadores (comissão mais alta) em comparação com parceiros gerais (comissão mais baixa).

### Revisando Solicitações
Novas solicitações de afiliados aparecem em **Marketing > Afiliados** com o status **Pendente**. Revise cada solicitação para verificar se o parceiro é adequado para sua marca. Aprove para ativar sua conta ou rejeite com um motivo.

### Aprovando Comissões
Quando os afiliados geram vendas, as comissões aparecem em **Marketing > Comissões** com o status **Pendente**. Revise o pedido vinculado para verificar se é legítimo (não é uma auto-referência, não é um pedido devolvido) e, em seguida, aprove ou rejeite conforme apropriado.

### Processamento de Pagamentos

Assim que os afiliados acumularem comissões aprovadas acima do seu limite mínimo de pagamento, processe pagamentos em lote em **Marketing > Pagamentos**. O Spwig integra-se ao PayPal e Airwallex para pagamentos automatizados ou você pode registrar transferências bancárias manuais.

## Visão Geral do Fluxo de Trabalho dos Afiliados

Entender como os afiliados experimentam seu programa ajuda você a projetar um onboarding e suporte melhores:

### Aplicar

Os afiliados visitam o portal de afiliados, leem os detalhes do programa (taxa de comissão, vida útil do cookie, termos de pagamento) e enviam um pedido com seus dados de contato e canais promocionais.

### Criar Links

Após a aprovação, os afiliados entram em seu painel para gerar links de rastreamento. Eles podem criar links gerais da loja ou links para produtos/categorias específicas que desejam promover.

### Promover

Os afiliados compartilham seus links de rastreamento em qualquer lugar em que se conectem com clientes potenciais — artigos de blog, vídeos do YouTube, stories do Instagram, newsletters por e-mail ou sites de comparação.

### Solicitar Pagamentos

Os afiliados acompanham seus ganhos em tempo real pelo painel do portal de afiliados. Quando seu saldo aprovado atingir o limite mínimo de pagamento, eles podem solicitar um pagamento.

## Onde Encontrar Cada Recurso

| Recurso | Localização do Admin | Descrição |
|---------|-------------------|-----------|
| **Programas** | Marketing > Programas de Afiliados | Crie e configure estruturas de comissão |
| **Afiliados** | Marketing > Afiliados | Revise os pedidos, gerencie contas de afiliados |
| **Comissões** | Marketing > Comissões | Revise e aprova comissões pendentes |
| **Pagamentos** | Marketing > Pagamentos | Processar pagamentos em lote para afiliados |
| **Configurações** | Marketing > Configurações de Afiliados | Configurações globais, provedores de pagamento, personalização do portal |
| **Painel** | Marketing > Painel de Afiliados | Visão geral de análises com cliques, pedidos e totais de comissão |

O portal voltado para os afiliados está automaticamente disponível em `/affiliate/` na URL pública da sua loja.

## Casos de Uso Comuns

Aqui estão quatro formas comprovadas que os comerciantes usam o programa de afiliados Spwig para crescer seu negócio:

### Parcerias com Influenciadores

Parceria com influenciadores de mídia social que possuem públicos engajados no seu nicho. Ofereça taxas de comissão maiores (15-20%) para atrair influenciadores de qualidade que possam trazer tráfego significativo. Use links de rastreamento para medir o ROI de cada parceria.

### Embaixadores da Marca

Construa uma rede de clientes leais que se tornem embaixadores da marca. Ofereça esses clientes repetidos contas de afiliados para que eles possam ganhar comissões quando indicarem amigos e familiares. Isso funciona especialmente bem para produtos de nicho com comunidades apaixonadas.

### Criadores de Conteúdo

Recrute blogueiros, YouTubers e apresentadores de podcasts que criam guias de compra, revisões ou conteúdo de comparação. Afiliados com conteúdo evergreen podem gerar indicações consistentes mês após mês.

### Redes de Indicação

Permita que clientes existentes entrem no seu programa e ganhem comissões ao compartilhar produtos que amam. Isso cria um loop viral onde clientes satisfeitos se tornam promotores, trazendo novos clientes que podem se tornar afiliados.

## Dicas

- **Comece com um programa** — Crie um programa geral com taxa de comissão de 10% e vida útil do cookie de 30 dias.

Você pode adicionar programas especializados posteriormente, uma vez que entenda quais parceiros se saem melhor.
- **Estabeleça expectativas claras** — Documente seu processo de aprovação, cronograma de comissão e horário de pagamento no portal de afiliados.

Transparência constrói confiança e reduz as solicitações de suporte.
- **Monitore fraudes** — Revise comissões com cuidado quanto a sinais de alerta como auto-referrals (afiliados comprando por meio de seus próprios links), taxas de devolução inusitadamente altas ou padrões de cliques suspeitos.

Rejeite comissões fraudulentas imediatamente.
- **Comunique-se regularmente** — Envie atualizações mensais aos seus afiliados com notícias do programa, destaque do calendário promocional e reconhecimento dos melhores desempenhadores.

Preserve todos os formatações de markdown, caminhos de imagens, blocos de código e termos técnicos.

A comunicação ativa mantém os afiliados engajados e promovendo.
- **Otimize para mobile** — A maioria dos afiliados compartilha links em redes sociais, onde a maior parte dos cliques vem de dispositivos móveis.

Teste seu fluxo de checkout em celulares para garantir uma experiência tranquila para os clientes referenciados.
- **Forneça ativos criativos** — Facilite a promoção dos seus produtos pelos afiliados, fornecendo imagens de banners, fotos de produtos e textos prontos que eles possam usar em seu conteúdo.