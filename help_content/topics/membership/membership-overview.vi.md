---
title: Tổng quan về Thành viên
---

Chức năng Thành viên cho phép bạn vận hành một câu lạc bộ thành viên trên cửa hàng của mình. Hãy tạo một hoặc nhiều **hạng** — chẳng hạn như hạng "Bạn bè & Gia đình" miễn phí hoặc hạng "VIP" trả phí — và cung cấp cho khách hàng ở mỗi hạng giá thấp hơn, quyền truy cập độc quyền vào một số sản phẩm, hoặc cả hai. Khác với chương trình khách hàng thân thiết (mà khách hàng tích lũy được thông qua việc chi tiêu), thành viên là **được cấp**: bởi bạn, qua đăng ký tự phục vụ, hoặc bằng cách đăng ký một gói trả phí.

![Bảng điều khiển Thành viên](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Nơi tìm thấy Thành viên

Thành viên có nhóm riêng trong thanh bên quản trị, với sáu khu vực bên dưới:

| Mục thanh bên | Mục đích |
|---|---|
| **Membership** (chính nhóm) | Mở bảng điều khiển — cái nhìn tổng quan về chương trình thành viên của bạn |
| **Members** | Danh sách tất cả khách hàng từng có tư cách thành viên và trạng thái hiện tại của họ |
| **Tiers** | Tạo và cấu hình các hạng mà khách hàng có thể thuộc về |
| **Member Prices** | Giá cụ thể cho từng sản phẩm dành cho các hạng sử dụng danh sách giá thay vì giảm giá theo phần trăm |
| **Product Gates** | Quy tắc cho từng sản phẩm về những gì người không phải thành viên có thể xem hoặc mua |
| **Invitations** | Mời người vào một hạng qua email và xem các lời mời mà thành viên của bạn đã gửi |
| **Requests** | Hàng đợi phê duyệt cho khách hàng đã yêu cầu tham gia một hạng cần phê duyệt |

Nhấp vào **Membership** trong thanh bên để đến bảng điều khiển được hiển thị ở trên. Bốn thẻ thống kê hiển thị tổng số thành viên của bạn, số lượng hiện đang **Active** (Hoạt động), số lượng đang **Pending** (Chờ xử lý) và số hạng bạn đã bật. Bên dưới đó, phần **Tiers** (Các hạng) liệt kê từng hạng cùng chế độ định giá và số lượng thành viên, và **Recent Members** (Thành viên gần đây) hiển thị các lần cấp thành viên mới nhất cùng trạng thái của chúng. Các nút **New Tier** (Hạng mới) và **All Members** (Tất cả thành viên) ở trên cùng là các đường tắt vào hai danh sách quản trị bạn sẽ sử dụng nhiều nhất.

## Cách một Hạng được chọn

Một khách hàng chỉ có thể thuộc về một tư cách thành viên tại một thời điểm, nhưng các hạng của bạn là độc lập — bạn có thể có một hạng miễn phí và một số hạng trả phí. Mỗi hạng có một **Rank** (Xếp hạng): nếu bạn thiết kế một kịch bản mà một khách hàng có thể đủ điều kiện cho nhiều hơn một hạng, hạng có xếp hạng cao hơn sẽ là hạng mà Spwig coi là chính thức. Trên thực tế, vì một khách hàng giữ một bản ghi thành viên duy nhất, xếp hạng chủ yếu quan trọng cho kế hoạch của chính bạn — hãy gán số xếp hạng cao nhất cho hạng tốt nhất và độc quyền nhất của bạn.

Tác động của tư cách thành viên đối với giá và khả năng hiển thị không bao giờ dựa trên cờ "là thành viên" được lưu trữ — Spwig luôn kiểm tra lại bản ghi trực tiếp (trạng thái và ngày hết hạn của nó, và gói đăng ký liên kết cho các hạng trả phí) vào thời điểm một mức giá được hiển thị hoặc một giao dịch mua được thực hiện. Điều đó có nghĩa là một gói đăng ký hết hạn hoặc một tư cách thành viên bị hủy sẽ ngay lập tức ngừng mở khóa giá thành viên, không còn gì để dọn dẹp.

## Bốn điều mà một chương trình Thành viên kiểm soát

1. **Pricing** (Định giá) — thành viên có thể trả ít hơn giá công khai. Xem [Setting Up Membership Tiers](membership-tiers) để biết cách cấu hình này cho từng hạng, và [Members-Only Pricing](member-pricing) để biết cách giảm giá thực sự được tính toán và tính phí.
2. **Visibility and purchase access** (Khả năng hiển thị và quyền truy cập mua hàng) — bạn có thể ẩn giá, chặn giao dịch mua hoặc ẩn hoàn toàn một sản phẩm đối với người không phải thành viên. Xem [Members-Only Gates](membership-gates).
3. **Who becomes a member** (Ai trở thành thành viên) — bạn cấp từ danh sách Khách hàng, khách hàng tự tham gia, bạn hoặc thành viên của bạn gửi lời mời, hoặc khách hàng yêu cầu tham gia và bạn phê duyệt. Xem [Converting Customers to Members](managing-members), [Inviting People to a Membership Tier](membership-invitations) và [Approving Membership Requests](membership-requests).
4. **Paid membership via subscription** (Thành viên trả phí qua gói đăng ký) — một hạng có thể được bán như một gói đăng ký định kỳ, với tư cách thành viên được cấp và thu hồi tự động khi trạng thái của gói đăng ký thay đổi.

## Mẹo

- Bắt đầu với một cấp độ miễn phí trước khi xây dựng các cấp độ trả phí — đây là cách nhanh nhất để xác minh xem các lựa chọn định giá và kiểm soát của bạn có phù hợp với khách hàng thực sự trước khi bất kỳ khoản tiền nào được trao đổi.
- Muốn một câu lạc bộ chọn lọc?

Chọn **Yêu cầu được phê duyệt để gia nhập** trên một cấp độ và xem xét các ứng viên dưới **Thành viên > Yêu cầu**, hoặc mời người dùng trực tiếp dưới **Thành viên > Lời mời**.
- Tắt một cấp độ (bỏ chọn **Được kích hoạt**) là có thể đảo ngược và ngay lập tức dừng việc cấp quyền truy cập hoặc giảm giá của cấp độ đó — hãy sử dụng để tạm dừng một cấp độ mà không xóa bỏ lịch sử của nó.
- Nếu bạn cũng chạy chương trình điểm thưởng, trường **Cấp độ điểm thưởng được liên kết** trên một cấp độ thành viên chỉ là một tham chiếu chéo để ghi chú của bạn; nó không đồng bộ điểm số hoặc trạng thái tự động.
- Cấp quyền truy cập vào khu vực này cho các thành viên nhân sự cụ thể thông qua **Vai trò nhân sự**, dưới danh mục quyền **Thành viên**, mà không cần phải làm họ trở thành admin đầy đủ.