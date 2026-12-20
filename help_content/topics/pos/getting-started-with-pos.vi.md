---
title: Bắt đầu với POS
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS dashboard as it appears on a fresh install with no terminals registered
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Payment provider wizard first step showing available provider options
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Warehouse list showing a store location with the POS toggle enabled
  save-to: core/static/core/admin/img/help/pos/
-->

Spwig POS biến bất kỳ tablet hoặc trình duyệt nào thành một máy thu ngân trong cửa hàng đầy đủ — kết nối với danh mục sản phẩm, tồn kho và lịch sử đơn hàng của bạn. Danh sách kiểm tra này sẽ hướng dẫn bạn từ cài đặt mới đến việc ghi nhận giao dịch đầu tiên. Mỗi bước đều có liên kết đến một chủ đề riêng nếu bạn muốn biết chi tiết đầy đủ.

![Bảng điều khiển POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Bước 1: Bật POS cho một vị trí cửa hàng

Các thiết bị POS được gắn với một vị trí cửa hàng vật lý. Trong Spwig, các vị trí cửa hàng là các kho được đánh dấu là vị trí bán lẻ.

1. Điều hướng đến **Catalog > Warehouses** trong thanh bên quản trị của bạn.
2. Mở kho mà bạn muốn sử dụng làm cửa hàng, hoặc tạo một kho mới.
3. Bật công tắc **Retail location** và nhập **POS display name** (ví dụ: "Cửa hàng High Street"). Tên này sẽ xuất hiện trên hóa đơn và trình chọn thiết bị.
4. Lưu kho.

Nếu bạn có nhiều cửa hàng hoặc muốn nhóm chúng lại để báo cáo theo khu vực, hãy tạo một **Store Group** trước tại **POS > Store Groups**, sau đó gán mỗi kho cho nhóm đó. Nhóm cửa hàng cho phép bạn thiết lập tiền tệ, múi giờ và mẫu hóa đơn chung mà tất cả các vị trí trong nhóm sẽ kế thừa.

## Bước 2: Tạo hoặc xác minh ít nhất một tài khoản nhân viên có quyền truy cập POS

Nhân viên của bạn đăng nhập vào POS bằng cùng thông tin xác thực mà họ sử dụng cho Spwig admin. Bất kỳ tài khoản nhân viên nào có trạng thái **Active** và ít nhất quyền `pos_admin` đều có thể truy cập POS.

Để kiểm tra hoặc cấp quyền truy cập, hãy đến **Settings > Staff Management**, mở tài khoản của nhân viên và xác nhận họ đã được gán vai trò POS phù hợp. Không cần tài khoản POS riêng biệt.

> **Đăng nhập hai yếu tố tại quầy thu ngân:** nếu tài khoản sử dụng đăng nhập hai yếu tố, quầy thu ngân sẽ yêu cầu mã từ ứng dụng xác thực sau mật khẩu. Mã khôi phục cũng hoạt động.

## Bước 3: Đăng ký thiết bị POS đầu tiên của bạn

Một thiết bị (terminal) đại diện cho một máy thu ngân hoặc thiết bị đơn lẻ. Bạn đăng ký nó trong admin, sau đó ghép nối một thiết bị vật lý với nó bằng mã ghép nối dùng một lần.

1. Điều hướng đến **POS > POS Terminals** và nhấp vào **+ Add POS Terminal**.
2. Đặt tên cho thiết bị (ví dụ: "Quầy thu ngân chính") và gán nó cho vị trí cửa hàng mà bạn đã bật ở Bước 1.
3. Lưu thiết bị. Spwig sẽ tạo một **mã ghép nối 8 ký tự** — bạn sẽ thấy nó trên trang chi tiết của thiết bị.
4. Trên thiết bị mà bạn muốn sử dụng làm máy thu ngân, mở trình duyệt và truy cập `/pos/`.
5. Nhập mã ghép nối khi được yêu cầu. Thiết bị bây giờ đã được liên kết với thiết bị này.

Mã ghép nối chỉ dùng một lần. Nếu bạn cần ghép nối lại thiết bị, hãy mở thiết bị trong admin và nhấp vào **Regenerate pairing code**.

Để biết các tùy chọn cấu hình phần cứng (máy in hóa đơn, máy quét mã vạch, ngăn kéo tiền mặt), xem [POS Terminal Setup](pos-terminal-setup).

## Bước 4: Cấu hình nhà cung cấp thanh toán

Nhà cung cấp thanh toán kết nối các máy đọc thẻ của bạn với mạng thanh toán như Stripe Terminal hoặc Square. Sử dụng trình hướng dẫn cài đặt 5 bước để nhập thông tin xác thực của bạn.

1. Điều hướng đến **POS > Payment Providers** và nhấp vào **Configure provider**.
2. Trình hướng dẫn mở tại `/admin/pos/terminal-provider/wizard/step1/`.

![Trình hướng dẫn nhà cung cấp thanh toán](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Chọn nhà cung cấp của bạn (ví dụ: **Stripe Terminal**) và làm theo hướng dẫn trên màn hình qua năm bước: chọn nhà cung cấp → hướng dẫn cài đặt → nhập thông tin đăng nhập → kiểm tra kết nối → cấu hình vị trí.
4.

Một nhãn **Kết nối** màu xanh lá xác nhận việc tích hợp đã hoạt động.

Nếu bạn chỉ cần tiền mặt và nhập thẻ thủ công, hãy chọn **Thủ công** làm nhà cung cấp — không cần thông tin đăng nhập.

Để xem các trường thông tin chi tiết cho mỗi nhà cung cấp được hỗ trợ, xem [Cài đặt Nhà cung cấp Thanh toán POS](pos-payment-provider-setup).

## Bước 5: Kết nối máy đọc thẻ

Khi đã kết nối nhà cung cấp thanh toán, bạn có thể kết nối một thiết bị máy đọc thẻ vật lý với một trong các terminal của bạn bằng trình hướng dẫn máy đọc 3 bước.

1. Điều hướng đến **POS > Máy đọc thẻ** và nhấn **Thêm máy đọc**.
2. Trình hướng dẫn máy đọc bắt đầu tại `/admin/pos/reader/wizard/step1/`.
3. Chọn nhà cung cấp của bạn, sau đó chọn **Đăng ký thiết bị mới** (nhập mã được hiển thị trên màn hình máy đọc) hoặc **Phát hiện thiết bị đã tồn tại** (Spwig sẽ truy xuất các thiết bị đã đăng ký với nhà cung cấp).
4. Ở bước cuối cùng, gán máy đọc cho terminal bạn đã tạo ở Bước 3.

Mỗi terminal chỉ hỗ trợ một máy đọc thẻ được gán. Bạn có thể thay đổi máy đọc bất kỳ lúc nào từ danh sách Máy đọc thẻ.

## Bước 6: Thiết kế hóa đơn của bạn (tùy chọn cho ngày đầu tiên)

Spwig tạo mẫu hóa đơn mặc định tự động. Bạn có thể bắt đầu bán hàng ngay lập tức mà không cần chỉnh sửa — hóa đơn mặc định in tên cửa hàng, địa chỉ, danh sách mặt hàng bán, phương thức thanh toán và phần chân trang "Cảm ơn bạn đã mua hàng!".

Khi bạn sẵn sàng tùy chỉnh, hãy đến **POS > Mẫu hóa đơn**. Các tùy chọn bao gồm logo của bạn, số ID thuế, mã QR quảng cáo, chính sách hoàn trả, và chiều rộng giấy (58mm hoặc 80mm cho máy in nhiệt). Bạn có thể tạo các mẫu riêng biệt cho từng cửa hàng hoặc nhóm cửa hàng.

## Bước 7: Mở ca làm việc đầu tiên của bạn

Các ca làm việc theo dõi ai đã xử lý doanh số và số tiền mặt nên có trong hộp. Các nhân viên bán hàng mở và đóng ca làm việc trên chính thiết bị POS.

1. Trên thiết bị đã kết nối, truy cập `/pos/` và đăng nhập bằng thông tin tài khoản nhân viên của bạn.
2. Chọn terminal và vị trí cửa hàng.
3. Spwig sẽ yêu cầu bạn **đếm số tiền mặt ban đầu** — nhập số tiền mặt đã có trong hộp (nhập `0` nếu hộp trống).
4. Nhấn **Mở ca**. Máy quét thanh toán hiện tại đã sẵn sàng để bán hàng.

Để tìm hiểu đầy đủ về các ca làm việc, các chuyển động tiền mặt và báo cáo đối soát, xem [Quản lý các ca làm việc POS](pos-shifts).

## Bước 8: Thực hiện giao dịch đầu tiên của bạn

Một khi ca làm việc đã mở, việc bán hàng là điều đơn giản:

1. Tìm kiếm sản phẩm theo tên, quét mã vạch hoặc duyệt danh mục để thêm mặt hàng vào giỏ hàng.
2. Áp dụng khuyến mãi hoặc mã phiếu giảm giá nếu cần thiết.
3. Nhấn **Tính tiền** để bắt đầu thanh toán. Chọn phương thức thanh toán (tiền mặt, thẻ qua máy đọc, hoặc thanh toán nhiều phương thức).
4. Đối với thanh toán bằng thẻ, máy đọc sẽ yêu cầu khách hàng chạm hoặc chèn thẻ của họ.
5. Hóa đơn được in tự động (hoặc hiển thị tùy chọn hóa đơn kỹ thuật số). Đơn hàng được lưu vào lịch sử đơn hàng của bạn theo thời gian thực.

## Bước 9: Đóng ca làm việc vào cuối ngày

Việc đóng ca làm việc sẽ khóa máy quét và tạo ra báo cáo tổng hợp đối soát.

1. Từ menu POS, nhấn **Đóng ca**.
2. Đếm số tiền mặt trong hộp và nhập tổng số tiền khi được yêu cầu.
3. Spwig tính toán số tiền mặt mong đợi dựa trên số tiền mặt ban đầu, doanh số tiền mặt, và bất kỳ chuyển động tiền mặt nào trong ca, và hiển thị cho bạn sự chênh lệch.
4. Xác nhận để đóng ca. Báo cáo ca làm việc sẽ được lưu và hiển thị trong **POS > Ca làm việc** trong bảng điều khiển của bạn.

Ghi nhận bất kỳ khoản tiền mặt nào được rút ra hoặc thêm vào hộp trong ngày dưới dạng **chuyển động tiền mặt** (qua menu ca làm việc) thay vì điều chỉnh số tiền đóng ca — điều này giữ cho việc đối soát của bạn chính xác.

## Mẹo

- Hoàn thành các bước 1 đến 5 trước ngày đầu tiên kinh doanh của bạn.

Giữ nguyên định dạng markdown, đường dẫn hình ảnh, khối mã, và các thuật ngữ kỹ thuật.

Các bước 6 đến 9 có thể được thực hiện trong ngày.
- Sử dụng mật khẩu nhân viên mạnh nhưng dễ nhớ — nhân viên POS nhập thông tin đăng nhập tại máy thu ngân, vì vậy mật khẩu quá phức tạp sẽ làm chậm họ.
- Nếu đầu đọc thẻ không xuất hiện trực tuyến, hãy nhấp vào **Đồng bộ đầu đọc** trên trang Đầu đọc thẻ để lấy trạng thái mới nhất từ nhà cung cấp của bạn.
- Kiểm tra toàn bộ quy trình (mở ca → bán hàng → hóa đơn → đóng ca) bằng một giao dịch kiểm tra $0.01 trước thời kỳ kinh doanh bận rộn của bạn.
- POS hoạt động ngoại tuyến cho các giao dịch tiền mặt cơ bản.

Thanh toán bằng máy POS yêu cầu kết nối internet để phê duyệt.
- Bạn có thể có nhiều máy POS tại một địa điểm cửa hàng — thêm một bản ghi máy POS mới trong admin và ghép nối nó với một thiết bị khác.