---
title: Kho hàng và Kho lưu trữ
---

Hệ thống kho cho phép bạn quản lý hàng tồn kho ở nhiều địa điểm khác nhau, thiết lập thứ tự thực hiện đơn hàng, và theo dõi mức hàng tồn kho theo thời gian thực. Truy cập **Sản phẩm > Kho** trong thanh điều hướng quản trị để quản lý các địa điểm kho của bạn.

![Danh sách kho](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Kho

### Danh sách kho

Trang kho hiển thị tất cả các địa điểm hàng hóa của bạn dưới dạng thẻ với:

- **Tên và mã** — Mã nhận diện kho (ví dụ: "Kho chính", mã "CHINH-WH")
- **Vùng bán hàng** — Phân vùng địa lý
- **Biểu tượng trạng thái** — Đang hoạt động/dừng hoạt động, cửa hàng bán lẻ
- **Thống kê** — Số sản phẩm tồn kho, thứ tự thực hiện, tỷ lệ hàng tồn kho dự phòng
- **Vị trí** — Thành phố và quốc gia
- **Cập nhật lần cuối** — Thời điểm mức hàng tồn kho được thay đổi gần nhất

### Tạo kho

1. Nhấn **+ Thêm Kho**
2. Điền thông tin **Cơ bản**:
   - **Tên** — Nhãn mô tả (ví dụ: "Kho Đông Hoa Kỳ")
   - **Mã** — Mã định danh ngắn duy nhất (ví dụ: "ĐÔNG-HOA") — phải duy nhất trên toàn bộ các kho
   - **Vùng bán hàng** — Gán cho một khu vực địa lý để phân luồng thực hiện đơn hàng
   - **Đang hoạt động** — Kích hoạt để bao gồm trong quá trình thực hiện đơn hàng
3. Điền phần **Địa chỉ** với địa chỉ đầy đủ của kho
4. Cấu hình **Cài đặt Thực hiện**:
   - **Mức độ ưu tiên** — Số lớn hơn = mức ưu tiên cao hơn cho việc thực hiện đơn hàng
   - **Tỷ lệ hàng tồn kho dự phòng** — Phần trăm hàng tồn kho được giữ lại làm hàng dự phòng (0–100)
   - **Vị trí giao hàng** — Liên kết tùy chọn đến địa điểm lấy hàng nếu kho này hỗ trợ khách hàng lấy hàng trực tiếp
5. Cấu hình **Hiển thị cho Người dùng** (tùy chọn):
   - **Tên hiển thị** — Nhãn cho người dùng (ví dụ: "Giao từ Úc"). Để trống để sử dụng tên kho.
   - **Hiển thị trên Trang chủ** — Hiển thị nguồn hàng của kho này cho người dùng trên trang sản phẩm
6. Cấu hình **POS / Cửa hàng Bán lẻ** (tùy chọn):
   - **Cửa hàng Bán lẻ** — Kiểm tra nếu kho này đồng thời là cửa hàng vật lý có máy POS
   - **Tên hiển thị POS** — Tên ngắn được hiển thị trong giao diện POS
   - **Nhóm Cửa hàng** — Gán vào nhóm cửa hàng POS để kế thừa cài đặt
7. Thêm **Thông tin Liên hệ** nếu cần (tên, email, số điện thoại)
8. Nhấn **Lưu**

### Mức độ Ưu tiên Thực hiện

Khi có đơn hàng đến, hệ thống chọn kho phù hợp nhất dựa trên:

1. **Giá trị ưu tiên** — Kho có mức ưu tiên cao hơn sẽ được ưa tiên
2. **Sự sẵn có của hàng hóa** — Phải có đủ hàng tồn kho
3. **Phù hợp khu vực** — Kho ở khu vực khách hàng được ưa tiên

Ví dụ, nếu bạn có kho Hoa Kỳ (ưu tiên 100) và kho châu Âu (ưu tiên 60), đơn hàng Hoa Kỳ sẽ được thực hiện từ kho Hoa Kỳ trước.

### Tỷ lệ Hàng tồn kho Dự phòng

Hàng tồn kho dự phòng giữ lại một phần hàng hóa không được bán trực tuyến. Điều này hữu ích cho:

- Cửa hàng bán lẻ vật lý cần hàng trưng bày
- Hàng tồn kho an toàn để tránh bán quá số lượng
- Hàng tồn kho được giữ riêng cho đơn hàng bán buôn

Một tỷ lệ 10% trên 100 đơn vị có nghĩa là chỉ có 90 đơn vị được bán trực tuyến.

## Mặt hàng Hàng tồn kho

Mặt hàng hàng tồn kho đại diện cho hàng tồn kho thực tế của một sản phẩm cụ thể tại một kho cụ thể.

### Xem Mức hàng tồn kho

1. Nhấn vào **biểu tượng hàng tồn kho** trên bất kỳ thẻ kho nào để xem các mặt hàng hàng tồn kho của nó
2. Hoặc truy cập tab **Hàng tồn kho** của sản phẩm để xem hàng tồn kho trên toàn bộ các kho

Mỗi mặt hàng hàng tồn kho hiển thị:

- **Tên sản phẩm** và biến thể (nếu có)
- **Số lượng hiện có** — Tổng hàng tồn kho vật lý
- **Đã phân bổ** — Số lượng được giữ lại cho các đơn hàng đang chờ
- **Số lượng có thể bán** — Số lượng hiện có trừ đi đã phân bổ (điều mà có thể bán)

### Cách đơn hàng thay đổi hàng tồn kho của bạn

Spwig giữ cho các con số này phù hợp với trạng thái của từng đơn hàng:

| Điều gì xảy ra | Số lượng hiện có | Đã phân bổ | Số lượng có thể bán |
|---|---|---|---|
| Khách hàng đặt hàng | Không thay đổi | Tăng lên | Giảm xuống |
| Bạn đánh dấu đơn hàng là Đã giao hoặc Đã nhận | Giảm xuống | Giảm xuống | Không thay đổi |
| Bạn hủy đơn hàng trước khi giao | Không thay đổi | Giảm xuống | Tăng lên |
| Bạn đặt lại đơn hàng đã giao về Trạng thái Đang xử lý | Tăng lên | Tăng lên | Không thay đổi |

Nếu bạn hủy đơn hàng sau khi đã giao, hàng hóa sẽ không được tự động đưa trở lại kho.

Hãy tự thêm chúng vào kho khi chúng được trả về và có thể bán lại.

Khi bạn kiểm kê hàng hóa, hãy tính cả hàng hóa của các đơn hàng chưa được giao. Chúng vẫn đang **trên tay**.

### Thêm hàng tồn kho

1. Điều hướng đến **Sản phẩm > Mặt hàng tồn kho** và nhấp vào **+ Thêm mặt hàng tồn kho**, hoặc
2. Mở biểu mẫu chỉnh sửa của một sản phẩm và sử dụng phần **Mặt hàng tồn kho** dạng inline ở phía dưới
3. Chọn **sản phẩm** và **kho** (và tùy chọn một **biến thể** cho các sản phẩm có biến thể)
4. Nhập số lượng **trên tay**
5. Đặt **ngưỡng tồn kho thấp** — ngưỡng này cho từng mặt hàng sẽ kích hoạt cảnh báo tồn kho thấp
6. Lưu

### Chuyển động tồn kho

Mọi thay đổi đối với hàng tồn kho đều được theo dõi như một **chuyển động tồn kho**:

| Loại chuyển động | Mô tả |
|--------------|-------------|
| **Nhập kho** | Hàng tồn kho mới nhận từ nhà cung cấp |
| **Bán hàng** | Hàng tồn kho bị trừ cho một đơn hàng đã hoàn thành |
| **Trả hàng** | Hàng tồn kho được trả lại từ khách hàng |
| **Điều chỉnh** | Chỉnh sửa thủ công (sai lệch trong kiểm đếm) |
| **Chuyển kho** | Di chuyển giữa các kho |
| **Đặt chỗ** | Giữ tạm thời cho một giỏ hàng đang hoạt động |
| **Hư hỏng** | Bị loại bỏ do hư hỏng hoặc mất mát |
| **Kiểm đếm lại** | Được chỉnh sửa để khớp với số lượng kiểm đếm vật lý |

Các chuyển động tồn kho cung cấp một hồ sơ kiểm toán đầy đủ về các thay đổi hàng tồn kho. Ngoài hành động **Điều chỉnh mức tồn kho**, Spwig còn cung cấp các hành động hàng loạt trên danh sách Mặt hàng tồn kho để chuyển, loại bỏ và kiểm đếm lại hàng tồn kho cho nhiều mặt hàng cùng lúc — xem [Hành động tồn kho hàng loạt](/help/stock-bulk-actions).

## Theo dõi hàng tồn kho trên sản phẩm

### Bật theo dõi hàng tồn kho

Trong phần **Hàng tồn kho** của một sản phẩm:

1. Bật **Theo dõi hàng tồn kho** để kích hoạt quản lý hàng tồn kho cho sản phẩm này
2. Đặt **Ngưỡng tồn kho thấp** — kích hoạt cảnh báo trên bảng điều khiển khi hàng tồn kho tại bất kỳ kho nào giảm xuống dưới mức này
3. Cấu hình **Cho phép đặt hàng khi hết hàng** nếu bạn muốn chấp nhận đơn hàng khi hết hàng
4. Tùy chọn đặt một **Hành động khi hết hàng** để ghi đè lên hành vi của toàn bộ trang web hoặc danh mục cho sản phẩm cụ thể này

Sau khi bật theo dõi, quản lý số lượng hàng tồn kho thực tế bằng cách sử dụng phần **Mặt hàng tồn kho** dạng inline ở phía dưới biểu mẫu sản phẩm, hoặc thông qua **Sản phẩm > Mặt hàng tồn kho**.

### Tồn kho đa kho

Khi theo dõi hàng tồn kho được bật, tab Hàng tồn kho hiển thị mức tồn kho trên tất cả các kho trong một bảng tóm tắt:

- Tổng số trên tay trên tất cả các vị trí
- Chi tiết theo từng kho
- Số lượng khả dụng sau khi trừ các đặt chỗ và phân bổ

## Cảnh báo tồn kho thấp

Hệ thống tự động theo dõi mức tồn kho và cảnh báo cho bạn khi:
- Một sản phẩm giảm xuống dưới **ngưỡng tồn kho thấp** của nó
- Một sản phẩm đạt **số lượng khả dụng bằng không**

Các cảnh báo tồn kho thấp xuất hiện trên:
- **Bảng điều khiển Cửa hàng** trong phần Các hành động cần thực hiện
- Danh sách sản phẩm với chỉ báo trực quan

## Mẹo

- Bắt đầu với một kho và thêm nhiều hơn khi doanh nghiệp của bạn phát triển.
- Đặt ưu tiên thực hiện dựa trên tốc độ và chi phí vận chuyển đến từng khu vực.
- Sử dụng bộ đệm hàng tồn kho cho các vị trí bán lẻ để đảm bảo khả năng có sẵn hàng trên sàn.
- Xem xét các chuyển động tồn kho thường xuyên để xác định hao hụt hoặc sai lệch.
- Đặt ngưỡng tồn kho thấp dựa trên thời gian đặt hàng lại của bạn — nếu mất 2 tuần để bổ sung hàng, hãy đặt ngưỡng để bao phủ 2 tuần bán hàng.
- Bật theo dõi hàng tồn kho trước khi đi vào hoạt động để tránh bán quá số lượng có sẵn.