---
title: Chương trình Khách hàng Thân thiết
---

Chương trình Khách hàng Thân thiết cho phép bạn thưởng cho khách hàng vì các giao dịch mua hàng và sự tương tác thông qua hệ thống dựa trên điểm. Khách hàng tích lũy điểm, thăng cấp qua các hạng và đổi phần thưởng. Điều hướng đến **Marketing > Loyalty Program** trong thanh bên quản trị.

![Bảng điều khiển khách hàng thân thiết](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Bảng điều khiển Khách hàng Thân thiết

Bảng điều khiển cung cấp cái nhìn tổng quan toàn diện về chương trình khách hàng thân thiết của bạn:

### Các chỉ số chính

- **Tổng số thành viên** — Tổng số khách hàng đã đăng ký
- **Thành viên hoạt động (30 ngày)** — Thành viên đã tích lũy hoặc đổi điểm trong 30 ngày qua
- **Điểm chưa đổi** — Tổng số điểm chưa được đổi của tất cả thành viên
- **Tỷ lệ đổi điểm** — Tỷ lệ phần trăm điểm đã tích lũy được đổi
- **Điểm đã tích lũy (30 ngày)** — Điểm đã tích lũy trong 30 ngày qua
- **Điểm đã đổi (30 ngày)** — Điểm đã đổi trong 30 ngày qua
- **Điểm trung bình/thành viên** — Số dư điểm trung bình cho mỗi thành viên
- **Quy tắc đang hoạt động** — Số lượng quy tắc tích lũy điểm đang hoạt động

### Thao tác nhanh

Bảng điều khiển có các thẻ tắt để quản lý mọi khía cạnh của chương trình:
- **Thành viên** — Xem và quản lý thành viên khách hàng thân thiết
- **Hạng** — Cấu hình các hạng thành viên
- **Phần thưởng** — Thiết lập danh mục phần thưởng
- **Lịch sử đổi** — Xem lịch sử đổi điểm
- **Quy tắc** — Cấu hình cách tích lũy điểm
- **Huy hiệu** — Quản lý huy hiệu thành tựu
- **Chiến dịch** — Chạy các chiến dịch khách hàng thân thiết đặc biệt
- **Phân khúc** — Tạo các phân khúc thành viên để nhắm mục tiêu

### Biểu đồ và Phân tích

- **Xu hướng đăng ký thành viên** — Số lượng thành viên mới đăng ký theo thời gian
- **Điểm tích lũy so với Điểm đã đổi** — Theo dõi cân bằng luồng điểm
- **Phân bố hạng** — Xem cách thành viên được phân bố qua các hạng

## Thiết lập Chương trình

### Bước 1: Tạo các Hạng

Các hạng xác định cấp độ thành viên với các lợi ích tăng dần:

1. Điều hướng đến **Loyalty > Tiers**
2. Tạo các hạng như Bronze, Silver, Gold, Platinum
3. Đối với mỗi hạng, thiết lập:
   - **Tên** — Tên hiển thị của hạng
   - **Xếp hạng** — Thứ tự sắp xếp (xếp hạng thấp hơn = hạng thấp hơn, ví dụ: Bronze = 1, Silver = 2)
   - **Màu sắc** — Màu sắc nhấn mạnh trực quan hiển thị trên huy hiệu thành viên
   - **Điểm tích lũy tối thiểu** — Tổng số điểm tích lũy trọn đời để đủ điều kiện cho hạng này
   - **Chi tiêu tối thiểu** — Tổng số tiền chi tiêu để đủ điều kiện cho hạng này
   - **Số đơn hàng tối thiểu** — Số lượng đơn hàng để đủ điều kiện cho hạng này
   - **Hệ số nhân điểm** — Tỷ lệ tích lũy điểm thưởng cho thành viên ở hạng này (ví dụ: 2.0 = 2 lần điểm)

Một thành viên đủ điều kiện cho một hạng nếu **bất kỳ** một trong ba ngưỡng được đáp ứng. Bạn có thể sử dụng chỉ một ngưỡng hoặc kết hợp cả ba.

### Bước 2: Cấu hình Quy tắc Tích lũy

Quy tắc xác định cách khách hàng tích lũy điểm:

1. Điều hướng đến **Loyalty > Rules**
2. Tạo quy tắc bằng cách sử dụng một trong bốn loại quy tắc:

| Loại quy tắc | Mô tả | Ví dụ |
|-----------|-------------|---------|
| **Chi tiêu** | Điểm cho mỗi số tiền chi tiêu | 1 điểm cho mỗi $1 |
| **Sản phẩm** | Điểm cho mỗi sản phẩm mua | 50 điểm cho mỗi sản phẩm trong một danh mục cụ thể |
| **Hành động** | Điểm cho một hành động cụ thể | 200 điểm cho việc đăng ký |
| **Sự kiện** | Điểm cho một sự kiện trong lịch | Điểm thưởng sinh nhật |

3. Cấu hình các cài đặt quy tắc bổ sung:
   - **Phạm vi / Bộ lọc Phạm vi** — Giới hạn quy tắc cho các sản phẩm, danh mục hoặc hạng khách hàng cụ thể
   - **Số tiền đơn hàng tối thiểu** — Giá trị giỏ hàng tối thiểu để quy tắc được áp dụng
   - **Các hạng được phép** — Giới hạn quy tắc cho các hạng thành viên cụ thể
   - **Độc quyền** — Khi được bật, quy tắc này không thể kết hợp với các quy tắc khác
   - **Số ngày điểm chờ** — Số ngày trước khi điểm tích lũy được sử dụng (hữu ích để tính đến thời gian hoàn hàng)
   - **Số ngày điểm hết hạn** — Số ngày sau khi tích lũy trước khi điểm hết hạn (để trống nếu không hết hạn)
   - **Ngày bắt đầu / Kết thúc** — Giới hạn quy tắc cho một khoảng thời gian

### Bước 3: Thiết lập Phần thưởng

Phần thưởng là những gì khách hàng có thể dùng điểm để đổi:

1. Điều hướng đến **Loyalty > Rewards**
2. Tạo các phần thưởng như:
   - **Phiếu giảm giá $5** — 500 điểm
   - **Miễn phí vận chuyển** — 300 điểm
   - **Giảm giá 10%** — 1000 điểm

> **Phần thưởng Mã giảm giá hiện không thể được sử dụng.** Phần thưởng có **Loại phần thưởng** được đặt thành **Mã giảm giá** — như ví dụ Voucher giảm $5 hoặc Giảm giá 10% ở trên — hiện đang gặp lỗi khi sử dụng.

Thành viên sẽ thấy một thông báo lỗi rõ ràng và điểm của họ sẽ được tự động hoàn lại vào số dư, vì vậy không có gì bị mất, nhưng phần thưởng chưa thể sử dụng được.

Đây là một bản sửa lỗi có chủ đích: trước đây, quá trình sử dụng phần thưởng báo cáo thành công nhưng lại âm thầm trừ điểm và không phát hành gì cả.

Nếu thành viên phản ánh việc sử dụng phần thưởng "không hoạt động", đó chính là vấn đề này — không phải một lỗi mới.

Phần thưởng giảm giá sẽ bắt đầu hoạt động trở lại trong một bản phát hành sắp tới.

Điều này không ảnh hưởng đến phần thưởng Miễn phí vận chuyển, Sản phẩm miễn phí, hoặc Trải nghiệm/Quyền lợi.

### Bước 4: Tạo Huy hiệu (Tùy chọn)

Huy hiệu ghi nhận các thành tựu của khách hàng:

1. Điều hướng đến **Loyalty > Badges**
2. Tạo huy hiệu cho các cột mốc:
   - **First Purchase** — Được trao sau đơn hàng đầu tiên
   - **Big Spender** — Được trao sau khi chi tiêu từ $500 trở lên
   - **Loyal Customer** — Được trao sau 10 đơn hàng

Huy hiệu có thể bao gồm việc thưởng thêm điểm khi đạt được.

## Quản lý Thành viên

### Danh sách Thành viên

Xem tất cả thành viên chương trình khách hàng thân thiết cùng với:
- Cấp bậc và trạng thái hiện tại
- Số dư điểm
- Ngày tham gia
- Hoạt động gần đây

### Người kiếm điểm hàng đầu

Bảng điều khiển nổi bật các thành viên hoạt động tích cực nhất của bạn với một bảng xếp hạng hiển thị thứ hạng, tên, cấp bậc và số điểm kiếm được trong kỳ.

### Giao dịch Gần đây

Nhật ký giao dịch hiển thị tất cả hoạt động điểm gần đây. Các loại giao dịch bao gồm:

| Loại | Ý nghĩa |
|------|---------|
| **Earn** | Điểm được ghi nhận từ một đơn hàng đủ điều kiện hoặc quy tắc |
| **Redeem** | Điểm đã chi tiêu cho một phần thưởng |
| **Bonus** | Điểm thưởng thêm từ huy hiệu, chiến dịch hoặc thưởng thủ công |
| **Adjustment** | Chỉnh sửa điểm thủ công do nhân viên thực hiện |
| **Revoke** | Điểm bị thu hồi (ví dụ: sau khi hủy đơn hàng) |
| **Expire** | Điểm đã quá hạn sử dụng |

### Chỉnh sửa Điểm Thủ công

Bạn có thể thêm hoặc trừ điểm thủ công cho bất kỳ thành viên nào:

1. Mở trang chi tiết của thành viên
2. Nhấp vào **Adjust Points**
3. Nhập số điểm (dương để thêm, âm để trừ)
4. Nhập lý do cho việc chỉnh sửa
5. Nhấp vào **Save**

Việc chỉnh sửa được ghi nhận như một giao dịch và có thể xem trong lịch sử giao dịch của thành viên.

## Chiến dịch

Các chiến dịch khách hàng thân thiết cho phép bạn chạy các chương trình khuyến mãi đặc biệt:
- **Double points weekends** — Tăng tạm thời tỷ lệ kiếm điểm
- **Bonus point events** — Thưởng thêm điểm cho các hành động cụ thể
- **Tier upgrade promotions** — Hạ thấp ngưỡng để thăng cấp bậc

## Mẹo

- Bắt đầu với các quy tắc kiếm điểm đơn giản (1 điểm cho mỗi $1 chi tiêu) và mở rộng theo thời gian.
- Đặt các ngưỡng phần thưởng có thể đạt được để giữ chân thành viên — nếu phần thưởng cảm thấy không thể đạt được, thành viên sẽ mất hứng thú.
- Sử dụng huy hiệu để gamify trải nghiệm và khuyến khích các hành vi cụ thể.
- Theo dõi Tỷ lệ sử dụng phần thưởng — một chương trình lành mạnh có tỷ lệ sử dụng từ 10-30%.
- Chạy các chiến dịch trong những thời kỳ chậm để tăng mức độ tương tác.
- Sử dụng biểu đồ Điểm kiếm được so với Điểm đã sử dụng để đảm bảo chương trình của bạn có tính bền vững.