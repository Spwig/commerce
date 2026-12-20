---
title: Primeiros passos com o POS
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS dashboard as it appears on a fresh install with no terminals registered
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Payment provider wizard first step showing available provider options
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Warehouse list showing a store location with the POS toggle enabled
  save-to: core/static/core/admin/img/help/pos/
-->

O Spwig POS transforma qualquer tablet ou navegador em um caixa completo para loja física — conectado ao seu catálogo de produtos, estoque e histórico de pedidos. Esta lista de verificação o guia desde uma instalação nova até a realização da sua primeira venda. Cada etapa possui um link para um tópico dedicado, caso deseje os detalhes completos.

![Painel do POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Etapa 1: Ativar o POS para uma localização da loja

Os terminais do POS estão vinculados a uma localização física da loja. No Spwig, as localizações da loja são armazéns marcados como localizações de varejo.

1. Navegue até **Catálogo > Armazéns** na barra lateral do seu painel administrativo.
2. Abra o armazém que deseja usar como loja ou crie um novo.
3. Marque a opção **Localização de varejo** e insira um **Nome de exibição do POS** (ex.: "Loja da Rua Principal"). Este nome aparecerá nos recibos e no seletor de terminais.
4. Salve o armazém.

Se você tiver várias lojas ou desejar agrupá-las para relatórios regionais, crie primeiro um **Grupo de Lojas** em **POS > Grupos de Lojas** e, em seguida, atribua cada armazém a esse grupo. Os grupos de lojas permitem definir uma moeda, fuso horário e modelo de recibo compartilhados, que todas as localizações do grupo herdarão.

## Etapa 2: Criar ou verificar pelo menos uma conta de funcionário com acesso ao POS

Seus funcionários fazem login no POS usando as mesmas credenciais que utilizam para o painel administrativo do Spwig. Qualquer conta de funcionário com status **Ativo** e pelo menos a permissão `pos_admin` pode acessar o POS.

Para verificar ou conceder acesso, vá para **Configurações > Gerenciamento de Funcionários**, abra a conta do funcionário e confirme se ele tem o papel de POS apropriado atribuído. Não é necessária uma conta separada para o POS.

> **Login com verificação em duas etapas no caixa:** se uma conta usar login com verificação em duas etapas, o caixa solicitará o código do aplicativo autenticador após a senha. Um código de recuperação também funciona.

## Etapa 3: Registrar seu primeiro terminal POS

Um terminal representa um único caixa ou dispositivo. Você o registra no painel administrativo e, em seguida, vincula um dispositivo físico a ele usando um código de pareamento de uso único.

1. Navegue até **POS > Terminais POS** e clique em **+ Adicionar Terminal POS**.
2. Dê um nome ao terminal (ex.: "Caixa da Frente") e atribua-o à localização da loja que você ativou na Etapa 1.
3. Salve o terminal. O Spwig gera um **código de pareamento de 8 caracteres** — você o verá na página de detalhes do terminal.
4. No dispositivo que deseja usar como caixa, abra um navegador e acesse `/pos/`.
5. Insira o código de pareamento quando solicitado. O dispositivo agora está vinculado a este terminal.

O código de pareamento é de uso único. Se precisar vincular novamente um dispositivo, abra o terminal no painel administrativo e clique em **Regenerar código de pareamento**.

Para opções de configuração de hardware (impressora de recibos, leitor de código de barras, gaveta de dinheiro), consulte [Configuração do Terminal POS](pos-terminal-setup).

## Etapa 4: Configurar um provedor de pagamento

O provedor de pagamento conecta seus leitores de cartão a uma rede de pagamento, como Stripe Terminal ou Square. Use o assistente de configuração em 5 etapas para inserir suas credenciais.

1. Navegue até **POS > Provedores de Pagamento** e clique em **Configurar provedor**.
2. O assistente abre em `/admin/pos/terminal-provider/wizard/step1/`.

![Assistente de Provedor de Pagamento](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Selecione seu provedor (por exemplo, **Stripe Terminal**) e siga as instruções na tela por todos os cinco passos: selecionar provedor → instruções de configuração → inserir credenciais → testar conexão → configurar localização.
4.

Um selo verde **Conectado** confirma que a integração está ativa.

Se você precisar apenas de dinheiro e entrada manual de cartão, selecione **Manual** como o provedor — nenhuma credencial é necessária.

Para obter detalhes sobre os campos de credenciais para cada provedor compatível, consulte [Configuração do Provedor de Pagamento do Ponto de Venda](pos-payment-provider-setup).

## Etapa 5: Associar um leitor de cartões

Com um provedor de pagamento conectado, você pode associar um leitor de cartão físico a um dos seus terminais usando o assistente de leitor de 3 etapas.

1. Navegue até **POS > Leitores de Cartões** e clique em **Adicionar leitor**.
2. O assistente de leitor começa em `/admin/pos/reader/wizard/step1/`.
3. Selecione seu provedor e escolha entre **Registrar novo dispositivo** (insira o código exibido na tela do leitor) ou **Descobrir existente** (o Spwig busca leitores já registrados com o provedor).
4. Na etapa final, atribua o leitor ao terminal que você criou na Etapa 3.

Cada terminal suporta um leitor de cartão atribuído. Você pode reatribuir leitores a qualquer momento a partir da lista de leitores de cartões.

## Etapa 6: Projete seu comprovante (opcional para o primeiro dia)

O Spwig cria automaticamente um modelo de comprovante padrão. Você pode começar a vender imediatamente sem tocá-lo — o comprovante padrão imprime o nome da sua loja, endereço, venda detalhada, método de pagamento e um rodapé com "Obrigado pela sua compra!".

Quando estiver pronto para personalizar, acesse **POS > Modelos de Comprovante**. As opções incluem seu logotipo, número de identificação fiscal, código QR de promoção, política de devolução e largura do papel (58mm ou 80mm para impressoras térmicas). Você pode criar modelos separados por loja ou grupo de lojas.

## Etapa 7: Abra seu primeiro turno

Os turnos rastreiam quem processou as vendas e quanto dinheiro deve estar no caixa. Atendentes abrem e encerram os turnos no próprio POS.

1. Em um dispositivo associado, acesse `/pos/` e faça login com suas credenciais de funcionário.
2. Selecione o terminal e a localização da loja.
3. O Spwig solicita que você **conte o valor inicial** — insira o valor em dinheiro já no caixa (insira `0` se o caixa estiver vazio).
4. Toque em **Abrir Turno**. O caixa agora está pronto para vender.

Para uma explicação completa sobre os turnos, movimentações de caixa e relatórios de conciliação, consulte [Gerenciando os Turnos do POS](pos-shifts).

## Etapa 8: Registre sua primeira venda

Assim que um turno estiver aberto, vender é simples:

1. Procure produtos pelo nome, varra o código de barras ou navegue pelas categorias para adicionar itens ao carrinho.
2. Aplique um desconto ou código de cupom, se necessário.
3. Toque em **Cobrar** para iniciar o pagamento. Escolha o método de pagamento (dinheiro, cartão pelo leitor ou pagamento misto).
4. Para pagamentos com cartão, o leitor pede ao cliente que toque ou insira seu cartão.
5. O comprovante é impresso automaticamente (ou exibe uma opção de comprovante digital). O pedido é salvo em seu histórico de pedidos em tempo real.

## Etapa 9: Encerre o turno ao final do dia

Encerrar um turno trava o caixa e produz um resumo de conciliação.

1. A partir do menu do POS, toque em **Encerrar Turno**.
2. Conte o dinheiro no caixa e insira o total quando solicitado.
3. O Spwig calcula o dinheiro esperado com base no valor inicial, vendas em dinheiro e quaisquer movimentações de caixa durante o turno e mostra a diferença para você.
4. Confirme para encerrar. O relatório do turno é salvo e visível em **POS > Turnos** no seu admin.

Registre qualquer dinheiro removido ou adicionado ao caixa durante o dia como **movimentações de caixa** (por meio do menu do turno) em vez de ajustar a contagem final — isso mantém sua conciliação precisa.

## Dicas

- Conclua os Passos 1 a 5 antes do primeiro dia de negócios.


Os passos 6 a 9 podem ser feitos no dia.
- Use uma senha forte, mas fácil de lembrar — os funcionários do POS digitam suas credenciais no balcão, então senhas excessivamente complexas os atrapalham.
- Se o leitor de cartões não aparecer online, clique em **Sincronizar leitores** na página de leitores de cartões para buscar o status mais recente do seu provedor.
- Teste o fluxo completo (abrir turno → venda → comprovante → encerrar turno) com uma transação de teste de $0,01 antes da sua alta temporada de negócios.
- O POS funciona offline para vendas básicas à vista.

Pagamentos com terminal de cartão exigem uma conexão com a internet para autorização.
- Você pode ter múltiplos terminais em um mesmo local da loja — adicione um novo registro de terminal no painel de administração e o associe a um dispositivo diferente.