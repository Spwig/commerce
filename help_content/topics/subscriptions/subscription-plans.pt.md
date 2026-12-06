---
title: Assinaturas de Planos
---

Os planos de assinatura permitem que você ofereça cobrança recorrente para seus produtos — ideal para itens consumíveis, serviços, caixas personalizadas ou qualquer produto que os clientes comprem repetidamente. Este guia explica como criar e configurar planos, definir níveis de preços, adicionar períodos de teste e anexar complementos opcionais.

## Começando

Navegue até **Assinaturas > Planos de Assinatura** no menu lateral do administrador. A lista de planos mostra todos os seus planos com seu modelo de preços, quantidade de assinantes ativos e status de visibilidade.

![Lista de planos de assinatura](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Para criar um novo plano, clique no botão **Criar com o Assistente** — isso abre o assistente de criação de plano, que o leva passo a passo pela configuração. O botão **+ Adicionar Plano** ao lado abre um formulário em branco para comerciantes que preferem configurar tudo manualmente.

Um plano por si só não é passível de compra — é um modelo. Depois de criá-lo aqui, anexe-o a um ou mais produtos a partir da aba **Assinaturas** do produto (apenas produtos simples, variáveis e digitais), para que os clientes possam se inscrever realmente. Veja [Vendendo Produtos como Assinaturas](/help/selling-products-as-subscriptions) para esse passo.

## O editor de planos

Abrir um plano existente (clique no nome ou no ícone de lápis, da lista) o leva ao editor de planos. O cabeçalho mostra o nome do plano, seu modelo de preços, os selos de status **Ativo**/**Inativo** e **Público**/**Privado**, e a data em que foi criado. Os dois botões no canto superior direito do cabeçalho salvam suas alterações — o ícone de círculo verde salva e retorna à lista, o ícone de check simples salva e mantém você na página para continuar editando.

Abaixo do cabeçalho, uma faixa de estatísticas resume o plano de uma olhada: **Assinaturas Ativas**, **Níveis de Preços**, **Complementos** e **Receita Total**.

O restante do formulário é organizado em cinco guias:

| Guia | O que contém |
|-----|-------------------|
| **Geral** | Informações do plano (nome, slug, descrição) e Status (ativo/público) |
| **Preço** | Configuração de Preço, Período de Teste e Limites & Restrições |
| **Níveis & Complementos** | Editores de Níveis de Preço e Complementos |
| **Ciclo de Vida** | Política de Cancelamento e Comportamento de Alteração de Plano |
| **Avançado** | Integração do Provedor e Estatísticas |

As seções a seguir percorrem os ajustes de cada guia. Quando você cria um novo plano diretamente a partir de **+ Adicionar Plano** (em vez do assistente), os mesmos campos aparecem em um único formulário rolável em vez de guias — salve o plano uma vez e o reabra para obter o editor com guias completo.

## Informações do plano (aba Geral)

O cartão **Informações do Plano** captura a identidade central do seu plano.

- **Nome do Plano** — O nome que os clientes veem ao se inscrever. Clique no ícone do globo para adicionar traduções para outros idiomas da loja.
- **Slug** — Um identificador amigável para URLs gerado automaticamente a partir do nome (ex.: `plano-premium`). Esse é usado internamente e em integrações.
- **Descrição** — Texto opcional descrevendo o que o plano inclui. Suporta traduções.

O cartão **Status** na mesma aba controla os interruptores **Ativo** e **Público** — veja [Visibilidade e status](#visibilidade-e-status) abaixo.

![Aba Geral do editor de planos](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Modelo de Preço (aba Preço)

O cartão **Configuração de Preço** controla como a estrutura de preços é feita para este plano:

| Modelo de Preço | Melhor para |
|---------------|----------|
| **Preço em Níveis** | Oferecendo opções de compromisso mensal, trimestral e anual com descontos para prazos maiores |
| **Baseado na Quantidade** | Preço por assento ou por usuário, onde o total escala com a quantidade (ex.: licenças de equipe) |
| **Taxa Fixa** | Um preço único fixo sem variações |

Para planos **Baseados na Quantidade**, marque **Permitir Quantidade** e defina a **Quantidade Mínima** (mínimo de assentos necessários) e, opcionalmente, uma **Quantidade Máxima** para limitar quantos assentos um assinante pode comprar.

![Aba de preços do editor de planos](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Níveis de preço (Aba Níveis e Adicionais)

Os níveis de preço definem a frequência de cobrança e as opções de desconto disponíveis para os clientes neste plano. Adicione-os no cartão **Níveis de Preço** na aba **Níveis e Adicionais**, ao lado do editor de Adicionais.

Cada nível possui os seguintes campos:

- **Nome do Nível** — O rótulo exibido aos clientes (ex.: `Mensal`, `Anual — Economize 20%`). Suporta traduções.
- **Ciclo de Cobrança** — Com que frequência o cliente é cobrado: Diário, Semanal, Mensal, Trimestral, Semestral ou Anual.
- **Intervalo de Cobrança** — O multiplicador para o ciclo de cobrança. Defina como `2` com Mensal para cobrar a cada 2 meses.
- **Percentual de Desconto** — O desconto aplicado ao preço do produto para este nível. Defina como `0` para o preço cheio, ou `20` para dar 20% de desconto. Este desconto se acumula sobre qualquer preço de promoção no próprio produto.
- **Nível Padrão** — Marque um nível como padrão para pré-selecioná-lo para os clientes quando visualizarem as opções de assinatura.

O desconto se aplica a partir do primeiro ciclo de cobrança do cliente, e não apenas nas renovações — um nível com 20% de desconto cobra 20% de desconto desde o primeiro dia (ou a partir da primeira cobrança após um período de teste, se o plano tiver um).

### Exemplo: plano por níveis com três opções

Para um plano de assinatura "Clube do Café":

| Nome do Nível | Ciclo de Cobrança | Desconto |
|-----------|---------------|----------|
| Mensal | Mensal | 0% |
| Trimestral — Economize 10% | Trimestral | 10% |
| Anual — Economize 20% | Anual | 20% |

## Adicionais do plano (Aba Níveis e Adicionais)

Os adicionais são extras opcionais que os assinantes podem anexar ao seu plano. Adicione-os no cartão **Adicionais**, logo abaixo de Níveis de Preço na mesma aba:

- **Nome do Adicional** — O nome exibido aos clientes. Suporta traduções.
- **Descrição** — O que o adicional oferece.
- **Preço** — Custo do adicional.
- **Frequência de Cobrança** — Se o adicional é cobrado **Por Ciclo de Cobrança** (recorrente) ou **Única Vez** no início da assinatura.
- **Permitir Quantidade** — Ative para permitir que os clientes comprem múltiplas unidades do adicional.
- **Obrigatório** — Marque esta opção para incluir automaticamente o adicional em todas as novas assinaturas. Adicionais obrigatórios não podem ser removidos pelo cliente.

![Aba Níveis e Adicionais do editor de planos](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Período de teste (Aba de Preços)

Um período de teste permite que os clientes experimentem sua assinatura antes da primeira cobrança completa. Configure isso no cartão **Período de Teste**, abaixo de Configuração de Preços:

- **Período de Teste (Dias)** — Número de dias de teste gratuito. Defina como `0` para desativar testes. O máximo é 365 dias.
- **Preço de Teste** — Preço reduzido opcional durante o teste (ex.: $1 para o primeiro mês). Deixe em branco para um teste completamente gratuito.

## Limites e restrições (Aba de Preços)

O cartão **Limites e Restrições**, também na aba de Preços, contém:

- **Ciclos de Cobrança Máximos** — O número total de ciclos de cobrança antes de a assinatura terminar automaticamente. Deixe em branco para cobrança recorrente ilimitada. Útil para planos de parcelamento ou assinaturas com tempo limitado.

**Taxa de Configuração** e **Ordem de Classificação** não fazem parte deste cartão — eles são definidos uma vez, quando você cria o plano pela primeira vez através do fluxo **Criar com Assistente**, e não podem ser alterados na tela de edição posteriormente. Se você precisar ajustar qualquer um dos valores, desative o plano e recrie-o com o assistente em vez de editar o existente. Observe que as taxas de configuração ainda não são cobradas automaticamente no checkout nesta versão — trate o campo como reservado para uma atualização futura em vez de uma cobrança funcional.

## Política de cancelamento (Aba de Ciclo de Vida)

Controle como os clientes podem cancelar sua assinatura no cartão **Política de Cancelamento**:


| Policy | Description |
|--------|-------------|
| **Cancela a qualquer momento** | Os clientes podem cancelar imediatamente a qualquer momento |
| **Cancela ao final do período** | O cancelamento entra em vigor ao final do período pago — os clientes mantêm acesso até a expiração |
| **Compromisso Mínimo Necessário** | Os clientes devem completar um número mínimo de ciclos de cobrança antes de cancelar |

Configurações adicionais:

- **Compromisso Mínimo (Ciclos)** — Ao usar a política de compromisso, defina o número necessário de ciclos de cobrança (por exemplo, `3` para um mínimo de 3 meses).
- **Período de Carência (Dias)** — Dias de acesso contínuo após uma falha no pagamento antes que a assinatura seja suspensa. Defina como `0` para suspensão imediata.
- **Período de Reativação (Dias)** — Dias após o cancelamento durante os quais um cliente pode reativar sua assinatura sem recomeçar do zero.

## Comportamento de alteração de plano (aba de Ciclo de Vida)

O cartão **Comportamento de Alteração de Plano**, abaixo da Política de Cancelamento, controla o que acontece quando os clientes atualizam ou diminuem os planos:

- **Comportamento de Atualização** — Defina como **Imediato** (cobrar valor proporcional agora) ou **Na Renovação** (mudar na data de cobrança seguinte).
- **Comportamento de Diminuição** — Defina como **Imediato** (aplicar crédito na próxima fatura) ou **Na Renovação** (mudar na data de cobrança seguinte).

![Aba de Ciclo de Vida do editor de planos](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## aba Avançada

A **aba Avançada** contém configurações que você raramente precisará no dia a dia:

- **Integração com Provedor** — Mapeie este plano para IDs de plano/valor dos seus provedores de pagamento (por exemplo, `"stripe": "price_xxx", "paypal": "P-xxx"`), para lojas que gerenciam assinaturas nativamente pelo provedor em vez do próprio motor de cobrança do Spwig.
- **Estatísticas** — Números somente leitura: **Assinaturas Ativas**, **Receita Total**, e os timestamps **Criado Em** / **Atualizado Em** do plano. Essas estatísticas refletem a faixa de estatísticas no topo da página.

![Aba Avançada do editor de planos](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Visibilidade e status (aba Geral)

- **Ativo** — Desmarque para desativar um plano para que nenhuma nova assinatura possa ser criada. As assinaturas existentes não são afetadas.
- **Público** — Desmarque para ocultar o plano das páginas voltadas ao cliente (útil para planos internos ou legados que os assinantes existentes permaneçam neles).

## Dicas

- Use um **período de teste** para reduzir a hesitação — mesmo um teste gratuito de 7 dias pode melhorar significativamente as taxas de conversão em produtos de assinatura.
- Configure **três níveis de preços** (mensal, trimestral, anual) com descontos crescentes para incentivar os compromissos anuais e melhorar seu fluxo de caixa.
- Para assinaturas baseadas em serviço, defina a **Política de Cancelamento** como **Cancela ao final do período** para que os clientes mantenham acesso durante o período pago — isso parece justo e reduz as reembolsos.
- Mantenha o **Período de Carência** entre 3–7 dias para falhas na cobrança. Isso dá aos clientes tempo para atualizar seu método de pagamento antes de perder o acesso.
- Use a flag **Obrigatório** em complementos com parcimônia — use-a apenas para coisas que sejam verdadeiramente obrigatórias (por exemplo, um contrato de serviço), e não como forma de aumentar os preços.
- Desative planos sem assinantes em vez de excluí-los — isso preserva os dados históricos para quaisquer clientes que tenham se inscrito anteriormente.