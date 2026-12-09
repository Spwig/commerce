---
title: Criando Programas de Parceria
---

Programas de parceria definem como seus parceiros ganham comissões quando indicam clientes para sua loja. Cada programa tem sua própria estrutura de comissão, regras de rastreamento e limites de pagamento. Você pode criar vários programas para atender diferentes segmentos de parceria — como influenciadores, criadores de conteúdo ou parceiros de indicação em massa.

![Lista de Programas](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Componentes do Programa

Todo programa de parceria consiste em:

- **Nome e Descrição** — Identifique o programa e explique-o para os parceiros
- **Estrutura de Comissão** — Quanto os parceiros ganham por venda (porcentagem ou valor fixo)
- **Prazo do Cookie** — Por quantos dias o rastreamento de indicação permanece ativo após um clique (1-365 dias)
- **Auto-Aprovação** — Se novos parceiros se juntam automaticamente ou requerem revisão manual
- **Limite Mínimo de Pagamento** — Quanto os parceiros devem ganhar antes de solicitar um pagamento
- **Status** — Ativo, pausado ou arquivado

## Tipos de Comissão

Escolha entre dois modelos de comissão ao criar seu programa:

| Tipo | Como Funciona | Quando Usar | Cálculo Exemplo |
|------|-------------|-------------|---------------------|
| **Porcentagem** | O parceiro ganha uma porcentagem do que o cliente pagou pelos produtos, após todos os descontos | Recompensas escalonadas que crescem com o valor da venda | 10% de uma venda de $150 = $15 de comissão |
| **Valor Fixo** | O parceiro ganha um valor fixo por venda | Custos previsíveis; ideal para produtos de alto volume e margem baixa | $25 por venda, independentemente do valor da venda |

**Comissões por porcentagem** escalonam naturalmente — os parceiros ganham mais quando indicam clientes de alto valor. Isso alinha seus incentivos aos seus e é o modelo mais comum (normalmente 5–15%)

A porcentagem é calculada no valor da venda, e não no preço de varejo: após preços de venda, preços para membros e vouchers, e sem frete, impostos e cartões-presente na compra. Por exemplo, um cliente compra produtos no valor de $150 com um voucher de 50%. Uma comissão de 10% seria de $7,50. Pagar com um cartão-presente ou crédito da loja não muda a comissão.

**Comissões fixas** funcionam bem para serviços, assinaturas ou programas de indicação em massa, onde você quer custos previsíveis por venda. Elas são fáceis de entender e orçar, mas podem subcompensar os parceiros que trazem grandes pedidos.

## Criando um Programa

Navegue até **Marketing > Programas de Parceria** e clique em **+ Adicionar Programa**.

### Configuração Passo a Passo

1. **Nome do Programa**
   Insira um nome descritivo visível para os parceiros (ex.: "Programa de Parceiros" ou "Nível de Influenciador").

2. **Slug**
   Um identificador amigável ao URL gerado automaticamente a partir do nome. Usado em URLs e referências internas. Você pode personalizá-lo se necessário.

3. **Descrição**
   Texto opcional explicando os benefícios e termos do programa. Os parceiros o veem ao revisar os programas nos quais podem se juntar.

4. **Tipo de Comissão**
   Selecione **Porcentagem** ou **Valor Fixo**.

5. **Valor da Comissão**
   - Para porcentagem: Insira um valor entre 0 e 100 (ex.: `10` para 10%)
   - Para valor fixo: Insira o valor em dólares por venda (ex.: `25.00` para $25)

6. **Dias do Prazo do Cookie**
   Quantos dias o cookie de rastreamento permanece ativo (1–365). Veja a seção abaixo para orientação.

7. **Auto-Aprovação de Parceiros**
   - **Marcado** — Novos parceiros se juntam automaticamente
   - **Desmarcado** — Você revisa e aprova manualmente cada aplicação

8. **Pagamento Mínimo**
   O saldo mínimo que um parceiro deve acumular antes de solicitar um pagamento (ex.: `50.00` para $50).

9. **Status**
   Defina como **Ativo** para aceitar novos parceiros e rastrear indicações.

10. **Salvar** o programa.

## Explicação do Prazo do Cookie

O prazo do cookie determina por quanto tempo o Spwig lembra que um cliente clicou no link de indicação de um parceiro.

### Como Funciona

1.

Um cliente clica no link de um parceiro
2.

O Spwig define um cookie de rastreamento no navegador do cliente
3.

Se o cliente completar uma compra **dentro do prazo do cookie**, a venda é atribuída ao parceiro
4.

Se o cookie expirar antes da compra, o afiliado não receberá comissão

### Escolhendo a Duração

| Duração | Caso de Uso | Cenário Típico |
|----------|----------|------------------|
| **1–7 dias** | Compras por impulso, vendas relâmpago | Bens de consumo rápido, ofertas por tempo limitado |
| **30 dias** | E-commerce padrão | Varejo online geral, recomendação padrão |
| **60–90 dias** | Compras ponderadas | Itens de maior valor, B2B, serviços |
| **180+ dias** | Ciclos de venda longos | Software corporativo, assinaturas, produtos de luxo |

**O padrão da indústria é de 30 dias.** Isso equilibra a atribuição justa para os afiliados com limites práticos de rastreamento. Durações mais curtas favorecem clientes que convertem rapidamente; durações mais longas dão tempo aos clientes para pesquisar e retornar para concluir a compra.

### Nota Técnica

A duração do cookie afeta apenas a **atribuição**. Comissões aprovadas permanecem válidas indefinidamente — a duração do cookie apenas determina se um pedido será creditado ao afiliado em primeiro lugar.

## Configurações de Aprovação Automática

A configuração de aprovação automática controla se novas solicitações de afiliados exigem revisão manual.

### Quando Ativar a Aprovação Automática

- **Programas públicos** — Você deseja expandir sua base de afiliados rapidamente, sem gargalos
- **Produtos de baixo risco** — O risco de fraude ou para a marca é mínimo
- **Programas de alto volume** — Você espera muitas solicitações e não pode revisar cada uma manualmente

### Quando Exigir Revisão Manual

- **Programas apenas por convite** — Você só aceita parceiros pré-avaliados
- **Programas premium** — Taxas de comissão altas ou benefícios exclusivos
- **Produtos sensíveis à marca** — Você precisa garantir que os afiliados estejam alinhados com os valores da sua marca
- **Prevenção de fraude** — Você deseja triar contas suspeitas

### Considerações de Segurança

A revisão manual de afiliados ajuda a prevenir:
- Esquemas de auto-referência (afiliados criando contas falsas para ganhar comissões)
- Violações de marca registrada (afiliados leiloando termos da sua marca em busca paga)
- Desalinhamento de marca (afiliados promovendo seus produtos em contextos inadequados)

Para a maioria das lojas, começar com **aprovação manual** é mais seguro. Você sempre pode ativar a aprovação automática mais tarde, após estabelecer padrões de confiança.

## Limite Mínimo de Pagamento

O limite mínimo de pagamento evita a sobrecarga administrativa de processar muitos pequenos pagamentos.

### Por Que Definir um Mínimo

- **Reduz taxas de transação** — Processadores de pagamento cobram por transação, então agrupar pagamentos economiza dinheiro
- **Simplifica a contabilidade** — Menos eventos de pagamento significam menos trabalho de conciliação
- **Padrão da indústria** — A maioria dos programas de afiliados tem mínimos ($25–$100)

### Limites Típicos

| Limite | Caso de Uso |
|-----------|----------|
| **$25–$50** | Programas de alto volume onde os afiliados atingem o mínimo rapidamente |
| **$50–$100** | Limite padrão para a maioria dos programas |
| **$100–$200** | Programas premium ou pagamentos internacionais com altas taxas de processamento |

### Equilibrando a Satisfação dos Afiliados

Definir o limite **muito alto** frustra afiliados que podem esperar meses para receber seu primeiro pagamento. Definir **muito baixo** cria sobrecarga administrativa e reduz suas margens com taxas.

**Recomendação:** Comece com $50. Isso é baixo o suficiente para que afiliados ativos o alcancem em suas primeiras vendas, mas alto o suficiente para agrupar pagamentos de forma eficiente.

### Sem Máximo

Não há saldo máximo — os afiliados podem acumular ganhos indefinidamente antes de solicitar um pagamento. Alguns afiliados preferem agrupar suas solicitações trimestralmente ou anualmente para planejamento fiscal.

## Gerenciamento do Status do Programa

Os programas podem estar em um de três status:


| Status | Descrição | Comportamento |
|--------|-------------|----------|
| **Ativo** | O programa está em execução | Aceita novos afiliados, rastreia referências e calcula comissões |
| **Pausado** | Desativado temporariamente | Afiliados existentes permanecem, mas não há novas inscrições; cookies de referência existentes ainda funcionam |
| **Arquivado** | Fechado permanentemente | Nenhum novo afiliado, nenhum novo rastreamento de referências; dados históricos preservados para relatórios |

### Quando pausar um programa

- Você está revisando taxas de comissão ou termos
- Você está acima do orçamento para pagamentos a afiliados neste trimestre
- Você está testando uma nova estrutura de programa e deseja impedir que novos afiliados se juntem ao antigo

Programas pausados ainda honram cookies de rastreamento existentes e comissões pendentes — você apenas está impedindo novos afiliados de se juntarem.

### Quando arquivar um programa

- Você substituiu o programa por uma nova estrutura
- O programa era de duração limitada (ex.: campanha sazonal)
- Você está consolidando vários programas em um único

Programas arquivados permanecem no banco de dados para relatórios históricos, mas são removidos das visões de gerenciamento ativo.

## Exemplos de Programas

### Exemplo 1: Programa de Influenciadores (Porcentagem)

| Campo | Valor |
|-------|-------|
| Nome | Programa de Influenciadores |
| Tipo de Comissão | Porcentagem |
| Valor da Comissão | 10 |
| Duração do Cookie (dias) | 30 |
| Aprovação Automática | Desmarcado (revisão manual) |
| Pagamento Mínimo | 50.00 |
| Status | Ativo |

**Caso de Uso:** Recrutar influenciadores de mídia social e criadores de conteúdo. A comissão de 10% escala com o valor do pedido, recompensando afiliados que atraem clientes de alto gasto. A aprovação manual garante que você avalie a audiência e o alinhamento de marca de cada influenciador.

### Exemplo 2: Programa de Referência em Massa (Fixo)

| Campo | Valor |
|-------|-------|
| Nome | Programa de Parceiros de Referência |
| Tipo de Comissão | Valor Fixo |
| Valor da Comissão | 25.00 |
| Duração do Cookie (dias) | 7 |
| Aprovação Automática | Marcado |
| Pagamento Mínimo | 100.00 |
| Status | Ativo |

**Caso de Uso:** Parcerias com sites de ofertas, agregadores de cupons e redes de referência que geram alto volume. A comissão fixa de $25 mantém os custos previsíveis, e a curta duração do cookie (7 dias) visa conversores rápidos. Aprovação automática habilitada, pois esses parceiros geralmente são autosserviço.

### Exemplo 3: Parceiro Premium (Alta Porcentagem)

| Campo | Valor |
|-------|-------|
| Nome | Nível de Parceiro Premium |
| Tipo de Comissão | Porcentagem |
| Valor da Comissão | 15 |
| Duração do Cookie (dias) | 90 |
| Aprovação Automática | Desmarcado |
| Pagamento Mínimo | 200.00 |
| Status | Ativo |

**Caso de Uso:** Programa exclusivo para afiliados de alto desempenho ou parceiros estratégicos. A comissão mais alta (15%) recompensa seu tráfego de qualidade, e a duração do cookie de 90 dias acomoda ciclos de consideração mais longos. Apenas aprovação manual — este é um nível por convite.

## Dicas

- Comece com uma **comissão por porcentagem** (5–15%) para a maioria dos programas — é mais fácil de explicar aos afiliados e escala naturalmente com o valor do pedido.
- Use **duração de cookie de 30 dias** como linha de base — é o padrão da indústria e equilibra atribuição justa com limites práticos de rastreamento.
- Habilite a **aprovação manual** inicialmente para avaliar afiliados, depois alterne para aprovação automática após estabelecer padrões de confiança e controles de fraude.
- Defina seu **pagamento mínimo** em $50–$100 para equilibrar a satisfação dos afiliados (não alto demais para alcançar) com a eficiência administrativa (não muitos pequenos pagamentos).
- Crie **programas separados** para diferentes segmentos de afiliados (influenciadores, sites de conteúdo, agregadores de ofertas) para que você possa rastrear o desempenho e ajustar comissões independentemente.
- Monitore o **painel de análises** regularmente para identificar afiliados de alto desempenho e ajustar as taxas de comissão para reter parceiros de topo.