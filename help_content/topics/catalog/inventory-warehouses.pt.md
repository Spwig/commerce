---
title: Inventário e Armazéns
---

O sistema de armazéns permite gerenciar o inventário em vários locais, definir prioridades de atendimento e acompanhar os níveis de estoque em tempo real. Navegue até **Produtos > Armazéns** na barra lateral de administração para gerenciar seus locais de armazém.

![Lista de armazéns](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Armazéns

### Lista de Armazéns

A página de armazéns exibe todos os seus locais de inventário como cartões com:

- **Nome e código** — Identificador do armazém (ex.: "Armazém Principal", código "MAIN-WH")
- **Região de vendas** — Atribuição de região geográfica
- **Badges de status** — Ativo/inativo, local de varejo
- **Estatísticas** — Produtos em estoque, prioridade de atendimento, porcentagem de buffer de estoque
- **Localização** — Cidade e país
- **Última atualização** — Quando os níveis de estoque foram modificados pela última vez

### Criando um armazém

1. Clique em **+ Adicionar Armazém**
2. Preencha as **Informações Básicas**:
   - **Nome** — Rótulo descritivo (ex.: "Armazém Leste dos EUA")
   - **Código** — Identificador curto e único (ex.: "US-EAST") — deve ser único entre todos os armazéns
   - **Região de Vendas** — Atribua a uma região geográfica para roteamento de atendimento
   - **Ativo** — Ative para incluir no atendimento
3. Preencha a seção **Endereço** com o endereço completo do armazém
4. Configure as **Configurações de Atendimento**:
   - **Prioridade de Atendimento** — Números maiores = maior prioridade para o atendimento de pedidos
   - **Porcentagem de Buffer de Estoque** — Porcentagem do estoque a ser reservada como buffer de segurança (0–100)
   - **Local de Envio** — Opcionalmente, vincule a um local de retirada se este armazém suportar retirada pelo cliente
5. Configure a **Exibição para o Cliente** (opcional):
   - **Nome de Exibição** — Rótulo voltado para o cliente (ex.: "Enviado da Austrália"). Deixe em branco para usar o nome do armazém.
   - **Mostrar no Frontend** — Exibir a origem deste armazém para os clientes nas páginas de produto
6. Configure **POS / Loja de Varejo** (opcional):
   - **Local de Varejo** — Marque se este armazém também funciona como loja física com terminais POS
   - **Nome de Exibição POS** — Nome curto exibido na interface POS
   - **Grupo da Loja** — Atribua a um grupo de loja POS para herança de configurações
7. Adicione as **Informações de Contato** se necessário (nome, e-mail, telefone)
8. Clique em **Salvar**

### Prioridade de Atendimento

Quando um pedido chega, o sistema seleciona o melhor armazém com base em:

1. **Valor de prioridade** — Armazéns com prioridade mais alta são preferidos
2. **Disponibilidade de estoque** — Deve ter estoque suficiente
3. **Correspondência de região** — Armazéns na região do cliente são preferidos

Por exemplo, se você tiver um armazém nos EUA (prioridade 100) e um armazém na UE (prioridade 60), os pedidos dos EUA serão atendidos primeiro pelo armazém dos EUA.

### Buffer de Estoque

O buffer de estoque reserva uma porcentagem do inventário que não será vendida online. Isso é útil para:
- Lojas de varejo físico que precisam de estoque na loja
- Estoque de segurança para evitar vendas excessivas
- Inventário reservado para pedidos de atacado

Um buffer de 10% em 100 unidades significa que apenas 90 unidades estão disponíveis para pedidos online.

## Itens de Estoque

Os itens de estoque representam o inventário físico de um produto específico em um armazém específico.

### Visualizando Níveis de Estoque

1. Clique no **ícone de estoque** em qualquer cartão de armazém para ver seus itens de estoque
2. Ou navegue até a aba **Inventário** de um produto para ver o estoque em todos os armazéns

Cada item de estoque mostra:
- **Nome do produto** e variante (se aplicável)
- **Em mãos** — Inventário físico total
- **Alocado** — Quantidade reservada para pedidos pendentes
- **Disponível** — Em mãos menos alocado (o que pode ser vendido)

### Como os pedidos alteram seu estoque

O Spwig mantém esses números alinhados com o status de cada pedido:

| O que acontece | Em mãos | Alocado | Disponível |
|---|---|---|---|
| Um cliente faz um pedido | Permanece o mesmo | Aumenta | Diminui |
| Você marca o pedido como Enviado ou Entregue | Diminui | Diminui | Permanece o mesmo |
| Você cancela o pedido antes do envio | Permanece o mesmo | Diminui | Aumenta |
| Você define um pedido enviado de volta para Processamento | Aumenta | Aumenta | Permanece o mesmo |

Se você cancelar um pedido após ele ter sido despachado, os produtos não são devolvidos ao estoque.

Adicione-os manualmente quando eles voltarem e puderem ser vendidos novamente.

Ao contar seu estoque, conte também os produtos dos pedidos que ainda não foram despachados. Eles ainda estão **em estoque**.

### Adicionando estoque

1. Navegue até **Produtos > Itens de Estoque** e clique em **+ Adicionar Item de Estoque**, ou
2. Abra o formulário de edição de um produto e use a seção **Itens de Estoque** no final
3. Selecione o **produto** e o **armazém** (e, opcionalmente, uma **variação** para produtos variáveis)
4. Insira a quantidade **em estoque**
5. Defina o **limiar de estoque baixo** — este limiar por item aciona um alerta de estoque baixo
6. Salve

### Movimentações de Estoque

Toda alteração no estoque é registrada como uma **movimentação de estoque**:

| Tipo de Movimentação | Descrição |
|----------------------|-----------|
| **Recebimento** | Novo estoque recebido do fornecedor |
| **Venda** | Estoque deduzido para um pedido concluído |
| **Devolução** | Estoque devolvido por um cliente |
| **Ajuste** | Correção manual (discrepância na contagem) |
| **Transferência** | Movido entre armazéns |
| **Reserva** | Mantido temporariamente para um carrinho ativo |
| **Danos** | Registrado como danificado ou perdido |
| **Recontagem** | Corrigido para corresponder a uma contagem física do estoque |

As movimentações de estoque fornecem um histórico completo de alterações no estoque. Além da ação **Atualizar os níveis de estoque**, o Spwig também oferece ações em lote na lista de Itens de Estoque para transferir, escrever fora e recontar estoque em muitos itens de uma vez — veja [Ações em Lote de Estoque](/help/stock-bulk-actions).

## Rastreamento de Estoque nos Produtos

### Ativando o rastreamento de estoque

Na seção **Estoque** de um produto:

1. Ative **Rastrear Estoque** para habilitar a gestão de estoque para este produto
2. Defina o **limiar de estoque baixo** — aciona alertas no painel quando o estoque em qualquer armazém cair abaixo deste nível
3. Configure **Permitir Encomendas fora de estoque** se quiser aceitar pedidos quando estiver sem estoque
4. Defina opcionalmente uma **Ação de Estoque Esgotado** para substituir o comportamento do site ou categoria para este produto específico

Após ativar o rastreamento, gerencie as quantidades reais de estoque usando a seção **Itens de Estoque** no final do formulário do produto, ou através de **Produtos > Itens de Estoque**.

### Estoque em Múltiplos Armazéns

Ao ativar o rastreamento de estoque, a aba de Estoque mostra os níveis de estoque em todos os armazéns em uma tabela resumo:

- Total em estoque em todos os locais
- Demonstrativo por armazém
- Quantidades disponíveis após reservas e alocações

## Alertas de Estoque Baixo

O sistema monitora automaticamente os níveis de estoque e alerta você quando:
- Um produto cai abaixo de seu **limiar de estoque baixo**
- Um produto atinge **estoque disponível zero**

Alertas de estoque baixo aparecem em:
- O **Painel de Controle da Loja** na seção Ações Necessárias
- Na lista de produtos com um indicador visual

## Dicas

- Comece com um único armazém e adicione mais à medida que o negócio cresce.
- Defina prioridades de atendimento com base na velocidade e no custo de envio para cada região.
- Use buffer de estoque para lojas físicas para garantir a disponibilidade de estoque no chão.
- Revise regularmente as movimentações de estoque para identificar perdas ou discrepâncias.
- Defina os limiares de estoque baixo com base no tempo de reposição — se leva 2 semanas para reposicionar, defina o limiar para cobrir 2 semanas de vendas.
- Ative o rastreamento de estoque antes de ir ao ar para evitar vendas excessivas.