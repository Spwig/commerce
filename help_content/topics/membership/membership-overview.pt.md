---
title: Visão Geral da Membros
---

A Membros permite que você execute um clube de membros sobre sua loja. Crie um ou mais **níveis** — como um nível gratuito "Amigos e Família" ou um nível pago "VIP" — e ofereça aos clientes de cada nível preços mais baixos, acesso exclusivo a certos produtos, ou ambos. Diferente do programa de fidelidade (no qual os clientes ganham pontos ao gastar), uma membresia é **concedida**: por você, por um cadastro autosserviço ou por uma assinatura de um plano pago.

![Painel de Membros](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Onde Encontrar a Membros

A Membros tem seu próprio grupo na barra lateral do admin, com seis áreas abaixo dele:

| Item da barra lateral | Para que serve |
|---|---|
| **Membros** (o próprio grupo) | Abre o painel — uma visão geral do seu programa de membros |
| **Membros** | A lista de todos os clientes que já tiveram uma membresia e seu status atual |
| **Níveis** | Criar e configurar os níveis aos quais os clientes podem pertencer |
| **Preços de Membros** | Preços explícitos por produto para níveis que usam uma lista de preços em vez de um desconto percentual |
| **Restrições de Produto** | Regras por produto para o que não-membros podem ver ou comprar |
| **Convites** | Convidar pessoas para um nível por e-mail e ver convites enviados por seus membros |
| **Solicitações** | A fila de aprovação para clientes que pediram para entrar em um nível que requer aprovação |

Clique em **Membros** na barra lateral para chegar ao painel mostrado acima. Os quatro cartões de estatísticas mostram seu total de membros, quantos estão atualmente **Ativos**, quantos estão **Pendentes** e quantos níveis você tem habilitados. Abaixo disso, a seção **Níveis** lista cada nível com seu modo de precificação e contagem de membros, e **Membros Recentes** mostra as concessões mais recentes com seu status. Os botões **Novo Nível** e **Todos os Membros** no topo são atalhos para as duas listas de admin que você usará mais.

## Como um Nível é Escolhido

Um cliente só pode pertencer a uma membresia de cada vez, mas seus níveis são independentes — você pode ter um nível gratuito e vários pagos. Cada nível tem uma **Classificação**: se você projetar um cenário em que um cliente possa se qualificar para mais de um nível, o nível com a classificação mais alta é aquele que o Spwig trata como autoritativo. Na prática, como um cliente detém um único registro de membresia, a classificação importa principalmente para seu próprio planejamento — dê ao seu melhor nível, o mais exclusivo, o número de classificação mais alto.

O efeito de uma membresia na precificação e visibilidade nunca é baseado em uma flag armazenada "é membro" — o Spwig sempre reconfere o registro ao vivo (seu status e data de expiração, e a assinatura vinculada para níveis pagos) no momento em que um preço é exibido ou uma compra é tentada. Isso significa que uma assinatura expirada ou uma membresia cancelada para de desbloquear preços de membros imediatamente, sem nada restante para limpar.

## As Quatro Coisas que um Programa de Membros Controla

1. **Precificação** — membros podem pagar menos que o preço público. Veja [Configurando Níveis de Membros](membership-tiers) para saber como configurar isso por nível, e [Precificação Exclusiva para Membros](member-pricing) para saber como o desconto é calculado e cobrado.
2. **Visibilidade e acesso à compra** — você pode ocultar um preço, bloquear uma compra ou ocultar um produto inteiramente de não-membros. Veja [Restrições Exclusivas para Membros](membership-gates).
3. **Quem se torna membro** — você concede a partir da lista de Clientes, o cliente se junta sozinho, você ou seus membros enviam um convite, ou o cliente pede para entrar e você aprova. Veja [Convertendo Clientes em Membros](managing-members), [Convidando Pessoas para um Nível de Membros](membership-invitations) e [Aprovando Solicitações de Membros](membership-requests).
4. **Membros paga via assinatura** — um nível pode ser vendido como um plano de assinatura recorrente, com a membresia concedida e revogada automaticamente conforme o status da assinatura muda.

- Comece com um plano gratuito antes de criar os planos pagos — é a maneira mais rápida de confirmar que suas escolhas de preços e restrições parecem corretas para um cliente real antes de qualquer troca financeira.
- Quer um clube seletivo?

Marque **Exige aprovação para entrar** em um plano e revise os solicitantes em **Membros > Solicitações**, ou convide pessoas diretamente em **Membros > Convites**.
- Desativar um plano (desmarcando **Ativado**) é reversível e impede imediatamente que ele conceda seu desconto ou restrições — use-o para pausar um plano sem excluir seu histórico.
- Se você também opera o programa de pontos de fidelidade, o campo opcional **Nível de fidelidade vinculado** em um plano de membro é apenas uma referência cruzada para seus próprios registros; ele não sincroniza pontos ou status automaticamente.
- Conceda acesso a toda esta área a membros específicos da equipe por meio de **Funções de Equipe**, na categoria de permissão **Membros**, sem torná-los administradores completos.