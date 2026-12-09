---
title: Vai trò và quyền của nhân viên
---

Các vai trò của nhân viên cho phép bạn kiểm soát chính xác những gì mỗi thành viên trong nhóm có thể xem và thực hiện — cả trong bảng điều khiển quản trị và máy tính tiền mặt. Xác định các vai trò với các quyền nhất định, sau đó gán chúng cho nhân viên. Một người dùng có thể đảm nhận nhiều vai trò, và quyền hiệu lực của họ là sự kết hợp của tất cả các vai trò đã được gán.

![Vai trò nhân viên](/static/core/admin/img/help/staff-roles/role-list.webp)

## Cách hoạt động

1. Bạn tạo các **vai trò** xác định một tập hợp quyền (ví dụ: "Người quản lý đơn hàng", "Nhân viên thu ngân")
2. Mỗi vai trò kiểm soát hai loại truy cập: **quyền bảng điều khiển quản trị** và **quyền máy tính tiền mặt**
3. Bạn **gán vai trò** cho nhân viên từ trang hồ sơ của họ
4. Quyền hiệu lực của nhân viên là **tập hợp** của tất cả các vai trò của họ — nếu bất kỳ vai trò nào cấp quyền truy cập, người dùng sẽ có quyền đó
5. Quyền được **lưu trữ** để hiệu suất và tự động làm mới khi vai trò thay đổi

## Các vai trò được định nghĩa sẵn

Spwig bao gồm 7 vai trò tích hợp sẵn bao phủ cấu trúc nhóm phổ biến nhất. Những vai trò này không thể xóa được, nhưng bạn có thể tạo các vai trò tùy chỉnh cho các nhu cầu cụ thể hơn.

| Vai trò | Truy cập | Mô tả |
|------|--------|-------------|
| **Chủ cửa hàng** | Quản trị + Máy tính tiền mặt | Truy cập đầy đủ mọi thứ. Dành cho quản trị viên cửa hàng chính. |
| **Quản lý cửa hàng** | Quản trị + Máy tính tiền mặt | Các hoạt động hàng ngày — truy cập đầy đủ sản phẩm, đơn hàng, khách hàng, tiếp thị và tìm kiếm. Chỉ xem cho thiết kế, email, thanh toán và cài đặt. |
| **Người chỉnh sửa nội dung** | Quản trị | Quản lý trang, bài viết blog, thiết kế và phương tiện. Chỉ xem cho sản phẩm. |
| **Người quản lý đơn hàng** | Quản trị | Xử lý đơn hàng, vận chuyển, trả lại và dịch vụ khách hàng. Chỉ xem cho sản phẩm. |
| **Quản lý tiếp thị** | Quản trị | Quản lý khuyến mãi, phiếu giảm giá, đại lý, chương trình trung thành và giới thiệu. Chỉ xem cho sản phẩm, khách hàng và phương tiện. |
| **Nhân viên thu ngân** | Chỉ máy tính tiền mặt | Nhân viên thu ngân tuyến đầu. Có thể xử lý doanh số và kiểm tra số dư thẻ quà tặng. Không có chiết khấu, hoàn tiền hoặc quản lý tiền mặt. |
| **Nhân viên thu ngân cao cấp** | Chỉ máy tính tiền mặt | Nhân viên thu ngân có kinh nghiệm. Có thể xử lý hoàn tiền, áp dụng chiết khấu (tối đa 25%), quản lý tiền mặt và đóng ca. |

## Tạo vai trò tùy chỉnh

Đi tới **Cài đặt > Vai trò nhân viên** và nhấn **Thêm vai trò**.

### Cài đặt chung

| Cài đặt | Mô tả |
|---------|-------------|
| **Tên hiển thị** | Tên vai trò được hiển thị trong bảng điều khiển quản trị (ví dụ: "Nhân viên kho") |
| **Mô tả** | Giải thích ngắn gọn về vai trò này |
| **Thứ tự sắp xếp** | Kiểm soát thứ tự hiển thị trong danh sách vai trò |
| **Biểu tượng** | Chọn từ 20 biểu tượng để xác định vai trò một cách trực quan |
| **Màu sắc thẻ** | Màu được sử dụng cho thẻ vai trò (Xanh dương, Xanh lá, Cam, Đỏ, Xanh lá cây nước, Xám) |
| **Bảng điều khiển quản trị** | Bật tắt xem vai trò này có cấp quyền truy cập bảng điều khiển quản trị không |
| **Máy tính tiền mặt** | Bật tắt xem vai trò này có cấp quyền truy cập máy tính tiền mặt không |

### Các danh mục quyền quản trị

Tab quyền quản trị phân loại tất cả các tính năng nền tảng thành 13 danh mục. Đối với mỗi danh mục, bạn đặt một trong ba cấp độ truy cập:

- **Không** — Không truy cập vào khu vực này (các mục menu bị ẩn)
- **Xem** — Truy cập chỉ đọc (có thể xem dữ liệu nhưng không thay đổi được)
- **Toàn diện** — Truy cập đầy đủ (có thể xem, tạo, chỉnh sửa và xóa)

![Các danh mục quyền](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Danh mục | Nội dung kiểm soát |
|----------|-----------------|
| **Danh mục sản phẩm** | Sản phẩm, danh mục, thương hiệu, thuộc tính, tồn kho, kho, tài nguyên kỹ thuật số |
| **Đơn hàng & Xử lý** | Đơn hàng, hoàn tiền, trả hàng, vận chuyển, cấu hình vận chuyển |
| **Khách hàng** | Hồ sơ khách hàng, phân khúc, phân tích |
| **Nội dung & Trang** | Trang, bài viết blog, thông báo, biểu mẫu |
| **Thiết kế & Giao diện** | Giao diện, mẫu header/footer, menu, token thiết kế, CSS tùy chỉnh |
| **Marketing & Khuyến mãi** | Khuyến mãi, voucher, liên kết, lòng trung thành, giới thiệu, feed sản phẩm |
| **Thư viện phương tiện** | Hình ảnh, video, thư mục, thẻ |
| **Hệ thống Email** | Tài khoản email, mẫu, hàng đợi gửi |
| **Thanh toán & Hóa đơn** | Nhà cung cấp thanh toán, giao dịch, webhooks, đăng ký, tỷ giá hối đoái |
| **Tìm kiếm** | Cài đặt tìm kiếm, từ đồng nghĩa, chuyển hướng, phân tích |
| **Cài đặt cửa hàng** | Cài đặt trang web, định vị địa lý, ánh xạ quốc gia, quy tắc kinh doanh |
| **Quản lý POS** | Thiết bị POS, ca làm việc, giao dịch tiền mặt, mẫu hóa đơn |
| **Người dùng & Vai trò** | Tài khoản người dùng nhân viên, vai trò, token API |

Khi một người dùng có nhiều vai trò, mức quyền truy cập **cao nhất** sẽ được ưu tiên. Ví dụ, nếu Vai trò A cấp quyền "Xem" cho Sản phẩm và Vai trò B cấp quyền "Toàn quyền", người dùng sẽ có quyền "Toàn quyền".

### Cờ phân quyền POS

Nếu vai trò cấp quyền truy cập POS, tab Phân quyền POS cho phép bạn tinh chỉnh chính xác những gì một nhân viên POS có thể thực hiện. Những quyền này tách biệt với phân quyền quản trị viên và được kiểm tra tại thiết bị POS.

![Phân quyền POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Nhóm | Phân quyền | Mô tả |
|-------|-----------|-------------|
| **Chung** | Truy cập POS | Có thể sử dụng hệ thống POS hay không |
| **Bán hàng & Giảm giá** | Giảm giá thủ công | Có thể áp dụng giảm giá thủ công cho từng mặt hàng hoặc toàn bộ giỏ hàng |
| | % Giảm giá tối đa | Phần trăm giảm giá tối đa được phép (0–100) |
| | Ghi đè giá | Có thể ghi đè giá sản phẩm tại quầy thu ngân |
| **Hoàn tiền & Hủy** | Xử lý hoàn tiền | Có thể xử lý hoàn tiền cho các đơn hàng POS |
| | Hủy đơn hàng | Có thể hủy các đơn hàng POS từ ca hiện tại |
| **Thẻ quà tặng** | Phát hành thẻ quà tặng | Có thể phát hành thẻ quà tặng mới tại quầy thu ngân |
| | Kiểm tra số dư thẻ quà tặng | Có thể tra cứu số dư thẻ quà tặng |
| **Quản lý tiền mặt** | Quản lý tiền mặt | Có thể thực hiện các thao tác nạp tiền và rút tiền mặt |
| | Mở ngăn kéo tiền | Có thể mở ngăn kéo tiền mà không cần giao dịch bán hàng |
| | Đóng ca | Có thể đóng ca và thực hiện đối soát tiền mặt |
| **Báo cáo** | Xem báo cáo POS | Có thể xem báo cáo ca làm việc và tóm tắt doanh số |
| **Tồn kho** | Điều chỉnh tồn kho | Có thể điều chỉnh mức tồn kho (nhập, hư hỏng, đếm lại, trả hàng) |

Đối với các phân quyền boolean, nếu **bất kỳ** vai trò nào của người dùng kích hoạt nó, người dùng sẽ có quyền đó. Đối với % Giảm giá tối đa, giá trị **cao nhất** trong tất cả các vai trò sẽ được áp dụng.

## Quản lý nhân viên

Truy cập **Cài đặt > Quản lý nhân viên** để xem và quản lý đội ngũ của bạn.

### Danh sách nhân viên

Danh sách nhân viên hiển thị tất cả người dùng có quyền truy cập nhân viên. Đối với mỗi thành viên, bạn có thể xem:
- **Tên và email**
- **Vai trò được gán** (hiển thị dưới dạng huy hiệu màu)
- **Loại truy cập** — Chỉ quản trị viên, chỉ POS, hoặc Cả hai
- **Trạng thái 2FA** — Xác thực hai yếu tố có được bật hay không
- **Trạng thái Hoạt động/Không hoạt động**

Sử dụng bộ lọc để thu hẹp phạm vi theo vai trò, loại truy cập hoặc trạng thái 2FA.

### Gán vai trò cho nhân viên

1. Nhấp vào một nhân viên để mở hồ sơ của họ
2. Trong phần **Vai trò**, bạn sẽ thấy các thẻ cho mỗi vai trò khả dụng
3. Nhấp vào công tắc trên bất kỳ thẻ vai trò nào để gán hoặc bỏ gán
4. Thay đổi có hiệu lực ngay lập tức — không cần nút lưu
5. Tóm tắt **Phân quyền hiệu lực** bên dưới hiển thị kết quả tổng hợp của tất cả các vai trò được gán

### Thêm nhân viên mới

1. Truy cập **Cài đặt > Quản lý nhân viên** và nhấp vào **Thêm nhân viên**
2. Nhập email, tên và họ của người dùng
3. Đặt mật khẩu tạm thời
4. Gán một hoặc nhiều vai trò
5. Người dùng giờ có thể đăng nhập với quyền truy cập do vai trò của họ cung cấp

## Nhân bản vai trò

Để tạo một vai trò mới dựa trên vai trò hiện có:

1.

Mở vai trò mà bạn muốn sao chép
2.

Nhấp vào **Nhân bản vai trò** ở cuối trang
3.

Một vai trò mới được tạo với tất cả các quyền giống hệt
4.

Đổi tên và điều chỉnh quyền theo nhu cầu
5.

Lưu vai trò mới

Điều này hữu ích khi bạn cần một vai trò tương tự vai trò hiện có với một số khác biệt nhỏ — ví dụ, một "Quản lý cấp thấp" dựa trên "Quản lý cửa hàng" nhưng với ít quyền hơn.

## Cách các quyền được áp dụng

### Bảng điều khiển quản trị

- **Hiển thị menu** — Các phần trong thanh bên bị ẩn đối với các danh mục mà người dùng có quyền truy cập "Không có"
- **Truy cập trang** — Cố gắng truy cập một trang bị hạn chế sẽ hiển thị lỗi quyền
- **Hạn chế thao tác** — Với quyền "Xem", các nút chỉnh sửa và xóa bị ẩn và các thao tác lưu bị chặn
- **Vượt qua của Superuser** — Các tài khoản Superuser luôn có quyền truy cập đầy đủ bất kể việc gán vai trò
- **Cài đặt chỉ dành cho chủ sở hữu** — Chỉ các tài khoản superuser mới có thể sử dụng những cài đặt này, bất kể vai trò cho phép điều gì:
  - Tên miền & SSL (địa chỉ web và chứng chỉ bảo mật của cửa hàng bạn)
  - Trình duyệt cơ sở dữ liệu, trình chạy truy vấn, sao lưu và đích sao lưu
  - Trình quản lý tệp và nhật ký hệ thống
  - Di chuyển dữ liệu và đồng bộ hóa cửa hàng
  - Địa chỉ máy chủ cập nhật
- **Các tài khoản chủ sở hữu được bảo vệ** — Nhân viên có quyền "Toàn quyền" đối với Người dùng & Vai trò có thể quản lý các nhân viên khác và gán vai trò, nhưng họ không thể chỉnh sửa tài khoản superuser hoặc biến bất kỳ ai thành superuser
- **Thư viện phương tiện** — Bất kỳ nhân viên nào cũng có thể duyệt ảnh. Việc tải lên cần quyền "Toàn quyền" đối với một khu vực sử dụng ảnh, chẳng hạn như Danh mục hoặc Nội dung. Việc chỉnh sửa hoặc xóa ảnh cần quyền "Toàn quyền" đối với Phương tiện.
- **Trình hướng dẫn thiết lập** — Cần quyền "Toàn quyền" đối với Cài đặt. Nhân viên không có quyền này sẽ không thấy biểu ngữ hoặc liên kết menu của trình hướng dẫn.

### Các vai trò chỉ nên cấp cho những người bạn tin tưởng hoàn toàn

Một số danh mục rất mạnh ở mức "Toàn quyền", vì những gì chúng cho phép một người thực hiện:

- **Người dùng & Vai trò** — Có thể tạo vai trò và gán chúng cho bất kỳ ai, bao gồm cả bản thân, do đó có thể tiếp cận mọi danh mục khác
- **Nội dung** và **Thiết kế** — Có thể thêm HTML và JavaScript tùy chỉnh vào cửa hàng trực tuyến của bạn, điều này sẽ chạy cho tất cả những ai truy cập, bao gồm cả bạn
- **Hệ thống & Cập nhật** — Có thể cài đặt các thành phần và bản cập nhật nền tảng

Đối với tất cả những người khác, hãy cấp mức thấp nhất cho phép họ thực hiện công việc của mình.

### Máy POS

- **Cổng đăng nhập** — Chỉ những người dùng có ít nhất một vai trò được bật "Máy POS" mới có thể đăng nhập vào POS
- **Công tắc tính năng** — Các nút và thao tác POS (hoàn tiền, giảm giá, hủy, v.v.) được hiển thị hoặc ẩn dựa trên các quyền POS đã hợp nhất của người dùng
- **Giới hạn giảm giá** — % Giảm giá Tối đa áp dụng giới hạn cứng về mức giảm giá lớn nhất mà một người vận hành POS có thể áp dụng
- **Thực thi API** — Tất cả các quyền POS được kiểm tra phía máy chủ ở lớp API, không chỉ trong giao diện người dùng

## Mẹo

- **Bắt đầu với các vai trò có sẵn** — 7 vai trò tích hợp sẵn bao phủ hầu hết các cấu trúc nhóm. Chỉ tạo vai trò tùy chỉnh khi bạn cần kiểm soát truy cập cụ thể hơn.
- **Sử dụng tính năng nhân bản** — Khi bạn cần một vai trò tương tự vai trò hiện có, hãy nhân bản nó và điều chỉnh thay vì xây dựng từ đầu.
- **Gán nhiều vai trò khi cần** — Một nhân viên xử lý cả đơn hàng và marketing có thể được gán cả vai trò "Quản lý đơn hàng" và "Quản lý marketing". Các quyền sẽ được kết hợp tự động.
- **Tách biệt quyền truy cập quản trị và POS** — Nhân viên thu ngân thường không cần quyền truy cập quản trị, và nhân viên văn phòng không cần quyền truy cập POS. Sử dụng các công tắc truy cập để giữ mọi thứ gọn gàng.
- **Đặt giới hạn giảm giá cho nhân viên POS** — % Giảm giá Tối đa ngăn nhân viên thu ngân áp dụng các mức giảm giá quá mức. Đặt nó thành 0 để không có giảm giá, hoặc một mức giới hạn hợp lý như 10–25% cho nhân viên cấp cao.
- **Xem xét các vai trò định kỳ** — Khi đội ngũ của bạn phát triển, hãy kiểm toán việc gán vai trò để đảm bảo nhân viên có mức truy cập tối thiểu cần thiết cho công việc của họ. Xóa các vai trò khi người thay đổi vị trí.
- **Bật 2FA cho các vai trò nhạy cảm** — Nhân viên có quyền truy cập thanh toán, cài đặt hoặc quản lý người dùng nên bật xác thực hai yếu tố để bảo mật.