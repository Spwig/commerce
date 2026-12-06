---
title: Các Gói Đăng Ký
---

Các gói đăng ký cho phép bạn cung cấp thanh toán định kỳ cho sản phẩm của bạn — lý tưởng cho hàng tiêu dùng, dịch vụ, hộp được tuyển chọn, hoặc bất kỳ sản phẩm nào mà khách hàng mua lặp lại. Hướng dẫn này giải thích cách tạo và cấu hình các gói, thiết lập các cấp độ giá, thêm thời gian dùng thử, và gắn các tùy chọn bổ sung có thể tùy chỉnh.

## Bắt đầu

Đi đến **Phân khúc > Các gói đăng ký** trong thanh điều hướng quản trị. Danh sách gói hiển thị tất cả các gói của bạn với mô hình giá, số lượng người đăng ký đang hoạt động, và trạng thái hiển thị.

![Danh sách các gói đăng ký](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Để tạo một gói mới, nhấn nút **Tạo bằng Trình hướng dẫn** — điều này mở trình hướng dẫn tạo gói, giúp bạn thiết lập từng bước một. Nút **+ Thêm Gói** bên cạnh nó mở ra một biểu mẫu trống cho các chủ cửa hàng muốn cấu hình mọi thứ bằng tay thay vì dùng trình hướng dẫn.

Một gói riêng lẻ không thể mua được — đó là mẫu. Một khi bạn đã xây dựng nó ở đây, hãy gắn nó với một hoặc nhiều sản phẩm từ tab **Đăng ký** của sản phẩm (chỉ dành cho sản phẩm Đơn giản, Biến đổi và Số hóa) để khách hàng thực sự có thể đăng ký. Xem [Bán Sản phẩm dưới dạng Đăng ký](/help/selling-products-as-subscriptions) cho bước đó.

## Trình chỉnh sửa gói

Mở một gói hiện có (nhấn vào tên của nó, hoặc biểu tượng bút chì, từ danh sách) sẽ đưa bạn đến trình chỉnh sửa gói. Phần đầu hiển thị tên gói, mô hình giá, các thẻ trạng thái **Đang hoạt động**/**Không hoạt động** và **Công khai**/**Riêng tư**, cũng như ngày tháng tạo. Hai nút ở góc trên bên phải của phần đầu lưu trữ thay đổi của bạn — biểu tượng đồng hồ lưu trữ và quay lại danh sách, biểu tượng đồng hồ đơn giản lưu trữ và giữ bạn trên trang để tiếp tục chỉnh sửa.

Dưới phần đầu, một dải thống kê tóm tắt gói một cách nhanh chóng: **Đăng ký Đang hoạt động**, **Cấp độ Giá**, **Tùy chọn bổ sung**, và **Doanh thu Tổng cộng**.

Phần còn lại của biểu mẫu được tổ chức thành năm tab:

| Tab | Những gì nó chứa |
|-----|-------------------|
| **Tổng quan** | Thông tin Gói (tên, slug, mô tả) và Trạng thái (đang hoạt động/công khai) |
| **Giá** | Cấu hình Giá, Thời gian dùng thử, và Giới hạn & Hạn chế |
| **Cấp độ & Tùy chọn bổ sung** | Người chỉnh sửa Cấp độ Giá và Tùy chọn bổ sung |
| **Quy trình** | Chính sách Hủy bỏ và Hành vi Thay đổi Gói |
| **Nâng cao** | Tích hợp Nhà cung cấp và Thống kê |

Các phần dưới đây mô tả từng cài đặt của tab. Khi bạn tạo một gói mới trực tiếp từ **+ Thêm Gói** (thay vì trình hướng dẫn), các trường giống nhau xuất hiện trong một biểu mẫu cuộn duy nhất thay vì các tab — lưu gói một lần và mở lại để có trình chỉnh sửa có tab đầy đủ.

## Thông tin gói (tab Tổng quan)

Thẻ **Thông tin Gói** ghi nhận bản chất cốt lõi của gói của bạn.

- **Tên Gói** — Tên mà khách hàng nhìn thấy khi đăng ký. Nhấn vào biểu tượng hành tinh để thêm bản dịch cho các ngôn ngữ cửa hàng khác.
- **Slug** — Một định danh URL được tạo tự động từ tên (ví dụ: `premium-plan`). Điều này được sử dụng bên trong và trong các tích hợp.
- **Mô tả** — Văn bản tùy chọn mô tả những gì gói bao gồm. Hỗ trợ dịch thuật.

Thẻ **Trạng thái** trên cùng một tab kiểm soát các nút chuyển đổi **Đang hoạt động** và **Công khai** — xem [Hiển thị và Trạng thái](#visibility-and-status) bên dưới.

![Tab Tổng quan của trình chỉnh sửa gói](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Mô hình Giá (tab Giá)

Thẻ **Cấu hình Giá** kiểm soát cách cấu trúc giá cho gói này:

| Mô hình Giá | Tốt nhất cho |
|---------------|----------|
| **Giá theo cấp độ** | Cung cấp các tùy chọn cam kết hàng tháng, hàng quý và hàng năm với chiết khấu cho các khoản thời gian dài hơn |
| **Dựa trên Số lượng** | Giá theo người dùng hoặc người dùng, nơi tổng cộng thay đổi theo số lượng (ví dụ: giấy phép nhóm) |
| **Cố định** | Một mức giá cố định duy nhất mà không có sự thay đổi |

Đối với các gói **Dựa trên Số lượng**, hãy kiểm tra **Cho phép Số lượng** và đặt **Số lượng Tối thiểu** (số ghế tối thiểu được yêu cầu) và tùy chọn **Số lượng Tối đa** để giới hạn số ghế mà người đăng ký có thể mua.

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

![Tab Định giá của trình chỉnh sửa gói](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Các bậc giá (Tab Bậc giá & Tiện ích bổ sung)

Các bậc giá xác định tần suất thanh toán và các tùy chọn giảm giá có sẵn cho khách hàng trong gói này. Thêm chúng vào thẻ **Các bậc giá** trên tab **Bậc giá & Tiện ích bổ sung**, bên cạnh trình chỉnh sửa Tiện ích bổ sung.

Mỗi bậc có các trường sau:

- **Tên bậc** — Nhãn hiển thị cho khách hàng (ví dụ: `Hàng tháng`, `Hàng năm — Tiết kiệm 20%`). Hỗ trợ dịch thuật.
- **Chu kỳ thanh toán** — Tần suất khách hàng bị tính phí: Hàng ngày, Hàng tuần, Hàng tháng, Hàng quý, Bán niên hoặc Hàng năm.
- **Khoảng cách thanh toán** — Hệ số nhân cho chu kỳ thanh toán. Đặt thành `2` với Hàng tháng để tính phí mỗi 2 tháng.
- **Phần trăm giảm giá** — Mức giảm giá áp dụng cho giá sản phẩm của bậc này. Đặt thành `0` cho giá đầy đủ, hoặc `20` để giảm 20%. Mức giảm giá này được cộng dồn lên trên bất kỳ giá khuyến mãi nào của chính sản phẩm.
- **Bậc mặc định** — Đánh dấu một bậc là mặc định để chọn trước cho khách hàng khi họ xem các tùy chọn đăng ký.

Mức giảm giá được áp dụng bắt đầu từ chu kỳ thanh toán đầu tiên của khách hàng, không chỉ ở các lần gia hạn — một bậc có mức giảm giá 20% sẽ tính phí giảm 20% ngay từ ngày đầu tiên (hoặc từ lần tính phí đầu tiên sau thời gian dùng thử, nếu gói có thời gian dùng thử).

### Ví dụ: gói có bậc giá với ba tùy chọn

Đối với một gói đăng ký "Coffee Club":

| Tên bậc | Chu kỳ thanh toán | Giảm giá |
|-----------|---------------|----------|
| Hàng tháng | Hàng tháng | 0% |
| Hàng quý — Tiết kiệm 10% | Hàng quý | 10% |
| Hàng năm — Tiết kiệm 20% | Hàng năm | 20% |

## Tiện ích bổ sung của gói (Tab Bậc giá & Tiện ích bổ sung)

Tiện ích bổ sung là các tùy chọn thêm mà người đăng ký có thể gắn vào gói của họ. Thêm chúng vào thẻ **Tiện ích bổ sung**, ngay bên dưới Các bậc giá trên cùng một tab:

- **Tên tiện ích bổ sung** — Tên hiển thị cho khách hàng. Hỗ trợ dịch thuật.
- **Mô tả** — Tiện ích bổ sung cung cấp gì.
- **Giá** — Chi phí của tiện ích bổ sung.
- **Tần suất thanh toán** — Tiện ích bổ sung được tính phí **Mỗi chu kỳ thanh toán** (định kỳ) hay **Một lần** khi bắt đầu đăng ký.
- **Cho phép số lượng** — Bật để cho phép khách hàng mua nhiều đơn vị của tiện ích bổ sung.
- **Bắt buộc** — Đánh dấu này để tự động bao gồm tiện ích bổ sung trong tất cả các đăng ký mới. Tiện ích bổ sung bắt buộc không thể bị khách hàng xóa.

![Tab Bậc giá & Tiện ích bổ sung của trình chỉnh sửa gói](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Thời gian dùng thử (Tab Định giá)

Thời gian dùng thử cho phép khách hàng thử nghiệm gói đăng ký của bạn trước khi bị tính phí đầy đủ lần đầu. Cấu hình điều này trong thẻ **Thời gian dùng thử**, bên dưới Cấu hình Định giá:

- **Thời gian dùng thử (Số ngày)** — Số ngày dùng thử miễn phí. Đặt thành `0` để tắt dùng thử. Tối đa là 365 ngày.
- **Giá dùng thử** — Giá giảm tùy chọn trong thời gian dùng thử (ví dụ: 1 đô la cho tháng đầu tiên). Để trống cho một thời gian dùng thử hoàn toàn miễn phí.

## Giới hạn và hạn chế (Tab Định giá)

Thẻ **Giới hạn & Hạn chế**, cũng nằm trên tab Định giá, bao gồm:

- **Số chu kỳ thanh toán tối đa** — Tổng số chu kỳ thanh toán trước khi đăng ký tự động kết thúc. Để trống cho thanh toán định kỳ không giới hạn. Hữu ích cho các kế hoạch trả góp hoặc đăng ký có thời hạn.

**Phí thiết lập** và **Thứ tự sắp xếp** không phải là một phần của thẻ này — chúng được đặt một lần, khi bạn lần đầu tiên tạo gói thông qua luồng **Tạo bằng Trình hướng dẫn**, và không thể thay đổi từ màn hình chỉnh sửa sau đó. Nếu bạn cần điều chỉnh bất kỳ giá trị nào, hãy vô hiệu hóa gói và tạo lại nó bằng trình hướng dẫn thay vì chỉnh sửa gói hiện có. Lưu ý rằng phí thiết lập chưa được tính tự động tại trang thanh toán trong bản phát hành này — hãy coi trường này là dành cho một bản cập nhật trong tương lai thay vì một khoản phí hoạt động.

## Chính sách hủy (Tab Vòng đời)

Kiểm soát cách khách hàng có thể hủy đăng ký của họ trong thẻ **Chính sách hủy**:


| Chính sách | Mô tả |
|--------|-------------|
| **Hủy bất kỳ lúc nào** | Khách hàng có thể hủy ngay lập tức vào bất kỳ thời điểm nào |
| **Hủy vào cuối kỳ** | Việc hủy có hiệu lực vào cuối kỳ đã thanh toán — khách hàng vẫn giữ quyền truy cập cho đến khi hết hạn |
| **Yêu cầu cam kết tối thiểu** | Khách hàng phải hoàn thành một số lượng chu kỳ thanh toán tối thiểu trước khi hủy |

Các cài đặt bổ sung:

- **Cam kết tối thiểu (Số chu kỳ)** — Khi sử dụng chính sách cam kết, đặt số lượng chu kỳ thanh toán yêu cầu (ví dụ: `3` cho tối thiểu 3 tháng).
- **Thời gian ân hạn (Số ngày)** — Số ngày tiếp tục truy cập sau khi thanh toán thất bại trước khi gói đăng ký bị đình chỉ. Đặt thành `0` để đình chỉ ngay lập tức.
- **Thời gian kích hoạt lại (Số ngày)** — Số ngày sau khi hủy trong đó khách hàng có thể kích hoạt lại gói đăng ký của họ mà không cần đăng ký lại từ đầu.

## Hành vi thay đổi gói (Tab Vòng đời)

Thẻ **Hành vi thay đổi gói**, nằm bên dưới Chính sách hủy, kiểm soát những gì xảy ra khi khách hàng nâng cấp hoặc hạ cấp giữa các gói:

- **Hành vi nâng cấp** — Đặt thành **Ngay lập tức** (thu phí theo tỷ lệ ngay bây giờ) hoặc **Khi gia hạn** (chuyển đổi vào ngày thanh toán tiếp theo).
- **Hành vi hạ cấp** — Đặt thành **Ngay lập tức** (áp dụng tín dụng vào hóa đơn tiếp theo) hoặc **Khi gia hạn** (chuyển đổi vào ngày thanh toán tiếp theo).

![Tab Vòng đời của trình chỉnh sửa gói](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Tab Nâng cao

Tab **Nâng cao** chứa các cài đặt mà bạn hiếm khi cần sử dụng hàng ngày:

- **Tích hợp nhà cung cấp** — Ánh xạ gói này với các ID gói/giá từ nhà cung cấp thanh toán của bạn (ví dụ: `{"stripe": "price_xxx", "paypal": "P-xxx"}`), dành cho các cửa hàng quản lý đăng ký một cách bản địa thông qua nhà cung cấp thay vì bộ máy tính toán hóa đơn của riêng Spwig.
- **Thống kê** — Các con số chỉ đọc: **Đăng ký hoạt động**, **Doanh thu tổng** và các mốc thời gian **Được tạo vào** / **Được cập nhật vào** của gói. Những điều này phản ánh dải thống kê ở đầu trang.

![Tab Nâng cao của trình chỉnh sửa gói](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Hiển thị và trạng thái (Tab Chung)

- **Hoạt động** — Bỏ chọn để vô hiệu hóa gói để không thể tạo các đăng ký mới. Các đăng ký hiện có không bị ảnh hưởng.
- **Công khai** — Bỏ chọn để ẩn gói khỏi các trang dành cho khách hàng (hữu ích cho các gói nội bộ hoặc kế thừa mà người đăng ký hiện tại vẫn đang sử dụng).

## Mẹo

- Sử dụng **thời gian dùng thử** để giảm sự do dự — ngay cả một thời gian dùng thử miễn phí ngắn 7 ngày cũng có thể cải thiện đáng kể tỷ lệ chuyển đổi cho các sản phẩm đăng ký.
- Thiết lập **ba mức giá** (hàng tháng, hàng quý, hàng năm) với mức giảm giá tăng dần để khuyến khích cam kết hàng năm và cải thiện dòng tiền của bạn.
- Đối với các đăng ký dựa trên dịch vụ, đặt **Chính sách hủy** thành **Hủy vào cuối kỳ** để khách hàng giữ quyền truy cập trong suốt kỳ đã thanh toán — điều này mang lại cảm giác công bằng và giảm thiểu các trường hợp tranh chấp thanh toán.
- Giữ **Thời gian ân hạn** ở mức 3–7 ngày cho các trường hợp thanh toán thất bại. Điều này cho khách hàng thời gian để cập nhật phương thức thanh toán trước khi mất quyền truy cập.
- Sử dụng cờ **Bắt buộc** cho các tiện ích bổ sung một cách tiết kiệm — chỉ sử dụng nó cho những thứ thực sự bắt buộc (ví dụ: một thỏa thuận dịch vụ), không phải như một cách để phình giá.
- Vô hiệu hóa các gói không có người đăng ký thay vì xóa chúng — điều này bảo tồn dữ liệu lịch sử cho bất kỳ khách hàng nào đã đăng ký trước đó.
