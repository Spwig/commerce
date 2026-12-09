---
title: Quản lý đơn hàng
---

Hướng dẫn này bao gồm tất cả những gì bạn cần để quản lý đơn hàng của khách hàng — từ xem xét các đơn hàng mới đến xử lý vận chuyển và xử lý hoàn tiền.

## Danh sách đơn hàng

Điều hướng đến **Orders > All Orders** trong thanh bên để xem tất cả các đơn hàng. Danh sách hiển thị số đơn hàng, trạng thái, khách hàng, tổng tiền và ngày của từng đơn hàng.

![Danh sách đơn hàng](/static/core/admin/img/help/manage-orders/order-list.webp)

Sử dụng các bộ lọc ở trên để thu hẹp phạm vi đơn hàng theo trạng thái, khoảng thời gian hoặc tìm kiếm theo số đơn hàng hoặc tên khách hàng.

## Chi tiết đơn hàng

Nhấp vào bất kỳ đơn hàng nào để mở trang chi tiết của nó. Tại đây, bạn sẽ tìm thấy mọi thông tin về đơn hàng được tổ chức thành các phần rõ ràng.

![Chi tiết đơn hàng](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Thông tin đơn hàng

Phần trên cùng hiển thị:

- **Số đơn hàng** — Định danh duy nhất cho đơn hàng này
- **Trạng thái** — Trạng thái hiện tại của đơn hàng (Chờ xử lý, Đang xử lý, Đã vận chuyển, Đã giao, Đã hủy, Đã hoàn tiền)
- **Thanh toán** — Trạng thái thanh toán (Chưa thanh toán, Thanh toán một phần, Đã thanh toán, Đã hoàn tiền, Hoàn tiền một phần, Thất bại, Chờ xử lý)
- **Nguồn** — Cách khách hàng tiếp cận: Trực tiếp, Giới thiệu, Email, Mạng xã hội, Chương trình khách hàng thân thiết, Tìm kiếm tự nhiên, Chiến dịch UTM
- **Kiểm thử** — Nhãn TEST xuất hiện trên các đơn hàng được đặt thông qua tài khoản thanh toán sandbox/kiểm thử
- **Khách hàng** — Tên và email của khách hàng đã đặt đơn
- **Ngày tạo** — Thời điểm đơn hàng được đặt

### Các mặt hàng trong đơn

Phần mặt hàng liệt kê tất cả những gì khách hàng đã đặt:

- Tên sản phẩm và SKU
- Số lượng đã đặt
- Đơn giá và tổng tiền của dòng
- Các khoản giảm giá đã áp dụng

### Chi tiết thanh toán

Hiển thị phương thức thanh toán được sử dụng, ID giao dịch và trạng thái thanh toán. Đối với các đơn hàng đang chờ thanh toán, bạn có thể theo dõi trạng thái cổng thanh toán tại đây.

#### Các đơn hàng thanh toán một phần

Một đơn hàng được coi là **Thanh toán một phần** khi một khoản thanh toán đã đến nhưng không bao phủ toàn bộ tổng tiền. Điều này thường có nghĩa là thẻ quà tặng hoặc tín dụng cửa hàng được tính vào đơn hàng không còn khả dụng cho đơn hàng đó, ví dụ như vì khách hàng đã thay đổi giỏ hàng và sử dụng nó cho một đơn hàng mới hơn. **Số tiền đã thanh toán** hiển thị số tiền bạn đã nhận được.

Chưa vận chuyển đơn hàng. Mở ghi chú của nó để xem còn bao nhiêu tiền chưa thanh toán, sau đó thực hiện một trong các bước sau:

- **Thu phần còn lại** — Sắp xếp số tiền còn thiếu với khách hàng. Khi bạn có được số tiền đó, nhấp vào **Đánh dấu là Đã thanh toán** và ghi lại cách thức thanh toán.
- **Hoàn tiền** — Hoàn tiền trong ứng dụng Spwig Merchant.

Bạn sẽ tìm thấy những đơn hàng này dưới mục **Chờ thanh toán** ở đầu danh sách đơn hàng.

#### Ghi chú về các khoản thanh toán bất thường

Spwig thêm một ghi chú riêng tư vào đơn hàng khi một khoản thanh toán cần sự chú ý của bạn. Khách hàng không thể nhìn thấy những ghi chú này. Bạn sẽ nhận được một ghi chú khi:

- một đơn hàng chỉ được thanh toán một phần
- một khoản thanh toán đến cho một đơn hàng đã bị hủy
- một khoản thanh toán đến cho một đơn hàng mà khách hàng đã thay thế bằng một đơn hàng mới hơn
- một khoản thanh toán thứ hai đến cho một đơn hàng đã được thanh toán. Hãy hoàn khoản này trong bảng điều khiển của nhà cung cấp thanh toán của bạn, vì nó không phải là một phần của các khoản thanh toán của đơn hàng trong Spwig.

### Địa chỉ giao hàng

Địa chỉ giao hàng của khách hàng. Nếu địa chỉ thanh toán khác, cả hai địa chỉ sẽ được hiển thị.

Phương thức vận chuyển mà khách hàng đã chọn, chẳng hạn như giao hàng nhanh hoặc tự nhận tại địa phương, được hiển thị bên cạnh chi phí vận chuyển trong tổng tiền đơn hàng. Các đơn hàng được đặt trước Spwig 1.9.1 sẽ không hiển thị thông tin này.

## Vòng đời đơn hàng

Các đơn hàng thường chuyển qua các trạng thái sau:

1. **Chờ xử lý** — Đơn hàng mới nhận, chờ xác nhận thanh toán
2. **Đang xử lý** — Thanh toán đã được xác nhận, đang chuẩn bị vận chuyển
3. **Đã vận chuyển** — Đơn hàng đã được gửi đi kèm thông tin theo dõi
4. **Đã giao** — Khách hàng đã nhận được đơn hàng
5. **Đã hủy** — Đơn hàng bị hủy trước khi thực hiện
6. **Đã hoàn tiền** — Đơn hàng đã được hoàn tiền

## Xử lý đơn hàng

### 1. Xem xét đơn hàng

Kiểm tra rằng:

- Các mặt hàng và số lượng là chính xác
- Địa chỉ giao hàng đầy đủ
- Đã nhận được thanh toán
- Các ghi chú của khách hàng đã được giải quyết

### 2. Tạo lô hàng

Để vận chuyển đơn hàng:

1.

Nhấp vào **Tạo lô hàng** trên trang chi tiết đơn hàng
2.

Chọn các mặt hàng cần bao gồm (đối với các lô hàng một phần, chỉ chọn một số mặt hàng)
3.

Chọn nhà vận chuyển và dịch vụ giao hàng
4.

Nhập số theo dõi
5.

Nhấp **Lưu đơn hàng**

Trạng thái đơn hàng sẽ tự động được cập nhật thành **Đã giao hàng** và khách hàng sẽ nhận được email thông báo giao hàng kèm theo thông tin theo dõi.

### 3. Đánh dấu là đã giao

Khi khách hàng xác nhận đã nhận hàng hoặc thông tin theo dõi cho thấy đã giao, hãy cập nhật trạng thái thành **Đã giao**.

## Các hành động cho đơn hàng

### Thêm ghi chú

Thêm ghi chú nội bộ hoặc thông báo cho khách hàng:

1. Cuộn xuống phần **Ghi chú** trên trang chi tiết đơn hàng
2. Nhập thông điệp của bạn
3. Chọn xem đây có phải là ghi chú nội bộ (chỉ nhân viên) hay là thông báo cho khách hàng
4. Nhấp **Thêm ghi chú**

Những ghi chú dành cho khách hàng sẽ kích hoạt email thông báo.

### Xử lý hoàn tiền

Bạn có thể hoàn tiền đơn hàng ở ba nơi:

- **Trong ứng dụng Người bán Spwig** — Mở đơn hàng và hoàn tất toàn bộ hoặc một khoản nhất định. Số tiền sẽ được hoàn lại theo cách đã thanh toán: đầu tiên là thẻ quà tặng và tín dụng cửa hàng, sau đó là thẻ hoặc nhà cung cấp thanh toán.
- **Tại quầy thanh toán** — Hoàn tất toàn bộ đơn hàng hoặc các mặt hàng riêng lẻ. Nhân viên thu ngân có thể đưa tiền mặt, hoặc gửi lại số tiền về thẻ, thẻ quà tặng hoặc nhà cung cấp thanh toán mà nó đến từ.
- **Trong bảng điều khiển** — Vào **Đơn hàng > Hoàn tiền**. Sử dụng đây để hoàn tất các khoản hoàn tiền, và ghi nhận các khoản bạn đã thanh toán riêng.

Spwig tính tất cả các khoản hoàn tiền này cùng nhau, vì vậy bạn không thể hoàn tiền nhiều hơn số tiền mà khách hàng đã thanh toán. Khách hàng sẽ nhận được email cho mỗi khoản hoàn tiền. Nếu bạn hoàn tiền toàn bộ đơn hàng trước khi giao hàng, trạng thái của nó sẽ thay đổi thành **Đã hoàn tiền** và các mặt hàng của nó có thể được bán lại.

Hoàn tiền thanh toán trực tuyến trong Spwig, không phải trong bảng điều khiển nhà cung cấp thanh toán của bạn. Spwig không nhận biết các khoản hoàn tiền bạn thực hiện ở đó.

#### Ghi nhận khoản hoàn tiền bạn đã thanh toán riêng

Hãy thực hiện điều này nếu bạn đã hoàn tiền cho khách hàng bên ngoài Spwig, ví dụ như qua chuyển khoản ngân hàng hoặc máy đọc thẻ riêng:

1. Vào **Đơn hàng > Hoàn tiền** và nhấp **Thêm khoản hoàn tiền**
2. Chọn đơn hàng, lý do và số tiền
3. Thiết lập trạng thái thành **Hoàn tất**
4. Lưu lại

#### Nếu nhà cung cấp thanh toán không phản hồi

Đôi khi không rõ liệu nhà cung cấp có hoàn tiền hay không, ví dụ như do kết nối bị gián đoạn. Khi đó, khoản hoàn tiền sẽ ở trạng thái **Đang xử lý**, và Spwig sẽ hướng dẫn bạn cách thực hiện:

- **Hoàn tiền cùng số tiền lần nữa.** Spwig sẽ hoàn tất cùng một khoản hoàn tiền, và khách hàng sẽ không bị thanh toán hai lần. Điều này hoạt động trong 20 giờ với hầu hết các nhà cung cấp.
- **Hoặc kiểm tra trong bảng điều khiển của nhà cung cấp.** Sau đó, đến **Đơn hàng > Hoàn tiền**, chọn khoản hoàn tiền, và chọn hành động cho biết nhà cung cấp có hoàn tiền hay không.

Trong khi chờ đợi, bạn không thể thực hiện một khoản hoàn tiền khác cho đơn hàng này.

### Hủy đơn hàng

Để hủy:

1. Nhấp **Hủy đơn hàng**
2. Chọn lý do hủy
3. Chọn xem bạn có muốn tái nhập hàng hóa hay không
4. Xác nhận

Khách hàng sẽ được thông báo tự động và một khoản hoàn tiền sẽ được khởi tạo nếu đã nhận thanh toán.

Các mặt hàng mà bạn chưa giao có thể được bán lại ngay lập tức. Nếu bạn hủy nhầm, hãy đặt lại đơn hàng thành **Đang chờ** hoặc **Đang xử lý**, và Spwig sẽ giữ lại các mặt hàng của nó. Nếu lúc đó số lượng còn lại quá ít, đơn hàng sẽ có ghi chú riêng.

Nếu đơn hàng chưa được thanh toán, Spwig cũng hủy thanh toán với nhà cung cấp thanh toán của bạn, vì vậy khách hàng không thể thanh toán cho nó nữa. Các mặt hàng sẽ được nhập lại kho, và thẻ quà tặng có thể được sử dụng lại. Mã giảm giá có thể được sử dụng lại một khi nhà cung cấp đã xác nhận rằng thanh toán đã bị hủy. Nếu thanh toán đến ngay trước khi bạn hủy, Spwig sẽ thông báo và giữ đơn hàng.

### Các đơn hàng không bao giờ được thanh toán

Một số khách hàng bắt đầu thanh toán trực tuyến và không hoàn tất. Spwig hủy các đơn hàng này khoảng 24 giờ sau khi bắt đầu thanh toán, để các mặt hàng và mã giảm giá được tự do lại. Điều này chỉ xảy ra khi nhà cung cấp thanh toán xác nhận rằng đơn hàng không thể thanh toán được nữa. Các đơn hàng đang chờ tiền mặt hoặc chuyển khoản ngân hàng sẽ không bao giờ bị hủy tự động.

## Các hành động khối

Từ danh sách đơn hàng, bạn có thể chọn nhiều đơn hàng và áp dụng các hành động khối:


- **Đánh dấu là Đang xử lý / Đã gửi / Đã giao / Đã hủy** — Chuyển các đơn hàng sang trạng thái được chọn cùng lúc
- **Đánh dấu là Đã thanh toán / Chưa thanh toán / Chờ thanh toán** — Cập nhật trạng thái thanh toán cho nhiều đơn hàng cùng lúc
- **Tạo phiếu đóng gói** — Tạo phiếu đóng gói có thể in cho các đơn hàng được chọn
- **Tạo hóa đơn thương mại** — Tạo hóa đơn thương mại (hữu ích cho các lô hàng quốc tế)
- **Tạo biểu mẫu hải quan** — Tạo biểu mẫu khai báo hải quan cho các đơn hàng xuyên biên giới
- **Tạo giấy phép** — Kích hoạt thủ công việc tạo khóa giấy phép cho các sản phẩm kỹ thuật số

## Tài liệu vận chuyển

Sau khi một lô hàng được tạo cho một đơn hàng, các tài liệu vận chuyển sẽ khả dụng trong phần **Tài liệu** trên trang chi tiết đơn hàng:

- **Phiếu đóng gói** — Danh sách có thể in các mặt hàng trong lô hàng
- **Hóa đơn thương mại** — Bắt buộc cho các đơn hàng quốc tế
- **Biểu mẫu hải quan** — Khai báo hải quan cho các lô hàng xuyên biên giới

Các tài liệu có thể được tải xuống dưới dạng PDF từ trang chi tiết đơn hàng, hoặc được tạo hàng loạt từ danh sách đơn hàng.

## Thông báo đơn hàng

Khách hàng tự động nhận được email ở các giai đoạn chính:

- **Xác nhận đơn hàng** — Ngay sau khi đặt hàng
- **Đã nhận thanh toán** — Khi thanh toán được xác nhận
- **Thông báo vận chuyển** — Khi một lô hàng được tạo (bao gồm liên kết theo dõi)
- **Xác nhận giao hàng** — Khi được đánh dấu là đã giao

Cấu hình mẫu email trong **Cài đặt > Cấu hình Email**.

## Mẹo

- Xử lý đơn hàng hàng ngày để duy trì thời gian giao hàng nhanh.
- Sử dụng bộ lọc trạng thái để tập trung vào các đơn hàng cần chú ý (Chờ xử lý và Đang xử lý).
- Thêm ghi chú nội bộ để theo dõi bất kỳ yêu cầu xử lý đặc biệt nào.
- Đối với các thời kỳ có khối lượng lớn, sử dụng các thao tác hàng loạt để cập nhật nhiều đơn hàng cùng lúc.
- Thiết lập các quy tắc vận chuyển để tự động hóa việc chọn nhà vận chuyển dựa trên trọng lượng đơn hàng và điểm đến.