---
title: Quản lý tài khoản khách hàng
---

Tài khoản khách hàng cho phép nhà bán lẻ theo dõi thông tin khách hàng, lịch sử đơn hàng và sở thích. Điều hướng đến **Customers > All Customers** trong thanh bên quản trị để quản lý tài khoản khách hàng.

![Thêm khách hàng](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Hiểu về Tài khoản khách hàng và Hồ sơ khách hàng

**Tài khoản khách hàng** là thông tin đăng nhập (email/mật khẩu) được lưu trữ trong mô hình User. **Hồ sơ khách hàng** lưu trữ các thông tin bổ sung về khách hàng như số điện thoại, ngày sinh, sở thích và phân tích. Mỗi tài khoản khách hàng đều có một hồ sơ tương ứng lưu trữ dữ liệu mở rộng này.

Khi bạn quản lý khách hàng trong giao diện quản trị, bạn đang làm việc với Hồ sơ khách hàng, những hồ sơ này liên kết với tài khoản User ở phía sau.

## Xem tất cả khách hàng

Danh sách khách hàng hiển thị tất cả khách hàng đã đăng ký kèm theo các chỉ số chính:

| Cột | Mô tả |
|--------|-------------|
| **User** | Tên và địa chỉ email của khách hàng |
| **Affiliate Status** | Khách hàng có phải là đối tác liên kết hay không |
| **Customer Value** | Tổng số tiền khách hàng đã chi tiêu (được mã hóa bằng màu sắc) |
| **Customer Segment** | Phân khúc RFM (Champion, Loyal, At Risk, v.v.) |
| **Total Orders** | Số lượng đơn hàng đã hoàn thành |
| **Days Since Last Order** | Thời gian kể từ lần mua hàng gần nhất |
| **VIP Customer** | Huy hiệu nếu khách hàng được đánh dấu là VIP |

### Lọc khách hàng

Sử dụng thanh bên lọc để thu hẹp danh sách:

- **Account Type** — Khách vãng lai hoặc Đã đăng ký
- **Affiliate Status** — Là đối tác liên kết, Không phải đối tác liên kết, Đối tác liên kết đang chờ, Hoạt động, Bị đình chỉ, Bị từ chối
- **Dashboard Layout** — Bố cục bảng điều khiển ưa thích của khách hàng
- **Created At** — Lọc theo ngày đăng ký

### Tìm kiếm khách hàng

Sử dụng thanh tìm kiếm để tìm khách hàng theo:
- Tên người dùng
- Địa chỉ email
- Tên
- Họ
- Số điện thoại

### Thao tác hàng loạt

Chọn một hoặc nhiều khách hàng và sử dụng menu thả xuống **Action** để áp dụng các thao tác hàng loạt:

- **Refresh customer metrics** — Tính lại các chỉ số phân tích, LTV và điểm RFM cho các khách hàng được chọn
- **Export customer data** — Tải xuống tệp CSV chứa dữ liệu hồ sơ, đơn hàng và phân tích
- **Convert to Affiliate** — Tạo hồ sơ đối tác liên kết cho các khách hàng được chọn (đang chờ xem xét)
- **Send activation invitation email** — Gửi email chuyển đổi từ khách vãng lai sang khách hàng đã đăng ký cho các tài khoản khách vãng lai được chọn

## Xem chi tiết khách hàng

Nhấp vào tên của một khách hàng để xem hồ sơ đầy đủ của họ. Trang chi tiết khách hàng hiển thị:

![Chi tiết khách hàng](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Phần thông tin khách hàng

Các chi tiết liên hệ cơ bản và trạng thái tài khoản:
- **User** — Liên kết đến tài khoản User cơ bản
- **Phone** — Số điện thoại của khách hàng
- **Date of Birth** — Để xác minh độ tuổi và các chương trình khuyến mãi sinh nhật

### Thông tin B2B / Công ty

Đối với khách hàng doanh nghiệp, bạn có thể ghi lại:
- **Company Name** — Tên doanh nghiệp hoặc công ty
- **Tax ID / VAT Number** — Mã số thuế hoặc mã số đăng ký VAT của doanh nghiệp
- **Business Customer** — Đánh dấu vào đây để phân loại tài khoản là B2B

Các trường này giúp bạn quản lý khách hàng bán buôn và thương mại riêng biệt với khách hàng bán lẻ.

### Sở thích bảng điều khiển

Cách khách hàng đã tùy chỉnh bảng điều khiển tài khoản của họ:
- **Dashboard Layout** — Xem dạng lưới, danh sách hoặc gọn gàng
- **Show Order History** — Lịch sử đơn hàng có xuất hiện trên bảng điều khiển hay không
- **Show Wishlist** | Danh sách mong muốn có xuất hiện trên bảng điều khiển hay không
- **Show Recent Products** — Các sản phẩm đã xem gần đây có xuất hiện hay không
- **Show Recommendations** — Các gợi ý sản phẩm có xuất hiện hay không

### Sở thích liên lạc

Trạng thái đăng ký nhận các loại liên lạc khác nhau của khách hàng:
- **Newsletter Subscribed** — Đã đăng ký nhận bản tin chung
- **Marketing Emails** — Đã đăng ký nhận email quảng cáo
- **Order Notifications** — Đã đăng ký nhận cập nhật trạng thái đơn hàng

### Phân tích khách hàng

Các bản tóm tắt đọc-cho phép về hành vi và giá trị khách hàng:
- **Tổng quan Phân tích Khách hàng** — Điểm RFM, phân khúc, giá trị theo thời gian
- **Tổng quan Hành vi Mua hàng** — Tần suất mua hàng, giá trị đơn hàng trung bình, danh mục được ưa chuộng
- **Tổng quan Sự tương tác** — Lần đăng nhập cuối cùng, tỷ lệ mở email, hoạt động trên trang web

Các trường phân tích này được tính toán tự động và không thể chỉnh sửa thủ công. Xem [Hiểu về Phân tích Khách hàng](customer-analytics.md) để biết chi tiết.

## Tạo Tài khoản Khách hàng

Các chủ cửa hàng có thể tạo tài khoản khách hàng thủ công cho các đơn hàng điện thoại, nhận hàng tại cửa hàng, hoặc để đăng ký trước cho khách hàng bán buôn.

1. Nhấp vào **+ Thêm Hồ sơ Khách hàng** ở góc trên bên phải
2. Điền các trường bắt buộc và tùy chọn:

| Trường | Bắt buộc | Mô tả |
|-------|----------|-------------|
| **Người dùng** | Có | Chọn tài khoản Người dùng hiện có hoặc tạo một cái mới |
| **Số điện thoại** | Không | Số điện thoại của khách hàng |
| **Ngày sinh** | Không | Để xác minh độ tuổi và chiến dịch sinh nhật |
| **Tên Công ty** | Không | Tên doanh nghiệp cho khách hàng B2B |
| **Mã số Thuế / Số VAT** | Không | Số nhận dạng thuế doanh nghiệp |
| **Khách hàng Doanh nghiệp** | Không | Chọn để đánh dấu là tài khoản B2B |

### Tạo Tài khoản Người dùng Mới Khi Thêm Hồ sơ

Nếu khách hàng chưa có tài khoản Người dùng:
1. Nhấp vào biểu tượng **+** bên cạnh trường Người dùng
2. Nhập địa chỉ **email** của khách hàng (đây sẽ là tên người dùng của họ)
3. Tùy chọn nhập **tên đệm** và **họ**
4. Tùy chọn đặt **mật khẩu**
5. Kiểm tra **Gửi email đặt lại mật khẩu** nếu bạn chưa đặt mật khẩu
6. Lưu tài khoản Người dùng
7. Hoàn tất các trường Hồ sơ Khách hàng
8. Nhấp vào **Lưu**

### Email Chào mừng

Sau khi tạo tài khoản khách hàng:
- Nếu bạn đặt mật khẩu, khách hàng có thể đăng nhập ngay bằng mật khẩu đó
- Nếu bạn không đặt mật khẩu, hệ thống sẽ gửi email đặt lại mật khẩu để khách hàng có thể đặt mật khẩu riêng của họ
- Bạn có thể kích hoạt thủ công email chào mừng thông qua hệ thống email tại **Tiếp thị > Chiến dịch Email**

## Chỉnh sửa Thông tin Khách hàng

Để cập nhật thông tin khách hàng:
1. Điều hướng đến **Khách hàng > Tất cả Khách hàng**
2. Nhấp vào tên khách hàng
3. Sửa các trường bạn muốn cập nhật
4. Nhấp vào **Lưu**

### Bạn Có Thể Chỉnh Sửa

**Thông tin Liên hệ:**
- Tên (thông qua tài khoản Người dùng)
- Địa chỉ email (thông qua tài khoản Người dùng)
- Số điện thoại
- Ngày sinh

**Thông tin Doanh nghiệp:**
- Tên công ty
- Mã số Thuế / Số VAT
- Cờ Khách hàng Doanh nghiệp

**Lựa chọn:**
- Thiết lập giao diện bảng điều khiển và tính khả dụng

### Bạn Không Thể Chỉnh Sửa

Các trường này được tính toán tự động dựa trên hành vi của khách hàng:
- Tổng số tiền đã chi / Giá trị khách hàng
- Số lượng đơn hàng
- Nhóm khách hàng (Champion, Loyal, Có Rủi ro, v.v.)
- Điểm RFM
- Dự đoán giá trị theo thời gian
- Ngày đặt hàng cuối cùng
- Các bản tóm tắt phân tích

Nếu các trường này hiển thị sai, hãy kiểm tra dữ liệu đơn hàng nền tảng hoặc kích hoạt tính toán lại thủ công tại **Khách hàng > Phân tích** → **Tính toán lại Chỉ số**.

## Ghi chú Khách hàng

Thêm ghi chú nội bộ về khách hàng để theo dõi các vấn đề hỗ trợ, yêu cầu VIP, hoặc nhiệm vụ theo dõi.

### Thêm Ghi chú

1. Mở hồ sơ khách hàng
2. Cuộn xuống phần **Ghi chú Khách hàng** (có thể là tab riêng biệt)
3. Nhấp vào **+ Thêm Ghi chú**
4. Điền thông tin ghi chú:

| Trường | Mô tả |
|-------|-------------|
| **Loại Ghi chú** | Chung, Vấn đề Hỗ trợ, Phàn nàn, Cảm ơn, Dịch vụ VIP, Yêu cầu Theo dõi, Vấn đề Thanh toán, Vấn đề Giao hàng |
| **Tiêu đề** | Tóm tắt ngắn của ghi chú |
| **Nội dung** | Nội dung ghi chú chi tiết |
| **Yêu cầu Theo dõi** | Chọn nếu cần hành động |
| **Ngày Theo dõi** | Ngày để theo dõi |
| **Hoàn tất** | Chọn khi hoàn thành theo dõi |

### Loại Ghi chú

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

{"Type":"Loại","Use Case":"Trường hợp sử dụng","------":"----------","**Ghi chú chung**":"Mọi nhận xét chung về khách hàng","**Vấn đề Hỗ trợ**":"Lịch sử vé hỗ trợ hoặc vấn đề","**Phản ánh**":"Phản ánh của khách hàng để theo dõi và giải quyết","**Lời cảm ơn**":"Phản hồi tích cực về khách hàng hoặc ý kiến của họ về bạn","**Dịch vụ VIP**":"Yêu cầu xử lý đặc biệt cho khách hàng VIP","**Cần theo dõi**":"Nhiệm vụ cần thực hiện trước một ngày nhất định","**Vấn đề Thanh toán**":"Ghi chú về vấn đề thanh toán hoặc tranh chấp","**Vấn đề Giao hàng**":"Ghi chú về vấn đề giao hàng hoặc yêu cầu giao hàng đặc biệt","### Xem lịch sử Ghi chú","Tất cả các ghi chú xuất hiện theo thứ tự thời gian trên hồ sơ khách hàng. Mỗi ghi chú bao gồm:","- Ngày và giờ tạo","- Người tạo (tên nhân viên)","- Thẻ loại ghi chú","- Tiêu đề và nội dung","- Trạng thái theo dõi nếu có","### Ghi chú Nội bộ vs Ghi chú Khách hàng","Tất cả các ghi chú của khách hàng đều là **chỉ dành cho nội bộ** theo mặc định — khách hàng không bao giờ nhìn thấy những ghi chú này. Chúng chỉ dành cho giao tiếp giữa đội ngũ người bán.","Nếu bạn cần giao tiếp với khách hàng, hãy sử dụng hệ thống email tại **Marketing > Chiến dịch Email** hoặc thêm nhận xét đơn hàng trên đơn hàng cụ thể.","## Chuyển đổi Khách hàng Mua sắm thành Khách hàng Đã đăng ký","Khách hàng mua sắm được tạo tự động khi ai đó hoàn tất thanh toán mà không tạo tài khoản. Tên người dùng của họ tuân theo mẫu `guest_10374` trong đó số là ID duy nhất.","Để chuyển đổi một khách hàng mua sắm thành khách hàng đã đăng ký:","1. Điều hướng đến **Khách hàng > Tất cả Khách hàng**","2. Tìm khách hàng mua sắm bằng địa chỉ email đơn hàng","3. Nhấp vào hồ sơ khách hàng mua sắm","4. Nhấp vào liên kết **Người dùng** để chỉnh sửa tài khoản Người dùng tương ứng","5. Thay đổi **tên người dùng** từ `guest_10374` thành địa chỉ email thực tế của khách hàng","6. Thay đổi **email** để khớp với","7. Tùy chọn thêm **tên đệm** và **họ"","8. Kiểm tra **Gửi email đặt lại mật khẩu** để khách hàng có thể đặt mật khẩu","9. Nhấp vào **Lưu**","Khách hàng giờ đây có thể đăng nhập bằng địa chỉ email của họ và sẽ thấy các đơn hàng mua sắm trước đây của họ trong lịch sử đơn hàng.","### Tại sao Chuyển đổi Khách hàng Mua sắm?","- Đơn hàng mua sắm không tính vào phân tích khách hàng hoặc phân khúc","- Khách hàng mua sắm không thể theo dõi đơn hàng hoặc truy cập lịch sử đơn hàng","- Việc chuyển đổi khách hàng mua sắm làm tăng số lượng khách hàng đã đăng ký và cải thiện độ chính xác của phân tích","- Khách hàng đã đăng ký có nhiều khả năng mua hàng lặp lại hơn","## Vô hiệu hóa so với Xóa Tài khoản","### Vô hiệu hóa Tài khoản Khách hàng","Việc vô hiệu hóa ngăn đăng nhập đồng thời giữ nguyên tất cả dữ liệu:","1. Mở hồ sơ khách hàng","2. Nhấp vào liên kết **Người dùng** để chỉnh sửa tài khoản Người dùng","3. **Bỏ chọn "Hoạt động"**","4. Nhấp vào **Lưu**","**Điều xảy ra:**","- Khách hàng không thể đăng nhập","- Lịch sử đơn hàng được giữ nguyên","- Khách hàng có thể được kích hoạt lại sau này bằng cách chọn "Hoạt động" lần nữa","- Phân tích và chỉ số vẫn nguyên vẹn","**Sử dụng việc vô hiệu hóa cho:**","- Tạm dừng tài khoản do tranh chấp thanh toán","- Khóa khách hàng gây rối","- Khách hàng đã yêu cầu dừng nhận quyền truy cập nhưng không xóa dữ liệu","### Xóa Tài khoản Khách hàng","Việc xóa tài khoản loại bỏ tài khoản và có thể làm mất liên kết lịch sử đơn hàng:","1. Mở hồ sơ khách hàng","2. Cuộn xuống dưới và nhấp vào **Xóa**","3. Xác nhận việc xóa","**Điều xảy ra:**","- Tài khoản khách hàng bị xóa vĩnh viễn","- Hồ sơ khách hàng bị xóa","- Lịch sử đơn hàng có thể bị mất liên kết (đơn hàng tồn tại nhưng không được liên kết với khách hàng)","- Không thể hoàn tác","**Sử dụng việc xóa cho:**","- Yêu cầu xóa dữ liệu GDPR/CCPA (xuất dữ liệu trước)","- Tài khoản kiểm tra mà nên không bao giờ tồn tại","- Tài khoản trùng lặp được tạo do lỗi","### Tuân thủ GDPR","Trước khi xóa tài khoản khách hàng theo yêu cầu GDPR:","1. Điều hướng đến **Khách hàng > Tất cả Khách hàng**","2. Chọn khách hàng","3. Sử dụng hành động **Xuất Dữ liệu** để tạo bản xuất dữ liệu hoàn chỉnh","4. Gửi bản xuất cho khách hàng nếu họ yêu cầu","5. Sau đó tiến hành xóa","Bản xuất bao gồm: hồ sơ khách hàng, lịch sử đơn hàng, địa chỉ, ghi chú và dữ liệu phân tích.","## Lời khuyên","Giữ nguyên tất cả định dạng markdown, đường dẫn hình ảnh, khối mã và thuật ngữ kỹ thuật."}

- **Sử dụng bộ lọc để xác định khách hàng có giá trị cao** — Lọc theo Giá trị khách hàng để tìm ra những khách hàng Cao cấp và VIP
- **Đánh giá các ghi chú của khách hàng thường xuyên** — Kiểm tra các nhiệm vụ theo dõi mở ít nhất mỗi tuần
- **Không chỉnh sửa phân tích một cách thủ công** — Hệ thống tính điểm RFM và phân khúc tự động
- **Chuyển đổi khách truy cập một cách chủ động** — Sau khi một khách truy cập mua hàng lần thứ hai, hãy liên hệ và cung cấp khả năng tạo tài khoản chính thức
- **Sử dụng tính năng vô hiệu hóa thay vì xóa** — Việc vô hiệu hóa giữ nguyên dữ liệu và có thể đảo ngược nếu cần thiết
- **Ghi chú trong các cuộc gọi hỗ trợ** — Ghi nhận các tương tác hỗ trợ để các thành viên nhóm khác có bối cảnh
- **Thiết lập ngày theo dõi tiếp theo** — Sử dụng hệ thống nhiệm vụ theo dõi trong ghi chú để đảm bảo không điều gì bị bỏ lỡ
- **Tôn trọng sở thích giao tiếp** — Không gửi email tiếp thị cho khách hàng đã chọn không nhận thông tin