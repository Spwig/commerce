---
title: 開始使用 POS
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

Spwig POS 可將任何平板或瀏覽器變為完整的店內收銀機——並與您的產品目錄、庫存和訂單歷史記錄相連。此清單將引導您從全新安裝到完成第一筆銷售。每個步驟都連結到專門的主題，如果您需要更多詳細資訊。

![POS 儀表板](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## 步驟 1：為商店位置啟用 POS

POS 終端機與實體商店位置綁定。在 Spwig 中，商店位置是標記為零售位置的倉庫。

1. 在管理側邊欄中導航至 **Catalog > Warehouses**。
2. 開啟您希望用作商店的倉庫，或建立一個新的倉庫。
3. 勾選 **Retail location** 開關並輸入 **POS display name**（例如："High Street Store"）。此名稱將顯示在收據和終端機選擇器上。
4. 儲存倉庫。

如果您有多個商店或希望將它們分組以進行區域報告，請先在 **POS > Store Groups** 中建立 **Store Group**，然後將每個倉庫分配到該群組。商店群組允許您設定共享的貨幣、時區和收據模板，該群組中的所有位置都會繼承這些設定。

## 步驟 2：建立或驗證至少一個具有 POS 存取權限的員工帳戶

您的員工使用與 Spwig 管理員相同的憑證登入 POS。

任何具有 **Active** 狀態且至少擁有 `pos_admin` 權限的員工帳戶都可以存取 POS。

若要檢查或授予存取權限，請前往 **Settings > Staff Management**，開啟該員工的帳戶，並確認已為其指派適當的 POS 角色。無需另外建立 POS 帳戶。

> **收銀台雙重驗證登入：** 如果帳戶使用雙重驗證登入，收銀台會在輸入密碼後要求輸入驗證器應用程式中的代碼。備用代碼也可以使用。

## 步驟 3：註冊您的第一個 POS 終端機

終端機代表單一台收銀機或裝置。您需在管理介面中註冊它，然後使用一次性配對代碼將實體裝置與其配對。

1. 前往 **POS > POS Terminals**，並點擊 **+ Add POS Terminal**。
2. 為終端機命名（例如："Front Register"），並將其指派給您在步驟 1 中啟用的商店位置。
3. 儲存終端機。Spwig 會產生一個 **8 字元的配對代碼** — 您可在終端機的詳細頁面中看到它。
4. 在您要用作收銀機的裝置上，開啟瀏覽器並前往 `/pos/`。
5. 在提示時輸入配對代碼。該裝置現在已連結到此終端機。

配對代碼為一次性使用。如果您需要重新配對裝置，請在管理介面中開啟該終端機，並點擊 **Regenerate pairing code**。

有關硬體設定選項（收據印表機、條碼掃描器、現金抽屜），請參閱 [POS 終端機設定](pos-terminal-setup)。

## 步驟 4：設定付款供應商

付款供應商將您的卡機連結至付款網路，例如 Stripe Terminal 或 Square。請使用 5 步驟設定精靈輸入您的憑證。

1. 前往 **POS > Payment Providers**，並點擊 **Configure provider**。
2. 精靈將開啟於 `/admin/pos/terminal-provider/wizard/step1/`。

![付款供應商精靈](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

選擇您的供應商（例如，**Stripe Terminal**）並按照螢幕上的指示完成五個步驟：選擇供應商 → 設定說明 → 輸入憑證 → 測試連接 → 設定位置。
4。

綠色的 **已連接** 標籤表示整合已啟用。

如果您只需要現金和手動輸入卡片，請選擇 **手動** 作為供應商 —— 不需要憑證。

有關每個支援供應商的詳細憑證欄位，請參閱 [POS 支付供應商設定](pos-payment-provider-setup)。

## 步驟 5：配對卡片讀取器

連接支付供應商後，您可以使用 3 步驅動程式精靈，將實體卡片讀取器與您的其中一個終端機配對。

1. 導航至 **POS > 卡片讀取器** 並點擊 **新增讀取器**。
2. 驅動程式精靈會從 `/admin/pos/reader/wizard/step1/` 開始。
3. 選擇您的供應商，然後選擇 **註冊新裝置**（輸入讀取器螢幕上顯示的代碼）或 **發現現有裝置**（Spwig 獲取已與供應商註冊的讀取器）。
4. 在最後一步，將讀取器分配給您在步驟 3 中建立的終端機。

每個終端機只支援一個已指派的卡片讀取器。您可以隨時從卡片讀取器清單中重新指派讀取器。

## 步驟 6：設計您的收據（第一天可選）

Spwig 會自動建立預設的收據範本。您可以馬上開始銷售，無需進行任何變更 —— 預設的收據會列印您的商店名稱、地址、明細銷售、付款方式，以及「感謝您的購買！」的頁腳。

當您準備好自定義時，請導航至 **POS > 收據範本**。選項包括您的商標、稅務 ID 編號、QR 碼推廣、退貨政策，以及紙張寬度（58mm 或 80mm 用於熱敏列印機）。您可以為每個商店或每個商店群組建立獨立的範本。

## 步驟 7：打開您的第一班次

班次追蹤誰處理了銷售以及抽屜中應該有多少現金。收銀員在 POS 本身上打開和關閉班次。

1。
在配對的裝置上，導航至 `/pos/` 並使用您的員工憑證登入。
2。

選擇終端機和商店位置。
3.

Spwig 會提示您**點算開機浮動現金** — 輸入錢箱中已有的現金金額（如果錢箱是空的，請輸入 `0`）。
4.

輕觸**開啟班次**。

收銀機現在已準備好進行銷售。

如需了解班次、現金流動和對帳報告的完整說明，請參閱[管理 POS 班次](pos-shifts)。

## 步驟 8：完成您的第一筆銷售

一旦班次開啟，銷售過程非常簡單：

1. 透過名稱搜尋產品、掃描條碼或瀏覽類別，將項目加入購物車。
2. 如有需要，套用折扣或優惠券代碼。
3. 輕觸**結帳**以開始付款。選擇付款方式（現金、透過讀卡機刷卡，或混合付款）。
4. 對於刷卡付款，讀卡機會提示客戶輕觸或插入卡片。
5. 收據會自動列印（或顯示電子收據選項）。訂單會即時儲存到您的訂單歷史記錄中。

## 步驟 9：在一天結束時關閉班次

關閉班次會鎖定收銀機並產生對帳摘要。

1. 從 POS 選單中，輕觸**關閉班次**。
2. 點算錢箱中的現金，並在提示時輸入總額。
3. Spwig 會根據開機浮動現金、現金銷售額以及班次期間的任何現金流動來計算預期現金，並向您顯示差異。
4. 確認關閉。班次報告將被儲存，並可在您的管理後台的**POS > 班次**中查看。

請將一天中從錢箱取出或加入的現金記錄為**現金流動**（透過班次選單），而不是調整關閉時的點算金額 — 這可確保您的對帳準確無誤。

## 提示

- 在第一個營業日之前完成步驟 1 至 5。

步驟 6 至 9 可在當天完成。
- 使用強勁但易記的員工密碼 — POS 員工會在收銀機輸入其憑證，過於複雜的密碼會拖慢他們的速度。
- 如果卡讀取器未顯示為線上狀態，請在卡讀取器頁面點擊 **同步讀取器**，以從您的供應商取得最新狀態。
- 在您的繁忙交易時段之前，使用 $0.01 的測試交易測試完整流程（開啟班次 → 銷售 → 收據 → 關閉班次）。
- POS 可在離線狀態下進行基本現金銷售。

卡終端機付款需要網際網路連線以進行授權。
- 您可以在同一商店位置擁有多個終端機 — 在管理員介面中新增一個新的終端機記錄，並將其配對到不同的裝置。