---
title: Tổng quan về chương trình liên kết
---

Tính năng chương trình liên kết của Spwig cho phép bạn tuyển dụng các đối tác quảng bá sản phẩm của bạn để đổi lấy hoa hồng. Kênh tiếp thị này mở rộng phạm vi tiếp cận của bạn thông qua các người có ảnh hưởng, blogger, nhà sáng tạo nội dung và đại sứ thương hiệu, những người chia sẻ các liên kết theo dõi duy nhất với khán giả của họ. Khi một người nhấp vào liên kết của đối tác liên kết và thực hiện mua hàng, đối tác liên kết sẽ nhận được hoa hồng và bạn có thêm một khách hàng.

Tổng quan này giải thích chương trình liên kết là gì, dành cho ai và các nhà bán hàng sử dụng nó như thế nào để xây dựng mạng lưới đối tác thúc đẩy doanh số.

![Bảng điều khiển nhà bán hàng](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Các khái niệm chính

Việc hiểu các thuật ngữ cốt lõi này sẽ giúp bạn cấu hình và quản lý chương trình liên kết của mình:

| Thuật ngữ | Định nghĩa |
|------|------------|
| **Đối tác liên kết** | Một đối tác quảng bá sản phẩm của bạn và nhận hoa hồng từ các đơn hàng được giới thiệu |
| **Chương trình** | Một cấu trúc hoa hồng với tỷ lệ, quy tắc và cài đặt (bạn có thể tạo nhiều chương trình) |
| **Liên kết theo dõi** | Một URL duy nhất chứa mã của đối tác liên kết (ví dụ: `yourstore.com/?ref=CODE`) |
| **Hoa hồng** | Khoản thanh toán mà đối tác liên kết nhận được cho một đơn hàng được giới thiệu, được tính toán dựa trên các quy tắc của chương trình |
| **Thời hạn Cookie** | Khoảng thời gian (tính bằng ngày) mà cookie theo dõi tồn tại sau khi khách hàng nhấp vào liên kết liên kết |
| **Thanh toán** | Một khoản thanh toán hàng loạt để xử lý nhiều hoa hồng đã được phê duyệt cùng lúc |
| **Bảng điều khiển nhà bán hàng** | Giao diện quản trị của bạn để quản lý các chương trình, đối tác liên kết, hoa hồng và thanh toán |
| **Cổng thông tin đối tác liên kết** | Bảng điều khiển công khai nơi các đối tác liên kết xem thu nhập, lấy liên kết theo dõi và yêu cầu thanh toán |

## Cách hoạt động

Quy trình liên kết tuân theo bốn giai đoạn chính:

### 1. Nộp đơn
Các đối tác liên kết tìm hiểu về chương trình của bạn và nộp đơn thông qua cổng thông tin đối tác liên kết công khai tại `/affiliate/` trên cửa hàng của bạn. Bạn có thể bật **phê duyệt tự động** cho các chương trình mở hoặc **xem xét thủ công** cho các quan hệ đối tác chỉ mời.

### 2. Phê duyệt
Bạn xem xét các đơn đăng ký đang chờ xử lý trong **Marketing > Affiliates**. Kiểm tra trang web, sự hiện diện trên mạng xã hội và sự phù hợp của khán giả của mỗi ứng viên trước khi phê duyệt. Sau khi được phê duyệt, đối tác liên kết sẽ nhận được thông tin đăng nhập và có thể truy cập bảng điều khiển của họ.

### 3. Quảng bá
Các đối tác liên kết được phê duyệt sẽ nhận được các liên kết giới thiệu duy nhất từ cổng thông tin của họ. Họ chia sẻ các liên kết này trong các bài đăng blog, mạng xã hội, bản tin email hoặc bất kỳ nơi nào họ kết nối với khán giả của mình. Spwig sẽ đặt một cookie theo dõi khi ai đó nhấp vào liên kết.

### 4. Nhận hoa hồng
Khi một khách hàng đặt hàng trong thời hạn cookie, trên trình duyệt mà họ đã nhấp vào liên kết, Spwig sẽ ghi nhớ đối tác liên kết với đơn hàng đó. Nếu họ đã nhấp vào liên kết của nhiều đối tác liên kết, liên kết cuối cùng sẽ được tính. Spwig tạo hoa hồng khi đơn hàng được giao. Các giao dịch tại quầy, gia hạn đăng ký và các đơn hàng do bạn tự tạo sẽ không nhận được hoa hồng. Bạn xem xét và phê duyệt hoa hồng trong **Marketing > Commissions**, sau đó xử lý thanh toán khi các đối tác liên kết đạt đến ngưỡng thanh toán tối thiểu.

## Tổng quan quy trình nhà bán hàng

Với tư cách là nhà bán hàng, bạn quản lý toàn bộ vòng đời của chương trình từ bảng quản trị của mình:

### Tạo chương trình
Bắt đầu bằng cách tạo một hoặc nhiều chương trình liên kết tại **Marketing > Affiliate Programs**. Mỗi chương trình có cấu trúc hoa hồng, thời hạn cookie và cài đặt phê duyệt riêng. Bạn có thể tạo các chương trình riêng biệt cho các người có ảnh hưởng (hoa hồng cao hơn) so với các đối tác chung (hoa hồng thấp hơn).

### Xem xét các đơn đăng ký
Các đơn đăng ký đối tác liên kết mới xuất hiện tại **Marketing > Affiliates** với trạng thái **Pending**. Xem xét từng đơn đăng ký để xác minh đối tác có phù hợp với thương hiệu của bạn hay không. Phê duyệt để kích hoạt tài khoản của họ hoặc từ chối kèm lý do.

### Phê duyệt hoa hồng
Khi các đối tác liên kết tạo ra doanh số, hoa hồng sẽ xuất hiện tại **Marketing > Commissions** với trạng thái **Pending**. Xem xét đơn hàng liên kết để xác minh tính hợp lệ (không phải tự giới thiệu, không phải đơn hàng đã trả lại), sau đó phê duyệt hoặc từ chối tương ứng.

### Xử lý thanh toán hoa hồng
Khi các đối tác tích lũy hoa hồng đã được phê duyệt vượt quá ngưỡng thanh toán tối thiểu của bạn, hãy xử lý thanh toán hàng loạt tại **Marketing > Payouts**. Spwig tích hợp với PayPal và Airwallex để thanh toán tự động, hoặc bạn có thể ghi nhận các khoản chuyển khoản ngân hàng thủ công.

## Tổng quan quy trình đối tác

Việc hiểu cách các đối tác trải nghiệm chương trình của bạn giúp bạn thiết kế quy trình onboarding và hỗ trợ tốt hơn:

### Nộp đơn
Các đối tác truy cập cổng đối tác của bạn, đọc chi tiết chương trình (tỷ lệ hoa hồng, thời gian sống của cookie, điều khoản thanh toán) và gửi đơn đăng ký kèm thông tin liên hệ và các kênh quảng bá của họ.

### Tạo liên kết
Sau khi được phê duyệt, các đối tác đăng nhập vào bảng điều khiển của họ để tạo các liên kết theo dõi. Họ có thể tạo các liên kết chung cho cửa hàng hoặc các liên kết đến các sản phẩm/danh mục cụ thể mà họ muốn quảng bá.

### Quảng bá
Các đối tác chia sẻ các liên kết theo dõi của họ ở bất kỳ nơi nào họ kết nối với khách hàng tiềm năng — bài viết blog, video YouTube, Instagram stories, bản tin email, hoặc các trang web so sánh.

### Yêu cầu thanh toán
Các đối tác theo dõi thu nhập của họ theo thời gian thực thông qua bảng điều khiển cổng đối tác. Khi số dư đã được phê duyệt của họ đạt đến ngưỡng thanh toán tối thiểu, họ có thể yêu cầu thanh toán.

## Nơi tìm thấy từng tính năng

| Tính năng | Vị trí quản trị | Mô tả |
|---------|---------------|-------------|
| **Programs** | Marketing > Affiliate Programs | Tạo và cấu trúc các cấu trúc hoa hồng |
| **Affiliates** | Marketing > Affiliates | Xem xét các đơn đăng ký, quản lý tài khoản đối tác |
| **Commissions** | Marketing > Commissions | Xem xét và phê duyệt các hoa hồng đang chờ xử lý |
| **Payouts** | Marketing > Payouts | Xử lý thanh toán hàng loạt cho các đối tác |
| **Settings** | Marketing > Affiliate Settings | Cài đặt toàn cục, nhà cung cấp thanh toán, tùy chỉnh cổng đối tác |
| **Dashboard** | Marketing > Affiliate Dashboard | Tổng quan phân tích với số lượt nhấp, đơn hàng và tổng hoa hồng |

Cổng đối tác dành cho người dùng được tự động khả dụng tại `/affiliate/` trên URL công khai của cửa hàng của bạn.

## Các trường hợp sử dụng phổ biến

Dưới đây là bốn cách đã được chứng minh mà các nhà bán lẻ sử dụng chương trình đối tác Spwig để phát triển doanh nghiệp của họ:

### Hợp tác với người có ảnh hưởng
Hợp tác với các người có ảnh hưởng trên mạng xã hội có lượng khán giả tương tác cao trong ngách của bạn. Cung cấp tỷ lệ hoa hồng cao hơn (15–20%) để thu hút các người có ảnh hưởng chất lượng có thể tạo ra lưu lượng truy cập đáng kể. Sử dụng các liên kết theo dõi để đo lường ROI cho mỗi mối quan hệ đối tác.

### Đại sứ thương hiệu
Xây dựng một mạng lưới các khách hàng trung thành trở thành những người ủng hộ thương hiệu. Cung cấp cho những khách hàng thường xuyên này các tài khoản đối tác để họ có thể kiếm hoa hồng khi giới thiệu bạn bè và gia đình. Cách này đặc biệt hiệu quả cho các sản phẩm ngách có cộng đồng đam mê.

### Người sáng tạo nội dung
Tuyển dụng các blogger, YouTuber và người dẫn chương trình podcast tạo ra các hướng dẫn mua sắm, đánh giá hoặc nội dung so sánh. Các đối tác có nội dung evergreen có thể tạo ra các lượt giới thiệu ổn định từ tháng này sang tháng khác.

### Mạng lưới giới thiệu
Cho phép các khách hàng hiện tại tham gia chương trình của bạn và kiếm hoa hồng bằng cách chia sẻ các sản phẩm họ yêu thích. Điều này tạo ra một vòng lặp lan truyền trong đó các khách hàng hài lòng trở thành những người quảng bá, mang lại các khách hàng mới có thể cũng trở thành các đối tác.

## Mẹo

- **Bắt đầu với một chương trình** — Tạo một chương trình đối tác chung với tỷ lệ hoa hồng 10% và thời gian sống của cookie 30 ngày.

Bạn có thể thêm các chương trình chuyên biệt sau khi đã hiểu đối tác nào hoạt động tốt nhất.
- **Đặt kỳ vọng rõ ràng** — Tài liệu hóa quy trình phê duyệt, thời gian biểu hoa hồng và lịch thanh toán trong cổng đối tác.

Sự minh bạch xây dựng niềm tin và giảm thiểu các yêu cầu hỗ trợ.
- **Giám sát gian lận** — Xem xét kỹ lưỡng các hoa hồng để tìm các dấu hiệu cảnh báo như tự giới thiệu (đối tác mua hàng từ chính liên kết của họ), tỷ lệ trả hàng cao bất thường, hoặc các mẫu nhấp đáng ngờ.

Từ chối các hoa hồng gian lận ngay lập tức.
- **Giao tiếp thường xuyên** — Gửi các bản cập nhật hàng tháng cho các đối tác của bạn với tin tức chương trình, các điểm nổi bật trong lịch khuyến mãi và ghi nhận các đối tác xuất sắc nhất.


Giao tiếp chủ động giúp các đại lý giữ được sự tham gia và quảng bá sản phẩm.
- **Tối ưu cho điện thoại di động** — Hầu hết các đại lý chia sẻ liên kết trên mạng xã hội, nơi phần lớn lượt nhấp đến từ thiết bị di động.

Kiểm tra quy trình thanh toán trên điện thoại để đảm bảo trải nghiệm mượt mà cho khách hàng được giới thiệu.
- **Cung cấp tài nguyên sáng tạo** — Giúp các đại lý dễ dàng quảng bá sản phẩm của bạn bằng cách cung cấp hình ảnh banner, hình ảnh sản phẩm và nội dung đã viết sẵn mà họ có thể sử dụng trong nội dung của mình.