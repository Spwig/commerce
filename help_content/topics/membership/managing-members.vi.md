---
title: Chuyển đổi Khách hàng thành Thành viên
---

Một khách hàng có thể trở thành thành viên theo một trong năm cách: bạn cấp cho họ từ danh sách Khách hàng, họ tự đăng ký vào cấp miễn phí, họ đăng ký vào kế hoạch cấp trả phí, họ nhận được lời mời, hoặc họ yêu cầu truy cập và bạn phê duyệt. Hướng dẫn này mô tả chi tiết ba cách đầu tiên và tóm tắt các cách còn lại, cũng như cách đọc trạng thái của một tư cách thành viên.

## Cấp tư cách thành viên từ Trang quản trị

Đi đến **Khách hàng > Tất cả khách hàng**, chọn một hoặc nhiều khách hàng bằng ô chọn, chọn **Chuyển đổi thành thành viên** từ danh sách **Hành động**, rồi nhấn **Chuyển tiếp**.

![Chuyển đổi khách hàng thành thành viên](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Trên màn hình xác nhận, chọn **Cấp bậc thành viên** bạn muốn cấp và nhấn **Cấp tư cách thành viên**. Một số điều cần biết:

- **Các cấp phí có thể được cấp như một món quà.** Việc chọn cấp phí ở đây sẽ cấp trực tiếp, không cần khách hàng qua bước thanh toán hoặc đăng ký — nó được đánh dấu trong trình chọn cấp bậc là "cấp như một món quà." Sử dụng điều này cho các tư cách thành viên quảng bá, mẫu báo chí, hoặc các cử chỉ tốt bụng.
- **Những thành viên đang hoạt động ở cấp bậc được chọn sẽ bị bỏ qua.** Nếu bạn chọn một khách hàng đã có tư cách thành viên đang hoạt động ở cấp bậc bạn chọn, Spwig sẽ không thay đổi hồ sơ của họ mà thay vào đó là sao chép hoặc đặt lại — bạn sẽ thấy tổng quan về số lượng được cấp so với bị bỏ qua.
- **Việc cấp cấp bậc khác sẽ chuyển khách hàng sang cấp bậc đó.** Nếu một khách hàng được chọn đã thuộc cấp bậc khác, hành động này sẽ chuyển họ sang cấp bậc được chọn mới.

Mọi lần cấp tư cách thành viên theo cách này đều được ghi lại trong nhật ký kiểm toán của quản trị viên, bao gồm ai đã cấp và thời điểm nào.

## Tư cách thành viên tự quản lý

Khách hàng quản lý tư cách thành viên của họ tại **Tài khoản > Tư cách thành viên** (`/account/membership/`), có thể truy cập từ bảng điều khiển tài khoản của họ khi họ đã đăng nhập.

- **Các cấp miễn phí** hiển thị nút **Tham gia miễn phí**. Nhấn vào đó sẽ kích hoạt tư cách thành viên ngay lập tức — không cần bước phê duyệt, không cần thanh toán.
- **Các cấp miễn phí yêu cầu phê duyệt** hiển thị nút **Yêu cầu truy cập** thay vào đó. Sau khi nhấn vào đó, khách hàng sẽ thấy **Yêu cầu đang chờ** cho đến khi bạn quyết định. Xem [Phê duyệt Yêu cầu Tư cách thành viên](membership-requests).
- **Các cấp phí** hiển thị nút **Đăng ký**, điều này đưa khách hàng đến sản phẩm liên quan đến kế hoạch đăng ký của cấp bậc đó. Họ hoàn tất quá trình đăng ký thông thường; khi Spwig ghi nhận kế hoạch đăng ký đó là **Đang hoạt động** (hoặc **Thử nghiệm**), tư cách thành viên sẽ được cấp tự động — bạn không cần thực hiện bất kỳ hành động nào ở phía bạn.
- Nếu khách hàng đã có tư cách thành viên, trang này sẽ hiển thị cấp bậc hiện tại của họ và nhãn **Kế hoạch hiện tại** thay vì nút **Tham gia/Đăng ký** cho cấp bậc đó.
- Những thành viên có cấp bậc có số lượng lời mời và vẫn còn lời mời cũng sẽ thấy hộp **Gửi lời mời cho bạn bè**. Xem [Gửi lời mời cho người dùng cấp bậc thành viên](membership-invitations).

## Lời mời

Bạn cũng có thể gửi lời mời cho ai đó bằng email từ **Tư cách thành viên > Lời mời**. Họ sẽ nhận được một liên kết dùng một lần (hết hạn sau 14 ngày) đến trang chấp nhận của **Tài khoản > Tư cách thành viên**, và trở thành thành viên khi họ chấp nhận. Xem [Gửi lời mời cho người dùng cấp bậc thành viên](membership-invitations).

## Cách các tư cách thành viên trả phí được đồng bộ với các gói đăng ký

Tư cách thành viên của cấp phí là bản sao của trạng thái gói đăng ký được liên kết của nó:

- Gói đăng ký trở thành **Đang hoạt động** hoặc bắt đầu **Thử nghiệm** → tư cách thành viên được cấp (hoặc kích hoạt lại) tự động.
- Gói đăng ký bị **Hủy** hoặc **Hết hạn** → tư cách thành viên bị hủy tự động.

Quy trình đồng bộ này chạy mỗi lần bản ghi gói đăng ký được lưu, do đó không cần bước "đồng bộ" riêng cho tư cách thành viên — một gói đăng ký đã hủy sẽ dừng việc mở khóa giá thành viên và truy cập bị chặn ngay khi việc hủy được thực hiện.

## Hiểu về trạng thái tư cách thành viên

Mọi tư cách thành viên (**Tư cách thành viên > Thành viên**, hoặc liên kết **Thành viên** trên bảng điều khiển) đều hiển thị một trong năm trạng thái:


| Trạng thái | Ý nghĩa |
|---|---|
| **Miễn phí** | Chưa được cấp gói — trạng thái mặc định của khách hàng |
| **Chờ xử lý** | Dự phòng; hiện tại không có quy trình nào tạo ra trạng thái này. Khách hàng đang chờ phê duyệt có một *yêu cầu* (xem **Thành viên > Yêu cầu**), chứ không phải thành viên ở trạng thái chờ. Họ sẽ trở thành **Hoạt động** khi bạn phê duyệt |
| **Hoạt động** | Thành viên đang có hiệu lực — khách hàng được hưởng giá thành viên và vượt qua mọi cổng kiểm tra cho gói của họ |
| **Hết hạn** | Ngày hết hạn của thành viên đã qua, hoặc gói đăng ký liên kết đã kết thúc |
| **Đã hủy** | Thành viên đã bị hủy bỏ rõ ràng |

Chỉ các thành viên ở trạng thái **Hoạt động** (chưa qua ngày hết hạn) mới được tính vào giá thành viên và các cổng kiểm tra — khách hàng có bất kỳ trạng thái nào khác sẽ được xử lý giống hệt như khách hàng không phải thành viên.

## Mẹo

- Sử dụng **Chuyển thành thành viên** để đăng ký hàng loạt — ví dụ, cấp thành viên VIP miễn phí cho các khách hàng chi tiêu cao nhất hiện có của bạn cùng một lúc bằng cách lọc danh sách Khách hàng trước, sau đó chọn tất cả kết quả.
- Thành viên trả phí được miễn phí hoạt động giống hệt với thành viên đăng ký về mặt giá và cổng kiểm tra — khác biệt duy nhất là không có gói đăng ký nào điều khiển ngày hết hạn, nên nó sẽ giữ trạng thái hoạt động cho đến khi bạn thay đổi.
- Hướng dẫn khách hàng đến **Tài khoản > Thành viên của tôi** trong email hướng dẫn hoặc banner trang web của bạn — đó là nơi duy nhất họ có thể xem trạng thái của mình và tham gia hoặc đăng ký mà không cần liên hệ với bạn.
- Nếu khách hàng nói rằng giá thành viên không hiển thị, hãy kiểm tra trạng thái của họ trên **Thành viên > Thành viên** trước — bản ghi **Hết hạn** hoặc **Đã hủy** là nguyên nhân phổ biến nhất.
- Giao phó toàn bộ khu vực này cho nhân viên hỗ trợ mà không cần cấp cho họ quyền quản trị viên đầy đủ — cấp danh mục quyền **Thành viên** dưới **Vai trò nhân viên**.