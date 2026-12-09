---
title: 管理客户订阅
---

客户订阅部分为您提供商店中所有活跃、暂停和已取消的循环订阅的完整视图。您可以在此监控账单健康状况、查看单个订阅详情，并在出现问题时采取相应措施。

## 查看客户订阅

导航至 **订阅 > 客户订阅** 以查看所有客户的完整订阅列表。

![客户订阅列表](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

列表显示每个订阅的客户、计划名称、当前状态、下次账单日期以及已完成的计费周期数。

### 筛选和搜索

使用右侧的筛选面板，按以下条件缩小订阅范围：

- **状态** — 按活跃、试用、逾期、暂停、已取消或已过期进行筛选
- **计划** — 查看特定计划的订阅
- **提供商模式** — 原生（由 Stripe/PayPal 管理）或回退（内部计费）
- **首单：从未支付** — 首单未支付或已取消的订阅

订阅在其首单支付后开始。对于银行转账或现金支付，即为您将订单标记为已支付之时。在 1.9.1 版本之前，订阅可以在没有支付的情况下开始。更新后，请检查一次 **活跃** 状态且 **首单：从未支付** 的订阅。如果款项已到账（例如通过银行转账），请将订单标记为已支付。否则，请取消该订阅，否则其下次续订费用将向客户保存的卡片收取。

退款或取消订单不会终止已经启动的订阅。如果订阅应当结束，请同时取消该订阅。

使用搜索栏通过客户电子邮件地址查找订阅。

## 订阅状态

了解每种状态有助于您识别需要关注的订阅：

| 状态 | 含义 |
|--------|---------------|
| **试用** | 客户处于免费或优惠价格的试用期内 |
| **活跃** | 订阅状态正常 — 账单已结清且访问权限有效 |
| **逾期** | 付款尝试失败 — 系统正在重试。客户在宽限期内仍保留访问权限 |
| **已暂停** | 订阅已暂时中止 — 不产生账单，无访问权限 |
| **已取消** | 已请求取消。客户可能仍可在周期结束日期前保留访问权限 |
| **已过期** | 订阅已完全结束 — 试用期已过期、达到最大计费周期数或取消期已过 |

处于 **逾期** 状态的订阅需要最密切关注 — 如果付款持续失败且宽限期结束，订阅将被暂停。

## 查看订阅详情

点击任意订阅以打开详情视图。此处显示：

### 当前计费周期

- **当前周期开始 / 结束** — 当前有效计费窗口的日期
- **下次计费日期** — 下次尝试扣款的日期
- **上次计费日期** 和 **上次计费状态** — 最近一次计费尝试的结果
- **计费周期计数** — 已完成的成功计费周期数量

### 订阅信息

- **计划** 和 **价格层级** — 客户所使用的计划及计费频率
- **产品 / 变体** — 与此订阅关联的目录产品（如适用）
- **数量** — 席位或单位数量（适用于基于数量的计划）
- **支付令牌** — 用于定期扣款的已存储支付方式

### 试用详情

如果订阅处于试用状态，**试用结束日期** 将显示客户试用期何时结束以及正式计费何时开始。

### 取消详情

对于已取消的订阅，您可以查看：

- **Cancellation Type** — Whether cancellation was immediate, at period end, or scheduled
- **Canceled At** — When the cancellation was requested
- **Cancellation Reason** — Notes about why the customer cancelled (if recorded)
- **Reactivation Deadline** — The last date the customer can reactivate without re-subscribing from scratch

### Grace period and commitments

- **Grace Period End Date** — If a payment has failed, this shows the deadline before access is suspended
- **Minimum Commitment End Date** — For plans with minimum commitments, the earliest cancellation date

## Pausing a subscription

A paused subscription stops billing temporarily while also suspending access. This is useful for customers who want to take a break without fully cancelling.

To view paused subscriptions, filter by **Status: Paused**. The detail view shows:

- **Paused At** — When the pause began
- **Pause Reason** — Notes on why it was paused
- **Auto Resume Date** — If set, the date the subscription will automatically resume billing and access

Subscriptions resume either on the auto-resume date or when the customer manually reactivates.

## Billing cycle logs

Every billing attempt — successful or failed — is recorded in the billing cycle log. Navigate to **Subscriptions > Billing Cycle Logs** to view this history.

![Billing cycle log list](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Reading a billing cycle log entry

Each log entry records:

- **Subscription** — 此计费尝试所属的客户订阅
- **Cycle Number** — 顺序计费周期（周期 1 = 试用期后的首次扣款）
- **Billing Date** — 尝试扣款的日期
- **Status** — 待处理、处理中、成功、失败或重试中
- **Amount breakdown**:
  - **Base Amount** — 任何调整之前的套餐价格
  - **Quantity Amount** — 座位/单位数量的额外费用
  - **Add-ons Amount** — 活跃附加组件的总成本
  - **Discount Amount** — 应用的总折扣
  - **Total Amount** — 最终收取（或尝试收取）的金额
- **Payment Method** — 使用的银行卡或支付方式
- **Provider Transaction ID** — 支付提供商的参考编号（用于退款查询）
- **Failure Reason** — 如果计费失败，失败的原因（例如，银行卡被拒、余额不足）

### 诊断支付失败

如果客户就计费问题联系您，请找到他们的订阅并检查计费周期日志。**Failure Reason** 字段解释了出错的原因。常见的失败原因包括：

- **Card declined** — 客户的银行卡被其银行拒绝
- **Insufficient funds** — 计费时账户余额过低
- **Card expired** — 已保存的支付方式已过期
- **Network error** — 与支付提供商之间的临时连接问题 — 通常在重试后解决

对于持续失败的情况，请引导客户在其账户设置中更新支付方式。

## 续订如何履行

每次成功的续订扣款都会为该计费周期创建一个全新的已支付订单 — 它不仅仅是一条支付记录。该订单将完全按照结账时下单的流程，通过您正常的履行流程进行处理：

- **Physical products** — 续订订单进入您的常规履行队列，进行拣货、包装和发货。

扣款成功后，库存并不会立即自动分配，因此临时的库存不足永远不会阻止已经成功的扣款——您仍然可以看到该订单，并可根据库存情况进行履约。
- **数字产品** — 在续订订单创建的那一刻，访问权限（下载链接、许可证密钥）会自动重新授予，方式与首次购买时完全相同。

续订订单会复制启动订阅的那个订单的收货和账单信息，因此您无需重新输入任何内容。它们在您的**订单**列表中不会带有特殊标记，但您始终可以追溯特定周期对应的订单：打开**订阅 > 计费周期日志**，点击该周期的日志条目，**订单**字段会直接链接到对应订单。

## 自动订阅邮件

Spwig 会自动发送订阅生命周期邮件——您无需手动触发这些邮件。商家最常询问的邮件包括：

| 邮件 | 发送时机 |
|-------|----------------|
| **续订提醒** | 在即将进行的续订扣款之前 |
| **试用即将结束** | 在免费或优惠价格试用转为正式计费之前 |
| **支付失败** | 在续订扣款失败后立即发送，并在宽限期即将结束时再次发送最终通知（催款） |
| **取消确认** | 当订阅被取消时 |

Spwig 还会在订阅生命周期的相关节点发送欢迎、支付成功、暂停/恢复、到期、重新激活、套餐变更以及支付方式即将过期的邮件。所有这些均为普通邮件模板——请参阅[邮件模板](/help/email-templates)以查看或自定义其内容，并确认它们处于启用状态。

## 客户自助服务

客户无需就常规订阅变更联系您——他们可以从自己的账户中管理订阅：查看详细信息和账单历史、暂停、恢复、取消订阅以及更新已保存的支付方式。

这涵盖了大多数本会进入您支持队列的问题，因此当客户就其订阅事宜联系您时，值得先检查他们是否已尝试过其账户页面，然后再在管理后台中为他们进行修改。

## 提示

- 每周检查 **逾期** 筛选器，以发现面临流失风险的订阅。在宽限期到期之前，给客户发送一封简短的邮件通常可以解决付款问题。
- 计费周期日志为只读 — 它们会自动创建且无法修改。这确保了可靠的审计跟踪。
- 如果客户的订阅显示为 **逾期**，但他们已经更新了付款方式，下一次自动重试将使用新卡。重试遵循在计划中配置的宽限期时间表。
- **已过期** 的订阅不会被删除 — 它们仍可见以供报告使用。使用日期筛选器以关注当前处于活动状态的订阅。
- 对于处于 **试用** 状态的订阅，请检查 **试用结束日期**，以预判即将到来的首次扣款，并主动解决任何付款方式问题。
- 如果客户表示实体续订“尚未发货”，请检查您的常规履行队列，而不是订阅记录 — 续订订单与其他任何订单的履行方式相同，不会插队。