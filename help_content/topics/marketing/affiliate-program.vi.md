---
title: Chương Trình Đối Tác
---

Chương trình đối tác cho phép bạn tuyển dụng các đối tác quảng bá sản phẩm của bạn và nhận hoa hồng từ các đơn hàng mà họ tạo ra. Các đối tác chia sẻ các liên kết giới thiệu duy nhất, và Spwig tự động theo dõi các lần nhấp chuột, gán đơn hàng và tính toán hoa hồng.

![Chương trình đối tác](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Cách Hoạt Động

1. Bạn tạo một hoặc nhiều **chương trình đối tác** với tỷ lệ hoa hồng và quy tắc
2. Các đối tác **đăng ký** thông qua cổng công khai hoặc được thêm thủ công
3. Mỗi đối tác nhận được một **liên kết giới thiệu duy nhất** có mã theo dõi
4. Khi khách hàng nhấp vào liên kết và mua hàng, một **hoa hồng** sẽ được ghi nhận
5. Bạn xem xét và phê duyệt hoa hồng, sau đó xử lý **các khoản thanh toán**

## Tạo Một Chương Trình

Đi đến **Marketing > Chương Trình Đối Tác** và nhấn **Thêm Chương Trình**.

### Cài Đặt Chương Trình

| Cài đặt | Mô tả |
|---------|-------------|
| **Tên** | Tên chương trình hiển thị cho các đối tác (ví dụ: "Chương Trình Đối Tác") |
| **Loại Hoa Hồng** | **Phần trăm** của giá trị giao dịch hoặc **Cố định** theo đơn hàng |
| **Tỷ Lệ Hoa Hồng** | Số phần trăm hoặc số tiền cố định mà các đối tác nhận được |
| **Thời Gian Hết Hạn Cookie** | Số ngày cookie theo dõi giới thiệu tồn tại (mặc định: 30 ngày) |
| **Số Tiền Thanh Toán Tối Thiểu** | Số tiền tối thiểu trước khi đối tác có thể yêu cầu thanh toán |
| **Duyệt Tự Động Đối Tác** | Chấp nhận tự động các ứng dụng đối tác mới, hoặc yêu cầu duyệt thủ công |
| **Trạng Thái** | Đang hoạt động, tạm dừng hoặc đóng |

### Các Loại Hoa Hồng

- **Phần trăm** — Các đối tác nhận được phần trăm giá trị hàng hóa mà khách hàng đã thanh toán, sau khi tất cả các ưu đãi và không bao gồm phí vận chuyển và thuế (ví dụ: 10% giá trị hàng hóa bán được là $100 = $10 hoa hồng)
- **Cố Định** — Các đối tác nhận được một khoản tiền cố định cho mỗi đơn hàng bất kể giá trị đơn hàng (ví dụ: $5 cho mỗi đơn hàng)

## Quản Lý Các Đối Tác

Đi đến **Marketing > Đối Tác** để xem và quản lý các tài khoản đối tác.

### Thông Tin Đối Tác

Mỗi đối tác có:
- **Mã Đối Tác** — Mã duy nhất được sử dụng trong URL giới thiệu (tự động tạo hoặc tùy chỉnh)
- **Liên Kết Giới Thiệu** — URL theo dõi đầy đủ mà đối tác chia sẻ (ví dụ: `yourstore.com/?ref=CODE`)
- **Trạng Thái** — Đang chờ, được phê duyệt hoặc bị từ chối
- **Phương Thức Thanh Toán** — Cách đối tác nhận thanh toán (PayPal hoặc chuyển khoản ngân hàng)
- **Tham Gia Chương Trình** — Các chương trình mà đối tác tham gia

### Thêm Đối Tác Thủ Công

1. Nhấn **Thêm Đối Tác**
2. Chọn tài khoản khách hàng hiện có hoặc tạo tài khoản mới
3. Gán đối tác vào một hoặc nhiều chương trình
4. Thiết lập mã đối tác (hoặc để trống để tự động tạo)

### Cổng Đối Tác

Các đối tác truy cập vào cổng công khai nơi họ có thể:
- Xem bảng điều khiển của họ với số liệu doanh thu và lượt nhấp chuột
- Sao chép liên kết giới thiệu của họ
- Theo dõi lịch sử hoa hồng
- Yêu cầu thanh toán

URL của cổng được cung cấp tự động tại `/affiliate/` trên cửa hàng của bạn.

## Theo Dõi Và Hoa Hồng

### Cách Theo Dõi Hoạt Động

1. Khách hàng nhấp vào liên kết giới thiệu của đối tác
2. Một cookie theo dõi được đặt trong trình duyệt của khách hàng (hết hạn trong thời gian được cấu hình)
3. Nếu khách hàng đặt đơn hàng trong thời gian hết hạn cookie, đơn hàng sẽ được gán cho đối tác
4. Một bản ghi hoa hồng được tạo với trạng thái **Đang Chờ**

### Trạng Thái Hoa Hồng

| Trạng Thái | Mô Tả |
|--------|-------------|
| **Đang Chờ** | Hoa hồng được ghi nhận, đang chờ xem xét |
| **Được Phê Duyệt** | Đã xác minh và sẵn sàng thanh toán |
| **Bị Từ Chối** | Hoa hồng bị từ chối (ví dụ: đơn hàng gian lận hoặc hàng hóa bị trả lại) |
| **Đã Thanh Toán** | Hoa hồng được bao gồm trong khoản thanh toán hoàn tất |

### Xem Xét Hoa Hồng

Đi đến **Marketing > Hoa Hồng** để xem xét các hoa hồng đang chờ:

1. Kiểm tra chi tiết đơn hàng để xác minh giao dịch là hợp lệ
2. Nhấn **Phê Duyệt** để xác nhận, hoặc **Từ Chối** với lý do
3. Các khoản hoa hồng được phê duyệt tích lũy thành số dư thanh toán của đối tác

## Thanh Toán

Khi số dư hoa hồng được phê duyệt của đối tác đạt ngưỡng thanh toán tối thiểu, bạn có thể xử lý khoản thanh toán.

### Xử Lý Thanh Toán

1.

Đi đến **Marketing > Thanh Toán**
2.

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã và các thuật ngữ kỹ thuật.

Chọn các đối tác có số dư khả dụng
3.

Chọn phương thức thanh toán:
   - **PayPal** — Gửi tiền trực tiếp đến email PayPal của đối tác
   - **Chuyển khoản ngân hàng** — Ghi nhận giao dịch chuyển khoản thủ công
4.

Xác nhận và xử lý khoản thanh toán
5.

Trạng thái thanh toán được cập nhật thành **Hoàn tất** và hoa hồng được đánh dấu là **Đã thanh toán**

### Nhà cung cấp thanh toán

Spwig tích hợp với các nhà cung cấp thanh toán để thanh toán tự động:
- **PayPal** — Thanh toán hàng loạt tự động thông qua API PayPal
- **Airwallex** — Thanh toán quốc tế với tỷ giá hối đoái cạnh tranh
- **Thủ công** — Ghi nhận các khoản thanh toán được xử lý bên ngoài Spwig

## Liên kết giới thiệu

Mỗi liên kết giới thiệu của đối tác tuân theo mẫu sau:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Các đối tác cũng có thể tạo các liên kết đến sản phẩm hoặc danh mục cụ thể:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

 tham số `ref` hoạt động trên mọi trang — cookie theo dõi được thiết lập bất kể trang nào được truy cập.

## Phân tích chương trình

Bảng điều khiển chương trình đối tác hiển thị:
- **Tổng số lần nhấp chuột** — Số lần liên kết giới thiệu được nhấp
- **Tổng số đơn hàng** — Các đơn hàng được gán cho các đối tác
- **Tổng số hoa hồng** — Tổng số hoa hồng (đang chờ, được phê duyệt và đã thanh toán)
- **Đối tác đang hoạt động** — Số lượng đối tác được phê duyệt đang tạo ra các liên kết giới thiệu

## Mẹo

- Bắt đầu với **cơ chế hoa hồng dựa trên phần trăm** (5–15%) — nó mở rộng tự nhiên với giá trị đơn hàng và dễ cho các đối tác hiểu.
- Thiết lập **thời gian lưu trữ cookie 30 ngày** làm cơ sở — điều này cho phép khách hàng có thời gian quay lại và hoàn tất đơn hàng trong khi vẫn ghi nhận giao dịch cho đối tác.
- Kích hoạt **phê duyệt tự động** cho các chương trình công khai để giảm bớt rào cản, hoặc sử dụng phê duyệt thủ công cho các chương trình chỉ mời với mục đích kiểm tra từng đối tác.
- Thiết lập **mức thanh toán tối thiểu** hợp lý (ví dụ: $25–$50) để tránh xử lý nhiều giao dịch nhỏ.
- Tùy chỉnh **cổng đối tác** để phù hợp với thương hiệu của bạn — các đối tác sẽ có nhiều khả năng quảng bá cửa hàng của bạn hơn khi trải nghiệm cảm thấy chuyên nghiệp.
- Theo dõi hoa hồng định kỳ để phát hiện **các mô hình gian lận** như tự giới thiệu, tỷ lệ hoàn trả bất thường hoặc khối lượng nhấp chuột đáng ngờ.