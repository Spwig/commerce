---
title: Configuração de Domínio e SSL
---

Este guia explica como conectar um domínio personalizado à sua loja Spwig e configurar certificados SSL para acesso seguro via HTTPS. Você pode configurar um domínio durante a instalação ou adicioná-lo posteriormente.

> **Quem pode alterar isso:** Domínio e SSL controla o endereço web da sua loja e seu certificado de segurança, portanto, apenas contas de superusuário (dono da loja) podem gerenciá-lo. Nenhum papel de equipe concede acesso, e os membros da equipe não veem a aba **Domínio e SSL** nas Configurações do Site.

## Adicionando um domínio após a instalação

Se você instalou o Spwig sem um domínio (usando o endereço IP do servidor), pode adicionar um a qualquer momento.

### Etapa 1: Configurar o DNS

Com seu registrador de domínio ou provedor de DNS:

1. Crie um **registro A** apontando seu domínio (ou subdomínio) para o endereço IP do seu servidor
2. Se estiver usando um subdomínio como `shop.example.com`, crie o registro A para `shop`
3. Aguarde a propagação do DNS — isso geralmente leva de 5 a 60 minutos

Verifique se o registro DNS está funcionando:

```bash
dig +short shop.example.com
```

Isso deve retornar o endereço IP do seu servidor.

### Etapa 2: Executar o script de configuração de domínio

Faça login no seu servidor via SSH e navegue até o diretório de instalação do Spwig:

```bash
./configure-domain.sh
```

O script irá:

1. Pedir o nome do seu domínio
2. Verificar se o DNS está apontando para o seu servidor
3. Atualizar a configuração da loja
4. Obter um certificado SSL gratuito da Let's Encrypt
5. Configurar o servidor web para usar HTTPS
6. Reiniciar os serviços relevantes

Sua loja agora está acessível em `https://yourdomain.com`.

### Etapa 3: Atualizar as configurações da loja

Após adicionar um domínio, faça login no seu painel administrativo e vá para **Configurações da Loja**. Verifique se a **URL da Loja** corresponde ao seu novo domínio. Isso garante que e-mails, faturas e links usem o endereço correto.

## Certificados SSL

### SSL automático (Let's Encrypt)

No **modo standalone**, o instalador obtém automaticamente um certificado SSL gratuito da Let's Encrypt. Esses certificados:

- São confiáveis por todos os principais navegadores
- São válidos por 90 dias
- Renovam-se automaticamente — uma verificação de renovação é executada diariamente, e os certificados são renovados quando restam menos de 30 dias
- Cobrem seu domínio exato (ex.: `shop.example.com`)

Você não precisa gerenciar a renovação manualmente.

### Certificados autoassinados

Em algumas situações, o Spwig usa um certificado autoassinado em vez de um certificado oficial:

- Instalações em **modo local** (desenvolvimento/testes)
- Quando a Let's Encrypt não consegue acessar seu servidor (firewall bloqueando a porta 80, DNS ainda não propagado)
- Quando nenhum domínio está configurado (acesso apenas por IP)

Certificados autoassinados criptografam o tráfego, mas não são confiáveis pelos navegadores — os visitantes verão um aviso de segurança. Isso é aceitável para testes, mas não deve ser usado em produção.

### SSL no modo sidecar

No **modo sidecar**, seu servidor web existente (Apache, Nginx, Caddy, etc.) lida com a terminação SSL. O Spwig é executado em uma porta HTTP atrás do seu proxy. Configure o SSL no seu servidor web principal da maneira habitual.

O instalador gera um bloco de configuração de proxy que você pode adicionar ao seu servidor web. Para o Nginx, ele se parece com:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Alterando seu domínio

Para mudar para um domínio diferente:

1. Configure o DNS para o novo domínio (registro A apontando para o seu servidor)
2. Execute `./configure-domain.sh` novamente com o novo domínio
3. O script atualiza toda a configuração, obtém um novo certificado e reinicia os serviços
4. Atualize as **Configurações da Loja** no painel administrativo com a nova URL

Seu domínio antigo deixará de funcionar assim que a configuração for atualizada.

## Solução de problemas

### "Falha na validação do DNS"

O script configure-domain verifica se seu domínio aponta para o seu servidor antes de solicitar um certificado. Se essa verificação falhar:

- Verifique se o registro A está correto com `dig +short yourdomain.com`
- Aguarde mais alguns minutos para a propagação do DNS
- Verifique se você está configurando o domínio ou subdomínio exato (não um curinga)

### "Let's Encrypt rate limit reached"

O Let's Encrypt limita as solicitações de certificado a 5 por domínio por semana. Se você atingir esse limite:

- Aguarde 7 dias antes de tentar novamente
- Use um subdomínio diferente no meio tempo
- A loja permanece acessível via HTTP ou com um certificado autoassinado enquanto você espera

### "Port 80 is not reachable"

O Let's Encrypt deve se conectar ao seu servidor na porta 80 para verificar a propriedade do domínio. Certifique-se de que:

- Seu firewall permite conexões TCP de entrada na porta 80
- Nenhum outro aplicativo está bloqueando a porta 80
- O grupo de segurança ou firewall de rede do seu provedor de nuvem permite a porta 80

### Falhas na renovação do certificado

Se a renovação automática falhar, o certificado expirará após 90 dias. Para renovar manualmente:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Verifique o log de renovação para obter detalhes se isso falhar. A causa mais comum é a porta 80 estar bloqueada por uma alteração no firewall após a instalação inicial.