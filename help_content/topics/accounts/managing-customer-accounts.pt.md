---
title: Gerenciando Contas de Clientes
---

As contas de clientes permitem que os comerciantes rastreiem informações do cliente, histórico de pedidos e preferências. Navegue até **Clientes > Todos os Clientes** na barra lateral de administração para gerenciar as contas de clientes.

![Adicionar Cliente](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Compreendendo Contas de Clientes vs Perfis de Clientes

**Contas de Clientes** são as credenciais de login (e-mail/senha) armazenadas no modelo User. **Perfis de Clientes** armazenam informações adicionais do cliente, como número de telefone, data de nascimento, preferências e análises. Cada conta de cliente possui um perfil correspondente que armazena esses dados estendidos.

Quando você gerencia clientes na administração, está trabalhando com Perfis de Clientes que se vinculam a contas de User nos bastidores.

## Visualizando Todos os Clientes

A lista de clientes mostra todos os clientes registrados com métricas principais:

| Coluna | Descrição |
|--------|-------------|
| **Usuário** | Nome e endereço de e-mail do cliente |
| **Status de Afiliado** | Se o cliente também é um parceiro afiliado |
| **Valor do Cliente** | Valor total gasto pelo cliente (codificado por cores) |
| **Segmento do Cliente** | Segmento RFM (Champion, Loyal, At Risk, etc.) |
| **Total de Pedidos** | Número de pedidos concluídos |
| **Dias Desde o Último Pedido** | Recência da última compra |
| **Cliente VIP** | Selo se o cliente for marcado como VIP |

### Filtrando Clientes

Use a barra lateral de filtros para reduzir a lista:

- **Tipo de Conta** — Convidado ou Registrado
- **Status de Afiliado** — É Afiliado, Não Afiliado, Afiliado Pendente, Ativo, Suspenso, Rejeitado
- **Layout do Painel** — Layout de painel preferido do cliente
- **Criado Em** — Filtrar por data de registro

### Buscando Clientes

Use a barra de pesquisa para encontrar clientes por:
- Nome de usuário
- Endereço de e-mail
- Nome
- Sobrenome
- Número de telefone

### Ações em Lote

Selecione um ou mais clientes e use o menu suspenso **Ação** para aplicar operações em lote:

- **Atualizar métricas do cliente** — Recalcula análises, LTV e pontuações RFM para os clientes selecionados
- **Exportar dados do cliente** — Baixa um arquivo CSV com dados de perfil, pedidos e análises
- **Converter para Afiliado** — Cria um perfil de afiliado para os clientes selecionados (pendente de revisão)
- **Enviar e-mail de convite de ativação** — Envia um e-mail de conversão de convidado para registrado para as contas de convidados selecionadas

## Visualizando Detalhes do Cliente

Clique no nome de um cliente para visualizar seu perfil completo. A página de detalhes do cliente mostra:

![Detalhes do Cliente](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Seção de Informações do Cliente

Detalhes básicos de contato e status da conta:
- **Usuário** — Link para a conta User subjacente
- **Telefone** — Número de telefone do cliente
- **Data de Nascimento** — Para verificação de idade e promoções de aniversário

### Informações B2B / Empresa

Para clientes empresariais, você pode registrar:
- **Nome da Empresa** — Nome do negócio ou empresa
- **CNPJ / Número de IVA** — Número de registro fiscal ou de IVA do negócio
- **Cliente Empresarial** — Marque esta opção para classificar a conta como B2B

Esses campos ajudam você a gerenciar clientes de atacado e comércio separadamente dos clientes de varejo.

### Preferências do Painel

Como o cliente personalizou seu painel de conta:
- **Layout do Painel** — Visualização em grade, lista ou compacta
- **Mostrar Histórico de Pedidos** — Se o histórico de pedidos aparece no painel
- **Mostrar Lista de Desejos** — Se a lista de desejos aparece no painel
- **Mostrar Produtos Recentes** — Se os produtos visualizados recentemente aparecem
- **Mostrar Recomendações** — Se as recomendações de produtos aparecem

### Preferências de Comunicação

Status de opt-in do cliente para várias comunicações:
- **Inscrito na Newsletter** — Optou por receber newsletters gerais
- **E-mails de Marketing** — Optou por receber e-mails promocionais
- **Notificações de Pedido** — Optou por receber atualizações de status do pedido

### Análises do Cliente

Resumos somente leitura do comportamento e valor do cliente:
- **Resumo de Análise de Clientes** — Pontuações RFM, segmento, valor vitalício
- **Resumo de Comportamento de Compra** — Frequência de pedidos, valor médio do pedido, categorias preferidas
- **Resumo de Engajamento** — Último login, taxas de abertura de e-mail, atividade no site

Esses campos de análise são calculados automaticamente e não podem ser editados manualmente. Consulte [Compreendendo a Análise de Clientes](customer-analytics.md) para mais detalhes.

## Criando uma Conta de Cliente

Os comerciantes podem criar manualmente contas de clientes para pedidos por telefone, retiradas na loja ou para pré-registrar clientes de atacado.

1. Clique em **+ Adicionar Perfil de Cliente** no canto superior direito
2. Preencha os campos obrigatórios e opcionais:

| Campo | Obrigatório | Descrição |
|-------|----------|-------------|
| **Usuário** | Sim | Selecione uma conta de Usuário existente ou crie uma nova |
| **Telefone** | Não | Número de telefone do cliente |
| **Data de Nascimento** | Não | Para verificação de idade e campanhas de aniversário |
| **Nome da Empresa** | Não | Nome da empresa para clientes B2B |
| **CNPJ / Número de IVA** | Não | Número de identificação fiscal da empresa |
| **Cliente Empresarial** | Não | Marque para indicar como uma conta B2B |

### Criando um Novo Usuário ao Adicionar um Perfil

Se o cliente ainda não tiver uma conta de Usuário:
1. Clique no ícone **+** ao lado do campo Usuário
2. Insira o **endereço de e-mail** do cliente (isso se tornará seu nome de usuário)
3. Opcionalmente, insira o **primeiro nome** e o **sobrenome**
4. Opcionalmente, defina uma **senha**
5. Marque **Enviar e-mail de redefinição de senha** se você não definiu uma senha
6. Salve a conta de Usuário
7. Complete os campos do Perfil do Cliente
8. Clique em **Salvar**

### E-mails de Boas-vindas

Após criar uma conta de cliente:
- Se você definiu uma senha, o cliente pode fazer login imediatamente com essa senha
- Se você não definiu uma senha, o sistema envia um e-mail de redefinição de senha para que o cliente possa definir sua própria senha
- Você pode acionar manualmente um e-mail de boas-vindas através do sistema de e-mail em **Marketing > Campanhas de E-mail**

## Editando Informações do Cliente

Para atualizar os detalhes do cliente:
1. Navegue até **Clientes > Todos os Clientes**
2. Clique no nome do cliente
3. Modifique os campos que deseja atualizar
4. Clique em **Salvar**

### O Que Você Pode Editar

**Dados de Contato:**
- Nome (via a conta de Usuário)
- Endereço de e-mail (via a conta de Usuário)
- Número de telefone
- Data de nascimento

**Informações B2B:**
- Nome da empresa
- CNPJ / Número de IVA
- Sinalizador de cliente empresarial

**Preferências:**
- Layout do painel e configurações de visibilidade

### O Que Você Não Pode Editar

Esses campos são calculados automaticamente com base no comportamento do cliente:
- Total gasto / Valor do cliente
- Contagem de pedidos
- Segmento do cliente (Campeão, Fiel, Em Risco, etc.)
- Pontuações RFM
- Previsões de valor vitalício
- Data do último pedido
- Resumos de análise

Se esses campos parecerem incorretos, verifique os dados subjacentes dos pedidos ou acione uma recálculo manual em **Clientes > Análise** → **Recalcular Métricas**.

## Notas do Cliente

Adicione notas internas sobre clientes para rastrear problemas de suporte, solicitações VIP ou tarefas de acompanhamento.

### Adicionando uma Nota

1. Abra o perfil de um cliente
2. Role até a seção **Notas do Cliente** (pode ser uma aba separada)
3. Clique em **+ Adicionar Nota**
4. Preencha os detalhes da nota:

| Campo | Descrição |
|-------|-------------|
| **Tipo de Nota** | Geral, Problema de Suporte, Reclamação, Elogio, Serviço VIP, Acompanhamento Necessário, Problema de Pagamento, Problema de Envio |
| **Título** | Resumo curto da nota |
| **Conteúdo** | Conteúdo detalhado da nota |
| **Requer Acompanhamento** | Marque se isso requer ação |
| **Data de Acompanhamento** | Data limite para o acompanhamento |
| **Concluído** | Marque quando o acompanhamento for concluído |

### Tipos de Notas


| Tipo | Caso de Uso |
|------|----------|
| **Nota Geral** | Qualquer observação geral sobre o cliente |
| **Problema de Suporte** | Registro de um ticket ou problema de suporte |
| **Reclamação** | Reclamação do cliente para rastreamento e resolução |
| **Elogio** | Feedback positivo sobre o cliente ou seu feedback sobre você |
| **Serviço VIP** | Solicitações de tratamento especial para clientes VIP |
| **Acompanhamento Necessário** | Tarefas que precisam de ação até uma data específica |
| **Problema de Pagamento** | Notas sobre problemas ou disputas de pagamento |
| **Problema de Envio** | Notas sobre problemas de envio ou solicitações especiais de entrega |

### Visualizando o Histórico de Notas

Todas as notas aparecem em ordem cronológica no perfil do cliente. Cada nota mostra:
- Data e hora de criação
- Criado por (nome do membro da equipe)
- Selo do tipo de nota
- Título e conteúdo
- Status de acompanhamento, se aplicável

### Notas Internas vs. Visíveis ao Cliente

Todas as notas de clientes são **apenas internas** por padrão — os clientes nunca veem essas notas. Elas são exclusivas para a comunicação da equipe do comerciante.

Se você precisar se comunicar com o cliente, use o sistema de e-mail em **Marketing > Campanhas de E-mail** ou adicione um comentário de pedido no pedido específico.

## Convertendo Convidado em Cliente Registrado

Clientes convidados são criados automaticamente quando alguém conclui o checkout sem criar uma conta. Seu nome de usuário segue o padrão `guest_10374`, onde o número é um ID único.

Para converter um convidado em um cliente registrado:

1. Navegue até **Clientes > Todos os Clientes**
2. Pesquise o convidado pelo endereço de e-mail do pedido
3. Clique no perfil do cliente convidado
4. Clique no link **Usuário** para editar a conta de Usuário subjacente
5. Altere o **nome de usuário** de `guest_10374` para o endereço de e-mail real do cliente
6. Altere o **e-mail** para corresponder
7. Opcionalmente, adicione **nome** e **sobrenome**
8. Marque **Enviar e-mail de redefinição de senha** para que o cliente possa definir uma senha
9. Clique em **Salvar**

O cliente agora pode fazer login com seu endereço de e-mail e verá seus pedidos anteriores de convidado em seu histórico de pedidos.

### Por que Converter Clientes Convidados?

- Pedidos de convidados não contam para análises ou segmentos de clientes
- Convidados não podem rastrear pedidos ou acessar o histórico de pedidos
- Converter convidados aumenta o número de clientes registrados e melhora a precisão das análises
- Clientes registrados têm mais probabilidade de fazer compras repetidas

## Desativando vs. Excluindo Contas

### Desativando uma Conta de Cliente

A desativação impede o login, preservando todos os dados:

1. Abra o perfil do cliente
2. Clique no link **Usuário** para editar a conta de Usuário
3. **Desmarque "Ativo"**
4. Clique em **Salvar**

**O que acontece:**
- O cliente não pode fazer login
- O histórico de pedidos é preservado
- O cliente pode ser reativado mais tarde marcando "Ativo" novamente
- As análises e métricas permanecem intactas

**Use a desativação para:**
- Suspender contas temporariamente devido a disputas de pagamento
- Bloquear clientes abusivos
- Clientes que solicitaram parar de receber acesso, mas não excluir dados

### Excluindo uma Conta de Cliente

A exclusão remove a conta e pode deixar o histórico de pedidos órfão:

1. Abra o perfil do cliente
2. Role até o final e clique em **Excluir**
3. Confirme a exclusão

**O que acontece:**
- A conta do cliente é removida permanentemente
- O Perfil do Cliente é excluído
- O histórico de pedidos pode ficar órfão (os pedidos existem, mas não estão vinculados a um cliente)
- Não pode ser desfeito

**Use a exclusão para:**
- Solicitações de exclusão de dados GDPR/CCPA (exporte os dados primeiro)
- Contas de teste que nunca deveriam ter existido
- Contas duplicadas criadas por engano

### Conformidade com o GDPR

Antes de excluir uma conta de cliente em resposta a uma solicitação do GDPR:

1. Navegue até **Clientes > Todos os Clientes**
2. Selecione o cliente
3. Use a ação **Exportar Dados** para gerar uma exportação completa de dados
4. Envie a exportação para o cliente, se ele tiver solicitado
5. Em seguida, prossiga com a exclusão

A exportação inclui: perfil do cliente, histórico de pedidos, endereços, notas e dados de análise.

## Dicas


- **Use filters to identify high-value customers** — Filter by Customer Value to find your Champions and VIPs
- **Review customer notes regularly** — Check for open follow-up tasks at least weekly
- **Don't manually edit analytics** — Let the system calculate RFM scores and segments automatically
- **Convert guests proactively** — After a guest makes a second purchase, reach out and offer to create a proper account
- **Use deactivate instead of delete** — Deactivation preserves data and can be reversed if needed
- **Add notes during support calls** — Document support interactions so other team members have context
- **Set follow-up dates** — Use the follow-up task system in notes to ensure nothing falls through the cracks
- **Respect communication preferences** — Never send marketing emails to customers who've opted out