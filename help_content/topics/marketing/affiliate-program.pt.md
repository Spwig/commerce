---
title: Programa de Parceria
---

O programa de parceria permite que você recrute parceiros que promovam seus produtos e ganhem comissões nas vendas que eles gerarem. Os afiliados compartilham links de indicação únicos, e o Spwig rastreia automaticamente cliques, atribui pedidos e calcula comissões.

![Programas de parceria](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Como Funciona

1. Você cria um ou mais **programas de parceria** com taxas de comissão e regras
2. Os afiliados **se inscrevem** por meio de um portal público ou são adicionados manualmente
3. Cada afiliado recebe um **link de indicação único** com um código de rastreamento
4. Quando um cliente clica no link e faz uma compra, uma **comissão** é registrada
5. Você revisa e aprova as comissões, depois processa as **pagamentos**

## Criando um Programa

Navegue até **Marketing > Programas de Parceria** e clique em **Adicionar Programa**.

### Configurações do Programa

| Configuração | Descrição |
|---------|-------------|
| **Nome** | Nome do programa visível para os afiliados (ex.: "Programa de Parceiros") |
| **Tipo de Comissão** | **Porcentagem** do valor da venda ou **Valor Fixo** por venda |
| **Taxa de Comissão** | A porcentagem ou valor fixo que os afiliados ganham |
| **Prazo do Cookie** | Quantos dias o cookie de rastreamento de indicação dura (padrão: 30 dias) |
| **Mínimo para Pagamento** | Ganho mínimo antes que um afiliado possa solicitar um pagamento |
| **Auto-aprovação de Afiliados** | Aceitar automaticamente os pedidos de novo afiliado, ou exigir aprovação manual |
| **Status** | Ativo, pausado ou fechado |

### Tipos de Comissão

- **Porcentagem** — Os afiliados ganham uma porcentagem do que o cliente pagou pelos produtos, após todos os descontos e sem incluir frete e impostos (ex.: 10% dos produtos vendidos por $100 = $10 de comissão)
- **Fixo** — Os afiliados ganham um valor fixo por venda, independentemente do valor do pedido (ex.: $5 por venda)

## Gerenciando Afiliados

Navegue até **Marketing > Afiliados** para visualizar e gerenciar contas de afiliados.

### Detalhes do Afiliado

Cada afiliado possui:
- **Código do Afiliado** — Um código único usado nos URLs de indicação (gerado automaticamente ou personalizado)
- **Link de Indicação** — O URL de rastreamento completo que o afiliado compartilha (ex.: `seusite.com/?ref=CÓDIGO`)
- **Status** — Pendente, aprovado ou rejeitado
- **Forma de Pagamento** — Como o afiliado recebe os pagamentos (PayPal ou transferência bancária)
- **Membros do Programa** — Quais programas o afiliado pertence

### Adicionando Afiliados Manualmente

1. Clique em **Adicionar Afiliado**
2. Selecione uma conta de cliente existente ou crie uma nova
3. Atribua o afiliado a um ou mais programas
4. Defina o código do afiliado (ou deixe em branco para gerar automaticamente)

### Portal de Afiliados

Os afiliados acessam um portal visível ao público onde podem:
- Visualizar seu painel com ganhos e estatísticas de cliques
- Copiar seus links de indicação
- Rastrear o histórico de comissões
- Solicitar pagamentos

O URL do portal está automaticamente disponível em `/affiliate/` na sua loja.

## Rastreamento e Comissões

### Como o Rastreamento Funciona

1. Um cliente clica no link de indicação de um afiliado
2. Um cookie de rastreamento é definido no navegador do cliente (dura o tempo configurado no prazo do cookie)
3. Se o cliente fizer um pedido dentro do prazo do cookie, o pedido é atribuído ao afiliado
4. Um registro de comissão é criado com o status **Pendente**

### Status das Comissões

| Status | Descrição |
|--------|-------------|
| **Pendente** | Comissão registrada, aguardando revisão |
| **Aprovado** | Verificado e pronto para pagamento |
| **Recusado** | Comissão negada (ex.: pedido fraudulento ou item devolvido) |
| **Pago** | Comissão incluída em um pagamento concluído |

### Revisando Comissões

Navegue até **Marketing > Comissões** para revisar comissões pendentes:

1. Verifique os detalhes do pedido para verificar se a venda é legítima
2. Clique em **Aprovar** para confirmar, ou **Recusar** com uma justificativa
3. Comissões aprovadas se acumulam no saldo de pagamento do afiliado

## Pagamentos

Quando o saldo de comissão aprovado do afiliado atinge o limite mínimo de pagamento, você pode processar um pagamento.

### Processando Pagamentos

1.

Navegue até **Marketing > Pagamentos**
2.

Preserve todos os formatos de markdown, caminhos de imagens, blocos de código e termos técnicos.

Selecione afiliados com saldos disponíveis
3.

Escolha o método de pagamento:
   - **PayPal** — Enviar fundos diretamente para o e-mail PayPal do afiliado
   - **Transferência Bancária** — Registrar uma transferência bancária manual
4.

Confirme e processe o pagamento
5.

O status do pagamento é atualizado para **Concluído** e as comissões são marcadas como **Pagas**

### Provedores de Pagamento

O Spwig integra-se com provedores de pagamento para pagamentos automatizados:
- **PayPal** — Pagamentos em massa automatizados via API do PayPal
- **Airwallex** — Pagamentos internacionais com taxas de câmbio competitivas
- **Manual** — Registrar pagamentos processados fora do Spwig

## Links de Indicação

O link de indicação de cada afiliado segue este padrão:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Os afiliados também podem criar links para produtos ou categorias específicos:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

O parâmetro `ref` funciona em qualquer página — o cookie de rastreamento é definido independentemente da página de destino.

## Análise do Programa

O painel do programa de afiliados exibe:
- **Cliques Totais** — Quantas vezes os links de indicação foram clicados
- **Pedidos Totais** — Pedidos atribuídos a afiliados
- **Comissões Totais** — Soma de todas as comissões (pendentes, aprovadas e pagas)
- **Afiliados Ativos** — Número de afiliados aprovados que atualmente estão gerando indicações

## Dicas

- Comece com uma **comissão baseada em porcentagem** (5–15%) — ela escala naturalmente com o valor do pedido e é fácil para os afiliados entenderem.
- Defina uma **vida útil de cookie de 30 dias** como base — isso dá aos clientes tempo para retornar e concluir a compra, atribuindo ainda assim a venda ao afiliado.
- Ative a **aprovação automática** para programas públicos para reduzir a fricção, ou use a aprovação manual para programas apenas por convite, onde você deseja avaliar cada afiliado.
- Defina um **pagamento mínimo** razoável (por exemplo, $25–$50) para evitar o processamento de muitas transações pequenas.
- Personalize o **portal do afiliado** para corresponder à sua marca — os afiliados têm mais probabilidade de promover sua loja quando a experiência parece profissional.
- Monitore as comissões regularmente em busca de **padrões fraudulentos**, como autoindicações, taxas de devolução incomum ou volumes de cliques suspeitos.