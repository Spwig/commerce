---
title: Configurando as Definições da Loja
---

As Definições da Loja é o local central para configurar a identidade, localização, marca e preferências operacionais da sua loja. Navegue até **Configurações > Definições da Loja** para começar.

![aba de configurações da loja](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Aba Geral

A **aba Geral** contém as configurações principais da identidade da sua loja.

### Identidade da Loja

- **Nome da Loja** — O nome exibido nos títulos das páginas, e-mails e no cabeçalho do painel de administração.
- **Slogan** — Uma breve descrição da sua loja, usada em SEO e compartilhamento em redes sociais.
- **URL do Site** — O endereço web público da sua loja. É usado em e-mails, geração de sitemap e construção de links.
- **URL da Loja sem Interface** — Apenas para lojas cujos clientes compram em um site separado conectado pelo API Spwig. Insira o endereço desse site, por exemplo `https://shop.example.com`. Quando os clientes solicitam redefinição de senha lá, o link no e-mail abre esse site. Deixe em branco se os clientes comprarem na sua loja Spwig.

### Informações de Contato

- **E-mail de Contato** — Recebe notificações de pedidos e é exibido nas comunicações com os clientes.
- **Número de Telefone** — Número de telefone opcional exibido no rodapé e nos e-mails.

### Endereço da Empresa

Digite o seu endereço completo (rua, cidade, estado, CEP, país). Isso é usado para:
- Cálculos da origem do envio
- Cálculos de impostos
- Requisitos legais e notas fiscais

## Marca

### Logotipo

Faça o upload do logotipo da sua loja (PNG ou SVG recomendado, ~200x50px com fundo transparente). O logotipo aparece em:
- O cabeçalho da loja
- Modelos de e-mail
- O painel de administração

### Ícone da Página (Favicon)

Faça o upload de um favicon quadrado (ICO ou PNG, 32x32px). Ele aparece como:
- O ícone da aba do navegador
- O ícone de favorito
- O ícone da tela inicial do celular

## Localização

### Idioma Padrão

Escolha o idioma principal da sua loja entre 10 opções suportadas:

| Idioma | Código |
|----------|------|
| Inglês | en |
| Espanhol | es |
| Francês | fr |
| Alemão | de |
| Português | pt |
| Japonês | ja |
| Chines Simplificado | zh-hans |
| Chines Tradicional | zh-hant |
| Russo | ru |
| Árabe | ar |

O idioma padrão controla o idioma da interface do administrador e o fallback para o conteúdo da loja.

### Fuso Horário

Selecione o fuso horário da sua loja para obter datas e horários de pedidos precisos, promoções agendadas e relatórios.

### Moeda

- **Moeda Padrão** — A moeda principal para preços e contabilidade.
- **Múltiplas Moedas** — Ative para permitir que os clientes vejam preços na moeda preferida deles com conversão automática usando taxas de câmbio em tempo real.

Configure moedas adicionais em **Configurações > Definições da Loja > Moeda**.

## Configurações de Comércio Eletrônico

### Compra sem Cadastro

Permita compras sem criar uma conta:
- Fluxo de checkout mais rápido
- Menos atrito para compradores pela primeira vez
- Coleta de menos dados dos clientes

### Tempo para Criação de Conta

Controle quando os clientes são convidados a criar uma conta:

| Opção | Descrição |
|--------|-------------|
| **Após a Compra (Recomendado)** | Peça para criar uma conta após um pedido bem-sucedido — aproveite o bom will pós-compra para melhorar a conversão |
| **Durante o Checkout** | Crie uma conta antes do processamento do pagamento |
| **Antes do Checkout** | Exija uma conta antes de comprar (não recomendado — reduz a conversão) |

Você também pode definir uma **Mensagem de Criação de Conta** personalizada para explicar os benefícios do cadastro.

### Configurações Padrão de Estoque

- **Rastrear Estoque** — Ative o controle de estoque globalmente
- **Limite de Estoque Baixo** — Nível de estoque no qual alertas de estoque baixo são enviados para o e-mail do administrador (padrão: 10 unidades)

### Inteligência de Estoque

![cartão de inteligência de estoque mostrando os campos de Prazo Padrão de Reabastecimento, Multiplicador de Estoque de Segurança, Janela de Cálculo de Velocidade, Permitir Compras com Estoque Esgotado por Padrão e Frequência de Alerta de Estoque Baixo](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Essas configurações ajustam os cálculos automáticos de reposição, estoque de segurança e velocidade de vendas, e controlam como situações de estoque esgotado e estoque baixo são tratadas.

- **Prazo Padrão de Reposição (Dias)** — Quantos dias normalmente leva para receber o reposicionamento do seu fornecedor após a realização de um pedido (padrão: 14).

A previsão de demanda usa isso para sinalizar produtos que precisam de reposição *agora* para evitar falta de estoque antes da chegada do novo estoque.
- **Multiplicador de Estoque de Segurança** — Uma margem aplicada sobre a demanda esperada para absorver picos de vendas ou atrasos do fornecedor.

Por exemplo, um multiplicador de `1,5` cria uma margem de 50% acima do seu estoque de segurança calculado; `2,0` o dobra.

Aumente este valor para produtos onde a falta de estoque é custosa (mais vendidos, itens sazonais); reduza-o para estoque de giro lento que você não deseja supercomprar.
- **Janela de Cálculo de Velocidade (Dias)** — A janela de retrospectiva que o Spwig usa para calcular a velocidade de vendas de cada produto, o que por sua vez impulsiona as sugestões de reposição e as figuras de dias de suprimento (padrão: 30).

Uma janela mais curta reage mais rapidamente às mudanças recentes na demanda; uma janela mais longa suaviza os picos sazonais para que uma única semana movimentada não distorça a previsão.
- **Permitir Pedidos Pendentes por Padrão** — A configuração inicial de pedidos pendentes aplicada a produtos recém-criados (desativado por padrão).

Cada produto ainda pode sobrescrevê-lo individualmente na sua própria página de produto, e os produtos existentes mantêm a configuração que já possuem — alterar isso apenas muda o padrão com que novos produtos começam, não atualiza retroativamente seu catálogo.
- **Frequência de Alertas de Estoque Baixo** — Com que frequência seu aplicativo móvel Spwig é notificado sobre estoque baixo: **Tempo real** envia uma notificação push no momento em que um produto ultrapassa seu limite de estoque baixo; **Resumo Diário** e **Resumo Semanal** enviam, em vez disso, uma única notificação push resumindo todos os produtos atualmente com estoque baixo nessa agenda.

Esta configuração só entra em vigor enquanto **Alertas de Estoque Baixo** (Configurações de E-mail, abaixo) estiver habilitado — com os alertas desativados, nenhuma notificação é enviada em nenhuma frequência.

### Documentos e Faturamento

![Cartão de Documentos e Faturamento mostrando os campos de ID Fiscal / Número de IVA, Texto de Rodapé da Fatura, Texto de Rodapé da Nota de Embalagem e Largura do Logotipo do Documento preenchidos com valores de exemplo](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Estes campos preenchem as faturas e notas de embalagem que o Spwig gera para os pedidos — por exemplo, quando um comerciante baixa ou envia por e-mail uma fatura em PDF, ou imprime uma nota de embalagem para um envio.

- **ID Fiscal / Número de IVA** — Seu número de identificação fiscal da empresa. Impresso nas faturas geradas para que elas atendam aos requisitos locais de documentação fiscal.
- **Texto de Rodapé da Fatura** — Texto livre exibido na parte inferior de cada fatura gerada. Usos comuns: condições de pagamento ("Pagamento devido em até 30 dias"), uma mensagem de agradecimento ou detalhes de transferência bancária.
- **Texto de Rodapé da Nota de Embalagem** — Texto livre exibido na parte inferior de cada nota de embalagem gerada. Usos comuns: instruções de devolução ou uma nota para a equipe de armazém/fulfillment.
- **Largura do Logotipo do Documento (px)** — A largura do logotipo da sua loja conforme aparece nas faturas em PDF e notas de embalagem geradas (padrão: 200px). A altura escala automaticamente para corresponder, preservando as proporções do seu logotipo. A imagem do logotipo em si vem do seu **Logotipo** (Identidade Visual, acima) — logotipos SVG não são desenhados em documentos PDF, portanto, faça o upload de uma versão PNG ou JPG do seu logotipo se você usar arte vetorial na loja.

## Configurações de E-mail

Configure as configurações de entrega de e-mail em **Configurações > Contas de E-mail** e **Configurações > Modelos de E-mail**. Veja [Configuração de E-mail](/help/email-configuration) para detalhes completos.

Principais configurações de e-mail disponíveis nas Configurações da Loja:

- **E-mails de Confirmação de Pedido** — Ative ou desative os e-mails de confirmação automáticos
- **E-mails de Notificação de Envio** — Ative ou desative as notificações de atualização de envio
- **Alertas de Estoque Baixo** — Envie alertas para o e-mail do administrador quando o estoque ficar abaixo do limite
- **Modo de Entrega de E-mail** — Ao vivo (entrega normal), Pausado (segurar todos os e-mails) ou Apenas Log (registrar, mas nunca enviar)
- **E-mail de Redirecionamento de Teste** — Redirecionar todos os e-mails de saída para um único endereço para testes

## Configurações de Segurança

### Autenticação de Dois Fatores (2FA)

Controle se os funcionários são obrigados a usar a autenticação de dois fatores:

| Configuração | Descrição |
|---------|-------------|
| **Opcional** | Os funcionários podem escolher ativar a 2FA, mas não é obrigatório |
| **Recomendado** | Os funcionários veem um aviso incentivando-os a configurar a 2FA |
| **Obrigatório** | Os funcionários não podem acessar o painel administrativo até que a 2FA seja ativada |

- **Período de Carência (Dias)** — Quantos dias os funcionários têm para configurar a 2FA após a aplicação da obrigatoriedade
- **Permitir Dispositivos Confiáveis** — Permite que os funcionários pulem a verificação 2FA em dispositivos reconhecidos por um número definido de dias

Quando alguém tem a 2FA ativada na sua conta, apenas a senha não é mais suficiente para fazer login. Até que entrem um código ou usem um dispositivo confiável, eles permanecem deslogados em todos os lugares, incluindo a loja virtual e o aplicativo móvel. Quando alguém ativa a 2FA, permanece logado no navegador que utilizou, mas precisa fazer login novamente com um código em outros navegadores e no aplicativo móvel.

O ponto de venda é a exceção: os funcionários fazem login em um terminal de POS apenas com a senha, e esse login abre apenas o POS, não o painel administrativo.

## Consentimento de Cookies

Configure o banner de consentimento de cookies exibido aos visitantes da loja virtual:

- **Consentimento de Cookies Ativado** — Mostrar ou ocultar o banner de cookies
- **Posição do Banner** — Onde o banner aparece na tela (barra inferior, pop-up no canto, etc.)
- **Modo de Consentimento** — Aviso simples, opt-in ou opt-out
- **Título e Texto do Banner** — Título e descrição personalizáveis exibidos aos visitantes
- **Descrições de Categorias** — Descrições separadas para cookies de análise, marketing e funcionais

Todos os campos de texto do banner suportam traduções para lojas multilíngues.

## Comunicações

A aba **Comunicações** controla como sua loja obtém, confirma e permite que os clientes gerenciem o consentimento para e-mails e SMS de marketing. Essas configurações definem sua postura de conformidade legal (GDPR para e-mails, TCPA para SMS), portanto, revise-as com seu próprio assessor jurídico antes do lançamento — o Spwig fornece os controles, não os conselhos.

![Aba de Comunicações mostrando cartões de Consentimento de Marketing por E-mail, Preferências e Cancelamento de Inscrição, e Consentimento de SMS](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Consentimento de Marketing por E-mail

- **Ativar Double Opt-In para E-mails de Marketing** — Quando ativado, um cliente que se inscreve no marketing por e-mail recebe um e-mail de confirmação e deve clicar no link nele antes que o Spwig envie qualquer mensagem de marketing. Quando desativado, marcar a caixa de inscrição no marketing é suficiente por si só. Ativado por padrão, em conformidade com as melhores práticas do GDPR.
- **Estado Padrão de Inscrição no Marketing** — O estado inicial de inscrição no marketing aplicado a novas contas de clientes criadas. Desativado por padrão (opt-out do GDPR), para que novos clientes comecem desinscritos do marketing por e-mail até que se inscrevam ativamente.

Quando o double opt-in está ativado, a inscrição dispara um e-mail de confirmação com um link de verificação. Até que o cliente clique nele, ele é registrado como inscrito, mas não confirmado, e os envios de marketing o ignoram — o e-mail transacional (confirmações de pedido, atualizações de envio, redefinições de senha) nunca é afetado por esta configuração.

### Preferências e Cancelamento de Inscrição

- **Ativar Centro de Preferências do Cliente** — Quando ativado, os clientes podem gerenciar suas preferências de e-mail e SMS a partir de uma página de autoatendimento vinculada ao painel da sua conta. Quando desativado, essa página e sua API de suporte retornam indisponível e o link no painel é ocultado. Os links de cancelamento de inscrição com um clique em seus e-mails continuam funcionando em qualquer caso — essa saída de emergência é necessária para conformidade e não é afetada por esta alternância.
- **Coletar Motivos de Cancelamento de Inscrição** — Quando ativado, a página de cancelamento de inscrição com um clique pergunta ao cliente um breve motivo antes de confirmar: *Recebo muitos e-mails*, *O conteúdo não é relevante para mim*, *Nunca me inscrevi para isso*, *Não tenho mais interesse* ou *Outro*. O motivo selecionado pelo cliente é registrado no rastro de auditoria de consentimento para que você possa revisar os padrões de cancelamento ao longo do tempo.

### Consentimento de SMS

- **Exigir Verificação por SMS** — Quando ativado (padrão), o cliente deve verificar seu número de telefone com um código de uso único antes que o Spwig envie qualquer SMS, incluindo mensagens de marketing.

Quando desativado, marcar a caixa de opt-in por SMS é suficiente por si só para iniciar o envio.

Este padrão foi alterado para **ativado** por segurança TCPA — desative apenas se você tiver outra etapa de verificação em seu fluxo de inscrição.

## Modo de Manutenção

Ative o modo de manutenção para tirar sua loja do ar temporariamente:
- Exibe uma mensagem de manutenção personalizada para os visitantes
- Você pode vincular uma **Página de Manutenção** criada no Page Builder para uma experiência de manutenção totalmente com a marca
- Restringe o acesso apenas a usuários administradores
- Útil durante atualizações ou migrações importantes

## Redes Sociais

Vincule os perfis de redes sociais da sua loja. Eles aparecem no rodapé e nos modelos de e-mail:

- **URL do Facebook**
- **URL do Twitter**
- **URL do Instagram**
- **URL do LinkedIn**

## Padrões de SEO

Defina as meta tags padrão usadas quando as páginas não têm suas próprias configurações de SEO:

- **Meta Title** — Título padrão da página (máximo de 60 caracteres)
- **Meta Description** — Descrição padrão exibida nos resultados de busca (máximo de 160 caracteres)
- **Meta Keywords** — Palavras-chave padrão separadas por vírgulas

## Configurações de Impostos

Configure a cobrança de impostos em **Configurações > Configurações de Impostos**:

1. **Método de Cálculo** — Pelo endereço de envio, endereço de cobrança ou localização da loja
2. **Alíquotas de Imposto** — Defina alíquotas por região e classe fiscal do produto
3. **Exibição de Impostos** — Mostrar preços com imposto, sem imposto ou ambos

## Dicas

- Defina seu fuso horário corretamente antes de processar qualquer pedido — isso afeta todos os carimbos de data/hora e relatórios.
- Ative o checkout como convidado para melhorar as taxas de conversão.
- Preencha o endereço da sua empresa para cálculos precisos de envio e impostos.
- Envie tanto um logotipo quanto um favicon para uma experiência profissional e com a marca.
- Use o momento de criação de conta **Após a Compra** para as melhores taxas de registro.
- Ative a aplicação da autenticação de dois fatores para a equipe para proteger o administrador da sua loja.
- Teste os fluxos de e-mail usando a configuração **Testar Redirecionamento de E-mail** antes de ir ao ar.
- Defina o **Tempo de Antecedência Padrão para Reabastecimento** para corresponder ao seu fornecedor regular mais lento — a previsão de reabastecimento aplica este único valor em todo o seu catálogo, então seja cauteloso com os produtos de maior tempo de antecedência.
- Encurte a **Janela de Cálculo de Velocidade** se você realiza promoções frequentes ou reabastecimentos e deseja que a previsão reaja rapidamente às vendas dos últimos dias; alongue-a para uma visão mais estável e menos sujeita a picos da demanda.
- Se você ativar **Permitir Pedidos Pendentes por Padrão**, lembre-se de que isso apenas define o ponto de partida para produtos criados *após* a alteração — revise os produtos existentes individualmente se você quiser que os pedidos pendentes sejam habilitados em todo o seu catálogo atual também.
- Alinhe a **Frequência de Alerta de Estoque Baixo** com a forma como você gerencia o estoque: **Tempo Real** para catálogos de alta rotatividade onde cada risco de ruptura de estoque precisa de atenção imediata, **Resumo Diário** ou **Resumo Semanal** para evitar fadiga de alertas em um catálogo maior.
- Preencha seu **ID Fiscal / Número de IVA** e o texto do rodapé antes que sua primeira fatura real seja enviada a um cliente — ambos os campos estão em branco por padrão.
- Se seu **Logotipo** for um SVG, envie também uma versão PNG ou JPG — a **Largura do Logotipo do Documento** não tem efeito em PDFs porque o Spwig não pode desenhar arte SVG em faturas e notas de embalagem geradas.
- Deixe **Ativar Duplo Opt-In para E-mails de Marketing** ativado, a menos que você tenha um motivo específico para desativá-lo — é o padrão mais seguro para o GDPR e protege sua reputação de remetente mantendo endereços não verificados fora dos seus envios de marketing.
- Deixe o **Estado Padrão de Opt-In de Marketing** desativado.

A pré-verificação do consentimento de marketing para novas contas compromete o requisito de opt-in do GDPR, mesmo que o cliente possa tecnicamente desmarcá-lo.
- Não desative **Ativar Centro de Preferências do Cliente** apenas para simplificar o painel da conta — sem ele, os clientes ainda podem se desinscrever de um único tipo de mensagem, mas perdem a capacidade de ajustar as preferências (por exemplo, manter atualizações de envio, mas cancelar a newsletter).
- Mantenha **Exigir Verificação por SMS** ativado, a menos que seu fluxo de cadastro já confirme números de telefone de outra forma (por exemplo, um login baseado em SMS) — a configuração existe especificamente para mantê-lo dentro das regras da TCPA.

## Solução de Problemas

**Alterações não aparecendo na loja virtual:**
- Limpe o cache do seu navegador
- Execute a limpeza do cache a partir do painel administrativo
- Verifique se o modo de manutenção não está acidentalmente ativado

**E-mails não estão sendo enviados:**
- Verifique as configurações do seu provedor de e-mail na Configuração de E-mail
- Verifique se o **Modo de Entrega de E-mail** está definido como **Ao Vivo**
- Certifique-se de que o **E-mail de Redirecionamento de Teste** está em branco se você deseja que os e-mails sejam enviados para destinatários reais

**Conversão de moeda não está funcionando:**
- Verifique se seu provedor de taxas de câmbio está conectado
- Verifique as credenciais da API nas configurações de taxa de câmbio
- Tente atualizar as taxas manualmente

**E-mails de marketing não estão chegando aos clientes que optaram por receber:**
- Verifique se **Ativar Double Opt-In para E-mails de Marketing** está ativado — se estiver, o cliente deve clicar no link de confirmação no e-mail de verificação antes que o envio de marketing retome
- Peça ao cliente para verificar a caixa de spam/lixo em busca do e-mail de confirmação
- Confirme se o opt-in de marketing do cliente ainda está ativado em suas preferências — um clique em desinscrever o desativa novamente

**Clientes dizem que não conseguem encontrar o centro de preferências:**
- Verifique se **Ativar Centro de Preferências do Cliente** está ativado — quando está desativado, o link do painel é ocultado e a página fica indisponível por design
- O link de desinscrição em qualquer e-mail de marketing sempre funciona, independentemente desta configuração, então direcione os clientes para lá como alternativa