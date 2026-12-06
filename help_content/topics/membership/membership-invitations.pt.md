---
title: Convidando Pessoas para uma Camada de Membros
---

Um convite permite que você (ou seus membros) traga uma pessoa específica para uma camada de membros por e-mail. É a melhor maneira de construir um círculo exclusivo, como um clube VIP ao qual as pessoas só podem entrar se forem convidadas. A pessoa recebe um e-mail com um link pessoal, faz login na sua conta e aceita.

## Como os Convites Funcionam

![Lista de convites](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Cada convite está vinculado a um **endereço de e-mail** e a uma **camada**.
- O e-mail contém um **link de uso único** que **expira após 14 dias**.
- O link só funciona para a conta que usa o **mesmo endereço de e-mail** para o qual o convite foi enviado. Se alguém encaminhar o e-mail, a pessoa que o receber não poderá reivindicar o convite, a menos que faça login com o endereço convidado.
- Uma vez aceito, um convite não pode ser usado novamente.

## Enviando um Convite a Partir do Admin

![Formulário de novo convite](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Vá para **Membros > Convites** e clique em **Adicionar Convite de Membro**.
2. Insira o **E-mail** da pessoa. **Nome** e **Sobrenome** são opcionais, mas um nome torna o e-mail mais pessoal.
3. Escolha a **Camada** para a qual a pessoa é convidada.
4. Clique em **Salvar**.

O Spwig cria o convite e envia o link imediatamente, e você verá uma confirmação, "Convite enviado para ...". Se o e-mail não puder ser enfileirado, você verá um aviso em vez disso. Nesse caso, verifique suas configurações de e-mail antes de tentar novamente.

A lista de **Convites** mostra o e-mail, a camada, a origem (**Admin** ou **Membro**), se foi aceito e quando expira, para cada convite. Use os filtros para encontrar convites aceitos ou para ver apenas aqueles enviados por membros. Abra um convite para ver quem o enviou, quando foi aceito e sua data de expiração. Esses detalhes são somente leitura.

> **Nota:** Um convite enviado por um admin conta como aprovação. Mesmo que a camada esteja definida como **Requer aprovação para entrar**, o convidado se torna membro assim que aceitar. Convidar alguém para uma camada paga concede diretamente, sem uma assinatura, da mesma forma que um comp (veja [Convertendo Clientes em Membros](managing-members)).

## Permitindo que Membros Convidem Outros

Você pode permitir que seus membros convidem seus amigos. Abra a camada (**Membros > Camadas**) e, na seção **Entrada e convites**, defina **Cota de convites de membro** para o número de convites que cada membro dessa camada pode ter pendentes de uma vez. O padrão de `0` desativa os convites de membros para essa camada.

- Um convite conta contra a cota de um membro até que seja **aceito** ou **expirado**. Depois disso, o membro recupera esse convite e pode enviar outro.
- Um membro só pode convidar pessoas para **a própria camada**.
- Apenas membros com uma associação ativa podem enviar convites.

Os membros enviam convites a partir de **Conta > Minha Associação**. Se tiverem convites restantes, uma caixa **Convidar um amigo** aparece, informando quantos restam. Eles digitam o e-mail do amigo e clicam em **Enviar convite**.

### Os Convites de Membros Devem Necessitar da Sua Aprovação?

Na mesma seção **Entrada e convites**, marque **Convites de membros requerem aprovação** se você quiser revisar os amigos antes que entrem. Quando o amigo convidado aceitar, ele não se torna membro imediatamente. Em vez disso, sua aceitação aparece na sua [fila de aprovação](membership-requests) para você aprovar ou rejeitar. Sem esta configuração, o convite de um membro concede a associação assim que é aceito. A única exceção é uma camada definida como **Requer aprovação para entrar**, onde convites de origem de membros também vão para a fila.

## O Que o Convidado Vê

1.

Eles abrem o link no e-mail.

Se não estiverem conectados, eles fazem login na sua conta primeiro (ou criam uma com o endereço de e-mail convidado).
2.

Uma página diz "Você está convidado" e nomeia a camada.

Eles clicam em **Aceitar convite** ou **Agora não** para deixar para depois.
3.

Eles veem uma mensagem de boas-vindas, ou 'Sua associação está pendente de aprovação' se o convite precisar da sua aprovação.

Se o link expirou ou já foi usado, o convidado vê 'Este convite não é mais válido'. Se eles estiverem conectados com um endereço de e-mail diferente, a página pede que entrem com o endereço para o qual o convite foi enviado.

Um convidado que já é membro ativo da mesma camada (ou de uma camada mais alta) não é rebaixado. O convite é simplesmente marcado como usado.

## Dicas

- Convites expiram após 14 dias. Se alguém perder o seu, envie um novo a partir de **Assinatura > Convites**.
- Peça aos convidados para entrarem com o mesmo endereço de e-mail que você convidou. A maioria dos relatos de 'este convite não funciona' vem de um desvio em relação ao endereço do seu perfil.
- Verifique se sua loja consegue enviar e-mails antes de convidar pessoas (veja as configurações da sua conta de e-mail). Sem isso, os convites para administradores não podem ser entregues.
- Uma cota pequena de membros (como 3 convites) torna sua assinatura exclusiva e mantém a comunidade gerenciável.
- Todo convite enviado ou aceito é registrado no log de auditoria do administrador.