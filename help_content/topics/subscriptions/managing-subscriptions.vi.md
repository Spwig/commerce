---
title: Quản lý Đăng ký của Khách hàng
---

Phần đăng ký của khách hàng cung cấp cho bạn cái nhìn tổng quan về tất cả các đăng ký định kỳ đang hoạt động, tạm dừng và đã hủy trong cửa hàng của bạn. Từ đây, bạn có thể theo dõi tình trạng thanh toán, xem chi tiết từng đăng ký và thực hiện các hành động khi có sự cố xảy ra.

## Xem đăng ký của khách hàng

Điều hướng đến **Subscriptions > Customer Subscriptions** để xem danh sách đầy đủ các đăng ký của tất cả khách hàng.

![Danh sách đăng ký của khách hàng](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

Danh sách hiển thị khách hàng, tên gói, trạng thái hiện tại, ngày thanh toán tiếp theo và số lượng chu kỳ thanh toán đã hoàn thành của mỗi đăng ký.

### Lọc và tìm kiếm

Sử dụng bảng điều khiển lọc bên phải để thu hẹp phạm vi đăng ký theo:

- **Status** — Lọc theo Active, Trial, Past Due, Paused, Canceled hoặc Expired
- **Plan** — Xem các đăng ký cho một gói cụ thể
- **Provider Mode** — Native (do Stripe/PayPal quản lý) hoặc Fallback (thanh toán nội bộ)
- **First order: Never paid** — Các đăng ký có đơn hàng đầu tiên chưa được thanh toán hoặc đã bị hủy

Các đăng ký bắt đầu khi đơn hàng đầu tiên được thanh toán. Với chuyển khoản ngân hàng hoặc tiền mặt, đó là thời điểm bạn đánh dấu đơn hàng đã được thanh toán. Trước phiên bản 1.9.1, một đăng ký có thể bắt đầu mà không có thanh toán. Hãy kiểm tra một lần các đăng ký ở trạng thái **Active** với **First order: Never paid** sau khi cập nhật. Nếu tiền đã được chuyển, ví dụ qua chuyển khoản ngân hàng, hãy đánh dấu đơn hàng đã được thanh toán. Nếu không, hãy hủy đăng ký, hoặc lần gia hạn tiếp theo sẽ được tính phí vào thẻ đã lưu của khách hàng.

Hoàn tiền hoặc hủy một đơn hàng sẽ không kết thúc một đăng ký đã bắt đầu. Hãy hủy cả đăng ký nếu nó cần phải kết thúc.

Sử dụng thanh tìm kiếm để tìm các đăng ký theo địa chỉ email của khách hàng.

## Trạng thái đăng ký

Hiểu rõ từng trạng thái giúp bạn xác định các đăng ký cần được chú ý:

| Trạng thái | Ý nghĩa |
|--------|---------------|
| **Trial** | Khách hàng đang trong thời gian dùng thử miễn phí hoặc giảm giá |
| **Active** | Đăng ký đang hoạt động tốt — thanh toán cập nhật và quyền truy cập đang hoạt động |
| **Past Due** | Một lần thử thanh toán đã thất bại — hệ thống đang thử lại. Khách hàng vẫn giữ quyền truy cập trong thời gian ân hạn |
| **Paused** | Đăng ký bị tạm dừng — không thanh toán, không quyền truy cập |
| **Canceled** | Đã yêu cầu hủy. Khách hàng có thể vẫn có quyền truy cập cho đến ngày kết thúc kỳ hạn |
| **Expired** | Đăng ký đã kết thúc hoàn toàn — hết thời gian dùng thử, đạt số chu kỳ thanh toán tối đa hoặc hết thời gian hủy |

Các đăng ký ở trạng thái **Past Due** cần được chú ý nhất — nếu thanh toán tiếp tục thất bại và thời gian ân hạn hết hạn, đăng ký sẽ bị đình chỉ.

## Xem chi tiết một đăng ký

Nhấp vào bất kỳ đăng ký nào để mở chế độ xem chi tiết. Phần này hiển thị:

### Kỳ thanh toán hiện tại

- **Current Period Start / End** — Ngày bắt đầu và kết thúc của cửa sổ thanh toán đang hoạt động
- **Next Billing Date** — Thời điểm sẽ thực hiện lần tính phí tiếp theo
- **Last Billing Date** và **Last Billing Status** — Kết quả của lần thử thanh toán gần nhất
- **Billing Cycle Count** — Số lượng chu kỳ thanh toán thành công đã hoàn thành

### Thông tin đăng ký

- **Plan** và **Pricing Tier** — Gói và tần suất thanh toán mà khách hàng đang sử dụng
- **Product / Variant** — Sản phẩm trong danh mục liên kết với đăng ký này (nếu có)
- **Quantity** — Số lượng chỗ ngồi hoặc đơn vị (đối với các gói dựa trên số lượng)
- **Payment Token** — Phương thức thanh toán được lưu đang được sử dụng cho thanh toán định kỳ

### Chi tiết dùng thử

Nếu đăng ký đang trong thời gian dùng thử, **Trial End Date** hiển thị thời điểm dùng thử của khách hàng hết hạn và bắt đầu thanh toán đầy đủ.

### Chi tiết hủy

Đối với các đăng ký đã hủy, bạn có thể xem:

- **Cancellation Type** — Loại hủy: ngay lập tức, vào cuối kỳ hạn hoặc đã lên lịch
- **Canceled At** — Thời điểm yêu cầu hủy được thực hiện
- **Cancellation Reason** — Ghi chú về lý do khách hàng hủy (nếu được ghi lại)
- **Reactivation Deadline** — Ngày cuối cùng khách hàng có thể kích hoạt lại mà không cần đăng ký lại từ đầu

### Thời gian ân hạn và cam kết

- **Ngày kết thúc thời gian ân hạn** — Nếu thanh toán thất bại, đây là hạn chót trước khi quyền truy cập bị tạm dừng
- **Ngày kết thúc cam kết tối thiểu** — Đối với các gói có cam kết tối thiểu, đây là ngày hủy bỏ sớm nhất

## Tạm dừng một gói đăng ký

Gói đăng ký bị tạm dừng sẽ ngừng tính phí tạm thời đồng thời cũng tạm dừng quyền truy cập. Điều này hữu ích cho các khách hàng muốn nghỉ ngơi mà không hủy hoàn toàn.

Để xem các gói đăng ký đang bị tạm dừng, hãy lọc theo **Trạng thái: Tạm dừng**. Khung xem chi tiết hiển thị:

- **Thời điểm tạm dừng** — Khi nào việc tạm dừng bắt đầu
- **Lý do tạm dừng** — Ghi chú về lý do bị tạm dừng
- **Ngày tự động khôi phục** — Nếu được thiết lập, đây là ngày gói đăng ký sẽ tự động khôi phục tính phí và quyền truy cập

Gói đăng ký sẽ được khôi phục vào ngày tự động khôi phục hoặc khi khách hàng kích hoạt lại thủ công.

## Nhật ký chu kỳ tính phí

Mọi nỗ lực tính phí — thành công hoặc thất bại — đều được ghi lại trong nhật ký chu kỳ tính phí. Điều hướng đến **Gói đăng ký > Nhật ký chu kỳ tính phí** để xem lịch sử này.

![Danh sách nhật ký chu kỳ tính phí](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Đọc một mục nhật ký chu kỳ tính phí

Mỗi mục nhật ký ghi lại:

- **Gói đăng ký** — Gói đăng ký của khách hàng nào mà nỗ lực tính phí này thuộc về
- **Số chu kỳ** — Chu kỳ tính phí tuần tự (Chu kỳ 1 = lần tính phí đầu tiên sau thời gian dùng thử)
- **Ngày tính phí** — Khi nào nỗ lực tính phí được thực hiện
- **Trạng thái** — Chờ xử lý, Đang xử lý, Thành công, Thất bại, hoặc Đang thử lại
- **Chi tiết số tiền**:
  - **Số tiền cơ bản** — Giá gói trước khi có bất kỳ điều chỉnh nào
  - **Số tiền theo số lượng** — Phí bổ sung cho số lượng chỗ/đơn vị
  - **Số tiền tiện ích bổ sung** — Tổng chi phí của các tiện ích bổ sung đang hoạt động
  - **Số tiền giảm giá** — Tổng số tiền giảm giá được áp dụng
  - **Tổng số tiền** — Số tiền cuối cùng được tính (hoặc đã cố gắng tính)
- **Phương thức thanh toán** — Thẻ hoặc phương thức thanh toán được sử dụng
- **ID giao dịch của nhà cung cấp** — Số tham chiếu của nhà cung cấp thanh toán (hữu ích để tra cứu hoàn tiền)
- **Lý do thất bại** — Nếu việc tính phí thất bại, lý do tại sao nó thất bại (ví dụ: thẻ bị từ chối, không đủ tiền)

### Chẩn đoán lỗi thanh toán

Nếu một khách hàng liên hệ với bạn về vấn đề tính phí, hãy tìm gói đăng ký của họ và kiểm tra nhật ký chu kỳ tính phí. Trường **Lý do thất bại** giải thích điều gì đã xảy ra. Các lý do thất bại phổ biến bao gồm:

- **Thẻ bị từ chối** — Thẻ của khách hàng đã bị ngân hàng của họ từ chối
- **Không đủ tiền** — Số dư tài khoản quá thấp vào thời điểm tính phí
- **Thẻ hết hạn** — Phương thức thanh toán đã lưu đã hết hạn
- **Lỗi mạng** — Một vấn đề kết nối tạm thời với nhà cung cấp thanh toán — thường được giải quyết khi thử lại

Đối với các lỗi kéo dài, hãy hướng dẫn khách hàng cập nhật phương thức thanh toán của họ trong cài đặt tài khoản.

## Cách các gia hạn được thực hiện

Mỗi lần tính phí gia hạn thành công sẽ tạo ra một đơn hàng trả phí hoàn toàn mới cho chu kỳ tính phí đó — nó không chỉ là một bản ghi thanh toán. Đơn hàng đó sẽ đi qua quy trình thực hiện đơn hàng bình thường của bạn giống hệt như một đơn hàng được đặt tại trang thanh toán:

- **Sản phẩm vật lý** — Đơn hàng gia hạn sẽ đi vào hàng đợi thực hiện đơn hàng thông thường của bạn để chọn, đóng gói và vận chuyển. Nó không được tự động phân bổ kho ngay lập tức khi thẻ được tính phí, vì vậy một sự thiếu hụt kho tạm thời sẽ không bao giờ chặn một lần tính phí đã thành công — bạn vẫn sẽ thấy đơn hàng và có thể thực hiện nó khi kho cho phép.
- **Sản phẩm kỹ thuật số** — Quyền truy cập (liên kết tải xuống, khóa giấy phép) sẽ được cấp lại tự động ngay khi đơn hàng gia hạn được tạo, giống như cách nó được thực hiện cho một lần mua đầu tiên.

Các đơn hàng gia hạn sao chép thông tin vận chuyển và hóa đơn từ đơn hàng đã khởi tạo gói đăng ký, vì vậy bạn không cần phải nhập lại bất cứ điều gì. Chúng không mang một huy hiệu đặc biệt trong danh sách **Đơn hàng** của bạn, nhưng bạn luôn có thể truy vết một chu kỳ cụ thể trở lại đơn hàng của nó: mở **Gói đăng ký > Nhật ký chu kỳ tính phí**, nhấp vào mục nhật ký cho chu kỳ đó, và trường **Đơn hàng** sẽ liên kết trực tiếp đến nó.

## Email tự động cho gói đăng ký

Spwig gửi các email vòng đời gói đăng ký tự động — bạn không cần phải kích hoạt chúng thủ công. Những email mà người bán hỏi nhiều nhất:

| Email | Khi nào gửi |
|-------|----------------|
| **Nhắc gia hạn** | Trước khi thực hiện thanh toán gia hạn sắp tới |
| **Kết thúc dùng thử** | Trước khi gói dùng thử miễn phí hoặc giảm giá chuyển sang thanh toán đầy đủ |
| **Thanh toán thất bại** | Ngay sau khi thanh toán gia hạn thất bại, và một lần nữa như thông báo cuối cùng nếu thời gian ân hạn sắp hết (dunning) |
| **Xác nhận hủy** | Khi một gói đăng ký bị hủy |

Spwig cũng gửi các email chào mừng, thanh toán thành công, tạm dừng/khôi phục, hết hạn, kích hoạt lại, thay đổi gói và phương thức thanh toán sắp hết hạn tại các thời điểm tương ứng trong vòng đời của gói đăng ký. Tất cả những email này đều là các mẫu email thông thường — xem [Mẫu Email](/help/email-templates) để xem xét hoặc tùy chỉnh nội dung và xác nhận chúng đang hoạt động.

## Tự phục vụ của khách hàng

Khách hàng không cần liên hệ với bạn cho các thay đổi đăng ký thường xuyên — họ có thể tự quản lý gói đăng ký của mình từ tài khoản: xem chi tiết và lịch sử thanh toán, tạm dừng, khôi phục, hủy và cập nhật phương thức thanh toán đã lưu. Điều này bao phủ phần lớn những gì thường rơi vào hàng đợi hỗ trợ của bạn, vì vậy khi một khách hàng liên hệ về gói đăng ký của họ, đáng để kiểm tra trước xem họ đã thử trang tài khoản của mình chưa trước khi bạn thực hiện thay đổi cho họ trong admin.

## Mẹo

- Kiểm tra bộ lọc **Quá hạn thanh toán** hàng tuần để phát hiện các gói đăng ký có nguy cơ hủy. Một email nhanh cho khách hàng thường giải quyết các vấn đề thanh toán trước khi thời gian ân hạn hết hạn.
- Nhật ký chu kỳ thanh toán chỉ đọc — chúng được tạo tự động và không thể chỉnh sửa. Điều này đảm bảo một bản ghi kiểm toán đáng tin cậy.
- Nếu gói đăng ký của khách hàng hiển thị **Quá hạn thanh toán** nhưng họ đã cập nhật phương thức thanh toán, lần thử lại tự động tiếp theo sẽ sử dụng thẻ mới. Các lần thử lại tuân theo lịch trình thời gian ân hạn được cấu hình trong gói.
- Các gói đăng ký **Hết hạn** không bị xóa — chúng vẫn hiển thị để phục vụ báo cáo. Sử dụng bộ lọc ngày để tập trung vào các gói đăng ký đang hoạt động hiện tại.
- Đối với các gói đăng ký trong giai đoạn **Dùng thử**, kiểm tra **Ngày kết thúc dùng thử** để dự đoán các lần thanh toán đầu tiên sắp tới và chủ động giải quyết bất kỳ vấn đề nào về phương thức thanh toán.
- Nếu một khách hàng nói rằng đơn gia hạn vật lý "chưa được gửi", hãy kiểm tra hàng đợi thực hiện đơn hàng thông thường của bạn thay vì bản ghi đăng ký — các đơn gia hạn được thực hiện theo cách tương tự như bất kỳ đơn hàng nào khác và không được ưu tiên trong hàng đợi.