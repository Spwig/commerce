---
title: Rào cản dành riêng cho thành viên
---

Rào cản kiểm soát những gì một người không phải thành viên có thể xem hoặc thực hiện trên một sản phẩm cụ thể, độc lập với giá cả. Hãy sử dụng rào cản khi bạn muốn dành riêng một sản phẩm cho thành viên — dù điều đó có nghĩa là ẩn giá, chặn nút mua hàng, hoặc ẩn hoàn toàn sản phẩm.

## Ba chế độ rào cản

Điều hướng đến **Membership > Product Gates**, tìm (hoặc thêm) sản phẩm bạn muốn hạn chế, và chọn một **Chế độ dành riêng cho thành viên**:

| Chế độ | Người không phải thành viên thấy gì |
|---|---|
| **Mở cho tất cả mọi người** | Không có hạn chế — mặc định cho mọi sản phẩm |
| **Ẩn giá với người không phải thành viên** | Trang sản phẩm và danh sách hiển thị sản phẩm, nhưng giá bị ẩn cho đến khi khách hàng là thành viên đủ điều kiện |
| **Hiển thị giá, chặn mua hàng với người không phải thành viên** | Giá hiển thị, nhưng thêm vào giỏ hàng và thanh toán bị chặn với người không phải thành viên |
| **Ẩn hoàn toàn sản phẩm với người không phải thành viên** | Sản phẩm không xuất hiện ở bất kỳ đâu mà người không phải thành viên có thể thấy — danh sách, tìm kiếm, hoặc liên kết trực tiếp |

Tùy chọn đặt **Cấp bậc yêu cầu** — để trống để cho phép *bất kỳ* thành viên hoạt động nào vượt qua rào cản, hoặc chọn một cấp bậc cụ thể (ví dụ: chỉ VIP) để các thành viên khác được đối xử giống như người không phải thành viên đối với một sản phẩm này.

## Chọn chế độ: Sự đánh đổi về SEO

**Ẩn giá** và **Hiển thị giá, chặn mua hàng** đều giữ cho sản phẩm có thể được khám phá — nó được chỉ mục bởi các công cụ tìm kiếm, xuất hiện trong sitemap và feed sản phẩm của bạn, và có thể thúc đẩy lưu lượng truy cập tự nhiên và sự quan tâm "mồi nhử" ngay cả từ những người chưa phải là thành viên. Đây thường là lựa chọn tốt hơn nếu bạn muốn sự độc quyền bản thân là một phần trong chiến dịch tiếp thị của bạn.

**Ẩn hoàn toàn sản phẩm** loại bỏ sản phẩm khỏi danh sách cửa hàng, tìm kiếm, và (vì nó không được hiển thị cho khách truy cập ẩn danh) thực tế là khỏi chỉ mục công cụ tìm kiếm. Chỉ chọn điều này khi một sản phẩm thực sự không nên được công chúng khám phá — ví dụ, một danh mục thương mại nội bộ, hoặc một dòng sản phẩm bị cấm cho đến khi ra mắt.

Nếu bạn không chắc chắn, hãy bắt đầu với **Ẩn giá** hoặc **Hiển thị giá, chặn mua hàng** — bạn luôn có thể siết chặt thành **Ẩn hoàn toàn** sau này, nhưng việc khôi phục khả năng hiển thị tìm kiếm đã mất sau khi ẩn một sản phẩm sẽ chậm hơn.

## Mặc định toàn bộ cửa hàng

Theo mặc định, mọi sản phẩm đều **Mở cho tất cả mọi người**. Để làm cho *toàn bộ cửa hàng* dành riêng cho thành viên ở một nơi, hãy đặt **Chế độ dành riêng cho thành viên toàn bộ cửa hàng** dưới **Site Settings > E-Commerce** (tùy chọn kết hợp với **Cấp bậc yêu cầu toàn bộ cửa hàng**). Mọi sản phẩm sau đó sẽ kế thừa rào cản đó — ngoại trừ các sản phẩm có rào cản riêng, luôn ghi đè mặc định toàn bộ cửa hàng (bao gồm việc đặt lại một sản phẩm cá nhân thành **Mở cho tất cả mọi người**).

## Cách xác định đủ điều kiện hoạt động

Một khách truy cập "đủ điều kiện" cho một rào cản khi họ có một thành viên hoạt động (xem [Tổng quan về Thành viên](membership-overview) để biết điều gì được tính là hoạt động) và, nếu rào cản chỉ định một **Cấp bậc yêu cầu**, thành viên của họ ở đúng cấp bậc đó. Một khách truy cập đủ điều kiện thấy sản phẩm giống hệt như một sản phẩm không có rào cản — giá đầy đủ, có thể mua hoàn toàn, hiển thị đầy đủ.

## Ví dụ: Ra mắt sớm

**Kịch bản:** Một dòng sản phẩm mới chỉ nên hiển thị và có thể mua được bởi cấp bậc VIP của bạn trong hai tuần đầu tiên.

1. Đăng sản phẩm như bình thường.
2. Đi đến **Membership > Product Gates**, chọn sản phẩm, và đặt **Chế độ dành riêng cho thành viên** thành **Ẩn hoàn toàn sản phẩm với người không phải thành viên**.
3. Đặt **Cấp bậc yêu cầu** thành `VIP`.
4. Sau khi thời gian truy cập sớm kết thúc, thay đổi chế độ trở lại **Mở cho tất cả mọi người** để làm cho nó có sẵn trên toàn cửa hàng.

## Mẹo

- Một cổng (gate) độc lập với [Giá dành riêng cho thành viên](member-pricing) — bạn có thể kiểm soát khả năng hiển thị của một sản phẩm mà không cần áp dụng giảm giá cho thành viên, và ngược lại.
- Nếu một sản phẩm cần duy trì khả năng hiển thị hoàn toàn nhưng chỉ thưởng cho thành viên bằng mức giá thấp hơn, bạn không cần đến cổng — Tính năng Giá dành riêng cho thành viên tự xử lý điều đó.
- Kết hợp **Cấp độ bắt buộc** với cấp độ cao nhất của bạn để tạo ra một dải sản phẩm "VIP độc quyền" thực sự, khác biệt với các cấp độ thấp hơn chỉ nhận được giảm giá.
- Xem xét các sản phẩm được kiểm soát định kỳ — một sản phẩm bị đặt ở chế độ **Ẩn hoàn toàn** sau khi một khung thời gian khuyến mãi kết thúc sẽ không hiển thị với những khách hàng mà bạn có thể muốn họ duyệt qua.
- Cổng được áp dụng cho từng sản phẩm, không phải cho từng danh mục — để kiểm soát toàn bộ một danh mục, hãy áp dụng cùng một chế độ cho mỗi sản phẩm trong đó.