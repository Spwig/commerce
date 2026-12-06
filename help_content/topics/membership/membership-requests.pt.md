---
title: Aprovação de Solicitações de Membro
---

Alguns níveis funcionam melhor quando você escolhe quem entra: um programa comercial para empresas verificadas, um clube de fundadores ou uma área de membros que você deseja manter seletiva. Marque um nível como **Requer aprovação para entrar**, e os clientes solicitarão acesso em vez de entrar na hora. Em seguida, você revisa cada solicitação.

## Ativando a Aprovação para um Nível

![Seção de adesão e convites do formulário de nível](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Vá para **Membros > Níveis** e abra o nível (ou adicione um novo).
2. Na seção **Adesão e convites**, marque **Requer aprovação para entrar**.
3. Clique em **Salvar**.

Como um cliente entra em cada tipo de nível:

| Configuração do nível | O que o cliente vê em Minha Membrosia |
|---|---|
| Gratuito, sem aprovação | **Entrar Grátis**, o que o torna membro imediatamente |
| Gratuito, **Requer aprovação para entrar** | **Solicitar acesso**, o que vai para a sua fila |
| Pago | **Assinar**, o que o leva para o checkout da assinatura |

> **Nota:** Níveis pagos são acessados por assinatura, portanto **Requer aprovação para entrar** afeta apenas níveis gratuitos. Níveis que não estão habilitados não são exibidos para os clientes.

## O Que os Clientes Fazem

Em **Conta > Minha Membrosia**, o cliente clica em **Solicitar acesso** no nível. O botão então muda para um selo de **Solicitação pendente**, e eles não podem apresentar uma segunda solicitação para o mesmo nível enquanto a primeira estiver aguardando. Eles não são membros e não recebem preços ou acesso de membro até você aprovar.

## Revisando Solicitações

![Fila de solicitações](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Abra **Membros > Solicitações**. Cada linha mostra o cliente, o nível, o status (**Pendente**, **Aprovado** ou **Rejeitado**), quando foi apresentada e quem a revisou. Filtre por **Status** para ver apenas solicitações **Pendentes**, ou por nível se você gerenciar vários. Você pode pesquisar pelo nome de usuário ou e-mail do cliente.

1. Marque as solicitações que deseja decidir.
2. Escolha uma ação no menu suspenso **Ação**:
   - **Aprovar solicitações selecionadas (concede membrosia)** torna cada cliente membro do nível e envia um e-mail informando sobre isso.
   - **Rejeitar solicitações selecionadas** as recusa e envia ao cliente um aviso de recusa.
3. Clique em **Ir**. Uma mensagem informa quantas solicitações foram aprovadas ou rejeitadas.

Apenas solicitações **Pendentes** são processadas. Se você selecionar uma solicitação que já foi decidida, ela permanece inalterada, para que dois membros da equipe revisando ao mesmo tempo não processem nada duas vezes. As colunas **Revisado por** e **Revisado em** registram quem decidiu e quando.

> **Nota:** Você precisa de permissão para alterar membrosias para aprovar ou rejeitar. Se você não vir as ações, peça ao proprietário da loja para dar acesso ao seu papel em **Papéis de Equipe > Membrosia** (veja [Papéis de Equipe](staff-roles)).

## Solicitações que Vêm de Convites

Quando um membro convida um amigo para um nível que requer aprovação (ou quando **Convites de membros requerem aprovação** está marcado), a aceitação do amigo também cai nesta fila como uma solicitação pendente. A nota nela diz "Aceitou um convite de membro." Aproveite-a exatamente da mesma forma. Veja [Convidando Pessoas para um Nível de Membrosia](membership-invitations).

## Dicas

- Verifique a fila regularmente. Os clientes só veem um selo de **Solicitação pendente** até você decidir, portanto, um processamento rápido faz uma boa primeira impressão. O item **Solicitações** no grupo lateral **Membros** leva você diretamente lá.
- Filtre a lista para **Pendente** primeiro, depois selecione tudo e revise o restante de relance.
- Rejeitar não bloqueia o cliente permanentemente. Eles podem ver **Solicitar acesso** novamente depois e pedir novamente, então avise-os separadamente se houver um motivo pelo qual não devem.
- Se você quiser deixar uma pessoa específica entrar sem nenhuma solicitação, use **Converter para membro** na lista de Clientes (veja [Convertendo Clientes em Membros](managing-members)), ou envie um [convite](membership-invitations).
- Aprovações e rejeições são registradas no log de auditoria do administrador.