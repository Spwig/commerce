---
title: Funções e Permissões da Equipe
---

As funções da equipe permitem que você controle exatamente o que cada membro da equipe pode ver e fazer — tanto no painel de administração quanto no terminal de vendas. Defina funções com permissões específicas e, em seguida, atribua-as aos funcionários. Um usuário pode ter várias funções e suas permissões efetivas são a combinação de todas as funções atribuídas.

![Funções da equipe](/static/core/admin/img/help/staff-roles/role-list.webp)

## Como Funciona

1. Você cria **funções** que definem um conjunto de permissões (por exemplo, "Gerente de Pedidos", "Caixa")
2. Cada função controla dois tipos de acesso: **permissões do painel de administração** e **permissões do terminal de vendas"
3. Você **atribui funções** aos funcionários a partir da página do perfil deles
4. As permissões efetivas de um funcionário são a **união** de todas as suas funções — se alguma função conceder acesso, o usuário o terá
5. As permissões são **armazenadas em cache** para desempenho e atualizadas automaticamente quando as funções mudam

## Funções Predefinidas

O Spwig inclui 7 funções internas que cobrem as estruturas mais comuns da equipe. Essas não podem ser excluídas, mas você pode criar funções personalizadas para necessidades mais específicas.

| Função | Acesso | Descrição |
|------|--------|-------------|
| **Proprietário da Loja** | Admin + POS | Acesso total a tudo. Para o administrador principal da loja. |
| **Gerente da Loja** | Admin + POS | Operações do dia a dia — acesso total a produtos, pedidos, clientes, marketing e pesquisa. Apenas leitura para design, e-mail, pagamentos e configurações. |
| **Editor de Conteúdo** | Admin | Gerencia páginas, postagens de blog, design e mídia. Apenas leitura para produtos. |
| **Gerente de Pedidos** | Admin | Trata pedidos, envio, devoluções e atendimento ao cliente. Apenas leitura para produtos. |
| **Gerente de Marketing** | Admin | Gerencia promoções, cupons, afiliados, programas de fidelidade e indicação. Apenas leitura para produtos, clientes e mídia. |
| **Caixa** | Apenas POS | Funcionários da linha de frente do terminal de vendas. Pode processar vendas e verificar o saldo de cartões-presente. Nenhuma descontos, devoluções ou gestão de dinheiro. |
| **Caixa Sênior** | Apenas POS | Funcionários experientes do terminal de vendas. Pode processar devoluções, aplicar descontos (até 25%), gerenciar dinheiro e encerrar turnos. |

## Criando uma Função Personalizada

Navegue até **Configurações > Funções da Equipe** e clique em **Adicionar Função**.

### Configurações Gerais

| Configuração | Descrição |
|---------|-------------|
| **Nome Exibido** | O nome da função exibido no painel de administração (por exemplo, "Funcionário do Armazém") |
| **Descrição** | Uma explicação breve do que essa função serve |
| **Ordem de Classificação** | Controla a ordem de exibição na lista de funções |
| **Icone** | Escolha entre 20 ícones para identificar visualmente a função |
| **Cor do Crachá** | Cor usada para crachás de funções (Azul, Verde, Laranja, Vermelho, Turquesa, Cinza) |
| **Painel de Administração** | Ative ou desative se essa função concede acesso ao painel de administração |
| **Terminals de Vendas** | Ative ou desative se essa função concede acesso aos terminais de vendas |

### Categorias de Permissões do Painel de Administração

A aba de permissões do painel de administração organiza todos os recursos da plataforma em 13 categorias. Para cada categoria, você define um dos três níveis de acesso:

- **Nenhum** — Nenhum acesso a essa área (os itens do menu estão ocultos)
- **Visualizar** — Acesso somente leitura (você pode ver os dados, mas não pode alterá-los)
- **Total** — Acesso completo (você pode visualizar, criar, editar e excluir)

![Categorias de permissões](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Categoria | O que ele controla |
|----------|-----------------|
| **Catálogo de Produtos** | Produtos, categorias, marcas, atributos, estoque, armazéns, ativos digitais |
| **Pedidos e Atendimento** | Pedidos, reembolsos, devoluções, envios, configuração de envio |
| **Clientes** | Perfis de clientes, segmentos, análises |
| **Conteúdo e Páginas** | Páginas, posts de blog, anúncios, formulários |
| **Design e Tema** | Temas, modelos de cabeçalho/rodapé, menus, tokens de design, CSS personalizado |
| **Marketing e Promoções** | Promoções, cupons, afiliados, fidelidade, indicações, feeds de produtos |
| **Biblioteca de Mídia** | Imagens, vídeos, pastas, tags |
| **Sistema de E-mails** | Contas de e-mail, modelos, fila de entrega |
| **Pagamentos e Cobrança** | Provedores de pagamento, transações, webhooks, assinaturas, taxas de câmbio |
| **Busca** | Configurações de busca, sinônimos, redirecionamentos, análises |
| **Configurações da Loja** | Configurações do site, geolocalização, mapeamento de países, regras de negócio |
| **Gerenciamento de PDV** | Terminais de PDV, turnos, movimentações de caixa, modelos de recibo |
| **Usuários e Perfis** | Contas de usuários da equipe, perfis, tokens de API |

Quando um usuário tem vários perfis, o **nível de acesso mais alto** vence. Por exemplo, se o Perfil A conceder "Visualizar" aos Produtos e o Perfil B conceder "Total", o usuário terá acesso "Total".

### Flags de Permissão do PDV

Se o perfil conceder acesso ao PDV, a guia Permissões do PDV permite ajustar exatamente o que um operador do PDV pode fazer. Essas permissões são separadas das permissões do administrador e são verificadas no terminal do PDV.

![Permissões do PDV](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grupo | Permissão | Descrição |
|-------|-----------|-------------|
| **Geral** | Acesso ao PDV | Pode usar o sistema do PDV em todos os lugares |
| **Vendas e Descontos** | Descontos Manuais | Pode aplicar descontos manuais em itens ou no carrinho |
| | Desconto Máximo % | A porcentagem de desconto mais alta permitida (0–100) |
| | Substituição de Preço | Pode substituir os preços dos produtos no caixa |
| **Reembolsos e Cancelamentos** | Processar Reembolsos | Pode processar reembolsos em pedidos do PDV |
| | Cancelar Pedidos | Pode cancelar pedidos do PDV do turno atual |
| **Cartões Presente** | Emitir Cartões Presente | Pode emitir novos cartões presentes no caixa |
| | Consultar Saldo do Cartão Presente | Pode verificar o saldo dos cartões presentes |
| **Gestão de Dinheiro** | Gestão de Dinheiro | Pode realizar operações de entrada e saída de dinheiro |
| | Abrir Gaveta de Caixa | Pode abrir a gaveta de caixa sem uma venda |
| | Encerrar Turnos | Pode encerrar turnos e realizar a conciliação de caixa |
| **Relatórios** | Ver Relatórios do PDV | Pode ver relatórios de turno e resumos de vendas |
| **Estoque** | Ajustes de Estoque | Pode ajustar os níveis de estoque (recebimento, danos, recontoagem, devolução) |

Para permissões booleanas, se **algum** dos perfis do usuário estiver habilitado, o usuário terá acesso a ele. Para o Desconto Máximo %, o **maior** valor entre todos os perfis aplica-se.

## Gerenciamento de Funcionários

Navegue até **Configurações > Gerenciamento de Funcionários** para visualizar e gerenciar sua equipe.

### Lista de Funcionários

A lista de funcionários mostra todos os usuários com acesso de equipe. Para cada membro, você pode ver:
- **Nome e e-mail**
- **Perfis atribuídos** (mostrados como faixas coloridas)
- **Tipo de acesso** — Apenas Admin, Apenas PDV, ou Ambos
- **Status de 2FA** — Se a autenticação de dois fatores estiver habilitada
- **Status Ativo/Inativo**

Use os filtros para estreitar por perfil, tipo de acesso ou status de 2FA.

### Atribuindo Perfis aos Funcionários

1. Clique em um funcionário para abrir seu perfil
2. Na seção **Perfis**, você verá cartões para cada perfil disponível
3. Clique no interruptor de qualquer cartão de perfil para atribuir ou remover
4. As alterações entram em vigor imediatamente — não é necessário salvar
5. O resumo **Permissões Efetivas** abaixo mostra o resultado combinado de todos os perfis atribuídos

### Adicionando um Novo Funcionário

1. Navegue até **Configurações > Gerenciamento de Funcionários** e clique em **Adicionar Funcionário**
2. Insira o e-mail, nome e sobrenome do usuário
3. Defina uma senha temporária
4. Atribua um ou mais perfis
5. O usuário agora pode entrar com o acesso que seus perfis proporcionam

## Clonagem de Perfis

Para criar um novo perfil baseado em um existente:

1.

Abra a função que deseja copiar
2.

Clique em **Clonar Função** na parte inferior da página
3.

Uma nova função é criada com todas as mesmas permissões
4.

Renomeie-a e ajuste as permissões conforme necessário
5.

Salve a nova função

Isso é útil quando você precisa de uma função semelhante a uma existente, com pequenas diferenças — por exemplo, um "Gerente Júnior" baseado em "Gerente da Loja", mas com menos permissões.

## Como as Permissões São Aplicadas

### Painel Administrativo

- **Visibilidade do menu** — As seções da barra lateral são ocultas para categorias em que o usuário tem acesso "Nenhum"
- **Acesso à página** — Tentar visitar uma página restrita exibe um erro de permissão
- **Restrições de ação** — Com acesso "Visualizar", os botões de editar e excluir são ocultados e as ações de salvar são bloqueadas
- **Bypass de superusuário** — As contas de superusuário sempre têm acesso total, independentemente das atribuições de função
- **Configurações exclusivas do proprietário** — Domínio e SSL (o endereço web da sua loja e o certificado de segurança) só podem ser gerenciados por contas de superusuário. Nenhuma função concede isso, independentemente dos níveis de permissão.
- **Assistente de Configuração** — Requer acesso "Total" às Configurações. Colaboradores sem esse acesso não veem o banner do assistente nem o link do menu.

### Terminal PDV

- **Controle de login** — Apenas usuários com pelo menos uma função que tenha "Terminais PDV" habilitados podem fazer login no PDV
- **Alternativas de recursos** — Os botões e ações do PDV (estorno, desconto, anulação, etc.) são exibidos ou ocultados com base nas permissões de PDV mescladas do usuário
- **Limite de desconto** — O Desconto Máximo % impõe um limite rígido sobre o tamanho do desconto que um operador de PDV pode aplicar
- **Aplicação via API** — Todas as permissões do PDV são verificadas no servidor na camada de API, e não apenas na interface

## Dicas

- **Comece com funções predefinidas** — As 7 funções integradas cobrem a maioria das estruturas de equipe. Crie funções personalizadas apenas quando precisar de controles de acesso mais específicos.
- **Use o recurso de clonagem** — Quando precisar de uma função semelhante a uma existente, clone-a e ajuste, em vez de construir do zero.
- **Atribua múltiplas funções quando necessário** — Um colaborador que lida tanto com pedidos quanto com marketing pode ser atribuído às funções "Gerente de Pedidos" e "Gerente de Marketing". As permissões são combinadas automaticamente.
- **Separe o acesso administrativo e o acesso ao PDV** — Operadores de caixa geralmente não precisam de acesso administrativo, e funcionários de escritório não precisam de acesso ao PDV. Use as alternativas de acesso para manter as coisas organizadas.
- **Defina limites de desconto para funcionários do PDV** — O Desconto Máximo % impede que operadores de caixa apliquem descontos excessivos. Defina-o como 0 para nenhum desconto, ou um limite razoável, como 10–25%, para funcionários seniores.
- **Revise as funções periodicamente** — À medida que sua equipe cresce, audite as atribuições de funções para garantir que os funcionários tenham o acesso mínimo necessário para suas funções. Remova funções quando as pessoas mudarem de cargo.
- **Ative a 2FA para funções sensíveis** — Funcionários com acesso a pagamentos, configurações ou gerenciamento de usuários devem ter a autenticação de dois fatores habilitada para segurança.