---
title: Configuração de Pagamento
---

Fornecedores de pagamento conectam sua loja a gateways de pagamento para que você possa aceitar cartões de crédito, carteiras digitais e outros métodos de pagamento no checkout. O Spwig suporta múltiplos fornecedores simultaneamente, oferecendo opções de pagamento flexíveis para seus clientes.

![Fornecedores de pagamento](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Fornecedores Disponíveis

| Fornecedor | Descrição |
|----------|-------------|
| **Stripe** | Cartões de crédito, Apple Pay, Google Pay e mais de 135 moedas |
| **PayPal** | Saldo do PayPal, cartões de crédito/debito e opções de pagamento parcelado |
| **Airwallex** | Pagamentos em múltiplas moedas otimizados para comércio transfrontaliero |
| **Square** | Pagamentos presenciais e online com suporte integrado ao POS |
| **Revolut** | Pagamentos rápidos na Europa com taxas de câmbio competitivas |

## Conectando um Fornecedor

Navegue até **Configurações > Fornecedores de Pagamento** e clique em **Conectar Fornecedor** para iniciar o assistente de configuração.

### Etapa 1: Selecionar Fornecedor

Escolha entre os fornecedores de pagamento disponíveis. Cada cartão mostra os recursos e regiões suportadas pelo fornecedor.

### Etapa 2: Instruções de Configuração

Revise o guia de configuração específico do fornecedor. Isso inclui:
- Como criar uma conta com o fornecedor (se você não tiver uma)
- Onde encontrar suas credenciais da API no painel do fornecedor
- Quaisquer requisitos prévios (ex.: verificação de empresa)

### Etapa 3: Inserir Credenciais

Insira suas credenciais da API:
- **Chave da API / Chave Secreta** — Suas credenciais de autenticação do painel do fornecedor
- **Modo de Checkout** — Escolha como os clientes interagem com o formulário de pagamento:

| Modo | Descrição |
|------|-------------|
| **Hospedado** | Os clientes são redirecionados para a página de pagamento do fornecedor (ex.: Stripe Checkout). Configuração mais simples, conformidade PCI é tratada pelo fornecedor. |
| **Integrado** | O formulário de pagamento é integrado diretamente na página de checkout. Experiência semelhante, mas requer o SDK JavaScript do fornecedor. |

- **Modo de Teste** — Comece com chaves de teste, ou desative o modo de teste e insira suas chaves ao vivo. Você precisa apenas das chaves para o modo ativado.
- **Segredo do Webhook** — Opcional aqui. Você pode adicioná-lo posteriormente, veja [Webhooks](#webhooks).

### Etapa 4: Testar Conexão

Clique em **Testar Conexão** para verificar se suas credenciais são válidas. O assistente verifica:
- Autenticação da chave da API
- Permissões da conta

### Etapa 5: Configurar e Salvar

Finalize as configurações do fornecedor:
- **Ativo** — Ative ou desative o fornecedor
- **Fornecedor Padrão** — Defina como o método de pagamento principal no checkout
- **Nome para Exibição** — O nome exibido aos clientes durante o checkout
- **Ordem de Exibição** — Controla a ordem em que os fornecedores aparecem no checkout (números menores aparecem primeiro)

## Alterando as Chaves de uma Conta

Você pode alterar um fornecedor conectado a qualquer momento, por exemplo, para renovar uma chave, adicionar um segredo do webhook ou alternar do modo de teste para o modo ao vivo:

1. Navegue até **Configurações > Fornecedores de Pagamento** e abra a conta
2. Clique em **Reconfigurar Credenciais"
3. Insira o que mudou. As chaves salvas não são exibidas. Deixe um campo em branco para manter a chave salva.
4. Clique em **Continuar**, teste a conexão e salve suas alterações

Pedidos, reembolsos e os métodos de pagamento escolhidos permanecem com a conta.

> **Nota:** Use apenas chaves da mesma conta do fornecedor. Para mover para outra, conecte-a como um novo fornecedor e desative o antigo. Você ainda pode reembolsar pedidos mais antigos.

## Bolão de Pagamento

Navegue até **Configurações > Bolão de Pagamento** para uma visão geral da sua atividade de pagamento:

### Ações Necessárias

Cartões de alerta no topo destacam problemas que exigem atenção:
- **Transações Falhadas** — Pagamentos que não puderam ser processados
- **Capturas Pendentes** — Pagamentos autorizados aguardando captura
- **Erros de Conexão** — Fornecedores com problemas de conectividade

### Análise de Receita

Preserve todos os formatos de markdown, caminhos de imagens, blocos de código e termos técnicos.

- **Gráfico de Receita** — Visão detalhada do volume de pagamentos ao longo do tempo, agrupado por dia, semana ou mês
- **Métricas de Desempenho** — Receita total, taxa de sucesso, valor médio da transação e taxa de reembolso
- **Comparação de Provedores** — Cartões de desempenho lado a lado para cada provedor conectado

### Detalhamento de Transações

- **Distribuição por Status** — Contagem de transações concluídas, pendentes, falhas e reembolsadas
- **Mistura de Métodos de Pagamento** — Quais métodos de pagamento os clientes usam com mais frequência (cartão de crédito, PayPal, carteiras digitais)

## Gerenciamento de Métodos de Pagamento

Cada provedor suporta diferentes métodos de pagamento. Você pode ativar ou desativar métodos específicos por país:

1. Acesse a página de configuração do provedor
2. Role até a seção **Métodos de Pagamento**
3. Ative ou desative métodos individuais
4. Use os controles por país para restringir métodos a mercados específicos

Isso é útil quando um método de pagamento é popular em uma região, mas não em outra (por exemplo, iDEAL nos Países Baixos, Bancontact na Bélgica).

## Webhooks

Webhooks mantêm sua loja sincronizada com o provedor de pagamento em tempo real. Eles processam eventos como:
- Pagamento concluído ou falho
- Reembolsos processados
- Disputas e chargebacks abertos
- Renovações de assinatura

### Configuração do Webhook

Você configura o webhook no painel do seu provedor:

1. Copie a **URL do webhook** exibida na última etapa do assistente de configuração
2. Crie um webhook no painel do seu provedor e cole a URL
3. Se o provedor fornecer um segredo de assinatura, copie-o
4. Abra a conta em **Configurações > Provedores de Pagamento**, clique em **Reconfigurar Credenciais** e insira-o como **segredo do webhook**

O modo de teste e os pagamentos ao vivo cada um precisam do seu próprio webhook.

### Monitoramento de Webhooks

Cada webhook recebido é registrado com:
- **Tipo de evento** (por exemplo, payment_intent.succeeded)
- **Carimbo de data e hora** e status de processamento
- **Payload** para depuração

Se um webhook falhar no processamento, ele será registrado como um erro para que você possa investigar.

## Usando Múltiplos Provedores

Você pode conectar vários provedores de pagamento simultaneamente:

- **Provedor Padrão** — O provedor selecionado por padrão no checkout. Marque um provedor como padrão em sua configuração.
- **Ordem de Classificação** — Controla a ordem de exibição no checkout. Os clientes veem todos os provedores ativos e podem escolher o preferido.
- **Failover** — Se um provedor tiver uma interrupção, os clientes ainda podem pagar usando um provedor alternativo.

## Dicas

- Comece com **Stripe** ou **PayPal** — eles cobrem a maior variedade de métodos de pagamento e regiões.
- Use o **modo sandbox/teste** para processar transações de teste antes de ir para o ambiente de produção. Cada provedor tem números de cartão de teste em sua documentação.
- Ative **múltiplos provedores** para que os clientes tenham uma opção de pagamento de reserva caso um provedor tenha problemas.
- Defina uma **ordem de classificação baixa** para o seu provedor preferido para que ele apareça primeiro no checkout.
- Monitore o Painel de Pagamentos semanalmente para detectar transações falhas e problemas de conexão precocemente.
- Mantenha suas credenciais de API seguras — elas são armazenadas criptografadas no banco de dados, mas nunca devem ser compartilhadas.