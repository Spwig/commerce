---
title: Gerenciamento de Pedidos
---

Este guia abrange tudo o que você precisa para gerenciar pedidos de clientes — desde a revisão de novos pedidos até o processamento de envios e o tratamento de reembolsos.

## Lista de Pedidos

Navegue até **Pedidos > Todos os Pedidos** na barra lateral para ver todos os pedidos. A lista exibe o número, status, cliente, total e data de cada pedido.

![Lista de pedidos](/static/core/admin/img/help/manage-orders/order-list.webp)

Use os filtros no topo para filtrar pedidos por status, intervalo de datas ou pesquisar por número do pedido ou nome do cliente.

## Detalhes do Pedido

Clique em qualquer pedido para abrir a página de detalhes. Aqui você encontrará tudo sobre o pedido organizado em seções claras.

![Detalhes do pedido](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Informações do Pedido

A seção superior mostra:

- **Número do Pedido** — O identificador único para este pedido
- **Status** — Status atual do pedido (Pendente, Em Processamento, Enviado, Entregue, Cancelado, Reembolsado)
- **Pagamento** — Status do pagamento (Não pago, Parcialmente pago, Pago, Reembolsado, Parcialmente reembolsado, Falhou, Pendente)
- **Origem** — Como o cliente chegou: Direto, Indicação, E-mail, Mídia Social, Programa de Fidelidade, Busca Orgânica, Campanha UTM
- **Teste** — Um selo TESTE aparece em pedidos realizados por meio de contas de pagamento sandbox/teste
- **Cliente** — Nome e e-mail do cliente que fez o pedido
- **Criado** — Quando o pedido foi realizado

### Itens do Pedido

A seção de itens lista tudo o que o cliente pediu:

- Nome do produto e SKU
- Quantidade pedida
- Preço unitário e total da linha
- Descontos aplicados

### Detalhes do Pagamento

Mostra o método de pagamento utilizado, o ID da transação e o status do pagamento. Para pedidos aguardando pagamento, você pode acompanhar o status do gateway de pagamento aqui.

#### Pedidos parcialmente pagos

Um pedido é **Parcialmente Pago** quando um pagamento chegou, mas não cobre o total. Isso geralmente significa que um cartão-presente ou crédito da loja que foi contado para o pedido não está mais disponível para ele, por exemplo, porque o cliente alterou seu carrinho e o usou para um pedido mais recente. **Valor Pago** mostra o que você recebeu.

Não envie o pedido ainda. Abra suas notas para ver quanto ainda é devido, depois faça uma das seguintes ações:

- **Cobrar o restante** — Combine o valor em falta com o cliente. Quando você tiver, clique em **Marcar como Pago** e registre como foi pago.
- **Reembolsar o pagamento** — Reembolse-o no aplicativo Spwig Merchant.

Você encontrará esses pedidos em **Aguardando pagamento** no topo da lista de pedidos.

#### Notas sobre pagamentos incomuns

O Spwig adiciona uma nota privada a um pedido quando um pagamento precisa da sua atenção. Os clientes não podem ver essas notas. Você recebe uma quando:

- um pedido é pago apenas parcialmente
- um pagamento chega para um pedido que já foi cancelado
- um pagamento chega para um pedido que o cliente substituiu por um mais recente
- um segundo pagamento chega para um pedido que já foi pago. Reembolse este no painel do seu provedor de pagamento, porque ele não faz parte dos pagamentos do pedido no Spwig.

### Endereço de Entrega

O endereço de entrega do cliente. Se o endereço de cobrança for diferente, ambos são exibidos.

O método de envio escolhido pelo cliente, como entrega expressa ou retirada local, é exibido ao lado do custo de envio nos totais do pedido. Pedidos realizados antes do Spwig 1.9.1 não o exibem.

## Ciclo de Vida do Pedido

Os pedidos geralmente passam por estes status:

1. **Pendente** — Novo pedido recebido, aguardando confirmação de pagamento
2. **Em Processamento** — Pagamento confirmado, preparando para envio
3. **Enviado** — Pedido despachado com informações de rastreamento
4. **Entregue** — Cliente recebeu o pedido
5. **Cancelado** — Pedido cancelado antes do cumprimento
6. **Reembolsado** — Pedido foi reembolsado

## Processando um Pedido

### 1. Revisar o Pedido

Verifique se:

- Itens e quantidades estão corretos
- O endereço de entrega está completo
- O pagamento foi recebido
- As notas do cliente foram atendidas

### 2. Criar um Envio

Para enviar o pedido:

1.

Clique em **Criar Envio** na página de detalhes do pedido
2.

Selecione quais itens incluir (para envios parciais, selecione apenas alguns itens)
3.

Escolha o transportador e o serviço de envio
4.

Insira o número de rastreamento
5.

Clique em **Salvar Envio**

O status do pedido é automaticamente atualizado para **Enviado** e o cliente recebe um e-mail de notificação de envio com as informações de rastreamento.

### 3. Marcar como Entregue

Assim que o cliente confirmar a entrega ou o rastreamento mostrar que foi entregue, atualize o status para **Entregue**.

## Ações do Pedido

### Adicionando Observações

Adicione observações internas ou mensagens visíveis para o cliente:

1. Role até a seção **Observações** na página de detalhes do pedido
2. Digite sua mensagem
3. Escolha se é uma observação interna (apenas para funcionários) ou uma notificação ao cliente
4. Clique em **Adicionar Observação**

Observações visíveis para o cliente acionam um e-mail de notificação.

### Processando um Reembolso

Você pode reembolsar um pedido em três locais:

- **No aplicativo do Mercador Spwig** — Abra o pedido e reembolse tudo ou uma quantia. O dinheiro volta pelo mesmo meio de pagamento: primeiro para cartões de presente e crédito da loja, depois para uma carta ou provedor de pagamento.
- **Na caixa registradora** — Reembolse tudo do pedido ou itens individuais. O atendente pode entregar dinheiro, ou enviar o dinheiro de volta para a carta, cartão de presente ou provedor de pagamento de onde ele veio.
- **Na administração** — Vá para **Pedidos > Reembolsos**. Use isso para finalizar os reembolsos e para registrar os que você pagou sozinho.

O Spwig conta todos eles juntos, então você não pode pagar de volta mais do que o cliente pagou. O cliente recebe um e-mail para cada reembolso. Se você reembolsar tudo de um pedido antes de enviá-lo, seu status muda para **Reembolsado** e seus itens podem ser vendidos novamente.

Reembolsar pagamentos online no Spwig, e não no painel do seu provedor de pagamento. O Spwig não vê os reembolsos que você faz lá.

#### Registrando um reembolso que você pagou sozinho

Faça isso se você reembolsou o cliente fora do Spwig, por exemplo, por transferência bancária ou em um terminal de cartão separado:

1. Vá para **Pedidos > Reembolsos** e clique em **Adicionar Reembolso**
2. Escolha o pedido, o motivo e o valor
3. Defina o status como **Concluído**
4. Salve

#### Se o provedor de pagamento não responder

Às vezes não é claro se o provedor pagou o reembolso, por exemplo, porque a conexão quebrou. O reembolso então fica em **Processamento**, e o Spwig lhe diz o que fazer:

- **Reembolse o mesmo valor novamente.** O Spwig finaliza o mesmo reembolso, e o cliente não é pago duas vezes. Isso funciona por 20 horas com a maioria dos provedores.
- **Ou procure no painel do provedor.** Em seguida, vá para **Pedidos > Reembolsos**, selecione o reembolso e escolha a ação que diz se o provedor pagou ou não.

Até então, você não pode fazer outro reembolso para este pedido.

### Cancelando um Pedido

Para cancelar:

1. Clique em **Cancelar Pedido**
2. Selecione um motivo de cancelamento
3. Escolha se deseja reestocar os itens
4. Confirme

O cliente é notificado automaticamente e um reembolso é iniciado se o pagamento já foi realizado.

Itens que você ainda não enviou podem ser vendidos novamente imediatamente. Se você cancelou por acidente, defina o pedido de volta para **Pendente** ou **Processando**, e o Spwig reserva seus itens novamente. Se houver poucos itens restantes naquela altura, o pedido recebe uma nota privada.

Se o pedido estiver em aberto, o Spwig também cancela o pagamento com seu provedor de pagamento, então o cliente não pode pagar por ele novamente. Os itens voltam para o estoque, e cartões de presente podem ser usados novamente. Códigos de cupom podem ser usados novamente uma vez que o provedor tenha confirmado que o pagamento foi cancelado. Se o pagamento chegou logo antes de você cancelar, o Spwig o informa e mantém o pedido.

### Pedidos que Nunca são Pagaos

Alguns clientes iniciam um pagamento online e não o concluem. O Spwig cancela esses pedidos cerca de 24 horas após o início do pagamento, para que os itens e códigos de cupom fiquem disponíveis novamente. Ele o faz somente quando o provedor de pagamento confirma que o pedido não pode mais ser pago. Pedidos aguardando dinheiro ou transferência bancária nunca são cancelados automaticamente.

## Ações em Lote

A partir da lista de pedidos, você pode selecionar vários pedidos e aplicar ações em lote:

- **Marcar como Processando / Enviado / Entregue / Cancelado** — Mova os pedidos para o status selecionado de uma vez
- **Marcar como Pago / Não Pago / Aguardando Pagamento** — Atualize o status de pagamento em múltiplos pedidos simultaneamente
- **Gerar notas de embalagem** — Crie notas de embalagem impressas para os pedidos selecionados
- **Gerar faturas comerciais** — Crie faturas comerciais (úteis para envios internacionais)
- **Gerar formulários de alfândega** — Crie formulários de declaração de alfândega para pedidos transfrontal eiros
- **Gerar licenças** — Dispare manualmente a geração de chaves de licença para produtos digitais

## Documentos de Envio

Assim que um envio for criado para um pedido, os documentos de envio ficam disponíveis na seção **Documentos** na página de detalhes do pedido:

- **Nota de Embalagem** — Lista impressa dos itens no envio
- **Nota Fiscal** — Necessária para pedidos internacionais
- **Formulário de Alfândega** — Declaração de alfândega para envios transfronteiriços

Os documentos podem ser baixados como PDF na página de detalhes do pedido, ou gerados em lote a partir da lista de pedidos.

## Notificações de Pedidos

Os clientes recebem e-mails automaticamente em estágios-chave:

- **Confirmação do Pedido** — Imediatamente após o pedido ser feito
- **Recebimento do Pagamento** — Quando o pagamento é confirmado
- **Notificação de Envio** — Quando um envio é criado (inclui link de rastreamento)
- **Confirmação de Entrega** — Quando marcado como entregue

Configure os modelos de e-mail em **Configurações > Configuração de E-mail**.

## Dicas

- Processar pedidos diariamente para manter tempos de envio rápidos.
- Use os filtros de status para focar nos pedidos que precisam de atenção (Pendente e Processando).
- Adicione anotações internas para acompanhar quaisquer requisitos especiais de manuseio.
- Para períodos de alta volume, use ações em lote para atualizar múltiplos pedidos de uma vez.
- Configure regras de envio para automatizar a seleção da transportadora com base no peso do pedido e no destino.