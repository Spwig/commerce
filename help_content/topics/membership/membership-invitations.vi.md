---
title: Mời Người Dùng Vào Một Cấp Độ Thành Viên
---

Một lời mời cho phép bạn (hoặc các thành viên của bạn) đưa một người cụ thể vào một cấp độ thành viên thông qua email. Đây là cách tốt nhất để xây dựng một vòng tròn đặc biệt, chẳng hạn như một câu lạc bộ VIP mà mọi người chỉ có thể tham gia nếu được mời. Người được mời nhận được email chứa một liên kết cá nhân, đăng nhập vào tài khoản của họ và chấp nhận.

## Cách thức hoạt động của các lời mời

![Danh sách lời mời](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Mỗi lời mời đều liên quan đến một **địa chỉ email** và một **cấp độ**.
- Email chứa một **liên kết dùng một lần** mà **sẽ hết hạn sau 14 ngày**.
- Liên kết chỉ hoạt động cho tài khoản sử dụng **cùng địa chỉ email** mà lời mời được gửi đến. Nếu ai đó chuyển tiếp email, người nhận không thể nhận lời mời trừ khi họ đăng nhập bằng địa chỉ được mời.
- Một khi được chấp nhận, lời mời không thể sử dụng lại.

## Gửi Lời Mời Từ Quản Trị Viên

![Mẫu lời mời mới](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Truy cập **Thành viên > Lời mời** và nhấn **Thêm Lời mời Thành viên**.
2. Nhập email của người đó. **Tên** và **họ** là tùy chọn, nhưng việc có tên đệm sẽ khiến email trở nên cá nhân hơn.
3. Chọn **Cấp độ** mà họ được mời.
4. Nhấn **Lưu**.

Spwig tạo ra lời mời và gửi liên kết ngay lập tức, và bạn sẽ thấy thông báo xác nhận, "Lời mời đã gửi đến ...". Nếu email không thể được xếp hàng, bạn sẽ thấy một thông báo cảnh báo thay vào đó. Trong trường hợp đó, hãy kiểm tra cài đặt email của bạn trước khi thử lại.

Danh sách **Lời mời** hiển thị email, cấp độ, nguồn (**Quản trị viên** hoặc **Thành viên**), xem nó có được chấp nhận hay không, và ngày hết hạn. Sử dụng bộ lọc để tìm lời mời đã được chấp nhận, hoặc chỉ hiển thị những lời mời do thành viên gửi. Mở một lời mời để xem ai đã gửi, thời điểm nó được chấp nhận và ngày hết hạn. Các chi tiết này là đọc và không thể chỉnh sửa.

> **Lưu ý:** Một lời mời do quản trị viên gửi được coi là sự phê duyệt. Dù cấp độ có được đặt là **Yêu cầu phê duyệt để tham gia**, người được mời sẽ trở thành thành viên ngay khi họ chấp nhận. Việc mời người nào đó đến cấp độ có trả phí sẽ được cấp trực tiếp mà không cần đăng ký, giống như một món quà (xem [Chuyển đổi Khách hàng thành Thành viên](managing-members)).

## Cho phép Thành viên Mời Người Khác

Bạn có thể cho phép các thành viên mời bạn bè của họ. Mở cấp độ (**Thành viên > Cấp độ**) và trong phần **Tham gia & Mời**, đặt **Số lượng lời mời của Thành viên** thành số lượng lời mời mà mỗi thành viên của cấp độ đó có thể có cùng lúc. Mặc định là `0` sẽ tắt tính năng mời thành viên cho cấp độ này.

- Một lời mời sẽ bị tính vào số lượng lời mời của thành viên cho đến khi nó được **chấp nhận** hoặc **hết hạn**. Sau đó, thành viên sẽ nhận lại lời mời đó và có thể gửi một lời mời khác.
- Một thành viên chỉ có thể mời người vào **cấp độ của chính họ**.
- Chỉ những thành viên có tư cách mới có thể gửi lời mời.

Thành viên gửi lời mời từ **Tài khoản > Thành viên Của Tôi**. Nếu họ còn lời mời, một hộp **Mời bạn bè** sẽ xuất hiện, cho họ biết số lượng còn lại. Họ nhập email của bạn bè và nhấn **Gửi lời mời**.

### Liệu các lời mời của Thành viên có cần sự phê duyệt của bạn không?

Trong cùng phần **Tham gia & Mời**, chọn **Lời mời của Thành viên cần phê duyệt** nếu bạn muốn xem xét trước khi họ tham gia. Khi người được mời chấp nhận, họ sẽ không trở thành thành viên ngay lập tức. Thay vào đó, sự chấp nhận của họ sẽ xuất hiện trong [hàng đợi phê duyệt](membership-requests) của bạn để bạn phê duyệt hoặc từ chối. Nếu không có cài đặt này, lời mời của thành viên sẽ cấp tư cách thành viên ngay khi được chấp nhận. Ngoại lệ duy nhất là cấp độ được đặt là **Yêu cầu phê duyệt để tham gia**, nơi các lời mời do thành viên gửi cũng sẽ đến hàng đợi.

## Điều mà Người được mời nhìn thấy

1.

Họ mở liên kết trong email.

Nếu họ chưa đăng nhập, họ sẽ đăng nhập tài khoản của họ trước (hoặc tạo một tài khoản mới với địa chỉ email được mời).
2.

Một trang hiển thị "Bạn được mời" và tên cấp độ.

Họ nhấn **Chấp nhận lời mời**, hoặc **Không, tôi sẽ làm sau** để giữ lại.
3.

Họ sẽ thấy một thông báo chào mừng, hoặc 'Thẻ thành viên của bạn đang chờ được duyệt' nếu lời mời cần sự phê duyệt của bạn.

Nếu liên kết đã hết hạn hoặc đã được sử dụng, người được mời sẽ thấy 'Lời mời này không còn hợp lệ'. Nếu họ đăng nhập bằng địa chỉ email khác, trang web sẽ yêu cầu họ đăng nhập bằng địa chỉ mà lời mời đã được gửi đến.

Một người được mời đã là thành viên hoạt động của cùng một cấp bậc (hoặc cấp bậc cao hơn) sẽ không bị giảm cấp. Lời mời sẽ được đánh dấu là đã sử dụng.

## Mẹo

- Lời mời sẽ hết hạn sau 14 ngày. Nếu ai đó bỏ lỡ, hãy gửi một lời mời mới từ **Thành viên > Các lời mời**.
- Hãy yêu cầu người được mời đăng nhập bằng cùng một địa chỉ email mà bạn đã gửi lời mời. Hầu hết các báo cáo "Lời mời này không hoạt động" đều do sự khác biệt giữa địa chỉ email trên tài khoản của họ và địa chỉ bạn đã gửi.
- Đảm bảo cửa hàng của bạn có thể gửi email trước khi mời mọi người (xem lại cài đặt tài khoản email của bạn). Nếu không, các lời mời quản trị viên không thể được gửi đi được.
- Một số lượng thành viên giới hạn (ví dụ: 3 lời mời) sẽ khiến danh sách thành viên trở nên đặc biệt và giữ cho cộng đồng dễ quản lý hơn.
- Mỗi lời mời được gửi hoặc chấp nhận đều được ghi lại trong nhật ký kiểm toán của quản trị viên.