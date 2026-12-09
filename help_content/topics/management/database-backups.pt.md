---
title: Cópia de Segurança do Banco de Dados
---

Cópias de segurança regulares protegem os dados da sua loja — pedidos, clientes, produtos e configuração — contra falhas de hardware, exclusões acidentais e outros eventos inesperados. O sistema de cópia de segurança do Spwig permite criar cópias sob demanda, definir agendamentos automáticos, baixar cópias localmente, restaurar a partir de qualquer cópia salva e copiar cópias para destinos de armazenamento remoto, como Amazon S3 ou Google Drive.

Navegue até **Gestão > Métricas do Sistema** e use os links da barra de ferramentas para acessar as ferramentas de cópia de segurança.

![Painel do Sistema com ferramentas de cópia de segurança](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Criando uma cópia de segurança manual

Execute uma cópia de segurança a qualquer momento antes de fazer alterações significativas — como uma importação de produtos, uma atualização de tema ou uma atualização da plataforma.

1. Navegue até **Gestão > Métricas do Sistema**
2. Clique em **Criar Cópia de Segurança Completa** na barra de ferramentas
3. Insira um **Nome** descritivo para a cópia de segurança (ex.: `before-july-import`)
4. Escolha um **Tipo de Cópia de Segurança**:
   - **Sistema Completo** — o banco de dados, todos os arquivos de mídia e os arquivos de produtos baixáveis (recomendado). Se estiver criptografado, também as configurações e chaves do servidor
   - **Apenas Banco de Dados** — apenas dados da loja, sem imagens e arquivos enviados. Use isso se a sua loja mantiver seus arquivos de mídia no S3: outras cópias não incluem esses arquivos
5. Opcionalmente, ative **Criptografar Cópia de Segurança** (veja [Criptografando cópias de segurança](#criptografando-copias-de-seguranca))
6. Clique em **Iniciar Cópia de Segurança**

O Spwig cria a cópia de segurança em segundo plano. Um indicador de progresso mostra o estágio atual. Quando estiver concluída, a cópia de segurança aparece na página **Restaurar** com seu tamanho de arquivo. Se não houver espaço em disco livre suficiente, a cópia de segurança para antes de começar e informa quanto espaço é necessário.

## Baixando uma cópia de segurança

Você pode baixar qualquer cópia de segurança concluída para manter uma cópia local no seu computador.

1. Navegue até **Gestão > Métricas do Sistema**
2. Clique em **Restaurar** na barra de ferramentas
3. Clique no botão de download ao lado da cópia de segurança

O arquivo de cópia de segurança é baixado como um arquivo compactado. Guarde-o em um local seguro — em um dispositivo separado ou armazenamento em nuvem — para que você tenha uma cópia independente do seu servidor. Ele contém os detalhes dos seus clientes, então mantenha-o privado.

## Agendando cópias de segurança automáticas

As cópias de segurança automáticas são executadas em segundo plano sem nenhuma ação da sua parte, para que seus dados fiquem protegidos mesmo se você esquecer de criar cópias manuais.

1. Navegue até **Gestão > Métricas do Sistema**
2. Clique em **Agendamento de Cópia de Segurança**
3. Marque **Ativar Cópias de Segurança Automáticas**
4. Defina a **Frequência**:
   - **Diária** — executa uma vez por dia no horário especificado
   - **Semanal** — executa uma vez por semana no dia escolhido
   - **Mensal** — executa em um dia específico do mês
5. Defina o **Horário** em que a cópia de segurança deve ser executada (horário do servidor, tipicamente UTC — 03:00 da manhã é um bom horário de baixo tráfego)
6. Escolha o **Tipo de Cópia de Segurança** (Sistema Completo ou Apenas Banco de Dados)
7. Defina **Dias de Retenção** — cópias de segurança mais antigas que esse número de dias são excluídas automaticamente (padrão: 30 dias). A cópia de segurança mais recente e válida é sempre mantida. Uma cópia de segurança completa tem aproximadamente o mesmo tamanho que seus arquivos de mídia, então 30 delas podem encher um servidor pequeno
8. Opcionalmente, marque **Criptografar Cópia de Segurança** para criptografar o arquivo de cópia de segurança em repouso
9. Se você tiver destinos de armazenamento remoto configurados, selecione-os em **Destinos Remotos** para enviar automaticamente as cópias de segurança agendadas
10. Clique em **Salvar Agendamento**

O carimbo de data e hora de **Próxima Execução** é atualizado imediatamente e mostra quando a próxima cópia de segurança automática ocorrerá.

## Criptografando cópias de segurança

Uma cópia de segurança criptografada só pode ser aberta com a sua senha de cópia de segurança. Recomendamos isso, e ainda mais se você baixar cópias de segurança ou enviá-las para armazenamento remoto. Apenas cópias de segurança criptografadas contêm as configurações e chaves do servidor, que um novo servidor precisa para ler suas senhas de pagamento e e-mail salvas.

1.

Adicione uma linha ao arquivo `.env` no seu servidor: `BACKUP_PASSPHRASE=` seguido por uma senha longa
2.

Aplique a alteração.

Na pasta que contém o arquivo `.env`, geralmente `/opt/spwig`, execute `docker compose up -d && docker compose restart nginx`.

Reiniciar apenas a loja não é suficiente, pois ela não relê o arquivo `.env`.

A loja ficará indisponível por um ou dois minutos
3. **Guarde uma cópia da senha em um local diferente do servidor.** Sem ela, ninguém poderá abrir seus backups criptografados, incluindo o suporte da Spwig

Você pode abrir um backup criptografado sem a Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Restaurando a partir de um backup

A restauração substitui os dados atuais da sua loja pelo conteúdo de um backup. Use isso para se recuperar de perda de dados ou para desfazer alterações indesejadas.

> **Importante:** A restauração substituirá todos os dados atuais pelos dados do backup. Sua loja será colocada em modo de manutenção durante a restauração. Informe sua equipe antes de executar uma restauração.

1. Navegue até **Gerenciamento > Métricas do Sistema**
2. Clique em **Restaurar** na barra de ferramentas
3. A lista de restauração mostra todos os backups disponíveis com suas datas e tamanhos
4. Clique em **Restaurar** ao lado do backup que deseja usar
5. Escolha se deseja pular o banco de dados ou os arquivos de mídia
6. Digite `RESTORE` e clique em **Iniciar Restauração**

A Spwig fecha a loja, incluindo sua API e tarefas em segundo plano, para que nenhum novo pedido ou pagamento seja recebido. Ela cria um backup de segurança da loja atual, para que você possa desfazer a restauração. Em seguida, carrega seu backup em um segundo banco de dados e apenas alterna para ele quando isso tiver funcionado. Se algo falhar antes da alternância, os dados da sua loja permanecerão inalterados e a loja será reaberta.

Bom saber:

- Pedidos feitos após a criação do backup não estão na loja restaurada. Eles estão no backup de segurança
- Pagamentos realizados desde o backup também não estão na loja restaurada, e seu provedor de pagamentos não os reportará novamente. Compare os pagamentos no painel do seu provedor com seus pedidos, começando pela data do backup
- Imagens adicionadas após o backup são mantidas
- Todos terão que fazer login novamente
- **As tarefas automáticas permanecem pausadas** até que você as retome: pagamentos de assinatura, saques, campanhas agendadas, jornadas do cliente, e-mails de cartão-presente e lembretes. A loja restaurada não sabe o que foi feito após a criação do backup e o faria novamente. Cada página de administração exibe um aviso com um link que informa o que verificar primeiro. As assinaturas permanecem como estão hoje, não como estavam no backup: uma que foi paga, pausada ou cancelada desde então não será cobrada novamente. O aviso lista aquelas que foram canceladas ou pausadas, para que você possa reativar qualquer uma que tenha sido interrompida por engano. Se um cliente alterou seu cartão ou complementos após o backup, verifique sua assinatura antes de retomar
- Alguns e-mails podem ser enviados uma segunda vez: aqueles que estavam aguardando envio quando o backup foi feito e mensagens de reposição de estoque
- As configurações do servidor no backup não são aplicadas. Elas estão lá para configurar um novo servidor
- O banco de dados substituído permanece no servidor por até 7 dias, caso algo esteja faltando. O suporte da Spwig pode ajudar você a procurar nele
- A página de Restauração mostra como a última restauração terminou. Se disser para reiniciar a loja, execute `docker compose restart` na pasta da loja

### Restaurando em um novo servidor

1. Instale a mesma versão da Spwig, ou uma mais recente
2. Se o backup estiver criptografado, abra-o e encontre `config/keys.env`. Use suas linhas para substituir as mesmas linhas no `.env` do novo servidor, em seguida execute `docker compose up -d && docker compose restart nginx`. Sem elas, as senhas de pagamento e e-mail salvas não podem ser lidas
3. Copie o arquivo de backup para o contêiner `celery`, por exemplo `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Execute `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Assinaturas que foram excluídas após a criação do backup estão ativas novamente: cancele-as antes de retomar as tarefas automáticas
5. Reinicie a loja com `docker compose restart`
6. Compare pagamentos, reembolsos e saques desde o backup com seu provedor de pagamentos, em seguida retome as tarefas automáticas na administração
7. Ative sua licença novamente e reinstale seus complementos de pagamento, envio e tema da loja de aplicativos

Restaure apenas um arquivo de backup do qual você confia.

Um arquivo criado por outra pessoa pode alterar qualquer coisa na sua loja.

## Configurando armazenamento remoto

O armazenamento remoto copia automaticamente seus backups para um destino externo: Amazon S3, Google Drive, Dropbox ou um servidor SFTP. Isso protege você contra falhas no nível do servidor.

1. Navegue até **Gerenciamento > Métricas do Sistema**
2. Clique em **Armazenamento Remoto**
3. Clique em **Adicionar Destino**
4. O assistente de configuração o guiará por três etapas:
   - **Etapa 1**: Escolha o tipo de armazenamento (S3, Google Drive, Dropbox ou SFTP)
   - **Etapa 2**: Insira as credenciais para o provedor escolhido (consulte os detalhes abaixo)
   - **Etapa 3**: Dê um nome ao destino e teste a conexão
5. Após a passagem do teste de conexão, clique em **Salvar**

### Amazon S3 (e serviços compatíveis com S3)

Você precisará de:
- **ID da Chave de Acesso** e **Chave de Acesso Secreta** de seu usuário IAM do AWS
- **Nome do Bucket** - o bucket S3 para o qual os backups serão carregados
- **Região** - a região AWS onde o bucket está localizado (ex.: `us-east-1`)
- Opcionalmente, um **Prefixo** (caminho da pasta dentro do bucket, ex.: `spwig-backups/`)

Serviços compatíveis com S3 (Backblaze B2, Wasabi, MinIO, etc.) funcionam da mesma forma: insira a URL do ponto de extremidade personalizado quando solicitado.

### Google Drive

Clique em **Conectar com o Google** na etapa de credenciais. O Spwig abre uma janela OAuth do Google: faça login e conceda permissão para fazer o upload de arquivos. Nenhuma credencial precisa ser copiada manualmente.

### Dropbox

Clique em **Conectar com o Dropbox** na etapa de credenciais. Faça login no Dropbox e aprovar o acesso. Os backups são carregados para uma pasta `Apps/Spwig` no seu Dropbox.

### SFTP

Você precisará de:
- **Nome do Host** do seu servidor SFTP
- **Porta** (padrão: 22)
- **Nome de Usuário** e **Senha** (ou chave privada SSH)
- **Caminho Remoto** - o diretório no servidor para o qual os backups serão carregados

### Definindo um destino como padrão

Na página **Armazenamento Remoto**, clique no interruptor ao lado de qualquer destino para torná-lo o **padrão**. O destino padrão recebe automaticamente todos os backups - manuais e programados - sem precisar selecioná-lo a cada vez.

## Dicas

- Faça um backup manual antes de qualquer alteração importante: importações de produtos, edições de tema, atualizações da plataforma ou campanhas de descontos
- Agende backups diários em um horário de baixa procura (ex.: 03:00 AM) para minimizar qualquer impacto no desempenho
- Configure pelo menos um destino de armazenamento remoto para que os backups sobrevivam mesmo que o servidor em si tenha um problema
- O recurso **Dias de Retenção** controla por quantos dias os backups locais são mantidos: 30 dias é um padrão razoável para a maioria das lojas, mas aumente-o se houver espaço de armazenamento
- Após uma restauração, verifique alguns pedidos e produtos para confirmar que os dados parecem corretos