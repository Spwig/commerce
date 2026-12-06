---
title: 添加产品
---

本指南将指导您在商店中创建新产品。产品表单分为多个部分，涵盖基本信息、媒体、价格、库存、SEO 等内容——您可以一次性填写所有内容，也可以稍后返回完成各个部分。

## 开始使用

从侧边栏导航到 **产品 > 所有产品** 以查看您的产品目录。点击右上角的 **+ 添加产品** 按钮以打开产品创建表单。

![产品列表页面](/static/core/admin/img/help/add-product/product-list-page.webp)

## 基本信息

**基本信息** 部分用于定义产品的核心身份。

![添加产品表单](/static/core/admin/img/help/add-product/add-product-form.webp)

### 必填字段

- **名称** — 向客户显示的产品名称。点击地球图标可为其他语言添加翻译。
- **Slug** — 名称的 URL 友好版本（自动生成）。如有需要，请自定义。
- **SKU** — 您的内部库存单位代码。
- **产品类型** — 从以下选项中选择：简单、可变、数字、捆绑、礼品卡、可定制、可配置或预订。
- **分类** — 将产品分配到某个分类，以便进行组织和店面导航。

### 状态和可见性

位于表单底部的 **状态** 部分：

- **状态** — 工作时设置为 **草稿**，准备销售时设置为 **已发布**，对于不再提供的产品设置为 **已停产**。
- **是否精选** — 勾选以在您的店面中突出显示此产品。
- **是否为数字产品** — 如果此产品包含数字下载（文件、许可证），请勾选。可以与任何产品类型组合使用。
- **从店面隐藏** — 将产品从目录列表中隐藏，同时保留其作为配置器选项或捆绑组件的可用性。

### 可选字段

- **品牌** — 如适用，请关联一个品牌。
- **标签** — 在此选项卡下方的 **标签** 卡片中分配一个或多个标签。

标签与系列是分开的——它们是用于组织和筛选产品的快速、自由形式的标签，而非商品分组。

开始输入以搜索现有标签，或输入新名称以即时创建标签。

请参阅 **产品标签** 帮助主题，了解如何直接创建、重命名和批量删除标签。

![基本信息选项卡上的标签卡片，标签选择器中已应用两个标签](/static/core/admin/img/help/add-product/tags-card.webp)

### 产品描述

- **简短描述** — 显示在产品列表和卡片中。请保持简洁且富有吸引力。
- **完整描述** — 显示在产品详情页上的详细产品描述。使用富文本编辑器添加格式、图片、视频和表格。

两个描述字段均支持翻译功能——点击地球图标以提供其他语言的内容。

### 特性和规格

**产品详情** 部分包含两个结构化数据字段：

- **特性** — 用于产品亮点的键值对（例如，“电池续航：20 小时”）。
- **规格** — 用于产品页面规格选项卡的技术细节（例如，“处理器：Intel i7”）。

## 媒体

**媒体** 部分允许您使用集成的媒体库管理产品图片。

![媒体选项卡](/static/core/admin/img/help/add-product/media-tab.webp)

1. 点击 **+ 从媒体库添加图片** 以打开媒体选择器。
2. 选择现有图片或直接上传新图片。
3. 拖动图片以重新排序——**第一张图片** 将成为在列表和卡片中显示的主要产品图片。

图片列表下方的 **图库设置** 卡片中的 **图库类型** 字段控制图片在商店前端的显示方式：标准图库、轮播、网格布局、缩放图库或 360° 视图。

## 定价

设置您的产品定价并配置销售。

![定价选项卡](/static/core/admin/img/help/add-product/pricing-tab.webp)

### 常规定价


- **Regular Price** — The standard retail price customers will see。

The currency is set alongside the price amount.
- **Cost** — Your cost of goods, used for profit calculations.

This is never shown to customers.

### Sale settings

Configure temporary discounts:

- **Sale Type** — Choose from: No Sale, Fixed Sale Price, Amount Off, or Percentage Off.
- **Sale Value** — The discount amount or percentage.
- **Sale Start Date / Sale End Date** — Schedule when the sale activates and expires. Leave empty for an immediate start or no end date.

### Multi-currency pricing

If multi-currency is enabled on your store, a **Pricing Strategy** field appears:

- **Dynamic Pricing** — Prices in other currencies are automatically calculated using your configured exchange rates.
- **Fixed Pricing** — Set a specific price for each currency independently using the **Multi-Currency Pricing** section that appears below.

## Inventory

Manage stock levels, shipping behavior, and physical product attributes.

![Inventory tab](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Stock management

- **Track Inventory** — Enable to track stock quantities (enabled by default).
- **Low Stock Threshold** — Get alerts when stock drops below this number (default: 5).
- **Allow Backorders** — Enable to accept orders even when out of stock. New products start with the **Allow Backorders by Default** value from **Settings > Store Settings > Commerce**, but you can override it per product here at any time.
- **Out of Stock Action** — Override the site-wide or category behavior when this product runs out: hide it, show it as unavailable, show a "Notify Me" button, or allow backorders.

Stock quantities are managed per warehouse. After saving the product, use the **Stock Items** section at the bottom of the form (or navigate to **Products > Stock Items**) to set quantities at each warehouse location.

### Physical attributes

Preserve all markdown formatting, image paths, code blocks, and technical terms.

输入产品的重量（千克）和尺寸（长、宽、高，单位：厘米），以便准确计算运费。

### 配送

- **需要配送** — 指示该产品是否需要配送给客户。实体产品默认开启；您的店面和结账流程会据此判断是否收集配送地址并计算订单运费。Spwig 会自动为数字产品、预订产品和礼品卡产品关闭此选项，因为这些产品从不通过邮寄方式交付——您无需（也无法）为这些产品类型重新开启此选项。对于看似数字产品但实际为实体的产品（例如装在盒子里邮寄的实体礼品卡），请保持勾选。
- **首选配送包装** — 可选地选择您已配置的配送包装之一。设置后，运费计算将使用该包装自身的尺寸，而非上述产品的重量和尺寸——适用于始终以相同标准纸箱或信封发货的产品。留空则使用产品自身的物理属性。在 **配送 > 包装** 下管理可用包装。

### 预售

使用 **预售** 卡片在产品无库存时进行销售——适用于希望在发布前开始接受订单的即将发布产品：

- **启用预售** — 启用后，即使产品缺货，客户也可购买该产品。
- **预售发布日期** — 预计可用日期，将显示给客户。
- **预售消息** — 显示给客户的简短自定义消息，最多 200 个字符（例如：“2026 年 3 月发货”）。

### 产品标识符

用于市场列表和库存系统的标准产品代码：

- **GTIN** — 全球贸易项目代码
- **EAN** — 欧洲商品编码
- **UPC** — 通用产品代码（美国）
- **ISBN** — 用于图书
- **ASIN** — Amazon 标识符
- **MPN** — 制造商部件号

### 国际配送 / 海关

国际运输所需（展开 **国际运输 / 海关** 部分）：

- **HS 编码** — 协调制度分类代码
- **原产国** — 产品的制造地
- **海关单价** — 用于海关申报的每单位价值
- **出口许可证号** — 仅管制或限制物品需要
- **出口许可证有效期** — 出口许可证的到期日期

## SEO

优化产品在搜索引擎中的可见性。

![SEO 选项卡](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Meta 标题** — 在搜索引擎结果中显示的标题。点击地球图标进行翻译。
- **Meta 描述** — 用于搜索结果的简短描述（最多 160 个字符）。点击地球图标进行翻译。
- **自动生成 SEO** — 勾选后，在保存产品时自动生成 SEO 内容。

实时的 **搜索结果预览** 会准确显示您的产品在 Google 搜索结果中的外观。

## 产品页面设置

在 **高级** 选项卡中，**产品页面设置** 卡片允许您控制该产品的店面页面外观：

- **页面模板** — 为单个产品覆盖站点默认的产品页面布局：经典、全宽、画廊聚焦或数字。保持设置为 **使用站点默认** 以继承您的设计设置中指定的布局——大多数产品应保持默认设置，以便那里的模板更改自动应用。
- **显示相关产品** — 在页面底部显示相关产品。
- **显示评论** — 显示客户评论。
- **显示规格** — 显示规格选项卡。

**画廊类型** 字段——控制产品图片的显示方式（标准画廊、轮播、网格布局、缩放画廊或 360° 视图）——在 **媒体** 选项卡中单独设置。

![显示产品页面设置卡片的高级选项卡，包含页面模板下拉菜单，下方为技术详情卡片](/static/core/admin/img/help/add-product/advanced-tab.webp)

## 销售渠道

**销售渠道** 字段（在状态部分）控制产品可以销售的渠道：

- **所有渠道** — 线上和线下门店（POS）均可销售。
- **仅限线上** — 不可通过 POS 终端销售。
- **仅限线下** — 不在网站上列出；仅在您的实体店中可用。

还提供一个 **条形码** 字段，用于 POS 扫描。

## 保存您的产品

准备好后，请使用右上角的保存按钮。一旦产品状态设置为 **已发布**，它将在前台商店中显示。

## 提示

- 以 **草稿** 状态开始，以便在客户看到产品之前完善它。
- 上传多张图片 —— 拍摄多张照片的产品转化率更高。
- 填写 **SEO** 字段以提高在搜索引擎中的可发现性。
- 使用 **分类**, **品牌** 和 **标签** 帮助客户浏览您的目录。
- 对于变体产品（例如不同尺寸或颜色），选择 **变体产品** 类型，并在保存后添加变体。
- 使用 **特性** 和 **规格** 添加结构化产品数据，这些数据会在产品页面的专用标签中显示。
- 如果 **需要配送** 无法保持勾选，请查看 **产品类型** —— Spwig 会自动关闭数字产品、预订产品和礼品卡产品的配送，因为这些产品不会被物理邮寄。
- 为始终使用相同箱子配送的产品设置 **首选配送包装** —— 这样可以避免您需要将该产品的重量和尺寸与实际使用的箱子保持同步。