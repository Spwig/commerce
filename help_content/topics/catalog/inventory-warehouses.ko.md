---
title: 재고 및 창고
---

창고 시스템은 여러 위치에서 재고를 관리하고, 이행을 위한 우선순위를 설정하며, 재고 수준을 실시간으로 추적할 수 있도록 합니다. 관리자 사이드바에서 **제품 > 창고**로 이동하여 창고 위치를 관리하세요.

![창고 목록](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## 창고

### 창고 목록

창고 페이지에는 다음 정보가 포함된 카드로 모든 재고 위치가 표시됩니다:

- **이름 및 코드** — 창고 식별자 (예: "주 창고", 코드 "MAIN-WH")
- **판매 지역** — 지리적 지역 할당
- **상태 배지** — 활성/비활성, 소매 위치
- **통계** — 입고된 제품 수, 이행 우선순위, 재고 버퍼 비율
- **위치** — 도시 및 국가
- **마지막 업데이트** — 재고 수준이 마지막으로 수정된 시점

### 창고 생성

1.

**+ 창고 추가** 클릭
2.

**기본 정보**를 입력하세요:
   - **이름** — 설명용 라벨 (예: "미국 동부 창고")
   - **코드** — 짧은 고유 식별자 (예: "US-EAST") — 모든 창고에서 고유해야 합니다
   - **판매 지역** — 이행 라우팅을 위해 지리적 지역에 할당
   - **활성** — 이행에 포함하려면 활성화
3.

**주소** 섹션에 창고 전체 주소를 입력하세요
4.

**이행 설정**을 구성하세요:
   - **이행 우선순위** — 숫자가 높을수록 주문 이행 우선순위가 높습니다
   - **재고 버퍼 비율** — 안전 버퍼로 예약할 재고의 비율 (0–100)
   - **배송 위치** — 이 창고가 고객 픽업을 지원하는 경우 픽업 위치에 연결할 수 있습니다
5.

**고객 표시**를 구성하세요 (선택 사항):
   - **표시 이름** — 고객에게 표시되는 라벨 (예: "호주에서 발송").

비워 두면 창고 이름이 사용됩니다.
   - **프론트엔드에서 표시** — 제품 페이지에서 고객에게 이 창고의 원출지를 표시
6.

모든 마크다운 형식, 이미지 경로, 코드 블록 및 기술 용어를 유지하세요.

   **POS / 소매 매장** 구성(선택 사항):
   - **소매 위치** — 이 창고가 POS 터미널이 있는 실제 매장으로 사용되는지 확인
   - **POS 표시 이름** — POS 인터페이스에 표시되는 짧은 이름
   - **매장 그룹** — 설정 상속을 위해 POS 매장 그룹에 할당
7.

필요한 경우 **연락처 정보**(이름, 이메일, 전화)를 추가
8.

**저장**을 클릭

### 이행 우선순위

주문이 들어오면 시스템은 다음 기준에 따라 최적의 창고를 선택합니다:

1. **우선순위 값** — 우선순위가 높은 창고가 우선적으로 선택됩니다
2. **재고 가용성** — 충분한 재고가 있어야 합니다
3. **지역 일치** — 고객의 지역에 있는 창고가 우선적으로 선택됩니다

예를 들어, 미국 창고(우선순위 100)와 EU 창고(우선순위 60)가 있는 경우, 미국 주문은 먼저 미국 창고에서 이행됩니다.

### 재고 버퍼

재고 버퍼는 온라인으로 판매되지 않는 재고의 일정 비율을 예약합니다. 이는 다음 경우에 유용합니다:
- 매장 재고가 필요한 실제 소매 매장
- 과다 판매를 방지하기 위한 안전 재고
- 도매 주문을 위한 예약 재고

100개 단위에 대해 10% 버퍼를 설정하면 온라인 주문에 사용 가능한 단위는 90개만 됩니다.

## 재고 항목

재고 항목은 특정 창고에서 특정 제품의 실제 재고를 나타냅니다.

### 재고 수준 보기

1. 창고 카드의 **재고 아이콘**을 클릭하여 해당 창고의 재고 항목을 확인
2. 또는 제품의 **재고** 탭으로 이동하여 모든 창고의 재고를 확인

각 재고 항목에는 다음이 표시됩니다:
- **제품 이름** 및 변형(해당하는 경우)
- **보유** — 총 물리적 재고
- **할당** — 대기 중인 주문을 위해 예약된 수량
- **가용** — 보유에서 할당을 뺀 값(판매 가능한 수량)

### 주문이 재고에 미치는 영향

Spwig는 각 주문의 상태와 일치하도록 이러한 수치를 유지합니다:

| What happens | On hand | Allocated | Available |
|---|---|---|---|
| A customer orders | Stays the same | Goes up | Goes down |
| You mark the order as Shipped or Delivered | Goes down | Goes down | Stays the same |
| You cancel the order before shipping it | Stays the same | Goes down | Goes up |
| You set a shipped order back to Processing | Goes up | Goes up | Stays the same |

If you cancel an order after shipping it, the goods are not put back in stock. Add them yourself when they come back and can be sold again.

When you count your stock, also count the goods of orders you haven't shipped yet. They are still **on hand**.

### Adding stock

1. Navigate to **Products > Stock Items** and click **+ Add Stock Item**, or
2. Open a product's edit form and use the **Stock Items** inline section at the bottom
3. Select the **product** and **warehouse** (and optionally a **variant** for variable products)
4. Enter the **on hand** quantity
5. Set the **low stock threshold** — this per-item threshold triggers a low stock alert
6. Save

### Stock Movements

Every change to inventory is tracked as a **stock movement**:

| Movement Type | Description |
|--------------|-------------|
| **Receipt** | New stock received from supplier |
| **Sale** | Stock deducted for a fulfilled order |
| **Return** | Stock returned from a customer |
| **Adjustment** | Manual correction (count discrepancy) |
| **Transfer** | Moved between warehouses |
| **Reservation** | Temporarily held for an active cart |
| **Damage** | Written off as damaged or lost |
| **Recount** | Corrected to match a physical stock count |

Stock movements provide a complete audit trail of inventory changes. Beyond the **Adjust stock levels** action, Spwig also offers bulk actions on the Stock Items list to transfer, write off, and recount stock across many items at once — see [Bulk Stock Actions](/help/stock-bulk-actions).

## Inventory Tracking on Products

### Enabling inventory tracking

Preserve all markdown formatting, image paths, code blocks, and technical terms.

제품의 **재고** 섹션에서:

1. **재고 추적**을 켜서 이 제품의 재고 관리를 활성화합니다
2. **저재고 임계값**을 설정합니다 — 어느 창고의 재고가 이 수준 이하로 떨어지면 대시보드 알림을 트리거합니다
3. 재고 부족 시 주문을 수락하려면 **대기 주문 허용**을 구성합니다
4. 이 특정 제품에 대해 사이트 전체 또는 카테고리 동작을 재정의하려면 **재고 부족 시 동작**을 선택적으로 설정합니다

추적을 활성화한 후에는 제품 양식 하단의 **재고 항목** 인라인 섹션 또는 **제품 > 재고 항목**을 통해 실제 재고 수량을 관리합니다.

### 다중 창고 재고

재고 추적이 활성화되면 재고 탭에 모든 창고의 재고 수준이 요약 테이블로 표시됩니다:

- 모든 위치의 총 보유 수량
- 창고별 상세 내역
- 예약 및 할당 후 가용 수량

## 저재고 알림

시스템은 재고 수준을 자동으로 모니터링하며 다음 경우에 알림을 표시합니다:
- 제품이 **저재고 임계값** 이하로 떨어질 때
- 제품의 **가용 재고가 0**이 될 때

저재고 알림은 다음 위치에 표시됩니다:
- **쇼핑 대시보드**의 조치 필요 섹션
- 시각적 표시기가 있는 제품 목록

## 팁

- 단일 창고로 시작하고 비즈니스가 성장함에 따라 추가 창고를 늘리세요.
- 각 지역별 배송 속도 및 비용을 기반으로 이행 우선순위를 설정하세요.
- 소매 매장의 재고 버퍼를 사용하여 매장 내 재고 가용성을 확보하세요.
- 재고 이동을 정기적으로 검토하여 손실 또는 불일치를 식별하세요.
- 재주문 리드 타임에 기반하여 저재고 임계값을 설정하세요 — 재고 보충에 2주가 걸린다면, 2주치의 판매량을 커버할 수 있도록 임계값을 설정하세요.
- 과다 판매를 방지하기 위해 라이브 전환 전에 재고 추적을 활성화하세요.