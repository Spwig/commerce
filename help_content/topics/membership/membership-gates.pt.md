---
title: Restrições Exclusivas para Membros
---

Uma restrição controla o que um não membro pode ver ou fazer em um produto específico, independentemente do preço. Use uma restrição quando quiser que um produto seja reservado para membros — seja ocultando seu preço, bloqueando o botão de compra ou ocultando o produto por completo.

## Os Três Modos de Restrição

Navegue até **Membros > Restrições de Produto**, encontre (ou adicione) o produto que deseja restringir e escolha um **Modo exclusivo para membros**:

| Modo | O que um não membro vê |
|---|---|
| **Aberto para todos** | Sem restrição — o padrão para todos os produtos |
| **Ocultar preço de não membros** | A página do produto e as listagens mostram o produto, mas o preço fica oculto até que o cliente seja um membro qualificado |
| **Mostrar preço, bloquear compra por não membros** | O preço é visível, mas adicionar ao carrinho e finalizar a compra são bloqueados para não membros |
| **Ocultar produto completamente de não membros** | O produto não aparece em nenhum lugar onde um não membro o veria — listagens, busca ou um link direto |

Opcionalmente, defina um **Nível obrigatório** — deixe em branco para permitir que *qualquer* membro ativo passe pela restrição, ou escolha um nível específico (por exemplo, apenas VIP) para que outros membros sejam tratados da mesma forma que não membros para este produto específico.

## Escolhendo um Modo: O Compromisso com SEO

**Ocultar preço** e **Mostrar preço, bloquear compra** mantêm o produto descobrível — ele é indexado pelos mecanismos de busca, aparece no seu sitemap e feeds de produtos, e pode gerar tráfego orgânico e interesse "teaser" mesmo de pessoas que ainda não são membros. Esta é geralmente a melhor escolha se você quiser que a exclusividade em si faça parte do seu marketing.

**Ocultar produto completamente** remove o produto das listagens da loja, da busca e (porque não é renderizado para visitantes anônimos) efetivamente da indexação dos mecanismos de busca também. Escolha esta opção apenas quando um produto realmente não deve ser descoberto pelo público em geral — por exemplo, um catálogo comercial interno, ou uma linha de produtos sob embargo até o lançamento.

Se você não tiver certeza, comece com **Ocultar preço** ou **Mostrar preço, bloquear compra** — você sempre pode apertar para **Ocultar completamente** depois, mas recuperar a visibilidade perdida na busca após ocultar um produto é mais lento.

## Padrão da Loja

Por padrão, todos os produtos são **Abertos para todos**. Para tornar a *loja inteira* exclusiva para membros em um único lugar, defina o **Modo exclusivo para membros em toda a loja** em **Configurações do Site > E-Commerce** (opcionalmente combinando com um **Nível obrigatório em toda a loja**). Todos os produtos então herdam essa restrição — exceto produtos que possuem sua própria restrição, que sempre sobrepõem o padrão da loja (incluindo definir um produto individual de volta para **Aberto para todos**).

## Como Funciona a Qualificação

Um visitante "qualifica" para uma restrição quando possui uma associação ativa (veja [Visão Geral de Membros](membership-overview) para o que conta como ativo) e, se a restrição especificar um **Nível obrigatório**, sua associação estiver exatamente naquele nível. Um visitante qualificado vê o produto exatamente como um produto sem restrição — preço completo, totalmente comprável, totalmente visível.

## Exemplo: Lançamento com Acesso Antecipado

**Cenário:** Uma nova linha de produtos deve ser visível e comprável apenas pelo seu nível VIP durante suas primeiras duas semanas.

1. Publique o produto normalmente.
2. Vá para **Membros > Restrições de Produto**, selecione o produto e defina o **Modo exclusivo para membros** como **Ocultar produto completamente de não membros**.
3. Defina o **Nível obrigatório** como `VIP`.
4. Após o fim da janela de acesso antecipado, mude o modo de volta para **Aberto para todos** para torná-lo disponível em toda a loja.

## Dicas

- Uma porta é independente da [Preço para Membros](member-pricing) — você pode restringir a visibilidade de um produto sem oferecê-lo com desconto para membros, e vice-versa.
- Se um produto deve permanecer totalmente visível, mas recompensar os membros com um preço mais baixo, você nem precisa de uma porta — o Preço para Membros cuida disso sozinho.
- Combine o **Nível Obrigatório** com o seu nível mais alto para criar um verdadeiro "exclusivo VIP", distinto dos níveis inferiores que recebem apenas descontos.
- Revise os produtos com portas periodicamente — um produto deixado em **Esconder totalmente** após o fim de uma janela promocional fica invisível para os clientes que talvez você queira que o visitem.
- As portas são aplicadas por produto, e não por categoria — para restringir uma categoria inteira, aplique o mesmo modo em cada produto dela.