---
title: Phê duyệt yêu cầu gia nhập thành viên
---

Một số cấp bậc hoạt động tốt nhất khi bạn tự chọn ai được tham gia: một chương trình thương mại dành cho các doanh nghiệp đã xác minh, một câu lạc bộ sáng lập, hoặc một khu vực thành viên mà bạn muốn giữ tính chọn lọc. Đánh dấu một cấp bậc là **Yêu cầu phê duyệt để gia nhập**, và khách hàng sẽ yêu cầu quyền truy cập thay vì gia nhập ngay lập tức. Sau đó, bạn sẽ xem xét từng yêu cầu.

## Bật phê duyệt cho một cấp bậc

![Phần gia nhập và lời mời của biểu mẫu cấp bậc](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Truy cập **Membership > Tiers** và mở cấp bậc (hoặc thêm một cấp bậc mới).
2. Trong phần **Joining & invites**, đánh dấu **Requires approval to join**.
3. Nhấp vào **Save**.

Cách khách hàng gia nhập từng loại cấp bậc:

| Cấu hình cấp bậc | Điều khách hàng thấy trên My Membership |
|---|---|
| Miễn phí, không cần phê duyệt | **Join Free**, giúp họ trở thành thành viên ngay lập tức |
| Miễn phí, **Requires approval to join** | **Request access**, được chuyển vào hàng đợi của bạn |
| Trả phí | **Subscribe**, đưa họ đến trang thanh toán đăng ký |

> **Lưu ý:** Các cấp bậc trả phí được gia nhập bằng cách đăng ký, do đó **Requires approval to join** chỉ ảnh hưởng đến các cấp bậc miễn phí. Các cấp bậc không được kích hoạt sẽ không hiển thị cho khách hàng.

## Khách hàng thực hiện gì

Trên **Account > My Membership**, khách hàng nhấp vào **Request access** trên cấp bậc. Nút sau đó sẽ thay đổi thành huy hiệu **Request pending**, và họ không thể gửi yêu cầu thứ hai cho cùng một cấp bậc trong khi yêu cầu đầu tiên đang chờ xử lý. Họ không phải là thành viên và không nhận được giá thành viên hoặc quyền truy cập thành viên cho đến khi bạn phê duyệt.

## Xem xét các yêu cầu

![Hàng đợi yêu cầu](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Mở **Membership > Requests**. Mỗi hàng hiển thị khách hàng, cấp bậc, trạng thái (**Pending**, **Approved** hoặc **Rejected**), thời điểm gửi và người đã xem xét. Lọc theo **Status** để chỉ xem các yêu cầu **Pending**, hoặc theo cấp bậc nếu bạn vận hành nhiều cấp bậc. Bạn có thể tìm kiếm theo tên người dùng hoặc email của khách hàng.

1. Đánh dấu các yêu cầu bạn muốn quyết định.
2. Chọn một hành động từ menu thả xuống **Action**:
   - **Approve selected requests (grants membership)** sẽ biến mỗi khách hàng thành thành viên của cấp bậc và gửi email thông báo cho họ.
   - **Reject selected requests** sẽ từ chối và gửi email thông báo từ chối cho khách hàng.
3. Nhấp vào **Go**. Một thông báo sẽ cho bạn biết bao nhiêu yêu cầu đã được phê duyệt hoặc từ chối.

Chỉ các yêu cầu **Pending** được xử lý. Nếu bạn chọn một yêu cầu đã được quyết định, nó sẽ không bị thay đổi, do đó hai nhân viên xem xét cùng lúc sẽ không xử lý trùng lặp bất kỳ điều gì. Các cột **Reviewed by** và **Reviewed at** ghi lại ai đã quyết định và khi nào.

> **Lưu ý:** Bạn cần quyền thay đổi thành viên để phê duyệt hoặc từ chối. Nếu bạn không thấy các hành động, hãy yêu cầu chủ cửa hàng cấp quyền truy cập cho vai trò của bạn dưới **Staff Roles > Membership** (xem [Staff Roles](staff-roles)).

## Các yêu cầu đến từ lời mời

Khi một thành viên mời bạn bè vào một cấp bậc yêu cầu phê duyệt (hoặc khi **Member invites require approval** được đánh dấu), việc chấp nhận của người bạn cũng sẽ xuất hiện trong hàng đợi này như một yêu cầu đang chờ. Ghi chú trên đó ghi là "Accepted a member invitation." Phê duyệt nó theo đúng cách tương tự. Xem [Inviting People to a Membership Tier](membership-invitations).

## Mẹo

- Kiểm tra hàng đợi thường xuyên. Khách hàng chỉ thấy huy hiệu **Request pending** cho đến khi bạn quyết định, do đó việc xử lý nhanh chóng sẽ tạo ấn tượng tốt ban đầu. Mục **Requests** trong nhóm thanh bên **Membership** sẽ đưa bạn đến đó ngay lập tức.
- Lọc danh sách theo **Pending** trước, sau đó chọn tất cả và xem xét phần còn lại một cách nhanh chóng.
- Việc từ chối không chặn khách hàng vĩnh viễn. Họ có thể thấy **Request access** một lần nữa sau đó và yêu cầu lại, vì vậy hãy thông báo cho họ riêng nếu có lý do họ không nên làm vậy.
- Nếu bạn muốn cho phép một người cụ thể tham gia mà không cần yêu cầu, hãy sử dụng **Convert to member** trong danh sách Customers (xem [Converting Customers to Members](managing-members)), hoặc gửi một [invitation](membership-invitations).
- Các phê duyệt và từ chối được ghi lại trong nhật ký kiểm toán quản trị.