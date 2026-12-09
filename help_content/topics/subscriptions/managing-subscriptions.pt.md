---
title: Gerenciando Assinaturas de Clientes
---

A seção de assinaturas de clientes fornece uma visão completa de todas as assinaturas recorrentes ativas, pausadas e canceladas na sua loja. Aqui você pode monitorar a saúde da cobrança, visualizar os detalhes individuais da assinatura e tomar ação quando surgirem problemas.

## Visualizando assinaturas de clientes

Navegue até **Assinaturas > Assinaturas de Clientes** para ver a lista completa de assinaturas de todos os clientes.

![Lista de assinaturas de clientes](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

A lista mostra o cliente, o nome do plano, o status atual, a data da próxima cobrança e o número de ciclos de cobrança concluídos de cada assinatura.

### Filtros e busca

Use o painel de filtro à direita para reduzir as assinaturas por:

- **Status** — Filtre por Ativo, Trial, Em dia, Pausado, Cancelado ou Expirado
- **Plano** — Visualize as assinaturas para um plano específico
- **Modo do Provedor** — Nativo (gerenciado pelo Stripe/PayPal) ou Falta (cobrança interna)
- **Primeira compra: Nunca paga** — Assinaturas cuja primeira compra não foi paga ou cancelada

As assinaturas começam quando o primeiro pedido é pago. Com transferência bancária ou dinheiro, isso é quando você marca o pedido como pago. Antes da versão 1.9.1, uma assinatura poderia começar sem pagamento. Faça uma verificação nas que estão **Ativas** com **Primeira compra: Nunca paga** uma vez após a atualização. Se o dinheiro chegar, por exemplo, por transferência bancária, marque o pedido como pago. Caso contrário, cancele a assinatura, ou o próximo renovação será cobrada do cartão do cliente.

Reembolsar ou cancelar um pedido não encerra uma assinatura que já começou. Se ela deve terminar, cancele a assinatura também.

Use a barra de pesquisa para encontrar assinaturas pelo endereço de e-mail do cliente.

## Status das assinaturas

Entender cada status ajuda você a identificar assinaturas que precisam de atenção:

| Status | O que isso significa |
|--------|---------------------|
| **Trial** | O cliente está na fase de teste gratuita ou com preço reduzido |
| **Ativo** | A assinatura está saudável — a cobrança está em dia e o acesso está ativo |
| **Em dia** | Um tentativa de pagamento falhou — o sistema está repetindo. O cliente mantém o acesso durante o período de carência |
| **Pausado** | A assinatura está temporariamente suspensa — nenhuma cobrança, nenhum acesso |
| **Cancelado** | O cancelamento foi solicitado. O cliente pode ainda ter acesso até a data de término do período |
| **Expirado** | A assinatura terminou totalmente — o teste expirou, o número máximo de ciclos de cobrança foi atingido ou o período de cancelamento expirou |

Assinaturas que estão **Em dia** exigem mais atenção — se o pagamento continuar a falhar e o período de carência se esgotar, a assinatura será suspensa.

## Visualizando os detalhes de uma assinatura

Clique em qualquer assinatura para abrir a visualização de detalhes. Isso mostra:

### Período de cobrança atual

- **Início / Fim do Período Atual** — As datas da janela de cobrança ativa
- **Próxima Data de Cobrança** — Quando a próxima cobrança será tentada
- **Data da Última Cobrança** e **Status da Última Cobrança** — Resultado da tentativa de cobrança mais recente
- **Contagem de Ciclos de Cobrança** — Quantos ciclos de cobrança bem-sucedidos foram concluídos

### Informações da assinatura

- **Plano** e **Nível de Preço** — Qual plano e frequência de cobrança o cliente está usando
- **Produto / Variação** — O produto do catálogo vinculado a essa assinatura (se aplicável)
- **Quantidade** — Número de assentos ou unidades (para planos baseados em quantidade)
- **Token de Pagamento** — O método de pagamento armazenado sendo usado para cobrança recorrente

### Detalhes da tentativa de teste

Se a assinatura estiver em teste, o **Data de Término do Teste** mostrará quando o teste do cliente expirar e a cobrança total começará.

### Detalhes de cancelamento

Para assinaturas canceladas, você pode ver:

- **Tipo de Cancelamento** — Se o cancelamento foi imediato, no final do período ou agendado
- **Cancelado Em** — Quando o cancelamento foi solicitado
- **Motivo do Cancelamento** — Observações sobre o motivo pelo qual o cliente cancelou (se registrado)
- **Data Limite para Reativação** — A última data em que o cliente pode reativar sem se inscrever do zero

### Período de carência e compromissos

Preserve todos os formatações de markdown, caminhos de imagens, blocos de código e termos técnicos.

- **Data de Fim do Período de Carência** — Se um pagamento falhou, isso mostra o prazo antes da suspensão do acesso
- **Data de Fim do Compromisso Mínimo** — Para planos com compromissos mínimos, a data mais cedo para cancelamento

## Pausando uma assinatura

Uma assinatura pausada interrompe temporariamente a cobrança, suspendendo também o acesso. Isso é útil para clientes que desejam fazer uma pausa sem cancelar completamente.

Para visualizar assinaturas pausadas, filtre por **Status: Pausado**. A visão de detalhes mostra:

- **Pausado Em** — Quando a pausa começou
- **Motivo da Pausa** — Anotações sobre o motivo da pausa
- **Data de Retomada Automática** — Se definida, a data em que a assinatura retomarará automaticamente a cobrança e o acesso

As assinaturas são retomadas na data de retomada automática ou quando o cliente reativa manualmente.

## Registros de ciclos de cobrança

Cada tentativa de cobrança — bem-sucedida ou falha — é registrada no log de ciclos de cobrança. Navegue até **Assinaturas > Registros de Ciclos de Cobrança** para visualizar esse histórico.

![Lista de registros de ciclos de cobrança](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Lendo uma entrada de registro de ciclo de cobrança

Cada entrada de registro registra:

- **Assinatura** — A qual assinatura do cliente pertence esta tentativa de cobrança
- **Número do Ciclo** — Ciclo de cobrança sequencial (Ciclo 1 = primeira cobrança após o período de teste)
- **Data da Cobrança** — Quando a cobrança foi tentada
- **Status** — Pendente, Processando, Bem-sucedido, Falhou ou Tentando novamente
- **Detalhamento do valor**:
  - **Valor Base** — O preço do plano antes de quaisquer ajustes
  - **Valor da Quantidade** — Cobrança adicional pela quantidade de assentos/unidades
  - **Valor dos Adicionais** — Custo total dos adicionais ativos
  - **Valor do Desconto** — Total de descontos aplicados
  - **Valor Total** — O valor final cobrado (ou tentado)
- **Método de Pagamento** — O cartão ou método de pagamento utilizado
- **ID da Transação do Provedor** — O número de referência do provedor de pagamento (útil para consultas de reembolso)
- **Motivo da Falha** — Se a cobrança falhou, o motivo da falha (ex.: cartão recusado, fundos insuficientes)

### Diagnosticando falhas de pagamento

Se um cliente entrar em contato sobre um problema de cobrança, localize a assinatura dele e verifique os registros de ciclos de cobrança. O campo **Motivo da Falha** explica o que deu errado. Os motivos comuns de falha incluem:

- **Cartão recusado** — O cartão do cliente foi rejeitado pelo banco dele
- **Fundos insuficientes** — O saldo da conta estava baixo demais no momento da cobrança
- **Cartão expirado** — O método de pagamento salvo expirou
- **Erro de rede** — Um problema temporário de conexão com o provedor de pagamento — geralmente se resolve na nova tentativa

Para falhas persistentes, oriente o cliente a atualizar seu método de pagamento nas configurações da conta.

## Como as renovações são processadas

Cada cobrança de renovação bem-sucedida cria uma nova ordem paga para aquele ciclo de cobrança — não é apenas um registro de pagamento. Essa ordem passa pelo seu processo normal de processamento exatamente como uma ordem feita no checkout:

- **Produtos físicos** — A ordem de renovação entra na sua fila regular de processamento para separação, embalagem e envio. Ela não é alocada automaticamente em estoque no momento em que o cartão é cobrado, portanto, uma falta temporária de estoque nunca bloqueia uma cobrança que já foi bem-sucedida — você ainda verá a ordem e poderá processá-la conforme o estoque permitir.
- **Produtos digitais** — O acesso (links de download, chaves de licença) é concedido novamente automaticamente no momento em que a ordem de renovação é criada, da mesma forma que seria para uma primeira compra.

As ordens de renovação copiam os detalhes de envio e cobrança da ordem que iniciou a assinatura, portanto, você não precisa reentrar nada. Elas não carregam um selo especial na sua lista de **Pedidos**, mas você sempre pode rastrear um ciclo específico até a sua ordem: abra **Assinaturas > Registros de Ciclos de Cobrança**, clique na entrada de registro para aquele ciclo e o campo **Pedido** leva diretamente a ela.

## E-mails automáticos de assinatura

O Spwig envia e-mails do ciclo de vida da assinatura automaticamente — você não precisa acioná-los manualmente. Os que os comerciantes mais perguntam:

| Email | Quando é enviado |
|-------|----------------|
| **Lembrete de renovação** | Antes de uma cobrança de renovação em andamento |
| **Fim da tentativa** | Antes de uma tentativa gratuita ou com preço reduzido se transformar em cobrança completa |
| **Falha no pagamento** | Imediatamente após uma falha na cobrança de renovação, e novamente como um aviso final se o período de carência estiver prestes a expirar (dunning) |
| **Confirmação de cancelamento** | Quando uma assinatura é cancelada |

O Spwig também envia e-mails de boas-vindas, pagamento bem-sucedido, pausa/retomada, expiração, reativação, alteração de plano e expiração de método de pagamento nos pontos apropriados na vida útil da assinatura. Todos esses são modelos de e-mail comuns — veja [Modelos de E-mail](/help/email-templates) para revisar ou personalizar seu conteúdo e confirmar que estão ativos.

## Autosserviço do cliente

Os clientes não precisam entrar em contato com você para alterações rotineiras na assinatura — eles podem gerenciar suas próprias assinaturas a partir de sua conta: visualizar detalhes e histórico de cobrança, pausar, retomar, cancelar e atualizar o método de pagamento em arquivo. Isso abrange a maioria das coisas que, de outra forma, chegariam à sua fila de suporte, então, quando um cliente entra em contato sobre sua assinatura, vale a pena verificar primeiro se ele já tentou a página da conta antes de fazer a alteração para ele no painel de administração.

## Dicas

- Verifique o filtro **Em dia** semanalmente para capturar assinaturas em risco de cancelamento. Um rápido e-mail ao cliente geralmente resolve problemas de pagamento antes que o período de carência expire.
- Os registros de ciclo de cobrança são somente leitura — são criados automaticamente e não podem ser modificados. Isso garante uma trilha de auditoria confiável.
- Se a assinatura de um cliente mostrar **Em dia**, mas ele já tiver atualizado seu método de pagamento, o próximo retry automático pegará o cartão novo. Os retries seguem o cronograma do período de carência configurado no plano.
- Assinaturas **Expiradas** não são excluídas — elas permanecem visíveis para fins de relatório. Use os filtros de data para se concentrar nas assinaturas ativas atualmente.
- Para assinaturas em **Tentativa**, verifique a **Data de Término da Tentativa** para antecipar as primeiras cobranças e resolver proativamente quaisquer problemas com o método de pagamento.
- Se um cliente disser que uma renovação física "não foi enviada", verifique sua fila regular de atendimento em vez da própria assinatura — os pedidos de renovação são atendidos da mesma forma que quaisquer outros pedidos e não pulam a fila.