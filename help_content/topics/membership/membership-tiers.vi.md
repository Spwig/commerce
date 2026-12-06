---
title: Cài đặt cấp độ thành viên
---

Một cấp độ là thành phần cơ bản của chương trình thành viên của bạn. Nó xác định những gì các thành viên trong cấp độ đó phải trả, việc tham gia có tốn chi phí không, khách hàng có thể tham gia ngay hay cần sự phê duyệt của bạn, và số lượng lời mời mà một thành viên có thể gửi đi. Hướng dẫn này sẽ đi qua từng trường trên biểu mẫu cấp độ.

Truy cập **Thành viên > Cấp độ** và nhấn **Thêm cấp độ thành viên** (hoặc **Cấp độ mới** từ trang tổng quan).

![Mẫu cấp độ thành viên](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Thông tin cơ bản

| Trường | Mô tả |
|---|---|
| **Tên** | Tên của cấp độ, được hiển thị cho khách hàng (ví dụ: `VIP`, `Thương mại`, `Bạn bè & Gia đình`) |
| **Slug** | Một định dạng URL, được điền tự động từ tên |
| **Mô tả** | Ghi chú tùy chọn được hiển thị cho khách hàng trên trang My Membership |
| **Thứ tự** | Số lớn hơn sẽ được ưu tiên - xem [Tổng quan Thành viên](membership-overview) để biết lý do tại sao điều này quan trọng |
| **Biểu tượng** | Một lớp biểu tượng Font Awesome (ví dụ: `fa-crown`) được sử dụng trên nhãn cấp độ |
| **Màu sắc** | Một mã màu hex (ví dụ: `#C9A227`) được sử dụng cho nhãn cấp độ |
| **Bật** | Bỏ chọn để tạm dừng cấp độ này — các thành viên giữ nguyên trạng thái của họ, nhưng không ai có thể gia nhập mới và ưu đãi của cấp độ sẽ dừng lại |

## Giá cả

Trường **Chế độ giá** quyết định cách (và có) cấp độ này có được mức giá tốt hơn so với mọi người khác không:

| Chế độ | Điều mà nó làm |
|---|---|
| **Không có giá thành thành viên** | Cấp độ tồn tại chỉ để truy cập có điều kiện — không có thay đổi giá |
| **Giảm phần trăm so với giá thông thường** | Mỗi sản phẩm phù hợp đều được giảm giá theo **phần trăm giảm giá** bạn đặt (0–100) |
| **Danh sách giá từng sản phẩm** | Bạn đặt giá cụ thể cho từng sản phẩm riêng lẻ, dưới **Thành viên > Giá thành viên** |

Nếu bạn chọn **Giảm phần trăm so với giá thông thường**, điền vào **phần trăm giảm giá** — ví dụ, `15` cho 15% giảm giá. Nếu bạn chọn **Danh sách giá từng sản phẩm**, trường phần trăm giảm giá sẽ bị bỏ qua; thay vào đó, hãy truy cập [Giá thành viên](member-pricing) để đặt giá từng sản phẩm.

Một cấp độ kiểm soát **giá cả** và ai đủ điều kiện — nó không mang theo các cài đặt riêng về tính khả kiến. Việc một người không phải thành viên có thể xem hoặc mua sản phẩm hay không được cấu hình riêng, theo từng sản phẩm (hoặc toàn bộ cửa hàng) dưới **Thành viên > Cửa hàng**, và có thể yêu cầu một cấp độ cụ thể — xem [Cửa hàng chỉ dành cho thành viên](membership-gates).

## Thành viên có trả phí

Đánh dấu **Thành viên có trả phí** để bán cấp độ này như một gói đăng ký định kỳ thay vì cấp cho miễn phí. Một khi đã đánh dấu, chọn một **Kế hoạch đăng ký** từ danh sách thả xuống — đây là cùng một động cơ kế hoạch đăng ký được sử dụng ở các nơi khác trong Spwig (xem [Kế hoạch đăng ký](subscription-plans)). Một khách hàng gia nhập cấp độ có trả phí bằng cách đăng ký gói đó; Spwig sau đó cấp và hủy bỏ thành viên tự động khi trạng thái đăng ký thay đổi — bạn không cần phải làm gì thêm để giữ cho họ đồng bộ. Xem [Chuyển đổi khách hàng thành thành viên](managing-members) để biết chính xác cách nó hoạt động, và cách bạn vẫn có thể cấp miễn phí cho một khách hàng theo cách thủ công.

Giữ nguyên **Thành viên có trả phí** chưa được đánh dấu cho cấp độ miễn phí — khách hàng có thể tự gia nhập chỉ với một lần nhấp chuột.

## Tham gia và Gửi lời mời

Phần này kiểm soát cách khách hàng tham gia cấp độ.

| Trường | Mô tả |
|---|---|
| **Yêu cầu phê duyệt để tham gia** | Khách hàng không thể gia nhập cấp độ miễn phí trực tiếp. Họ nhấn **Yêu cầu truy cập** và bạn phê duyệt hoặc từ chối họ dưới **Thành viên > Yêu cầu**. Giữ nguyên chưa được đánh dấu để cho phép khách hàng gia nhập cấp độ miễn phí ngay lập tức. Điều này không ảnh hưởng đến các cấp độ có trả phí, những cấp độ này được gia nhập bằng cách đăng ký.
| **Số lượng lời mời thành viên** | Số lượng lời mời mà mỗi thành viên của cấp độ này có thể có cùng lúc. `0` (mặc định) có nghĩa là thành viên không thể mời ai cả.
| **Lời mời thành viên cần phê duyệt** | Khi được đánh dấu, một người bạn nhận được lời mời của thành viên sẽ đến hàng đợi phê duyệt của bạn thay vì trở thành thành viên ngay lập tức. |

Xem [Phê duyệt Yêu cầu Thành viên](membership-requests) và [Gửi lời mời người dùng đến cấp độ thành viên](membership-invitations) để xem quy trình đầy đủ.

## Liên kết và Thông tin bổ sung

Giữ nguyên tất cả định dạng markdown, đường dẫn hình ảnh, khối mã và các thuật ngữ kỹ thuật.

Phần **Links** bị thu gọn chứa **Cấp độ liên kết trung thành** tùy chọn — một tham chiếu chéo đến cấp độ trong chương trình điểm trung thành của bạn, chỉ dành cho việc ghi chép nội bộ; nó sẽ không đồng bộ tự động.

Phần **Meta** bị thu gọn hiển thị UUID tham chiếu nội bộ của cấp độ và thời gian, bạn sẽ không thường xuyên cần phải thao tác đến chúng.

## Mẹo

- Đặt khoảng thời gian thanh toán cho kế hoạch đăng ký của cấp độ có phí sao cho phù hợp với cách bạn thực sự muốn giữ chân thành viên — hàng tháng là dễ bắt đầu nhất và dễ hủy bỏ nếu cần điều chỉnh giá.
- Một cấp độ với **Chế độ định giá** được đặt thành **Không có định giá thành viên** vẫn hữu ích riêng biệt — sử dụng nó cho cấp độ truy cập thuần túy, ví dụ như "Truy cập sớm," được kiểm soát thông qua **Cổng sản phẩm** thay vì thông qua giá tiền.
- Chọn số thứ tự có khoảng trống (10, 20, 30) thay vì các số liên tiếp, để bạn có thể chèn cấp độ mới ở giữa hai cấp độ hiện có mà không cần đổi số thứ tự cho tất cả.
- Việc thay đổi chế độ định giá hoặc phần trăm giảm giá của cấp độ sẽ có hiệu lực ngay lập tức cho mọi thành viên hiện có của cấp độ đó — không cần phải lưu lại từng lần thành viên.
- Các thành viên của cấp độ bị vô hiệu hóa vẫn giữ nguyên trạng thái thành viên của họ, nhưng cả [Định giá dành riêng cho thành viên](member-pricing) và [Cổng dành riêng cho thành viên](membership-gates) đều không còn xem xét họ là đủ điều kiện — hãy vô hiệu hóa cấp độ chỉ khi bạn sẵn sàng cho điều đó.