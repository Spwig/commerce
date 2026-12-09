---
title: Funções e Permissões da Equipe
---

As funções da equipe permitem controlar exatamente o que cada membro da equipe pode ver e fazer — tanto no painel administrativo quanto no terminal de PDV. Defina funções com permissões específicas e, em seguida, atribua-as aos membros da equipe. Um usuário pode ter múltiplas funções, e suas permissões efetivas são a combinação de todas as funções atribuídas.

![Funções da equipe](/static/core/admin/img/help/staff-roles/role-list.webp)

## Como Funciona

1. Você cria **funções** que definem um conjunto de permissões (ex.: "Gerente de Pedidos", "Caixa")
2. Cada função controla dois tipos de acesso: **permissões do painel administrativo** e **permissões do PDV**
3. Você **atribui funções** aos membros da equipe a partir da página de perfil deles
4. As permissões efetivas de um membro da equipe são a **união** de todas as suas funções — se qualquer função conceder acesso, o usuário o terá
5. As permissões são **cacheadas** para desempenho e atualizadas automaticamente quando as funções mudam

## Funções Predefinidas

O Spwig inclui 7 funções integradas que cobrem as estruturas de equipe mais comuns. Estas não podem ser excluídas, mas você pode criar funções personalizadas para necessidades mais específicas.

| Função | Acesso | Descrição |
|--------|--------|-----------|
| **Proprietário da Loja** | Admin + PDV | Acesso total a tudo. Para o administrador principal da loja. |
| **Gerente da Loja** | Admin + PDV | Operações diárias — acesso total a produtos, pedidos, clientes, marketing e busca. Somente visualização para design, e-mail, pagamentos e configurações. |
| **Editor de Conteúdo** | Admin | Gerencia páginas, posts de blog, design e mídia. Somente visualização para produtos. |
| **Gerente de Pedidos** | Admin | Lida com pedidos, envio, devoluções e atendimento ao cliente. Somente visualização para produtos. |
| **Gerente de Marketing** | Admin | Gerencia promoções, vales, afiliados, programas de fidelidade e indicação. Somente visualização para produtos, clientes e mídia. |
| **Caixa** | Somente PDV | Equipe de PDV de linha de frente. Pode processar vendas e verificar saldos de cartões-presente. Sem descontos, reembolsos ou gestão de caixa. |
| **Caixa Sênior** | Somente PDV | Equipe de PDV experiente. Pode processar reembolsos, aplicar descontos (até 25%), gerenciar caixa e encerrar turnos. |

## Criando uma Função Personalizada

Navegue até **Configurações > Funções da Equipe** e clique em **Adicionar Função**.

### Configurações Gerais

| Configuração | Descrição |
|--------------|-----------|
| **Nome de Exibição** | O nome da função exibido no admin (ex.: "Equipe do Almoxarifado") |
| **Descrição** | Uma breve explicação do que esta função é destinada |
| **Ordem de Classificação** | Controla a ordem de exibição na lista de funções |
| **Ícone** | Escolha entre 20 ícones para identificar visualmente a função |
| **Cor do Emblema** | Cor usada para os emblemas da função (Azul, Verde, Laranja, Vermelho, Azul-Verde, Cinza) |
| **Painel Administrativo** | Alterna se esta função concede acesso ao backend administrativo |
| **Terminais de PDV** | Alterna se esta função concede acesso aos terminais de PDV |

### Categorias de Permissão do Admin

A aba de permissões do admin organiza todos os recursos da plataforma em 13 categorias. Para cada categoria, você define um dos três níveis de acesso:

- **Nenhum** — Sem acesso a esta área (itens do menu são ocultos)
- **Visualizar** — Acesso somente leitura (pode ver dados, mas não alterá-los)
- **Completo** — Acesso completo (pode visualizar, criar, editar e excluir)

![Categorias de permissão](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Categoria | O que Controla |
|----------|-----------------|
| **Catálogo de Produtos** | Produtos, categorias, marcas, atributos, estoque, armazéns, ativos digitais |
| **Pedidos e Cumprimento** | Pedidos, reembolsos, devoluções, envios, configuração de frete |
| **Clientes** | Perfis de clientes, segmentos, análises |
| **Conteúdo e Páginas** | Páginas, posts de blog, anúncios, formulários |
| **Design e Tema** | Temas, modelos de cabeçalho/rodapé, menus, tokens de design, CSS personalizado |
| **Marketing e Promoções** | Promoções, vales-presente, afiliados, fidelidade, indicações, feeds de produtos |
| **Biblioteca de Mídia** | Imagens, vídeos, pastas, tags |
| **Sistema de E-mail** | Contas de e-mail, modelos, fila de entrega |
| **Pagamentos e Faturamento** | Provedores de pagamento, transações, webhooks, assinaturas, taxas de câmbio |
| **Busca** | Configurações de busca, sinônimos, redirecionamentos, análises |
| **Configurações da Loja** | Configurações do site, geolocalização, mapeamentos de países, regras de negócio |
| **Gestão de PDV** | Terminais de PDV, turnos, movimentações de caixa, modelos de recibo |
| **Usuários e Funções** | Contas de usuários da equipe, funções, tokens de API |

Quando um usuário possui múltiplas funções, o nível de acesso **mais alto** prevalece. Por exemplo, se a Função A concede "Visualizar" para Produtos e a Função B concede "Completo", o usuário obtém acesso "Completo".

### Bandeiras de Permissão do PDV

Se a função conceder acesso ao PDV, a aba Permissões do PDV permite ajustar exatamente o que um operador de PDV pode fazer. Estas são separadas das permissões de administrador e são verificadas no terminal de PDV.

![Permissões do PDV](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grupo | Permissão | Descrição |
|-------|-----------|-------------|
| **Geral** | Acesso ao PDV | Pode usar o sistema de PDV em geral |
| **Vendas e Descontos** | Descontos Manuais | Pode aplicar descontos manuais por item ou no nível do carrinho |
| | % Máximo de Desconto | O maior percentual de desconto permitido (0–100) |
| | Substituição de Preço | Pode substituir os preços dos produtos no caixa |
| **Reembolsos e Anulações** | Processar Reembolsos | Pode processar reembolsos em pedidos de PDV |
| | Anular Pedidos | Pode anular pedidos de PDV do turno atual |
| **Vales-Presente** | Emitir Vales-Presente | Pode emitir novos vales-presente no caixa |
| | Verificar Saldo do Vale-Presente | Pode consultar saldos de vales-presente |
| **Gestão de Caixa** | Gestão de Caixa | Pode realizar operações de entrada e saída de caixa |
| | Abrir Gaveta de Caixa | Pode abrir a gaveta de caixa sem uma venda |
| | Encerrar Turnos | Pode encerrar turnos e realizar conciliação de caixa |
| **Relatórios** | Visualizar Relatórios de PDV | Pode visualizar relatórios de turno e resumos de vendas |
| **Estoque** | Ajustes de Estoque | Pode ajustar níveis de estoque (recebimento, dano, contagem, devolução) |

Para permissões booleanas, se **qualquer** uma das funções do usuário a ativar, o usuário a possui. Para o % Máximo de Desconto, o valor **mais alto** entre todas as funções se aplica.

## Gerenciando Membros da Equipe

Navegue para **Configurações > Gerenciamento de Equipe** para visualizar e gerenciar sua equipe.

### Lista de Equipe

A lista de equipe mostra todos os usuários com acesso de equipe. Para cada membro, você pode ver:
- **Nome e e-mail**
- **Funções atribuídas** (exibidas como badges coloridos)
- **Tipo de acesso** — Apenas Admin, Apenas PDV ou Ambos
- **Status de 2FA** — Se a autenticação de dois fatores está habilitada
- Status **Ativo/Inativo**

Use os filtros para filtrar por função, tipo de acesso ou status de 2FA.

### Atribuindo Funções à Equipe

1. Clique em um membro da equipe para abrir seu perfil
2. Na seção **Funções**, você verá cartões para cada função disponível
3. Clique no alternador em qualquer cartão de função para atribuí-la ou removê-la
4. As alterações têm efeito imediato — nenhum botão de salvar é necessário
5. O resumo de **Permissões Efetivas** abaixo mostra o resultado combinado de todas as funções atribuídas

### Adicionando um Novo Membro da Equipe

1. Navegue para **Configurações > Gerenciamento de Equipe** e clique em **Adicionar Membro da Equipe**
2. Insira o e-mail, nome e sobrenome do usuário
3. Defina uma senha temporária
4. Atribua uma ou mais funções
5. O usuário agora pode fazer login com o acesso que suas funções fornecem

## Clonando Funções

Para criar uma nova função com base em uma existente:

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
- **Configurações exclusivas do proprietário** — Apenas contas de superusuário podem usar estas, independentemente do que uma função permita:
  - Domínio e SSL (o endereço web da sua loja e o certificado de segurança)
  - Navegador de banco de dados, executor de consultas, backups e destinos de backup
  - Gerenciador de arquivos e logs do sistema
  - Migração de dados e sincronização da loja
  - O endereço do servidor de atualização
- **Contas de proprietário são protegidas** — Funcionários com acesso "Total" a Usuários e Funções podem gerenciar outros funcionários e atribuir funções, mas não podem editar uma conta de superusuário ou tornar alguém superusuário
- **Biblioteca de mídia** — Qualquer funcionário pode navegar pelas imagens. O upload requer acesso "Total" a uma área que usa imagens, como Catálogo ou Conteúdo. Editar ou excluir imagens requer acesso "Total" a Mídia.
- **Assistente de Configuração** — Requer acesso "Total" a Configurações. Funcionários sem esse acesso não veem o banner do assistente nem o link do menu.

### Funções para dar apenas a pessoas em quem você confia completamente

Algumas categorias são poderosas em "Total", devido ao que permitem que alguém faça:

- **Usuários e Funções** — Pode criar funções e atribuí-las a qualquer pessoa, incluindo a si mesmo, portanto, pode alcançar todas as outras categorias
- **Conteúdo** e **Design** — Pode adicionar HTML e JavaScript personalizados à sua loja virtual, que são executados para todos que visitam, incluindo você
- **Sistema e Atualizações** — Pode instalar componentes e atualizações da plataforma

Para todos os outros, dê o nível mais baixo que permita que eles façam seu trabalho.

### Terminal PDV

- **Barreira de login** — Apenas usuários com pelo menos uma função que tenha "Terminais PDV" habilitados podem fazer login no PDV
- **Alternativas de recursos** — Os botões e ações do PDV (estorno, desconto, anulação, etc.) são exibidos ou ocultados com base nas permissões de PDV mescladas do usuário
- **Limite de desconto** — O Desconto Máximo % impõe um limite rígido sobre o tamanho do desconto que um operador de PDV pode aplicar
- **Aplicação via API** — Todas as permissões do PDV são verificadas no lado do servidor na camada de API, não apenas na interface

## Dicas

- **Comece com funções predefinidas** — As 7 funções integradas cobrem a maioria das estruturas de equipe. Crie funções personalizadas apenas quando precisar de controles de acesso mais específicos.
- **Use o recurso de clonagem** — Quando precisar de uma função semelhante a uma existente, clone-a e ajuste, em vez de construir do zero.
- **Atribua múltiplas funções quando necessário** — Um funcionário que lida tanto com pedidos quanto com marketing pode ser atribuído às funções "Gerente de Pedidos" e "Gerente de Marketing". As permissões são combinadas automaticamente.
- **Separe o acesso administrativo e de PDV** — Caixas normalmente não precisam de acesso administrativo, e funcionários de escritório não precisam de acesso ao PDV. Use as alternativas de acesso para manter as coisas organizadas.
- **Defina limites de desconto para funcionários de PDV** — O Desconto Máximo % impede que caixes apliquem descontos excessivos. Defina-o como 0 para nenhum desconto, ou um limite razoável como 10–25% para funcionários seniores.
- **Revise as funções periodicamente** — À medida que sua equipe cresce, audite as atribuições de funções para garantir que os funcionários tenham o acesso mínimo necessário para seu trabalho. Remova funções quando as pessoas mudarem de cargo.
- **Habilite 2FA para funções sensíveis** — Funcionários com acesso a pagamentos, configurações ou gerenciamento de usuários devem ter a autenticação de dois fatores habilitada para segurança.