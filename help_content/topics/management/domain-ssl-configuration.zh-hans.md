---
title: 域名与SSL配置
---

本指南说明如何将自定义域名连接到您的Spwig商店并设置SSL证书以实现安全的HTTPS访问。您可以在安装时配置域名，也可以稍后添加。

> **谁可以更改此设置:** 域名与SSL控制商店的网址及其安全证书，因此只有超级用户（商店所有者）账户可以管理它。没有员工角色可以访问此设置，员工成员在站点设置中看不到**域名与SSL**选项卡。

## 安装后添加域名

如果您在没有域名的情况下安装了Spwig（使用服务器的IP地址），则可以在任何时候添加域名。

### 步骤1: 设置DNS

通过您的域名注册商或DNS提供商:

1. 创建一个**A记录**，将您的域名（或子域名）指向服务器的IP地址
2. 如果使用类似`shop.example.com`的子域名，请为`shop`创建A记录
3. 等待DNS传播 - 这通常需要5-60分钟

验证DNS记录是否正常工作:

```bash

dig +short shop.example.com

```

这应该返回您的服务器IP地址。

### 步骤2: 运行域名配置脚本

通过SSH登录到您的服务器并导航到Spwig安装目录:

```bash

./configure-domain.sh

```

该脚本将:

1. 要求您输入域名
2. 验证DNS是否指向您的服务器
3. 更新商店的配置
4. 从Let's Encrypt获取免费SSL证书
5. 配置Web服务器使用HTTPS
6. 重启相关服务

您的商店现在可以通过`https://yourdomain.com`访问。

### 步骤3: 更新商店设置

在添加域名后，登录到您的管理面板并转到**商店设置**。验证**商店URL**是否与您的新域名匹配。这可以确保电子邮件、发票和链接使用正确的地址。

## SSL证书

### 自动SSL（Let's Encrypt）

在**独立模式**下，安装程序会自动从Let's Encrypt获取免费SSL证书。这些证书:

- 被所有主流浏览器信任
- 有效期为90天
- 自动续订 — 每天运行一次续订检查，当证书剩余时间少于30天时会自动续订
- 保护您的确切域名（例如 `shop.example.com`）

您无需手动管理续订。

### 自签名证书

在某些情况下，Spwig会使用自签名证书代替：

- **本地模式** 安装（开发/测试）
- 当Let's Encrypt无法访问您的服务器时（防火墙阻止端口80，DNS尚未传播）
- 当未配置域名时（仅IP访问）

自签名证书加密流量但不被浏览器信任 —— 访客会看到安全警告。这在测试中是可以接受的，但在生产环境中不应使用。

### Sidecar模式SSL

在**Sidecar模式**中，您的现有Web服务器（Apache、Nginx、Caddy等）处理SSL终止。Spwig在代理后面使用HTTP端口运行。按照常规方式在主Web服务器上配置SSL。

安装程序会生成一个代理配置块，您可以将其添加到Web服务器中。对于Nginx，它看起来类似于：

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## 更改您的域名

要切换到其他域名：

1. 为新域名设置DNS（A记录指向您的服务器）
2. 使用新域名再次运行 `./configure-domain.sh`
3. 脚本会更新所有配置，获取新证书并重启服务
4. 在管理面板中更新 **商店设置** 中的新URL

一旦配置更新，旧域名将停止工作。

## 故障 Diagnosis

### "DNS验证失败"

配置域名脚本会在请求证书前检查您的域名是否指向您的服务器。如果此检查失败：

- 使用 `dig +short yourdomain.com` 验证 A 记录是否正确
- 再等待几分钟以完成 DNS 传播
- 检查您配置的是确切的域名或子域名（而非通配符）

### “Let's Encrypt 速率限制已达到”

Let's Encrypt 将每个域名的证书请求限制为每周 5 次。如果您达到此限制：

- 等待 7 天后再重试
- 在此期间使用不同的子域名
- 在等待期间，商店仍可通过 HTTP 或使用自签名证书访问

### “端口 80 无法访问”

Let's Encrypt 必须通过端口 80 连接到您的服务器以验证域名所有权。请确保：

- 您的防火墙允许端口 80 的入站 TCP 连接
- 没有其他应用程序正在阻止端口 80
- 您的云提供商的安全组或网络防火墙允许端口 80

### 证书续期失败

如果自动续期失败，证书将在 90 天后过期。要手动续期：

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

如果此操作失败，请检查续期日志以获取详细信息。最常见的原因是初始安装后防火墙更改导致端口 80 被阻止。