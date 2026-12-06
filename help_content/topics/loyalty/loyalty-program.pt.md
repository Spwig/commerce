---
title: Programa de Fidelidade
---

O Programa de Fidelidade permite que você recompense os clientes por compras e engajamento com um sistema baseado em pontos. Os clientes ganham pontos, avançam por níveis e resgatam recompensas. Navegue até **Marketing > Programa de Fidelidade** no menu lateral do administrador.

![Painel de fidelidade](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Painel de Fidelidade

O painel fornece uma visão abrangente do seu programa de fidelidade:

### Métricas Principais

- **Total de Membros** — Clientes inscritos
- **Membros Ativos (30d)** — Membros que ganharam ou resgataram pontos nas últimas 30 dias
- **Pontos Pendentes** — Total de pontos não resgatados de todos os membros
- **Taxa de Resgate** — Percentual de pontos ganhos que foram resgatados
- **Pontos Ganhos (30d)** — Pontos ganhos nas últimas 30 dias
- **Pontos Resgatados (30d)** — Pontos resgatados nas últimas 30 dias
- **Média de Pontos/Membro** — Saldo médio de pontos por membro
- **Regras Ativas** — Número de regras de ganho ativas atualmente

### Ações Rápidas

O painel possui cartões de atalho para gerenciar todas as partes do programa:
- **Membros** — Visualizar e gerenciar membros de fidelidade
- **Níveis** — Configurar níveis de associação
- **Recompensas** — Configurar o catálogo de recompensas
- **Resgates** — Visualizar histórico de resgates
- **Regras** — Configurar como os pontos são ganhos
- **Emblemas** — Gerenciar emblemas de conquista
- **Campanhas** — Realizar campanhas de fidelidade especiais
- **Segmentos** — Criar segmentos de membros para direcionamento

### Gráficos e Análises

- **Tendência de Inscrição de Membros** — Novas inscrições de membros ao longo do tempo
- **Pontos Ganhos vs. Resgatados** — Rastrear o equilíbrio de pontos
- **Distribuição de Níveis** — Veja como os membros estão distribuídos pelos níveis

## Configurando o Programa

### Etapa 1: Criar Níveis

Níveis definem os níveis de associação com benefícios crescentes:

1. Navegue até **Fidelidade > Níveis**
2. Crie níveis como Prata, Prata, Ouro, Platina
3. Para cada nível, defina:
   - **Nome** — Nome de exibição do nível
   - **Classificação** — Ordem de classificação (menor classificação = nível mais baixo, por exemplo, Prata = 1, Prata = 2)
   - **Cor** — Cor de destaque visual exibida nos emblemas dos membros
   - **Pontos Mínimos Ganhos** — Pontos totais ganhos para qualificar para esse nível
   - **Valor Mínimo de Compra** — Valor total de compra para qualificar para esse nível
   - **Número Mínimo de Pedidos** — Número de pedidos para qualificar para esse nível
   - **Multiplicador de Pontos** — Taxa de ganho extra para membros nesse nível (ex.: 2.0 = 2x pontos)

Um membro qualifica-se para um nível se **algum** dos três limites for atingido. Você pode usar apenas um limite ou combinar os três.

### Etapa 2: Configurar Regras de Ganho

Regras definem como os clientes ganham pontos:

1. Navegue até **Fidelidade > Regras**
2. Crie regras usando um dos quatro tipos de regra:

| Tipo de Regra | Descrição | Exemplo |
|-----------|-------------|---------|
| **Gasto** | Pontos por valor gasto | 1 ponto por $1 |
| **Item** | Pontos por item comprado | 50 pontos por produto em uma categoria específica |
| **Ação** | Pontos para uma ação específica | 200 pontos para se cadastrar |
| **Evento** | Pontos para um evento do calendário | Pontos bônus para aniversário |

3. Configure configurações adicionais da regra:
   - **Escopo / Filtros de Escopo** — Limite a regra para produtos, categorias ou níveis de cliente específicos
   - **Valor Mínimo do Pedido** — Valor mínimo do carrinho para a regra se aplicar
   - **Níveis Permitidos** — Restrinja a regra a níveis de associação específicos
   - **É Exclusivo** — Quando ativado, essa regra não pode ser combinada com outras regras
   - **Dias de Pontos Pendentes** — Número de dias antes de os pontos ganhos ficarem disponíveis (útil para considerar janelas de devolução)
   - **Dias para Expirar Pontos** — Número de dias após ganhar antes que os pontos expiram (deixe em branco para nenhuma expiração)
   - **Data de Início / Fim** — Restrinja a regra a um período de datas

### Etapa 3: Configurar Recompensas

Recompensas são o que os clientes podem resgatar com seus pontos:

1. Navegue até **Fidelidade > Recompensas**
2. Crie recompensas como:
   - **Vale de $5** — 500 pontos
   - **Frete Grátis** — 300 pontos
   - **Desconto de 10%** — 1000 pontos

> **As recompensas de Código de Desconto não podem ser resgatadas no momento.** Uma recompensa com o **Tipo de Recompensa** definido como **Código de Desconto** — como os exemplos de Cupom de $5 de Desconto ou Desconto de 10% acima — atualmente falha ao ser resgatada.

O membro vê um erro claro e seus pontos são automaticamente devolvidos ao seu saldo, portanto nada é perdido, mas a recompensa ainda não está disponível para uso.

Esta é uma correção deliberada: o resgate costumava relatar sucesso enquanto silenciosamente descontava pontos e não emitia nada.

Se os membros mencionarem que um resgate "não está funcionando", é este o caso — não um novo problema.

As recompensas de desconto começarão a funcionar novamente em uma próxima versão.

Isso não afeta as recompensas de Frete Grátis, Produto Grátis ou Experiência/Benefício.

### Etapa 4: Criar Emblemas (Opcional)

Os emblemas reconhecem as conquistas dos clientes:

1. Navegue até **Fidelidade > Emblemas**
2. Crie emblemas para marcos:
   - **Primeira Compra** — Concedido após o primeiro pedido
   - **Grande Comprador** — Concedido após gastar $500 ou mais
   - **Cliente Fiel** — Concedido após 10 pedidos

Os emblemas podem incluir concessões de pontos bônus quando conquistados.

## Gerenciamento de Membros

### Lista de Membros

Visualize todos os membros do programa de fidelidade com seus:
- Nível e status atuais
- Saldo de pontos
- Data de inscrição
- Atividade recente

### Maiores Acumuladores de Pontos

O painel destaca seus membros mais ativos com uma tabela de classificação mostrando posição, nome, nível e pontos acumulados no período.

### Transações Recentes

Um registro de transações mostra toda a atividade recente de pontos. Os tipos de transação incluem:

| Tipo | Significado |
|------|---------|
| **Acúmulo** | Pontos creditados de uma compra elegível ou regra |
| **Resgate** | Pontos gastos em uma recompensa |
| **Bônus** | Pontos extras de um emblema, campanha ou concessão manual |
| **Ajuste** | Correção manual de pontos feita por um membro da equipe |
| **Revogação** | Pontos removidos (ex.: após cancelamento de pedido) |
| **Expiração** | Pontos que ultrapassaram sua data de expiração |

### Ajustes Manuais de Pontos

Você pode adicionar ou descontar pontos manualmente para qualquer membro:

1. Abra a página de detalhes do membro
2. Clique em **Ajustar Pontos**
3. Insira a quantidade de pontos (positivo para adicionar, negativo para descontar)
4. Insira um motivo para o ajuste
5. Clique em **Salvar**

O ajuste é registrado como uma transação e é visível no histórico de transações do membro.

## Campanhas

As campanhas de fidelidade permitem que você execute promoções especiais:
- **Finais de semana com pontos em dobro** — Aumente temporariamente as taxas de acúmulo
- **Eventos de pontos bônus** — Conceda pontos extras por ações específicas
- **Promoções de upgrade de nível** — Reduza o limite para avanço de nível

## Dicas

- Comece com regras de acúmulo simples (1 ponto por $1 gasto) e expanda ao longo do tempo.
- Defina limites de recompensa alcançáveis para manter os membros engajados — se as recompensas parecerem inalcançáveis, os membros perdem o interesse.
- Use emblemas para gamificar a experiência e incentivar comportamentos específicos.
- Monitore a Taxa de Resgate — um programa saudável tem uma taxa de resgate de 10-30%.
- Execute campanhas durante períodos de baixa atividade para aumentar o engajamento.
- Use o gráfico de Pontos Acumulados vs. Resgatados para garantir que seu programa seja sustentável.