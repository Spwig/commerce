---
title: Cài đặt Cửa hàng
---

Cài đặt Cửa hàng là nơi trung tâm để cấu hình danh tính, địa phương hóa, thương hiệu và các tùy chọn vận hành của cửa hàng bạn. Truy cập **Cài đặt > Cài đặt Cửa hàng** để bắt đầu.

![Tab Cài đặt Cửa hàng](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Tab Tổng quan

Tab **Tổng quan** chứa các cài đặt chính về danh tính của cửa hàng bạn.

### Danh tính Cửa hàng

- **Tên Cửa hàng** — Tên hiển thị được hiển thị trong tiêu đề trang, email và thanh tiêu đề quản trị.
- **Dòng tiêu đề** — Mô tả ngắn về cửa hàng của bạn, được sử dụng trong SEO và chia sẻ trên mạng xã hội.
- **URL Trang web** — Địa chỉ web công khai của cửa hàng. Được sử dụng trong email, tạo sitemap và xây dựng liên kết.
- **URL Cửa hàng Không cần Bàn phím** — Chỉ dành cho các cửa hàng mà khách hàng mua sắm trên một trang web riêng được kết nối thông qua API Spwig. Nhập địa chỉ trang web đó, ví dụ: `https://shop.example.com`. Khi khách hàng yêu cầu đặt lại mật khẩu ở đó, liên kết trong email sẽ mở trang web đó. Để trống nếu khách hàng mua sắm trên cửa hàng Spwig của bạn.

### Thông tin Liên hệ

- **Email Liên hệ** — Nhận thông báo đơn hàng và được hiển thị trong giao tiếp với khách hàng.
- **Số Điện thoại** — Số điện thoại hỗ trợ tùy chọn, được hiển thị trong chân trang và email.

### Địa chỉ Doanh nghiệp

Nhập địa chỉ đầy đủ của bạn (đường, thành phố, tiểu bang, mã bưu điện, quốc gia). Điều này được sử dụng cho:
- Tính toán điểm xuất phát giao hàng
- Tính toán thuế
- Yêu cầu pháp lý và hóa đơn

## Thương hiệu

### Logo

Tải lên logo cửa hàng của bạn (PNG hoặc SVG được khuyến khích, ~200x50px với nền trong suốt). Logo xuất hiện ở:
- Thanh đầu trang cửa hàng
- Mẫu email
- Bảng điều khiển quản trị

### Favicon

Tải lên favicon hình vuông (ICO hoặc PNG, 32x32px). Nó xuất hiện như:
- Biểu tượng tab trình duyệt
- Biểu tượng thư mục
- Biểu tượng màn hình chính điện thoại di động

## Địa phương hóa

### Ngôn ngữ Mặc định

Chọn ngôn ngữ chính cho cửa hàng của bạn từ 10 tùy chọn được hỗ trợ:

| Ngôn ngữ | Mã |
|----------|------|
| Tiếng Anh | en |
| Tiếng Tây Ban Nha | es |
| Tiếng Pháp | fr |
| Tiếng Đức | de |
| Tiếng Bồ Đào Nha | pt |
| Tiếng Nhật | ja |
| Tiếng Trung Quốc đơn giản | zh-hans |
| Tiếng Trung Quốc truyền thống | zh-hant |
| Tiếng Nga | ru |
| Tiếng Ả Rập | ar |

Ngôn ngữ mặc định kiểm soát ngôn ngữ giao diện quản trị và sự thay thế cho nội dung cửa hàng.

### Múi giờ

Chọn múi giờ cho cửa hàng của bạn để đảm bảo thời gian đơn hàng chính xác, khuyến mãi được lên kế hoạch và báo cáo.

### Tiền tệ

- **Tiền tệ Mặc định** — Tiền tệ chính cho giá cả và kế toán.
- **Nhiều Tiền tệ** — Kích hoạt để cho phép khách hàng xem giá theo tiền tệ ưa thích của họ với chuyển đổi tự động bằng tỷ giá hối đoái thời gian thực.

Cấu hình tiền tệ bổ sung trong **Cài đặt > Cài đặt Cửa hàng > Tiền tệ**.

## Cài đặt Thương mại điện tử

### Mua hàng Không cần Tài khoản

Cho phép mua hàng mà không cần tạo tài khoản:
- Quy trình thanh toán nhanh hơn
- Giảm bớt sự phức tạp cho người mua lần đầu
- Thu thập ít dữ liệu khách hàng hơn

### Thời điểm Tạo Tài khoản

Kiểm soát thời điểm khách hàng được yêu cầu tạo tài khoản:

| Tùy chọn | Mô tả |
|--------|-------------|
| **Sau Khi Mua (Được khuyến khích)** | Gợi ý tạo tài khoản sau khi đơn hàng thành công — tận dụng lòng tốt sau mua hàng để chuyển đổi tốt nhất |
| **Trong Quá trình Thanh toán** | Tạo tài khoản trước khi xử lý thanh toán |
| **Trước Khi Thanh toán** | Yêu cầu tài khoản trước khi mua sắm (không được khuyến khích — làm giảm tỷ lệ chuyển đổi) |

Bạn cũng có thể đặt tùy chỉnh **Thông điệp Tạo Tài khoản** để giải thích lợi ích của việc đăng ký.

### Cài đặt Kho hàng

- **Theo dõi Kho hàng** — Kích hoạt theo dõi tồn kho toàn cục
- **Ngưỡng Kho hàng Thấp** — Mức tồn kho tại đó thông báo hết hàng được gửi đến email quản trị (mặc định: 10 đơn vị)

## Thông số Kho hàng Thông minh

![Thẻ Thông số Kho hàng thể hiện các trường Default Reorder Lead Time, Safety Stock Multiplier, Velocity Calculation Window, Allow Backorders by Default, và Low Stock Alert Frequency](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Những cài đặt này điều chỉnh các tính toán tự động về đặt hàng lại, tồn kho an toàn và tốc độ bán hàng, và kiểm soát cách xử lý các tình huống hết hàng và tồn kho thấp.

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

- **Thời gian dẫn đầu đặt hàng mặc định (ngày)** — Số ngày trung bình bạn cần để nhận hàng tồn kho từ nhà cung cấp sau khi đặt hàng (mặc định: 14).

Việc dự báo sử dụng thông tin này để đánh dấu các sản phẩm cần đặt hàng *ngay* để tránh hết hàng trước khi hàng mới đến.
- **Hệ số an toàn** — Một lớp bảo vệ được áp dụng trên nhu cầu dự kiến để hấp thụ các đợt tăng doanh số hoặc chậm trễ từ nhà cung cấp.

Ví dụ, hệ số 1.5 sẽ tạo ra một lớp bảo vệ 50% trên số lượng hàng tồn kho an toàn đã tính toán của bạn; 2.0 sẽ nhân đôi nó.

Nâng hệ số này cho các sản phẩm mà việc hết hàng sẽ tốn kém (sản phẩm bán chạy, hàng mùa vụ); giảm nó cho hàng tồn kho chậm bán mà bạn không muốn đặt hàng quá nhiều.
- **Khoảng thời gian tính tốc độ (ngày)** — Khoảng thời gian mà Spwig sử dụng để tính tốc độ bán hàng của mỗi sản phẩm, từ đó đưa ra gợi ý đặt hàng và số ngày tồn kho (mặc định: 30).

Khoảng thời gian ngắn phản ứng nhanh hơn với sự thay đổi nhu cầu gần đây; khoảng thời gian dài làm mịn các đợt tăng trưởng theo mùa để một tuần bận rộn duy nhất không làm lệch dự báo.
- **Cho phép đặt hàng trước mặc định** — Cài đặt đặt hàng trước được áp dụng cho các sản phẩm mới được tạo (tắt theo mặc định).

Mỗi sản phẩm vẫn có thể ghi đè cài đặt này trên trang sản phẩm riêng của nó, và các sản phẩm hiện có giữ nguyên cài đặt mà chúng đã có — việc thay đổi này chỉ thay đổi cài đặt mặc định mà các sản phẩm mới bắt đầu với, nó không cập nhật lại danh mục của bạn theo chiều ngược lại.
- **Tần suất thông báo hàng tồn kho thấp** — Tần suất mà ứng dụng di động Spwig được thông báo về hàng tồn kho thấp: **Thời gian thực** gửi thông báo đẩy ngay khi một sản phẩm vượt qua ngưỡng hàng tồn kho thấp; **Tổng hợp hàng ngày** và **Tóm tắt hàng tuần** thay vào đó gửi một thông báo đẩy tổng hợp tất cả các sản phẩm tồn kho thấp hiện tại theo lịch trình.

Cài đặt này chỉ có hiệu lực khi **Thông báo hàng tồn kho thấp** (Cài đặt Email, bên dưới) được bật — khi tắt thông báo, không có thông báo nào được gửi ở bất kỳ tần suất nào.

### Tài liệu và Hóa đơn

![Thẻ Tài liệu và Hóa đơn hiển thị các trường Tax ID / Số VAT, Văn bản chân trang Hóa đơn, Văn bản chân trang Đơn hàng và Kích thước logo Tài liệu được điền bằng các giá trị ví dụ](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Các trường này điền vào hóa đơn và phiếu đóng gói mà Spwig tạo ra cho các đơn hàng — ví dụ khi một người bán tải xuống hoặc gửi email hóa đơn PDF, hoặc in phiếu đóng gói cho một đơn hàng.
- **Mã số thuế / Số VAT** — Số nhận dạng thuế doanh nghiệp của bạn. Được in trên hóa đơn được tạo ra để đáp ứng các yêu cầu tài liệu thuế địa phương.
- **Văn bản chân trang Hóa đơn** — Văn bản tự do được hiển thị ở cuối mỗi hóa đơn được tạo. Các mục phổ biến: điều khoản thanh toán ("Thanh toán trong vòng 30 ngày"), lời cảm ơn, hoặc chi tiết chuyển khoản ngân hàng.
- **Văn bản chân trang Phiếu đóng gói** — Văn bản tự do được hiển thị ở cuối mỗi phiếu đóng gói được tạo. Các mục phổ biến: hướng dẫn trả lại hoặc ghi chú cho đội ngũ kho hàng/xử lý đơn hàng.
- **Kích thước logo Tài liệu (px)** — Kích thước logo cửa hàng của bạn khi xuất hiện trên hóa đơn và phiếu đóng gói PDF (mặc định: 200px). Chiều cao được điều chỉnh tự động để phù hợp, vì vậy tỷ lệ logo của bạn được giữ nguyên. Hình ảnh logo của bạn đến từ **Logo** (Thương hiệu, phía trên) — các logo SVG không được vẽ trên tài liệu PDF, vì vậy hãy tải lên phiên bản PNG hoặc JPG của logo nếu bạn sử dụng nghệ thuật vector trên trang web.

## Cài đặt Email

Thiết lập các cài đặt giao tiếp email trong **Cài đặt > Tài khoản Email** và **Cài đặt > Mẫu Email**. Xem [Cấu hình Email](/help/email-configuration) để biết chi tiết đầy đủ.

Các cài đặt email chính có sẵn trong Cài đặt Cửa hàng:

- **Email xác nhận đơn hàng** — Bật hoặc tắt email xác nhận tự động
- **Email thông báo vận chuyển** — Bật hoặc tắt thông báo cập nhật vận chuyển
- **Thông báo hàng tồn kho thấp** — Gửi thông báo đến email quản trị khi hàng tồn kho giảm dưới ngưỡng
- **Chế độ giao email** — Sống (giao hàng bình thường), Tạm dừng (giữ tất cả email), hoặc Ghi lại (ghi nhận nhưng không bao giờ gửi)
- **Email chuyển tiếp kiểm tra** — Chuyển tất cả email đến một địa chỉ duy nhất để kiểm tra

## Cài đặt Bảo mật

### Xác thực hai yếu tố (2FA)

Giữ nguyên tất cả định dạng markdown, đường dẫn hình ảnh, khối mã, và thuật ngữ kỹ thuật.

Kiểm soát xem nhân viên có bắt buộc sử dụng xác thực hai yếu tố hay không:

| Cài đặt | Mô tả |
|---------|-------------|
| **Tùy chọn** | Nhân viên có thể chọn bật 2FA nhưng không bắt buộc |
| **Được khuyến khích** | Nhân viên thấy thông báo khuyến khích họ thiết lập 2FA |
| **Bắt buộc** | Nhân viên không thể truy cập admin cho đến khi 2FA được bật |

- **Thời gian chờ (ngày)** — Số ngày nhân viên có để thiết lập 2FA sau khi việc áp dụng được kích hoạt
- **Cho phép thiết bị đáng tin cậy** — Cho phép nhân viên bỏ qua xác minh 2FA trên các thiết bị được nhận diện trong một số ngày nhất định

Một khi ai đó có 2FA trên tài khoản của họ, mật khẩu của họ sẽ không còn đủ để đăng nhập. Cho đến khi họ nhập mã, hoặc sử dụng thiết bị đáng tin cậy, họ sẽ bị đăng xuất ở mọi nơi, bao gồm cả cửa hàng trực tuyến và ứng dụng di động. Khi ai đó bật 2FA, họ sẽ được đăng nhập trên trình duyệt mà họ đã sử dụng, và phải đăng nhập lại bằng mã ở các trình duyệt khác và trong ứng dụng di động.

Điểm bán hàng (POS) là trường hợp ngoại lệ: nhân viên đăng nhập vào máy tính tiền mặt chỉ bằng mật khẩu của họ, và việc đăng nhập này chỉ mở ra máy tính tiền mặt, không phải admin.

## Đồng ý cookie

Cấu hình banner đồng ý cookie được hiển thị cho khách truy cập cửa hàng trực tuyến:

- **Đồng ý cookie đã bật** — Hiển thị hoặc ẩn banner cookie
- **Vị trí banner** — Nơi banner xuất hiện trên màn hình (thanh dưới, cửa sổ bật lên góc, v.v.)
- **Chế độ đồng ý** — Thông báo đơn giản, chọn tham gia hoặc chọn không tham gia
- **Tiêu đề và nội dung banner** — Tiêu đề và mô tả có thể tùy chỉnh được hiển thị cho khách truy cập
- **Mô tả danh mục** — Mô tả riêng cho cookie phân tích, quảng cáo và chức năng

Tất cả các trường văn bản banner đều hỗ trợ dịch thuật cho các cửa hàng đa ngôn ngữ.

## Giao tiếp

Thẻ **Giao tiếp** kiểm soát cách cửa hàng của bạn nhận, xác nhận và cho phép khách hàng quản lý sự đồng ý cho email và SMS tiếp thị. Các cài đặt này định hình tư thế tuân thủ pháp lý của bạn (GDPR cho email, TCPA cho SMS), vì vậy hãy xem xét chúng với luật sư của riêng bạn trước khi ra mắt — Spwig cung cấp các công cụ, không phải lời khuyên.

![Thẻ Giao tiếp hiển thị các thẻ Email Tiếp thị, Lựa chọn và Hủy đăng ký, và SMS Đồng ý](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Đồng ý Email Tiếp thị

- **Bật xác nhận hai bước cho email tiếp thị** — Khi bật, một khách hàng đăng ký email tiếp thị sẽ nhận được email xác nhận và phải nhấp vào liên kết trong đó trước khi Spwig gửi bất kỳ thông điệp tiếp thị nào cho họ. Khi tắt, việc tích vào ô đăng ký email tiếp thị là đủ. Mặc định được bật, theo đúng thực hành tốt nhất của GDPR.
- **Trạng thái đăng ký tiếp thị mặc định** — Trạng thái đăng ký tiếp thị ban đầu được áp dụng cho các tài khoản khách hàng mới. Mặc định tắt (GDPR chọn không tham gia), vì vậy khách hàng mới bắt đầu không được đăng ký email tiếp thị cho đến khi họ chủ động đăng ký.

Khi xác nhận hai bước được bật, việc đăng ký sẽ kích hoạt email xác nhận với liên kết xác minh. Cho đến khi khách hàng nhấp vào nó, họ sẽ được ghi nhận là đã đăng ký nhưng chưa xác minh, và các cuộc gửi email tiếp thị sẽ bỏ qua họ — email giao dịch (xác nhận đơn hàng, cập nhật vận chuyển, khôi phục mật khẩu) bao giờ cũng không bị ảnh hưởng bởi cài đặt này.

### Lựa chọn và Hủy đăng ký

- **Bật Trung tâm Lựa chọn Khách hàng** — Khi bật, khách hàng có thể quản lý sở thích email và SMS của họ từ trang truy cập tự phục vụ được liên kết từ bảng điều khiển tài khoản của họ. Khi tắt, trang đó và API hỗ trợ sẽ trả về không khả dụng và liên kết bảng điều khiển bị ẩn. Các liên kết hủy đăng ký một bước trong email của bạn vẫn hoạt động trong mọi trường hợp — lối thoát này là bắt buộc cho việc tuân thủ và không bị ảnh hưởng bởi nút chuyển đổi này.
- **Thu thập lý do hủy đăng ký** — Khi bật, trang hủy đăng ký một bước hỏi khách hàng một lý do ngắn trước khi xác nhận: *Tôi nhận được quá nhiều email*, *Nội dung không liên quan đến tôi*, *Tôi chưa từng đăng ký*, *Tôi không còn quan tâm*, hoặc *Khác*. Lý do khách hàng chọn sẽ được ghi vào nhật ký kiểm toán đồng ý để bạn có thể xem xét các mô hình hủy đăng ký theo thời gian.

### Đồng ý SMS

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

- **Yêu cầu xác minh SMS** — Khi bật (mặc định), khách hàng phải xác minh số điện thoại của họ bằng mã một lần trước khi Spwig gửi bất kỳ tin nhắn SMS nào cho họ, bao gồm cả tin nhắn quảng cáo.

Khi tắt, việc đánh dấu vào ô đăng ký SMS là đủ để bắt đầu gửi.

Mặc định đã được thay đổi thành **bật** để đảm bảo an toàn theo TCPA — hãy tắt chỉ khi bạn có bước xác minh khác trong quy trình đăng ký của mình.

## Chế độ Bảo trì

Kích hoạt chế độ bảo trì để đưa cửa hàng của bạn tạm thời offline:
- Hiển thị thông báo bảo trì tùy chỉnh cho người truy cập
- Bạn có thể liên kết một **Trang Bảo trì** được xây dựng bằng Trình xây dựng Trang để có trải nghiệm thương hiệu đầy đủ
- Giới hạn truy cập chỉ cho người dùng quản trị
- Ích lợi khi cập nhật hoặc di dời lớn

## Mạng xã hội

Liên kết các hồ sơ mạng xã hội của cửa hàng. Những thông tin này xuất hiện ở chân trang và mẫu email:

- **URL Facebook**
- **URL Twitter**
- **URL Instagram**
- **URL LinkedIn**

## Cài đặt SEO

Thiết lập các thẻ meta mặc định khi các trang không có cài đặt SEO riêng:

- **Tiêu đề Meta** — Tiêu đề trang mặc định (tối đa 60 ký tự)
- **Mô tả Meta** — Mô tả mặc định hiển thị trong kết quả tìm kiếm (tối đa 160 ký tự)
- **Từ khóa Meta** — Từ khóa phân tách bằng dấu phẩy mặc định

## Cài đặt Thuế

Cấu hình việc thu thập thuế tại **Cài đặt > Cài đặt Thuế**:

1. **Phương pháp Tính toán** — Theo địa chỉ giao hàng, địa chỉ thanh toán hoặc vị trí cửa hàng
2. **Tỷ lệ Thuế** — Xác định tỷ lệ theo khu vực và lớp thuế sản phẩm
3. **Hiển thị Thuế** — Hiển thị giá cả có thuế, không có thuế, hoặc cả hai

## Lời khuyên

- Đặt múi giờ chính xác trước khi xử lý đơn hàng nào — nó ảnh hưởng đến tất cả thời điểm và báo cáo.
- Bật thanh toán khách truy cập để cải thiện tỷ lệ chuyển đổi.
- Điền đầy đủ địa chỉ doanh nghiệp để tính toán vận chuyển và thuế chính xác.
- Tải lên cả logo và favicon để có trải nghiệm chuyên nghiệp, thương hiệu.
- Sử dụng thời điểm **Tạo tài khoản Sau khi Mua** để đạt tỷ lệ đăng ký tốt nhất.
- Bật **Yêu cầu Xác minh Hai yếu tố** cho nhân viên để bảo vệ cửa hàng quản trị của bạn.
- Kiểm tra luồng email bằng cài đặt **Email Chuyển tiếp Thử nghiệm** trước khi phát hành chính thức.
- Thiết lập **Thời gian Dự báo Đặt hàng Lại Mặc định** để phù hợp với nhà cung cấp chậm nhất của bạn — việc dự báo đặt hàng áp dụng giá trị này cho toàn bộ danh mục sản phẩm của bạn, vì vậy hãy chọn giá trị có thời gian giao hàng lâu nhất.
- Ngắn gọn **Khoảng thời gian Tính toán Tốc độ** nếu bạn chạy các chương trình khuyến mãi hoặc nhập hàng thường xuyên và muốn dự báo phản ứng nhanh với doanh số trong vài ngày gần đây; kéo dài nó để có cái nhìn ổn định, ít biến động hơn về nhu cầu.
- Nếu bạn bật **Cho phép Đặt hàng trước Mặc định**, hãy nhớ rằng nó chỉ đặt điểm bắt đầu cho các sản phẩm được tạo *sau* lần thay đổi — quay lại các sản phẩm hiện có nếu bạn muốn đặt hàng trước được bật trên danh mục hiện tại của bạn nữa.
- Tương ứng **Tần suất Cảnh báo Hết hàng** với cách bạn quản lý hàng tồn kho: **Thời gian thực** cho danh mục di chuyển nhanh nơi mà mọi rủi ro hết hàng đều cần sự chú ý ngay lập tức, **Tổng hợp Hàng ngày** hoặc **Tóm tắt Hàng tuần** để tránh kiệt sức thông báo trên danh mục lớn.
- Điền đầy **Mã số Thuế / Số VAT** và văn bản chân trang trước khi hóa đơn đầu tiên thực sự được gửi cho khách hàng — cả hai trường đều trống theo mặc định.
- Nếu **Logo** của bạn là SVG, hãy tải lên phiên bản PNG hoặc JPG nữa — **Chiều rộng Logo Tài liệu** không ảnh hưởng đến PDF vì Spwig không thể vẽ hình minh họa SVG trên hóa đơn và phiếu đóng gói được tạo.
- Giữ nguyên **Bật Xác minh Hai bước cho Email Quảng cáo** trừ khi bạn có lý do cụ thể để tắt — đó là cài đặt mặc định an toàn cho GDPR và bảo vệ danh tính người gửi của bạn bằng cách giữ các địa chỉ chưa xác minh khỏi các email quảng cáo của bạn.
- Giữ nguyên **Trạng thái Tùy chọn Quảng cáo Mặc định** ở chế độ tắt.

Kiểm tra trước sự đồng ý tiếp thị cho các tài khoản mới làm suy yếu yêu cầu đăng ký chủ động (opt-in) của GDPR, ngay cả khi khách hàng về mặt kỹ thuật có thể bỏ chọn.
- Không tắt **Bật Trung tâm Tùy chọn Khách hàng** chỉ để đơn giản hóa bảng điều khiển tài khoản — nếu không có tính năng này, khách hàng vẫn có thể hủy đăng ký một loại thông báo duy nhất, nhưng họ sẽ mất khả năng tinh chỉnh tùy chọn (ví dụ: giữ lại cập nhật vận chuyển nhưng bỏ bản tin).
- Giữ **Yêu cầu Xác minh SMS** bật trừ khi quy trình đăng ký của bạn đã xác nhận số điện thoại bằng cách khác (ví dụ: đăng nhập dựa trên SMS) — cài đặt này tồn tại đặc biệt để giúp bạn tuân thủ các quy tắc TCPA.

## Khắc phục sự cố

**Thay đổi không hiển thị trên cửa hàng:**
- Xóa bộ nhớ đệm trình duyệt của bạn
- Chạy lệnh xóa bộ nhớ đệm từ bảng quản trị
- Kiểm tra xem chế độ bảo trì có bị bật nhầm hay không

**Email không gửi được:**
- Xác minh cài đặt nhà cung cấp email trong Cấu hình Email
- Kiểm tra xem **Chế độ Gửi Email** đã được đặt thành **Trực tiếp** chưa
- Đảm bảo **Email Chuyển hướng Kiểm tra** để trống nếu bạn muốn email được gửi đến người nhận thực

**Chuyển đổi tiền tệ không hoạt động:**
- Xác minh nhà cung cấp tỷ giá hối đoái của bạn đã được kết nối
- Kiểm tra thông tin xác thực API trong cài đặt tỷ giá hối đoái
- Thử cập nhật tỷ giá thủ công

**Email tiếp thị không đến được khách hàng đã đăng ký:**
- Kiểm tra xem **Bật Xác minh Hai Bước cho Email Tiếp thị** có đang bật không — nếu có, khách hàng phải nhấp vào liên kết xác nhận trong email xác minh trước khi gửi email tiếp thị được tiếp tục
- Yêu cầu khách hàng kiểm tra thư mục spam/rác cho email xác nhận
- Xác nhận rằng tùy chọn đăng ký tiếp thị của khách hàng vẫn đang bật trong phần tùy chọn của họ — một lần nhấp hủy đăng ký sẽ tắt nó lại

**Khách hàng nói họ không tìm thấy trung tâm tùy chọn:**
- Kiểm tra xem **Bật Trung tâm Tùy chọn Khách hàng** có đang bật không — khi tắt, liên kết trên bảng điều khiển sẽ bị ẩn và trang không khả dụng theo thiết kế
- Liên kết hủy đăng ký trong bất kỳ email tiếp thị nào luôn hoạt động bất kể cài đặt này, vì vậy hãy hướng khách hàng đến đó như một phương án dự phòng