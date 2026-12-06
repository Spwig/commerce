---
title: Convertendo Clientes em Membros
---

Um cliente se torna membro de uma de cinco maneiras: você concede isso a eles a partir da lista de Clientes, eles se juntam a uma camada gratuita por conta própria, assinam o plano de uma camada paga, aceitam um convite ou solicitam acesso e você aprova. Este guia cobre as três primeiras em detalhes e resume as outras, além de como ler o status de uma associação.

## Concedendo uma Associação a partir do Admin

Navegue para **Clientes > Todos os Clientes**, selecione um ou mais clientes usando as caixas de seleção, escolha **Converter em membro** no menu suspenso **Ação** e clique em **Ir**.

![Converter clientes em membros](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Na tela de confirmação, escolha a **Camada de associação** a ser concedida e clique em **Conceder Associação**. Algumas coisas a saber:

- **Camadas pagas podem ser concedidas como cortesia.** Escolher uma camada paga aqui a concede diretamente, sem que o cliente passe pelo checkout ou por uma assinatura — isso é sinalizado no seletor de camadas como "concede como cortesia". Use isso para associações promocionais, amostras para a imprensa ou gestos de boa vontade.
- **Membros já ativos da camada escolhida são ignorados.** Se você selecionar um cliente que já possui uma associação ativa na camada que você escolher, o Spwig não altera seu registro, em vez de duplicá-lo ou reiniciá-lo — você verá um resumo de quantas foram concedidas versus ignoradas.
- **Conceder uma camada diferente move o cliente para ela.** Se um cliente selecionado já pertence a uma camada diferente, esta ação o move para a camada recém-escolhida.

Cada concessão feita desta forma é registrada no log de auditoria do admin, incluindo quem concedeu e quando.

## Associação de Autoatendimento

Os clientes gerenciam sua própria associação em **Conta > Minha Associação** (`/account/membership/`), acessível a partir do painel da conta deles após o login.

- **Camadas gratuitas** exibem um botão **Juntar-se à Gratuita**. Clicar nele ativa a associação imediatamente — sem etapa de aprovação, sem pagamento.
- **Camadas gratuitas que exigem aprovação** exibem um botão **Solicitar acesso** em vez disso. Após clicar nele, o cliente vê **Solicitação pendente** até que você decida. Veja [Aprovando Solicitações de Associação](membership-requests).
- **Camadas pagas** exibem um botão **Assinar**, que leva o cliente ao produto vinculado ao plano de assinatura daquela camada. Eles completam um checkout de assinatura normal; assim que o Spwig marca aquela assinatura como **Ativa** (ou **Teste**), a associação é concedida automaticamente — você não precisa fazer nada do seu lado.
- Se o cliente já possui uma associação, a página exibe sua camada atual e um selo **Plano Atual** em vez de um botão de juntar-se/assinar para aquela camada.
- Membros cuja camada tem uma cota de convites e que têm convites restantes também veem uma caixa **Convidar um amigo**. Veja [Convidando Pessoas para uma Camada de Associação](membership-invitations).

## Convites

Você também pode convidar alguém por e-mail a partir de **Associação > Convites**. Eles recebem um link de uso único (válido por 14 dias) para a página de aceitação de **Conta > Minha Associação** e se tornam membros quando aceitam. Veja [Convidando Pessoas para uma Camada de Associação](membership-invitations).

## Como as Associações Pagas Permanecem Sincronizadas com as Assinaturas

A associação de uma camada paga é um espelho do status de sua assinatura vinculada:

- A assinatura se torna **Ativa** ou entra em **Teste** → a associação é concedida (ou reativada) automaticamente.
- A assinatura é **Cancelada** ou **Expirada** → a associação expira automaticamente.

Esta reconciliação é executada sempre que o registro da assinatura é salvo, portanto, não há uma etapa separada para "sincronizar" associações — uma assinatura cancelada para de desbloquear preços de membro e acesso restrito assim que o cancelamento entrar em vigor.

## Entendendo o Status da Associação

Cada associação (**Associação > Membros**, ou o link **Membros** no painel) exibe um de cinco status:

| Status | Significado |
|---|---|
| **Livre** | Nenhum nível concedido — estado padrão do cliente |
| **Pendente** | Reservado; nada atualmente produz este status. Um cliente aguardando aprovação tem uma *solicitação* (veja **Membros > Solicitações**), não uma membresia pendente. Eles se tornam **Ativos** assim que você aprovar |
| **Ativo** | A membresia está ativa — o cliente obtém preços de membro e passa por qualquer restrição para o seu nível |
| **Expirado** | A data de expiração da membresia passou, ou sua assinatura vinculada terminou |
| **Cancelado** | A membresia foi explicitamente cancelada |

Apenas membresias **Ativas** (que não passaram da data de expiração) contam para preços de membro e restrições — um cliente com qualquer outro status é tratado exatamente como um não membro.

## Dicas

- Use **Converter em membro** para onboarding em massa — por exemplo, concedendo a seus clientes existentes de maior gasto uma membresia VIP cortesia de uma só vez, filtrando primeiro a lista de Clientes e, em seguida, selecionando todos os resultados.
- Uma membresia paga cortesia se comporta identicamente a uma assinada para fins de preços e restrições — a única diferença é que não há assinatura impulsionando sua expiração, então ela permanece ativa até que você a altere.
- Direcione os clientes para **Conta > Minha Membresia** em seus próprios e-mails de onboarding ou banners do site — é o único lugar onde eles podem ver seu status e se juntar ou assinar sem entrar em contato com você.
- Se um cliente disser que seu preço de membro não está aparecendo, verifique primeiro seu status em **Membros > Membros** — um registro **Expirado** ou **Cancelado** é a causa mais comum.
- Delegue toda esta área para a equipe de suporte sem torná-los administradores completos — conceda a categoria de permissão **Membros** sob **Funções de Equipe**.