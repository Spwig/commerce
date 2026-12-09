---
title: Tạo chương trình liên kết
---

Các chương trình liên kết xác định cách đối tác của bạn kiếm hoa hồng khi họ giới thiệu khách hàng đến cửa hàng của bạn. Mỗi chương trình có cấu trúc hoa hồng, quy tắc theo dõi và ngưỡng thanh toán riêng. Bạn có thể tạo nhiều chương trình để phục vụ các phân khúc đối tác liên kết khác nhau — chẳng hạn như người có ảnh hưởng, nhà sáng tạo nội dung, hoặc đối tác giới thiệu số lượng lớn.

![Danh sách chương trình](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Thành phần của chương trình

Mỗi chương trình liên kết bao gồm:

- **Tên và Mô tả** — Xác định chương trình và giải thích cho các đối tác liên kết
- **Cấu trúc hoa hồng** — Số tiền đối tác kiếm được cho mỗi giao dịch (tỷ lệ phần trăm hoặc số tiền cố định)
- **Thời hạn Cookie** — Thời gian theo dõi giới thiệu kéo dài sau một lần nhấp (1-365 ngày)
- **Tự động phê duyệt** — Các đối tác mới có tham gia tự động hay cần xem xét thủ công
- **Ngưỡng thanh toán tối thiểu** — Số tiền đối tác phải kiếm được trước khi yêu cầu thanh toán
- **Trạng thái** — Đang hoạt động, tạm dừng hoặc đã lưu trữ

## Các loại hoa hồng

Chọn một trong hai mô hình hoa hồng khi tạo chương trình của bạn:

| Loại | Cách hoạt động | Khi nào nên dùng | Ví dụ tính toán |
|------|-------------|-------------|---------------------|
| **Tỷ lệ phần trăm** | Đối tác kiếm được một tỷ lệ phần trăm của số tiền khách hàng đã trả cho hàng hóa, sau tất cả các khoản giảm giá | Phần thưởng có thể mở rộng, tăng theo giá trị đơn hàng | 10% của đơn hàng $150 = hoa hồng $15 |
| **Số tiền cố định** | Đối tác kiếm được một số tiền cố định cho mỗi giao dịch | Chi phí có thể dự đoán; phù hợp nhất cho sản phẩm có doanh số cao, biên lợi nhuận thấp | $25 cho mỗi giao dịch bất kể giá trị đơn hàng |

**Hoa hồng theo tỷ lệ phần trăm** mở rộng một cách tự nhiên — đối tác kiếm được nhiều hơn khi họ giới thiệu khách hàng có giá trị cao. Điều này đồng bộ hóa động lực của họ với động lực của bạn và là mô hình phổ biến nhất (thường là 5–15%).

Tỷ lệ phần trăm được tính trên giá trị bán hàng, không phải trên giá bán lẻ: sau giá bán, giá thành viên và phiếu giảm giá, và không bao gồm phí vận chuyển, thuế và thẻ quà tặng trong đơn hàng. Ví dụ, một khách hàng mua hàng trị giá $150 với phiếu giảm giá 50%. Hoa hồng 10% lúc đó là $7.50. Thanh toán bằng thẻ quà tặng hoặc tín dụng cửa hàng không làm thay đổi hoa hồng.

**Hoa hồng cố định** hoạt động tốt cho các dịch vụ, đăng ký, hoặc chương trình giới thiệu số lượng lớn nơi bạn muốn chi phí cho mỗi giao dịch có thể dự đoán. Chúng dễ hiểu và lập ngân sách, nhưng có thể bồi thường không đủ cho các đối tác mang lại các đơn hàng lớn.

## Tạo một chương trình

Điều hướng đến **Marketing > Affiliate Programs** và nhấp vào **+ Add Program**.

### Thiết lập từng bước

1. **Tên chương trình**
   Nhập một tên mô tả hiển thị cho các đối tác (ví dụ: "Partner Program" hoặc "Influencer Tier").

2. **Slug**
   Một định danh thân thiện với URL được tạo tự động từ tên. Được sử dụng trong các URL và tham chiếu nội bộ. Bạn có thể tùy chỉnh nó nếu cần.

3. **Mô tả**
   Văn bản tùy chọn giải thích các lợi ích và điều khoản của chương trình. Các đối tác sẽ thấy điều này khi xem xét các chương trình họ có thể tham gia.

4. **Loại hoa hồng**
   Chọn **Percentage** hoặc **Fixed Amount**.

5. **Giá trị hoa hồng**
   - Đối với tỷ lệ phần trăm: Nhập một giá trị từ 0 đến 100 (ví dụ: `10` cho 10%)
   - Đối với số tiền cố định: Nhập số tiền đô la cho mỗi giao dịch (ví dụ: `25.00` cho $25)

6. **Số ngày thời hạn Cookie**
   Số ngày mà cookie theo dõi có hiệu lực (1–365). Xem phần bên dưới để có hướng dẫn.

7. **Tự động phê duyệt đối tác**
   - **Đã chọn** — Các đối tác mới tham gia tự động
   - **Chưa chọn** — Bạn xem xét và phê duyệt thủ công mỗi đơn đăng ký

8. **Thanh toán tối thiểu**
   Số dư tối thiểu mà một đối tác phải tích lũy trước khi yêu cầu thanh toán (ví dụ: `50.00` cho $50).

9. **Trạng thái**
   Đặt thành **Active** để chấp nhận các đối tác mới và theo dõi các giới thiệu.

10. **Lưu** chương trình.

## Giải thích về thời hạn Cookie

Thời hạn cookie xác định thời gian Spwig ghi nhớ rằng một khách hàng đã nhấp vào liên kết giới thiệu của một đối tác.

### Cách hoạt động

1.

Một khách hàng nhấp vào liên kết của đối tác
2.

Spwig đặt một cookie theo dõi trong trình duyệt của khách hàng
3.

Nếu khách hàng hoàn tất mua hàng **trong thời hạn cookie**, đơn hàng sẽ được quy cho đối tác
4.


Nếu cookie hết hạn trước khi mua hàng, đại lý không nhận được hoa hồng

### Chọn khoảng thời gian

| Khoảng thời gian | Trường hợp sử dụng | Tình huống thông thường |
|----------|----------|------------------|
| **1–7 ngày** | Mua sắm theo cảm hứng, chương trình giảm giá nhanh | Hàng tiêu dùng nhanh, các chương trình giảm giá có thời hạn |
| **30 ngày** | Thương mại điện tử tiêu chuẩn | Bán lẻ trực tuyến tổng quát, khuyến nghị mặc định |
| **60–90 ngày** | Mua sắm có suy nghĩ kỹ lưỡng | Hàng hóa có giá trị cao, doanh nghiệp, dịch vụ |
| **180+ ngày** | Chu kỳ bán hàng dài | Phần mềm doanh nghiệp, đăng ký, hàng cao cấp |

**Mức chuẩn ngành là 30 ngày**. Mức này cân bằng giữa việc ghi nhận công bằng cho các đại lý và giới hạn theo dõi thực tế. Thời gian sống ngắn hơn có lợi cho khách hàng chuyển đổi nhanh; thời gian sống dài hơn giúp khách hàng có thời gian nghiên cứu và quay lại để hoàn tất giao dịch của họ.

### Ghi chú kỹ thuật

Thời gian sống của cookie chỉ ảnh hưởng đến **việc ghi nhận**. Các khoản hoa hồng được phê duyệt vẫn có hiệu lực mãi mãi — thời gian sống của cookie chỉ xác định xem một đơn hàng có được ghi nhận cho đại lý hay không.

## Cài đặt Tự động Duyệt

Cài đặt tự động duyệt kiểm soát việc các ứng dụng đại lý mới có cần được xem xét thủ công hay không hay không.

### Khi nào bật Tự động duyệt

- **Chương trình công khai** — Bạn muốn mở rộng cơ sở đại lý nhanh chóng mà không có rào cản
- **Sản phẩm ít rủi ro** — Rủi ro gian lận hoặc thương hiệu là rất nhỏ
- **Chương trình có khối lượng lớn** — Bạn kỳ vọng có nhiều ứng dụng và không thể xem xét từng cái một

### Khi nào yêu cầu Xem xét thủ công

- **Chương trình chỉ chấp nhận theo lời mời** — Bạn chỉ chấp nhận các đối tác đã được kiểm tra kỹ
- **Chương trình cao cấp** — Tỷ lệ hoa hồng cao hoặc các lợi ích độc quyền
- **Sản phẩm nhạy cảm với thương hiệu** — Bạn cần đảm bảo các đại lý tuân thủ các giá trị thương hiệu của bạn
- **Phòng chống gian lận** — Bạn muốn kiểm tra các tài khoản đáng ngờ

### Xem xét bảo mật

Việc xem xét thủ công các đại lý giúp ngăn chặn:
- Các kế hoạch tự giới thiệu (các đại lý tạo tài khoản giả để nhận hoa hồng)
- Vi phạm bản quyền (các đại lý đấu giá từ khóa thương hiệu của bạn trong tìm kiếm trả phí)
- Không phù hợp với thương hiệu (các đại lý quảng bá sản phẩm của bạn trong các bối cảnh không phù hợp)

Đối với hầu hết các cửa hàng, việc bắt đầu với **việc phê duyệt thủ công** an toàn hơn. Bạn có thể bật tự động duyệt sau này một khi đã thiết lập được các mô hình tin cậy.

## Ngưỡng Thanh toán Tối thiểu

Ngưỡng thanh toán tối thiểu ngăn việc phát sinh chi phí hành chính do xử lý nhiều khoản thanh toán nhỏ.

### Tại sao lại đặt ngưỡng tối thiểu

- **Giảm phí giao dịch** — Người xử lý thanh toán tính phí theo giao dịch, do đó việc gộp các khoản thanh toán sẽ tiết kiệm được tiền
- **Đơn giản hóa kế toán** — Ít sự kiện thanh toán hơn có nghĩa là công việc đối chiếu ít hơn
- **Mức chuẩn ngành** — Hầu hết các chương trình đại lý đều có ngưỡng tối thiểu ($25–$100)

### Ngưỡng Thường thấy

| Ngưỡng | Trường hợp sử dụng |
|-----------|----------|
| **$25–$50** | Chương trình có khối lượng lớn mà các đại lý đạt ngưỡng tối thiểu nhanh chóng |
| **$50–$100** | Ngưỡng tiêu chuẩn cho hầu hết các chương trình |
| **$100–$200** | Chương trình cao cấp hoặc thanh toán quốc tế với phí xử lý cao |

### Cân bằng Sự hài lòng của Đại lý

Việc đặt ngưỡng **quá cao** làm các đại lý thất vọng vì họ có thể phải đợi hàng tháng để nhận khoản thanh toán đầu tiên. Việc đặt ngưỡng **quá thấp** tạo ra gánh nặng hành chính và làm giảm lợi nhuận của bạn do phí giao dịch.

**Lời khuyên:** Bắt đầu ở mức $50. Đây là mức đủ thấp để các đại lý tích cực đạt được trong vài giao dịch đầu tiên của họ, nhưng đủ cao để gộp các khoản thanh toán một cách hiệu quả.

### Không có giới hạn tối đa

Không có giới hạn số dư tối đa — các đại lý có thể tích lũy doanh thu mãi mãi trước khi yêu cầu thanh toán. Một số đại lý ưa thích gộp các yêu cầu của họ theo quý hoặc hàng năm để lập kế hoạch thuế.

## Quản lý Trạng thái Chương trình

Chương trình có thể ở một trong ba trạng thái:

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

| Trạng thái | Mô tả | Hành vi |
|--------|-------------|----------|
| **Đang hoạt động** | Chương trình đang chạy | Chấp nhận đại lý mới, theo dõi giới thiệu, tính hoa hồng |
| **Tạm dừng** | Bị vô hiệu hóa tạm thời | Đại lý hiện tại vẫn tồn tại nhưng không có đăng ký mới; cookie giới thiệu hiện tại vẫn hoạt động |
| **Lưu trữ** | Đã đóng cửa mãi mãi | Không có đại lý mới, không theo dõi giới thiệu mới; dữ liệu lịch sử được giữ nguyên để báo cáo |

### Khi nào nên tạm dừng chương trình

- Bạn đang sửa đổi tỷ lệ hoa hồng hoặc điều khoản
- Bạn đã hết ngân sách cho khoản thanh toán hoa hồng cho quý này
- Bạn đang kiểm tra cấu trúc chương trình mới và muốn ngăn không cho đại lý mới tham gia chương trình cũ

Chương trình tạm dừng vẫn giữ nguyên cookie theo dõi hiện tại và hoa hồng đang chờ — bạn chỉ ngăn không cho đại lý mới tham gia.

### Khi nào nên lưu trữ chương trình

- Bạn đã thay thế chương trình bằng cấu trúc mới
- Chương trình có thời hạn (ví dụ: chiến dịch mùa vụ)
- Bạn đang kết hợp nhiều chương trình thành một

Chương trình đã lưu trữ vẫn tồn tại trong cơ sở dữ liệu để báo cáo lịch sử nhưng bị xóa khỏi các chế độ quản lý hoạt động.

## Ví dụ chương trình

### Ví dụ 1: Chương trình Người nổi tiếng (Tỷ lệ phần trăm)

| Trường | Giá trị |
|-------|-------|
| Tên | Chương trình Người nổi tiếng |
| Loại hoa hồng | Tỷ lệ phần trăm |
| Giá trị hoa hồng | 10 |
| Thời gian lưu cookie (ngày) | 30 |
| Duyệt tự động | Không được chọn (xét duyệt thủ công) |
| Mức thanh toán tối thiểu | 50.00 |
| Trạng thái | Đang hoạt động |

**Trường hợp sử dụng:** Tuyển dụng các nhà sáng tạo nội dung và người nổi tiếng mạng xã hội. Hoa hồng 10% thay đổi theo giá trị đơn hàng, thưởng cho các đại lý thu hút khách hàng chi tiêu nhiều. Xét duyệt thủ công đảm bảo bạn kiểm tra kỹ đầu vào của mỗi người nổi tiếng và sự phù hợp với thương hiệu của họ.

### Ví dụ 2: Chương trình Giới thiệu Số lượng lớn (Cố định)

| Trường | Giá trị |
|-------|-------|
| Tên | Chương trình Đối tác Giới thiệu |
| Loại hoa hồng | Số tiền cố định |
| Giá trị hoa hồng | 25.00 |
| Thời gian lưu cookie (ngày) | 7 |
| Duyệt tự động | Được chọn |
| Mức thanh toán tối thiểu | 100.00 |
| Trạng thái | Đang hoạt động |

**Trường hợp sử dụng:** Hợp tác với các trang web giảm giá, tổng hợp phiếu giảm giá và mạng giới thiệu có lượng truy cập lớn. Hoa hồng cố định 25 USD giữ cho chi phí dự đoán được, và thời gian lưu cookie ngắn (7 ngày) nhắm đến những người dùng chuyển đổi nhanh. Tự động duyệt vì các đối tác này thường tự phục vụ.

### Ví dụ 3: Đối tác Cao cấp (Tỷ lệ phần trăm cao)

| Trường | Giá trị |
|-------|-------|
| Tên | Cấp bậc Đối tác Cao cấp |
| Loại hoa hồng | Tỷ lệ phần trăm |
| Giá trị hoa hồng | 15 |
| Thời gian lưu cookie (ngày) | 90 |
| Duyệt tự động | Không được chọn |
| Mức thanh toán tối thiểu | 200.00 |
| Trạng thái | Đang hoạt động |

**Trường hợp sử dụng:** Chương trình đặc biệt dành cho các đại lý có hiệu suất cao hoặc đối tác chiến lược. Hoa hồng cao hơn (15%) thưởng cho lưu lượng truy cập chất lượng của họ, và thời gian lưu cookie 90 ngày phù hợp với chu kỳ xem xét dài hơn. Chỉ có xét duyệt thủ công — đây là cấp bậc chỉ dành cho người được mời.

## Lời khuyên

- Bắt đầu với **tỷ lệ hoa hồng** (5–15%) cho hầu hết các chương trình — dễ giải thích cho đại lý và tự động mở rộng theo giá trị đơn hàng.
- Sử dụng **thời gian lưu cookie 30 ngày** như một cơ sở — đây là tiêu chuẩn ngành và cân bằng giữa ghi nhận công bằng và giới hạn theo dõi thực tế.
- Bật **xét duyệt thủ công** ban đầu để kiểm tra đại lý, sau đó chuyển sang xét duyệt tự động khi bạn đã thiết lập các mô hình tin cậy và kiểm soát gian lận.
- Đặt **mức thanh toán tối thiểu** ở $50–$100 để cân bằng giữa sự hài lòng của đại lý (không quá cao để đạt được) và hiệu quả hành chính (không có quá nhiều khoản thanh toán nhỏ).
- Tạo **các chương trình riêng biệt** cho các nhóm đại lý khác nhau (người nổi tiếng, trang web nội dung, tổng hợp phiếu giảm giá) để bạn có thể theo dõi hiệu suất và điều chỉnh hoa hồng độc lập.
- Theo dõi **bảng điều khiển phân tích** thường xuyên để phát hiện các đại lý có hiệu suất cao và điều chỉnh tỷ lệ hoa hồng để giữ chân các đối tác hàng đầu.