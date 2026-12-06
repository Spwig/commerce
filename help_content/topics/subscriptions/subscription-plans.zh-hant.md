---
title: 訂閱方案
---

訂閱方案讓您為您的產品提供重複計費 —— 對於消耗品、服務、精選禮盒或任何客戶會反覆購買的產品都非常理想。本指南說明如何建立和設定方案、設定定價等級、新增試用期間，以及附加可選的附加元件。

## 開始使用

導覽至管理介面側邊欄中的 **Subscriptions > Subscription Plans**。方案清單會顯示所有您的方案及其定價模式、活躍訂閱者數量和可見性狀態。

![訂閱方案清單](/static/core/admin/img/help/subscription-plans/plan-list.webp)

要建立新方案，請按一下 **Create with Wizard** 按鈕 —— 這會開啟方案建立精靈，逐步引導您完成設定。旁邊的 **+ Add Plan** 按鈕則會開啟空白表單，讓想要手動設定所有內容的商家可以自行設定。

單獨的方案無法購買 —— 它只是一個範本。在此建立之後，請從產品的 **Subscriptions** 標籤（僅限簡單、變量和數位產品）附加到一個或多個產品，讓客戶實際上可以訂閱。請參閱 [將產品作為訂閱方案銷售](/help/selling-products-as-subscriptions) 來完成這一步。

## 方案編輯器

開啟現有的方案（從清單中按一下其名稱，或按鈕筆圖示）會帶您到方案編輯器。標題列顯示方案名稱、其定價模式、**Active**/**Inactive** 和 **Public**/**Private** 狀態徽章，以及建立日期。標題列右上角的兩個按鈕用來儲存變更 —— 記號圓圈圖示儲存並返回清單，普通勾號圖示儲存並留在頁面中，以便繼續編輯。

在標題下方，一個統計條總結方案的概覽：**活躍訂閱**, **定價等級**, **附加元件**, 和 **總收入**。

其餘表單分為五個標籤：

{"| Tab | What it contains |\n|-----|-------------------|\n| **General** | Plan Information (name, slug, description) and Status (active/public) |\n| **Pricing** | Pricing Configuration, Trial Period, and Limits & Restrictions |\n| **Tiers & Add-ons** | The Pricing Tiers and Add-ons editor |\n| **Lifecycle** | Cancellation Policy and Plan Change Behavior |\n| **Advanced** | Provider Integration and Statistics |\n\nThe sections below walk through each tab's settings. When you create a brand-new plan directly from **+ Add Plan** (rather than the wizard), the same fields appear in a single scrollable form instead of tabs — save the plan once and reopen it to get the full tabbed editor.\n\n## Plan information (General tab)\n\nThe **Plan Information** card captures the core identity of your plan.\n\n- **Plan Name** — The name customers see when subscribing. Click the globe icon to add translations for other store languages.\n- **Slug** — A URL-friendly identifier auto-generated from the name (e.g., `premium-plan`). This is used internally and in integrations.\n- **Description** — Optional text describing what the plan includes. Supports translations.\n\nThe **Status** card on the same tab controls the **Active** and **Public** toggles — see [Visibility and status](#visibility-and-status) below.\n\n![General tab of the plan editor](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)\n\n## Pricing model (Pricing tab)\n\nThe **Pricing Configuration** card controls how pricing is structured for this plan:\n\n| Pricing Model | Best For |\n|---------------|----------|\n| **Tiered Pricing** | Offering monthly, quarterly, and annual commitment options with discounts for longer terms |\n| **Quantity-Based** | Per-seat or per-user pricing where the total scales with quantity (e.g., team licenses) |\n| **Flat Rate** | A single fixed price with no variations |\n"}

對於**基於數量**的方案，請勾選**允許數量**，並設定**最小數量**（所需的最少席位數），以及選擇性地設定**最大數量**以限制訂閱者可購買的席位上限。

![方案編輯器的定價分頁](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## 定價層級（層級與附加功能分頁）

定價層級定義了此方案中客戶可用的計費週期和折扣選項。請在**層級與附加功能**分頁的**定價層級**卡片中新增它們，與附加功能編輯器並列。

每個層級包含以下欄位：

- **層級名稱** — 顯示給客戶的標籤（例如：`每月`、`每年 — 節省 20%`）。支援多語言翻譯。
- **計費週期** — 客戶被收費的頻率：每日、每週、每月、每季、每半年或每年。
- **計費間隔** — 計費週期的倍數。若設定為 `2` 且週期為每月，則每 2 個月計費一次。
- **折扣百分比** — 應用於此層級產品價格的折扣。設定為 `0` 表示全價，或設定為 `20` 表示打八折。此折扣會疊加在產品本身的促銷價格之上。
- **預設層級** — 將其中一個層級標記為預設，以便客戶檢視訂閱選項時自動預選該層級。

折扣從客戶的第一個計費週期開始適用，而非僅限於續約——具有 20% 折扣的層級會從第一天開始收取 8 折費用（如果方案包含試用期，則從試用期結束後的首次收費開始）。

### 範例：具有三個選項的分層方案

對於一個「咖啡俱樂部」訂閱方案：

| 層級名稱 | 計費週期 | 折扣 |
|-----------|---------------|----------|
| 每月 | 每月 | 0% |
| 每季 — 節省 10% | 每季 | 10% |
| 每年 — 節省 20% | 每年 | 20% |

## 方案附加功能（層級與附加功能分頁）

附加功能是訂閱者可附加到其方案上的可選額外項目。請在同一分頁中定價層級下方的**附加功能**卡片中新增它們：

- **附加功能名稱** — 顯示給客戶的名稱。

支援翻譯。
- **描述** — 該附加模組提供的內容。
- **價格** — 該附加模組的費用。
- **計費頻率** — 該附加模組是按 **計費週期**（重複計費）還是 **一次性** 費用在訂閱開始時收取。
- **允許數量** — 選擇以讓客戶購買多個該附加模組單元。
- **必要** — 勾選此選項以在所有新訂閱中自動包含該附加模組。

必要附加模組無法由客戶刪除。

![方案編輯器的等級與附加模組選項卡](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## 試用期（定價選項卡）

試用期讓客戶在第一次完整收費前嘗試您的訂閱。在下面的 **試用期** 卡片中進行此設置：

- **試用期（天數）** — 免費試用天數。設為 `0` 以關閉試用期。最大為 365 天。
- **試用價格** — 試用期間的可選降低價格（例如，第一個月為 $1）。留空以完全免費試用。

## 限制與限制（定價選項卡）

**限制與限制** 卡片，也在定價選項卡中，包含：

- **最大計費週期** — 訂閱自動結束前的總計費週期數。留空以無限重複計費。適用於分期付款計畫或時間限制的訂閱。

**設定費用** 和 **排序順序** 不屬於此卡 — 它們是在您第一次透過 **建立精靈** 流程建立方案時設置的，之後無法從編輯畫面更改。如果您需要調整任一值，請停用方案並透過精靈重新建立，而不是編輯現有方案。請注意，在此版本中設定費用還未在結帳時自動收取 — 請將此欄位視為未來更新的保留欄位，而不是工作費用。

## 取消政策（生命週期選項卡）

在 **取消政策** 卡片中控制客戶如何取消其訂閱：

| 政策 | 說明 |
|--------|-------------|
| **隨時取消** | 客戶可隨時立即取消 |
| **週期結束時取消** | 取消將於已付費週期結束時生效 — 客戶可持續使用至到期日 |
| **需滿足最低承諾** | 客戶在取消前必須完成最低計費週期數 |

其他設定：

- **最低承諾（週期數）** — 使用承諾政策時，設定所需的計費週期數（例如，`3` 代表 3 個月的最低期限）。
- **寬限期（天數）** — 付款失敗後，訂閱被暫停前可繼續使用的天數。設定為 `0` 可立即暫停。
- **重新啟用期（天數）** — 取消後，客戶可重新啟用訂閱而無需從頭重新訂閱的天數。

## 方案變更行為（生命週期分頁）

位於取消政策下方的 **方案變更行為** 卡片，用於控制客戶在方案之間升級或降級時發生的情況：

- **升級行為** — 設定為 **立即**（現在收取按比例計算的金額）或 **續約時**（在下一個計費日期切換）。
- **降級行為** — 設定為 **立即**（將信用額度應用於下一張帳單）或 **續約時**（在下一個計費日期切換）。

![方案編輯器的生命週期分頁](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## 進階分頁

**進階** 分頁包含您日常操作中很少需要的設定：

- **供應商整合** — 將此方案對應至付款供應商（例如，`{"stripe": "price_xxx", "paypal": "P-xxx"}`）的方案/價格 ID，適用於透過供應商而非 Spwig 自身的計費引擎原生管理訂閱的商店。
- **統計資訊** — 唯讀數據：**活躍訂閱數**、**總營收**，以及方案的 **建立於** / **更新於** 時間戳記。這些數據與頁面頂部的統計條一致。

![方案編輯器的進階分頁](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## 可見性與狀態（一般分頁）

- **啟用** — 取消勾選以停用方案，使無法建立新的訂閱。現有訂閱不受影響。
- **公開** — 取消勾選以在客戶端頁面隱藏該方案（適用於內部或舊版方案，現有訂閱者仍可繼續使用）。

## 提示

- 使用**試用期**來減少猶豫 — 即使是短短 7 天的免費試用，也能顯著提高訂閱產品的轉換率。
- 設定**三個定價層級**（月付、季付、年付）並提供遞增折扣，以鼓勵年付承諾並改善現金流。
- 對於服務型訂閱，將**取消政策**設為**期末取消**，讓客戶在付費期間內保留存取權限 — 這感覺公平且能減少拒付。
- 將**寬限期**設為 3–7 天以應對付款失敗。這讓客戶有時間在失去存取權限前更新付款方式。
- 謹慎使用附加功能的**必要**旗標 — 僅用於真正強制要求的事項（例如：服務協議），不要將其作為抬高價格的手段。
- 停用沒有訂閱者的方案，而不是刪除它們 — 這可保留先前訂閱客戶的歷史數據。