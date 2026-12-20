---
title: 支付设置
---

支付服务商将您的商店连接到支付网关，使您能够在结账时接受信用卡、数字钱包和其他支付方式。Spwig 支持同时使用多个服务商，为您的客户提供灵活的支付选项。

![支付服务商](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## 可用服务商

| 服务商 | 描述 |
|----------|-------------|
| **Stripe** | 信用卡、Apple Pay、Google Pay 以及 135 多种货币 |
| **PayPal** | PayPal 余额、借记/信用卡以及“先买后付”选项 |
| **Airwallex** | 针对跨境商务优化的多币种支付 |
| **Square** | 支持集成 POS 的线下和线上支付 |
| **Revolut** | 具有竞争力的汇率的快速欧洲支付 |

## 连接服务商

导航至 **设置 > 支付服务商** 并点击 **连接服务商** 以启动设置向导。

### 第 1 步：选择服务商

从可用的支付服务商中进行选择。每张卡片显示该服务商支持的功能和地区。

### 第 2 步：设置说明

查看特定服务商的设置指南。内容包括：
- 如何在该服务商处创建账户（如果您还没有账户）
- 如何在服务商的控制面板中找到您的 API 凭据
- 任何先决条件（例如，企业验证）

### 第 3 步：输入凭据

输入您的 API 凭据：
- **API 密钥 / 密钥** — 来自服务商控制面板的身份验证凭据
- **结账模式** — 选择客户如何与支付表单交互：

| 模式 | 描述 |
|------|-------------|
| **托管** | 客户被重定向到服务商的支付页面（例如，Stripe Checkout）。设置最简单，PCI 合规性由服务商处理。 |
| **集成** | 支付表单直接嵌入到您的结账页面中。体验无缝，但需要服务商的 JavaScript SDK。 |

- **测试模式** — 从测试密钥开始，或者关闭测试模式并输入您的正式密钥。

您只需要输入已启用模式对应的密钥。
- **Webhook Secret** — 此处为可选项。

您可以稍后添加，请参阅 [Webhooks](#webhooks)。

### 第 4 步：测试连接

点击 **Test Connection** 以验证您的凭据是否有效。向导将检查：
- API 密钥身份验证
- 账户权限

### 第 5 步：配置并保存

完成提供商设置：
- **Active** — 启用或禁用该提供商
- **Default Provider** — 将其设置为结账时的主要支付方式
- **Display Name** — 结账时向客户显示的名称
- **Sort Order** — 控制提供商在结账时的显示顺序（数字越小，显示越靠前）

## 更改账户密钥

您可以随时更改已连接的提供商，例如更新密钥、添加 webhook 密钥或从测试模式切换到实时支付：

1. 导航至 **Settings > Payment Providers** 并打开该账户
2. 点击 **Reconfigure Credentials**
3. 输入已更改的内容。已保存的密钥不会显示。如果希望保留已保存的密钥，请留空该字段。
4. 点击 **Continue**，测试连接，然后保存您的更改

订单、退款以及您选择的支付方式将保留在该账户中。

> **注意：** 仅使用同一提供商账户的密钥。若要切换到其他账户，请将其作为新提供商连接，并关闭旧提供商。之后您仍然可以退款较早的订单。

## 支付仪表板

导航至 **Settings > Payment Dashboard** 以查看您的支付活动概览：

### 需要处理的操作

顶部的警报卡片会突出显示需要关注的问题：
- **Failed Transactions** — 无法处理的支付
- **Pending Captures** — 已授权但等待捕获的支付
- **Connection Errors** — 存在连接问题的提供商

### 收入分析

- **Revenue Chart** — Visual breakdown of payment volume over time, grouped by day, week, or month
- **Performance Metrics** — Total revenue, success rate, average transaction value, and refund rate
- **Provider Comparison** — Side-by-side performance cards for each connected provider

### Transaction Breakdown

- **Status Distribution** — Completed, pending, failed, and refunded transaction counts
- **Payment Method Mix** — Which payment methods customers use most (credit card, PayPal, digital wallets)

## Managing Payment Methods

Each provider supports different payment methods. You can enable or disable specific methods per country:

1. Navigate to a provider's configuration page
2. Scroll to the **Payment Methods** section
3. Toggle individual methods on or off
4. Use country-level controls to restrict methods to specific markets

This is useful when a payment method is popular in one region but not another (e.g., iDEAL in the Netherlands, Bancontact in Belgium).

## Webhooks

Webhooks keep your store synchronized with the payment provider in real time. They handle events like:
- Payment completed or failed
- Refunds processed
- Disputes and chargebacks opened
- Subscription renewals

### Setting Up the Webhook

You set up the webhook in your provider's dashboard:

1. Copy the **webhook URL** that the last step of the setup wizard shows
2. Create a webhook in your provider's dashboard and paste the URL
3. If the provider gives you a signing secret, copy it
4. Open the account under **Settings > Payment Providers**, click **Reconfigure Credentials** and enter it as the **webhook secret"

Test mode and live payments each need their own webhook.

### Webhook Monitoring

Each incoming webhook is logged with:
- **Event type** (e.g., payment_intent.succeeded)
- **Timestamp** and processing status
- **Payload** for debugging

If a webhook fails to process, it's logged as an error so you can investigate.

## Using Multiple Providers

Preserve all markdown formatting, image paths, code blocks, and technical terms.

您可以同时连接多个支付提供商：

- **默认提供商** — 结账时默认选中的提供商。请在其配置中将一个提供商标记为默认。
- **排序顺序** — 控制结账时的显示顺序。客户可以看到所有已启用的提供商，并选择他们偏好的一个。
- **故障转移** — 如果某个提供商出现停机，客户仍可使用备用提供商进行支付。

## 提示

- 从 **Stripe** 或 **PayPal** 开始 — 它们覆盖的支付方式和地区范围最广。
- 在正式上线前，使用**沙盒/测试模式**处理测试交易。每个提供商的文档中都提供了测试卡号。
- 启用**多个提供商**，以便在某个提供商出现问题时，客户拥有备用支付选项。
- 为您偏好的提供商设置**较低的排序顺序**，使其在结账时首先显示。
- 每周监控支付仪表板，以便及早发现失败的交易和连接问题。
- 妥善保管您的 API 凭据 — 它们以加密形式存储在数据库中，但绝不应共享。