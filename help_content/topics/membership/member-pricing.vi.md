---
title: Giá dành riêng cho thành viên
---

Giá dành riêng cho thành viên có nghĩa là một thành viên đã đăng nhập thuộc bậc đủ điều kiện sẽ thấy — và trả — mức giá thấp hơn so với tất cả mọi người khác đối với một sản phẩm đủ điều kiện. Cách tính mức giá thấp hơn đó phụ thuộc vào **Chế độ định giá** của bậc, được thiết lập trên [bậc thành viên](membership-tiers) đó.

## Hai chế độ định giá

**Giảm giá phần trăm so với giá thường** — được thiết lập một lần trên bậc (ví dụ: `15` cho giảm 15%) và được áp dụng tự động vào giá thường của mọi sản phẩm đủ điều kiện. Đây là tùy chọn đơn giản nhất: không cần thiết lập cho từng sản phẩm.

**Danh sách giá theo sản phẩm** — bạn thiết lập giá thành viên cụ thể cho từng sản phẩm (hoặc thậm chí từng biến thể) riêng lẻ, dưới **Thành viên > Giá thành viên**. Sử dụng chế độ này khi mức giảm giá phần trăm cố định không phù hợp — ví dụ, giá bán buôn/bán sỉ thay đổi theo biên lợi nhuận của từng sản phẩm thay vì theo một tỷ lệ giảm giá duy nhất.

## Thiết lập danh sách giá

Nếu chế độ định giá của một bậc là **Danh sách giá theo sản phẩm**, hãy điều hướng đến **Thành viên > Giá thành viên** và thêm một dòng cho mỗi sản phẩm mà bạn muốn định giá cho bậc đó:

| Trường | Mô tả |
|---|---|
| **Bậc** | Bậc mà giá này áp dụng |
| **Sản phẩm** | Sản phẩm được định giá |
| **Biến thể** | Để trống để định giá cho toàn bộ sản phẩm; thiết lập để định giá cho một biến thể cụ thể |
| **Giá thành viên** | Giá mà thành viên của bậc này phải trả |
| **Hoạt động** | Bỏ chọn để vô hiệu hóa dòng này mà không xóa nó |

Một sản phẩm có thể có tối đa một dòng danh sách giá cho mỗi bậc (ngoài ra, tùy chọn, các dòng bổ sung cho các biến thể cụ thể) — Spwig ngăn chặn các bản sao cho cùng tổ hợp bậc/sản phẩm/biến thể. **Giá thành viên** phải được nhập bằng tiền tệ cơ sở của cửa hàng bạn (được thiết lập trong Cài đặt trang web); Spwig sẽ tự động chuyển đổi khi một thành viên mua sắm bằng một loại tiền tệ khác.

Nếu một bậc danh sách giá không có dòng cho một sản phẩm, sản phẩm đó đơn giản là không được giảm giá cho bậc đó — không có mức giảm giá dự phòng.

## Quy tắc bảo vệ biên lợi nhuận và doanh số của bạn

Bất kể chế độ định giá nào mà một bậc sử dụng, một thành viên chỉ bao giờ bị tính phí **mức giá thấp hơn giữa giá bán thường và giá thành viên** — mức giảm giá thành viên không bao giờ cộng dồn lên một đợt giảm giá đang hoạt động, và một thành viên không bao giờ bị thiệt thòi hơn so với một người không phải thành viên. Cụ thể:

- Nếu một sản phẩm không đang giảm giá, thành viên sẽ thấy và trả mức giá đã giảm của họ.
- Nếu một sản phẩm đang giảm giá sâu hơn so với mức giảm giá thành viên sẽ mang lại, thành viên đơn giản là nhận được giá bán — giống như tất cả mọi người khác.
- Nếu đợt giảm giá của một sản phẩm nông hơn so với mức giảm giá thành viên, thành viên vẫn nhận được giá thành viên của họ.

So sánh này — và mức giá mà một thành viên thực sự bị tính phí tại bước thanh toán — được giải quyết theo cùng một cách ở mọi nơi nó được hiển thị: các trang sản phẩm, giỏ hàng, thanh toán và xác nhận đơn hàng luôn nhất quán.

## Những sản phẩm nào nhận được giá thành viên

Giá thành viên áp dụng cho các sản phẩm **Đơn giản**, **Biến thể** và **Số hóa**. Nó **không** áp dụng cho Gói sản phẩm, Thẻ quà tặng, Sản phẩm tùy chỉnh, Sản phẩm cấu hình hoặc Sản phẩm đặt chỗ — các loại sản phẩm đó được tính phí thông qua các đường dẫn định giá riêng của chúng hiện không hỗ trợ mức giảm giá thành viên. Nếu bạn cần một lợi ích dành riêng cho thành viên trên một trong những loại sản phẩm đó, hãy xem xét việc hạn chế quyền truy cập vào nó thay vì (xem [Cổng dành riêng cho thành viên](membership-gates)) thay vì dựa vào giá đã giảm.

## Ví dụ: Bậc Bán sỉ với định giá theo danh sách giá

**Kịch bản:** Bậc "Bán sỉ" của bạn nhận được giá bán buôn thay đổi theo từng sản phẩm, không phải một phần trăm cố định.

1. Trên bậc Bán sỉ, thiết lập **Chế độ định giá** thành **Danh sách giá theo sản phẩm**.
2. Đi đến **Thành viên > Giá thành viên** và thêm một dòng: Bậc = `Bán sỉ`, Sản phẩm = `Chậu gốm — Lớn`, Giá thành viên = `18.00`.
3. Lặp lại cho mỗi sản phẩm mà bạn muốn bán buôn. Các sản phẩm mà bạn không thêm dòng sẽ giữ nguyên giá thường cho các thành viên Bán sỉ.

## Ví dụ: Bậc VIP với mức giảm giá cố định

**Kịch bản:** Bậc "VIP" của bạn được giảm 15% cho mọi thứ, không cần thiết lập cho từng sản phẩm.

1.

Trên bậc VIP, thiết lập **Chế độ định giá** thành **Giảm giá phần trăm so với giá thường**.
2.

Thiết lập **Phần trăm giảm giá** thành `15`.
3.

Mọi sản phẩm đơn giản, sản phẩm biến đổi và sản phẩm số trong danh mục của bạn hiện đang được giảm 15% cho thành viên VIP, trừ khi có chương trình bán hàng trực tiếp đã vượt qua mức giảm này.

## Mẹo

- Sử dụng danh sách giá cho một tập hợp nhỏ, được chọn lọc các sản phẩm bạn đang quản lý chủ động (như một danh mục bán buôn); sử dụng phần trăm cho một lợi ích toàn cửa hàng dễ hiểu.
- Giá thành cho các phiên bản cho phép bạn đặt giá, ví dụ, kích thước nhỏ khác với kích thước lớn — đặt hàng hóa cấp độ sản phẩm làm điểm dừng và thêm các hàng phiên bản chỉ ở những nơi giá thực sự khác nhau.
- Hãy nhớ rằng giá thành thành viên và chương trình bán hàng trực tiếp không thể kết hợp — nếu bạn không thấy mức giảm giá thành viên mong muốn, hãy kiểm tra xem giá bán đang chạy có thấp hơn mức đó không.
- Kiểm tra giá thành thành viên bằng cách đăng nhập (hoặc giả danh) một thành viên thực sự và xem trang sản phẩm — đây là cách nhanh nhất để xác minh xem hàng danh sách giá có được kết nối đúng không.
- Các sản phẩm gói, thẻ quà tặng, có thể tùy chỉnh, có thể cấu hình và đặt lịch sẽ không hiển thị giá thành thành viên — đừng tốn thời gian để kiểm tra một mục danh sách giá trên một trong những sản phẩm này; thêm Cổng Truy cập Thành viên thay vì nếu bạn muốn giới hạn ai có thể mua nó.