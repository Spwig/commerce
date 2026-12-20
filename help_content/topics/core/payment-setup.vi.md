---
title: Cài đặt Thanh toán
---

Các nhà cung cấp thanh toán kết nối cửa hàng của bạn với cổng thanh toán để bạn có thể chấp nhận thẻ tín dụng, ví kỹ thuật số và các phương thức thanh toán khác tại trang thanh toán. Spwig hỗ trợ nhiều nhà cung cấp cùng lúc, mang lại các tùy chọn thanh toán linh hoạt cho khách hàng của bạn.

![Các nhà cung cấp thanh toán](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Các nhà cung cấp có sẵn

| Nhà cung cấp | Mô tả |
|----------|-------------|
| **Stripe** | Thẻ tín dụng, Apple Pay, Google Pay, và hơn 135 loại tiền tệ |
| **PayPal** | Số dư PayPal, thẻ tín dụng/banking, và tùy chọn thanh toán sau |
| **Airwallex** | Thanh toán đa tiền tệ tối ưu cho thương mại xuyên biên giới |
| **Square** | Thanh toán trực tiếp và trực tuyến với hỗ trợ POS tích hợp |
| **Revolut** | Thanh toán nhanh ở châu Âu với tỷ giá FX cạnh tranh |

## Kết nối với Nhà cung cấp

Đi đến **Cài đặt > Các nhà cung cấp thanh toán** và nhấp vào **Kết nối Nhà cung cấp** để khởi chạy trình hướng dẫn cài đặt.

### Bước 1: Chọn Nhà cung cấp

Chọn từ các nhà cung cấp thanh toán có sẵn. Mỗi thẻ hiển thị các tính năng và khu vực được hỗ trợ của nhà cung cấp.

### Bước 2: Hướng dẫn Cài đặt

Xem lại hướng dẫn cài đặt riêng cho nhà cung cấp. Điều này bao gồm:
- Cách tạo tài khoản với nhà cung cấp (nếu bạn chưa có)
- Nơi tìm khóa API của bạn trên bảng điều khiển của nhà cung cấp
- Các điều kiện tiên quyết (ví dụ: xác minh doanh nghiệp)

### Bước 3: Nhập Thông tin Đăng nhập

Nhập khóa API của bạn:
- **Khóa API / Khóa Mật khẩu** — Các thông tin đăng nhập xác thực từ bảng điều khiển của nhà cung cấp
- **Chế độ Thanh toán** — Chọn cách khách hàng tương tác với mẫu thanh toán:

| Chế độ | Mô tả |
|------|-------------|
| **Được lưu trữ** | Khách hàng được chuyển hướng đến trang thanh toán của nhà cung cấp (ví dụ: Stripe Checkout). Cài đặt đơn giản, tuân thủ PCI do nhà cung cấp đảm bảo).
| **Tích hợp** | Mẫu thanh toán được nhúng trực tiếp vào trang thanh toán của bạn. Trải nghiệm liền mạch, nhưng yêu cầu SDK JavaScript của nhà cung cấp.

- **Chế độ Thử nghiệm** — Bắt đầu với khóa thử nghiệm, hoặc tắt chế độ thử nghiệm và nhập khóa trực tiếp. Bạn chỉ cần các khóa cho chế độ đang bật.
- **Mật khẩu Webhook** — Tùy chọn ở đây. Bạn có thể thêm sau, xem [Webhooks](#webhooks).

### Bước 4: Kiểm tra Kết nối

Nhấp vào **Kiểm tra Kết nối** để xác minh khóa của bạn hợp lệ. Trình hướng dẫn kiểm tra:
- Xác thực khóa API
- Quyền truy cập tài khoản

### Bước 5: Cài đặt và Lưu

Hoàn tất cài đặt nhà cung cấp:
- **Hoạt động** — Kích hoạt hoặc vô hiệu hóa nhà cung cấp
- **Nhà cung cấp Mặc định** — Thiết lập làm phương thức thanh toán chính tại trang thanh toán
- **Tên Hiển thị** — Tên được hiển thị cho khách hàng trong quá trình thanh toán
- **Thứ tự Hiển thị** — Kiểm soát thứ tự nhà cung cấp xuất hiện tại trang thanh toán (số nhỏ hơn xuất hiện trước)

## Thay đổi Khóa của Tài khoản

Bạn có thể thay đổi nhà cung cấp đã kết nối bất kỳ lúc nào, ví dụ để gia hạn khóa, thêm mật khẩu Webhook hoặc chuyển từ thanh toán thử nghiệm sang thanh toán trực tiếp:

1. Đi đến **Cài đặt > Các nhà cung cấp thanh toán** và mở tài khoản
2. Nhấp vào **Cài đặt Lại Thông tin Đăng nhập"
3. Nhập những gì đã thay đổi. Các khóa đã lưu sẽ không được hiển thị. Để trống một trường để giữ nguyên khóa đã lưu.
4. Nhấp vào **Tiếp tục**, kiểm tra kết nối và lưu thay đổi của bạn

Các đơn hàng, hoàn tiền và các phương thức thanh toán bạn đã chọn sẽ vẫn giữ nguyên với tài khoản.

> **Lưu ý:** Chỉ sử dụng các khóa của cùng một tài khoản nhà cung cấp. Để chuyển sang tài khoản khác, hãy kết nối nó như một nhà cung cấp mới và tắt nhà cung cấp cũ. Bạn vẫn có thể hoàn tiền các đơn hàng cũ.

## Bảng điều khiển Thanh toán

Đi đến **Cài đặt > Bảng điều khiển Thanh toán** để xem tổng quan về hoạt động thanh toán của bạn:

### Hành động Cần Thiết

Các thẻ cảnh báo ở đầu hiển thị các vấn đề cần chú ý:
- **Giao dịch Thất bại** — Các khoản thanh toán không thể xử lý được
- **Chờ Lấy Lại** — Các khoản thanh toán được ủy quyền nhưng đang chờ lấy lại
- **Lỗi Kết nối** — Các nhà cung cấp có vấn đề kết nối

### Phân tích Doanh thu

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

- **Biểu đồ Doanh thu** — Phân tích trực quan về khối lượng thanh toán theo thời gian, nhóm theo ngày, tuần hoặc tháng
- **Chỉ số Hiệu suất** — Tổng doanh thu, tỷ lệ thành công, giá trị giao dịch trung bình và tỷ lệ hoàn tiền
- **So sánh Nhà cung cấp** — Các thẻ hiệu suất so sánh song song cho từng nhà cung cấp đã kết nối

### Phân tích Giao dịch

- **Phân bố Trạng thái** — Số lượng giao dịch đã hoàn thành, đang chờ, thất bại và đã hoàn tiền
- **Tỷ lệ Phương thức Thanh toán** — Các phương thức thanh toán mà khách hàng sử dụng nhiều nhất (thẻ tín dụng, PayPal, ví điện tử)

## Quản lý Phương thức Thanh toán

Mỗi nhà cung cấp hỗ trợ các phương thức thanh toán khác nhau. Bạn có thể bật hoặc tắt các phương thức cụ thể theo quốc gia:

1. Điều hướng đến trang cấu hình của nhà cung cấp
2. Cuộn xuống phần **Phương thức Thanh toán**
3. Bật hoặc tắt từng phương thức
4. Sử dụng các điều khiển theo quốc gia để hạn chế các phương thức cho các thị trường cụ thể

Điều này hữu ích khi một phương thức thanh toán phổ biến ở một khu vực nhưng không phổ biến ở khu vực khác (ví dụ: iDEAL ở Hà Lan, Bancontact ở Bỉ).

## Webhooks

Webhooks giúp cửa hàng của bạn đồng bộ hóa với nhà cung cấp thanh toán theo thời gian thực. Chúng xử lý các sự kiện như:
- Thanh toán hoàn thành hoặc thất bại
- Hoàn tiền đã được xử lý
- Tranh chấp và hoàn tiền bị mở
- Gia hạn đăng ký

### Thiết lập Webhook

Bạn thiết lập webhook trong bảng điều khiển của nhà cung cấp:

1. Sao chép **URL webhook** mà bước cuối cùng của trình hướng dẫn thiết lập hiển thị
2. Tạo một webhook trong bảng điều khiển của nhà cung cấp và dán URL
3. Nếu nhà cung cấp cung cấp cho bạn một bí mật ký (signing secret), hãy sao chép nó
4. Mở tài khoản trong **Cài đặt > Nhà cung cấp Thanh toán**, nhấp vào **Cấu hình lại Thông tin Xác thực** và nhập nó như **bí mật webhook**

Chế độ thử nghiệm và thanh toán trực tiếp mỗi loại cần có webhook riêng.

### Giám sát Webhook

Mỗi webhook đến được ghi lại với:
- **Loại sự kiện** (ví dụ: payment_intent.succeeded)
- **Thời gian** và trạng thái xử lý
- **Payload** để gỡ lỗi

Nếu một webhook không xử lý được, nó sẽ được ghi lại như một lỗi để bạn có thể điều tra.

## Sử dụng Nhiều Nhà cung cấp

Bạn có thể kết nối nhiều nhà cung cấp thanh toán đồng thời:

- **Nhà cung cấp Mặc định** — Nhà cung cấp được chọn mặc định tại trang thanh toán. Đánh dấu một nhà cung cấp là mặc định trong cấu hình của nó.
- **Thứ tự Sắp xếp** — Kiểm soát thứ tự hiển thị tại trang thanh toán. Khách hàng sẽ thấy tất cả các nhà cung cấp đang hoạt động và có thể chọn phương án họ ưa thích.
- **Dự phòng (Failover)** — Nếu một nhà cung cấp gặp sự cố ngừng hoạt động, khách hàng vẫn có thể thanh toán bằng một nhà cung cấp thay thế.

## Mẹo

- Bắt đầu với **Stripe** hoặc **PayPal** — chúng bao phủ phạm vi rộng nhất các phương thức thanh toán và khu vực.
- Sử dụng **chế độ sandbox/thử nghiệm** để xử lý các giao dịch thử nghiệm trước khi đi vào hoạt động. Mỗi nhà cung cấp có các số thẻ thử nghiệm trong tài liệu của họ.
- Bật **nhiều nhà cung cấp** để khách hàng có phương án thanh toán dự phòng nếu một nhà cung cấp gặp sự cố.
- Đặt **thứ tự sắp xếp thấp** cho nhà cung cấp bạn ưa thích để nó xuất hiện đầu tiên tại trang thanh toán.
- Giám sát Bảng điều khiển Thanh toán hàng tuần để phát hiện sớm các giao dịch thất bại và các vấn đề kết nối.
- Giữ thông tin xác thực API của bạn an toàn — chúng được lưu trữ dưới dạng mã hóa trong cơ sở dữ liệu nhưng không bao giờ được chia sẻ.