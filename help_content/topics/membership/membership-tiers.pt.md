---
title: Configurando Níveis de Membros
---

Um nível é a base do seu programa de membros. Ele define quanto os membros desse nível pagam, se a adesão tem algum custo, se os clientes entram instantaneamente ou precisam da sua aprovação e quantos convites um membro pode distribuir. Este guia percorre todos os campos do formulário de nível.

Navegue até **Membros > Níveis** e clique em **Adicionar Nível de Membro** (ou **Novo Nível** no painel de controle).

![Formulário de nível de membros](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Detalhes Básicos

| Campo | Descrição |
|---|---|
| **Nome** | O nome do nível, exibido aos clientes (ex.: `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | Identificador compatível com URL, preenchido automaticamente a partir do nome |
| **Descrição** | Observações opcionais exibidas aos clientes na página Meu Membro |
| **Rank** | Números maiores têm prioridade — veja [Visão Geral de Membros](membership-overview) para entender por que isso é importante |
| **Ícone** | Uma classe de ícone Font Awesome (ex.: `fa-crown`) usada no distintivo do nível |
| **Cor** | Uma cor em hexadecimal (ex.: `#C9A227`) usada no distintivo do nível |
| **Ativado** | Desmarque para pausar o nível — os membros mantêm seu status, mas ninguém pode entrar e seu desconto deixa de ser oferecido |

## Preços

O campo **Modo de preço** determina como (e se) este nível recebe um preço melhor do que os demais:

| Modo | O que ele faz |
|---|---|
| **Sem preço de membro** | O nível existe apenas para acesso restrito — sem alteração de preço |
| **Percentual sobre o preço regular** | Todo produto elegível é descontado pelo **Percentual de desconto** definido (0–100) |
| **Lista de preços por produto** | Você define um preço explícito para cada produto individualmente, em **Membros > Preços de Membros** |

Se você escolher **Percentual sobre o preço regular**, preencha o **Percentual de desconto** — por exemplo, `15` para 15% de desconto. Se você escolher **Lista de preços por produto**, o campo de percentual de desconto é ignorado; em vez disso, vá para [Preços Exclusivos para Membros](member-pricing) para definir preços produto por produto.

Um nível controla **preços** e quem é elegível — ele não possui configurações de visibilidade próprias. Se um não-membro pode ver ou comprar um produto é configurado separadamente, por produto (ou em toda a loja) em **Membros > Restrições de Produto**, e pode opcionalmente exigir um nível específico — veja [Restrições Exclusivas para Membros](membership-gates).

## Membro Pago

Marque **Membro pago** para vender este nível como uma assinatura recorrente em vez de concedê-lo gratuitamente. Uma vez marcado, escolha um **Plano de assinatura** na lista suspensa — este é o mesmo mecanismo de planos de assinatura usado em outras partes do Spwig (veja [Planos de Assinatura](subscription-plans)). Um cliente entra em um nível pago assinando esse plano; o Spwig então concede e revoga a membresia automaticamente conforme o status da assinatura muda — você não precisa fazer nada mais para mantê-los sincronizados. Veja [Convertendo Clientes em Membros](managing-members) para saber exatamente como isso funciona e como ainda conceder manualmente um nível pago a um cliente.

Deixe **Membro pago** desmarcado para um nível gratuito — os clientes podem entrar sozinhos com um clique.

## Adesão e Convites

Esta seção controla como os clientes entram no nível.

| Campo | Descrição |
|---|---|
| **Exige aprovação para entrar** | Clientes não podem entrar diretamente em um nível gratuito. Eles clicam em **Solicitar acesso** e você os aprova ou rejeita em **Membros > Solicitações**. Deixe desmarcado para permitir que os clientes entrem em níveis gratuitos instantaneamente. Não tem efeito em níveis pagos, que são acessados por assinatura. |
| **Cota de convites de membros** | Quantos convites cada membro deste nível pode ter pendentes ao mesmo tempo. `0` (o padrão) significa que os membros não podem convidar ninguém. |
| **Convites de membros exigem aprovação** | Quando marcado, um amigo que aceita o convite de um membro vai para sua fila de aprovação em vez de se tornar membro imediatamente. |

Veja [Aprovando Solicitações de Membros](membership-requests) e [Convidando Pessoas para um Nível de Membros](membership-invitations) para os fluxos de trabalho completos.

## Links e Metadados

A seção recolhida **Links** contém uma **Camada de fidelidade vinculada** opcional — uma referência cruzada para uma camada no seu programa de pontos de fidelidade, apenas para sua própria contabilidade; ela não é sincronizada automaticamente.

A seção recolhida **Meta** exibe o UUID de referência interna da camada e os carimbos de data e hora, que normalmente você não precisará modificar.

## Dicas

- Dê ao plano de assinatura de uma camada paga um intervalo de faturamento que corresponda à forma como você realmente deseja reter membros — mensal é o mais fácil para começar e o mais fácil de cancelar se o preço precisar ser ajustado.
- Uma camada com o **Modo de precificação** definido como **Sem precificação de membros** ainda é útil por si só — use-a para uma camada de acesso puro, como "Acesso Antecipado", controlada por Portões de Produto em vez de por preço.
- Escolha números de rank com intervalos (10, 20, 30) em vez de números consecutivos, para que você possa inserir uma nova camada entre duas existentes mais tarde, sem precisar renumerar tudo.
- Alterar o modo de precificação ou a porcentagem de desconto de uma camada tem efeito imediato para todos os membros existentes dessa camada — não é necessário salvar novamente as individualidades de cada associação.
- Os membros existentes de uma camada desativada mantêm seu status de associação, mas [Precificação Exclusiva para Membros](member-pricing) e [Portões Exclusivos para Membros](membership-gates) deixam de tratá-los como elegíveis — desative uma camada apenas quando estiver pronto para isso.