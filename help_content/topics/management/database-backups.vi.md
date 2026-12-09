---
title: Sao lưu cơ sở dữ liệu
---

Việc sao lưu định kỳ bảo vệ dữ liệu cửa hàng của bạn — đơn hàng, khách hàng, sản phẩm và cấu hình — khỏi các sự cố phần cứng, xóa nhầm và các sự kiện bất ngờ khác. Hệ thống sao lưu của Spwig cho phép bạn tạo bản sao lưu theo yêu cầu, thiết lập lịch tự động, tải xuống bản sao lưu cục bộ, khôi phục từ bất kỳ bản sao lưu nào đã lưu và sao chép bản sao lưu đến các đích lưu trữ từ xa như Amazon S3 hoặc Google Drive.

Điều hướng đến **Quản lý > Chỉ số hệ thống** và sử dụng các liên kết trên thanh công cụ để truy cập các công cụ sao lưu.

![Bảng điều khiển hệ thống với các công cụ sao lưu](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Tạo bản sao lưu thủ công

Chạy bản sao lưu bất kỳ lúc nào trước khi thực hiện các thay đổi quan trọng — chẳng hạn như nhập sản phẩm, cập nhật giao diện hoặc nâng cấp nền tảng.

1. Điều hướng đến **Quản lý > Chỉ số hệ thống**
2. Nhấp vào **Tạo bản sao lưu đầy đủ** từ thanh công cụ
3. Nhập **Tên** mô tả cho bản sao lưu (ví dụ: `before-july-import`)
4. Chọn **Loại bản sao lưu**:
   - **Hệ thống đầy đủ** — cơ sở dữ liệu, tất cả các tệp phương tiện và các tệp của sản phẩm có thể tải xuống (được khuyến nghị). Nếu được mã hóa, còn bao gồm cả cài đặt và khóa của máy chủ
   - **Chỉ cơ sở dữ liệu** — chỉ dữ liệu cửa hàng, không bao gồm hình ảnh và tệp đã tải lên. Sử dụng tùy chọn này nếu cửa hàng của bạn lưu các tệp phương tiện trong S3: các bản sao lưu khác không bao gồm những tệp đó
5. Tùy chọn bật **Mã hóa bản sao lưu** (xem [Mã hóa bản sao lưu](#encrypting-backups))
6. Nhấp vào **Bắt đầu sao lưu**

Spwig tạo bản sao lưu trong nền. Một chỉ báo tiến trình hiển thị giai đoạn hiện tại. Khi hoàn tất, bản sao lưu sẽ xuất hiện trên trang **Khôi phục** cùng với kích thước tệp. Nếu không có đủ dung lượng đĩa trống, bản sao lưu sẽ dừng lại trước khi bắt đầu và cho bạn biết cần bao nhiêu dung lượng.

## Tải xuống bản sao lưu

Bạn có thể tải xuống bất kỳ bản sao lưu nào đã hoàn thành để giữ một bản sao cục bộ trên máy tính của mình.

1. Điều hướng đến **Quản lý > Chỉ số hệ thống**
2. Nhấp vào **Khôi phục** từ thanh công cụ
3. Nhấp vào nút tải xuống bên cạnh bản sao lưu

Tệp bản sao lưu sẽ được tải xuống dưới dạng một tệp nén. Lưu trữ nó ở một nơi an toàn — trên một thiết bị riêng biệt hoặc lưu trữ đám mây — để bạn có một bản sao độc lập với máy chủ của mình. Nó chứa thông tin chi tiết của khách hàng của bạn, vì vậy hãy giữ bí mật.

## Lập lịch sao lưu tự động

Các bản sao lưu tự động chạy trong nền mà không cần bất kỳ hành động nào từ bạn, vì vậy dữ liệu của bạn được bảo vệ ngay cả khi bạn quên tạo bản sao lưu thủ công.

1. Điều hướng đến **Quản lý > Chỉ số hệ thống**
2. Nhấp vào **Lịch sao lưu**
3. Đánh dấu vào **Bật sao lưu tự động**
4. Đặt **Tần suất**:
   - **Hàng ngày** — chạy một lần mỗi ngày vào thời gian bạn chỉ định
   - **Hàng tuần** — chạy một lần mỗi tuần vào ngày bạn chọn
   - **Hàng tháng** — chạy vào một ngày cụ thể trong tháng
5. Đặt **Thời gian** bản sao lưu nên chạy (thời gian máy chủ, thường là UTC — 03:00 sáng là một thời điểm ít lưu lượng tốt)
6. Chọn **Loại bản sao lưu** (Hệ thống đầy đủ hoặc Chỉ cơ sở dữ liệu)
7. Đặt **Số ngày giữ lại** — các bản sao lưu cũ hơn số ngày này sẽ bị xóa tự động (mặc định: 30 ngày). Bản sao lưu tốt nhất gần đây nhất luôn được giữ lại. Một bản sao lưu đầy đủ có kích thước xấp xỉ bằng tệp phương tiện của bạn, vì vậy 30 bản có thể lấp đầy một máy chủ nhỏ
8. Tùy chọn đánh dấu vào **Mã hóa bản sao lưu** để mã hóa tệp bản sao lưu khi lưu trữ
9. Nếu bạn đã cấu hình các đích lưu trữ từ xa, hãy chọn chúng dưới **Các đích từ xa** để tự động tải lên các bản sao lưu theo lịch
10. Nhấp vào **Lưu lịch**

Con dấu thời gian **Lần chạy tiếp theo** được cập nhật ngay lập tức và hiển thị thời điểm bản sao lưu tự động tiếp theo sẽ diễn ra.

## Mã hóa bản sao lưu

Bản sao lưu được mã hóa chỉ có thể được mở bằng mật khẩu sao lưu của bạn. Chúng tôi khuyến nghị điều này, đặc biệt là nếu bạn tải xuống các bản sao lưu hoặc gửi chúng đến lưu trữ từ xa. Chỉ các bản sao lưu được mã hóa mới chứa cài đặt và khóa của máy chủ, mà một máy chủ mới cần để đọc mật khẩu thanh toán và email đã lưu của bạn.

1.

Thêm một dòng vào tệp `.env` trên máy chủ của bạn: `BACKUP_PASSPHRASE=` theo sau là một mật khẩu dài
2.

Áp dụng thay đổi.

Trong thư mục chứa tệp `.env`, thường là `/opt/spwig`, chạy `docker compose up -d && docker compose restart nginx`.

Chỉ khởi động lại cửa hàng là chưa đủ, vì nó không đọc lại tệp `.env`.

Cửa hàng sẽ không khả dụng trong một hoặc hai phút
3. **Giữ một bản sao của mật khẩu ở nơi khác ngoài máy chủ.** Nếu không có nó, không ai có thể mở các bản sao lưu được mã hóa của bạn, kể cả đội ngũ hỗ trợ Spwig

Bạn có thể mở một bản sao lưu được mã hóa mà không cần Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Khôi phục từ bản sao lưu

Việc khôi phục sẽ thay thế dữ liệu cửa hàng hiện tại của bạn bằng nội dung của bản sao lưu. Sử dụng tính năng này để khắc phục mất dữ liệu hoặc để hoàn tác các thay đổi không mong muốn.

> **Quan trọng:** Việc khôi phục sẽ thay thế tất cả dữ liệu hiện tại bằng dữ liệu từ bản sao lưu. Cửa hàng của bạn sẽ được đặt ở chế độ bảo trì trong quá trình khôi phục. Hãy thông báo cho đội ngũ của bạn trước khi thực hiện khôi phục.

1. Điều hướng đến **Quản lý > Chỉ số hệ thống**
2. Nhấp vào **Khôi phục** từ thanh công cụ
3. Danh sách khôi phục hiển thị tất cả các bản sao lưu khả dụng cùng với ngày tháng và kích thước của chúng
4. Nhấp vào **Khôi phục** bên cạnh bản sao lưu bạn muốn sử dụng
5. Chọn xem có bỏ qua cơ sở dữ liệu hay các tệp phương tiện hay không
6. Gõ `RESTORE`, sau đó nhấp vào **Bắt đầu khôi phục**

Spwig sẽ đóng cửa hàng, bao gồm cả API và các tác vụ nền, để không có đơn hàng hoặc thanh toán mới nào được thực hiện. Nó tạo một bản sao lưu an toàn của cửa hàng hiện tại, để bạn có thể hoàn tác việc khôi phục. Sau đó, nó tải bản sao lưu của bạn vào một cơ sở dữ liệu thứ hai và chỉ chuyển sang cơ sở dữ liệu đó khi quá trình này thành công. Nếu có điều gì đó thất bại trước khi chuyển đổi, dữ liệu cửa hàng của bạn sẽ không thay đổi và cửa hàng sẽ mở lại.

Điều cần biết:

- Các đơn hàng được đặt sau khi tạo bản sao lưu sẽ không có trong cửa hàng đã khôi phục. Chúng nằm trong bản sao lưu an toàn
- Các khoản thanh toán đã thực hiện kể từ bản sao lưu cũng không có trong cửa hàng đã khôi phục, và nhà cung cấp thanh toán của bạn sẽ không báo cáo lại chúng. Hãy so sánh các khoản thanh toán trong bảng điều khiển của nhà cung cấp với các đơn hàng của bạn, bắt đầu từ ngày tạo bản sao lưu
- Các hình ảnh được thêm sau bản sao lưu sẽ được giữ lại
- Mọi người đều phải đăng nhập lại
- **Các tác vụ tự động vẫn ở trạng thái tạm dừng** cho đến khi bạn tiếp tục chúng: thanh toán định kỳ, chi trả, chiến dịch lên lịch, hành trình khách hàng, email thẻ quà tặng và lời nhắc. Cửa hàng đã khôi phục không biết những gì đã xảy ra sau khi bản sao lưu được tạo, và sẽ thực hiện lại chúng. Mọi trang quản trị đều hiển thị một thông báo với liên kết cho bạn biết điều gì cần kiểm tra trước. Các gói đăng ký sẽ giữ nguyên trạng thái như hiện tại, không phải như trong bản sao lưu: một gói đã được thanh toán, tạm dừng hoặc hủy kể từ đó sẽ không bị tính phí lại. Thông báo liệt kê những gói đã bị hủy hoặc tạm dừng, để bạn có thể kích hoạt lại bất kỳ gói nào đã bị dừng do nhầm lẫn. Nếu một khách hàng đã thay đổi thẻ hoặc tiện ích bổ sung sau bản sao lưu, hãy kiểm tra gói đăng ký của họ trước khi tiếp tục
- Một vài email có thể được gửi lại lần thứ hai: những email đang chờ được gửi khi bản sao lưu được tạo, và các thông báo hàng có sẵn trở lại
- Các cài đặt máy chủ trong bản sao lưu sẽ không được áp dụng. Chúng ở đó để thiết lập một máy chủ mới
- Cơ sở dữ liệu bị thay thế sẽ được giữ trên máy chủ trong tối đa 7 ngày, trong trường hợp có điều gì đó bị thiếu. Đội ngũ hỗ trợ Spwig có thể giúp bạn kiểm tra trong đó
- Trang Khôi phục hiển thị cách lần khôi phục cuối cùng kết thúc. Nếu nó nói rằng cần khởi động lại cửa hàng, hãy chạy `docker compose restart` trong thư mục của cửa hàng

### Khôi phục trên một máy chủ mới

1. Cài đặt cùng phiên bản Spwig, hoặc một phiên bản mới hơn
2. Nếu bản sao lưu được mã hóa, hãy mở nó và tìm `config/keys.env`. Sử dụng các dòng của nó để thay thế các dòng tương ứng trong tệp `.env` của máy chủ mới, sau đó chạy `docker compose up -d && docker compose restart nginx`. Nếu không có chúng, các mật khẩu thanh toán và email đã lưu sẽ không thể đọc được
3. Sao chép tệp bản sao lưu vào container `celery`, ví dụ `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Chạy `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Các gói đăng ký đã bị xóa sau khi bản sao lưu được tạo sẽ hoạt động trở lại: hãy hủy chúng trước khi tiếp tục các tác vụ tự động
5. Khởi động lại cửa hàng bằng `docker compose restart`
6. So sánh các khoản thanh toán, hoàn tiền và chi trả kể từ bản sao lưu với nhà cung cấp thanh toán của bạn, sau đó tiếp tục các tác vụ tự động trong trang quản trị
7. Kích hoạt lại giấy phép của bạn và cài đặt lại các tiện ích bổ sung thanh toán, vận chuyển và giao diện từ thị trường ứng dụng

Chỉ khôi phục tệp sao lưu mà bạn tin tưởng.

Một tệp do người khác tạo có thể thay đổi bất kỳ thứ gì trong cửa hàng của bạn.

## Thiết lập lưu trữ từ xa

Lưu trữ từ xa tự động sao chép các bản sao lưu của bạn đến một vị trí bên ngoài — Amazon S3, Google Drive, Dropbox hoặc một máy chủ SFTP. Điều này bảo vệ bạn khỏi các sự cố ở cấp độ máy chủ.

1. Điều hướng đến **Quản lý > Chỉ số hệ thống**
2. Nhấp vào **Lưu trữ từ xa**
3. Nhấp vào **Thêm vị trí đích**
4. Trình hướng dẫn thiết lập sẽ dẫn bạn qua ba bước:
   - **Bước 1**: Chọn loại lưu trữ (S3, Google Drive, Dropbox hoặc SFTP)
   - **Bước 2**: Nhập thông tin xác thực cho nhà cung cấp bạn đã chọn (xem chi tiết bên dưới)
   - **Bước 3**: Đặt tên cho vị trí đích và kiểm tra kết nối
5. Sau khi kiểm tra kết nối thành công, nhấp vào **Lưu**

### Amazon S3 (và các dịch vụ tương thích S3)

Bạn sẽ cần:
- **Access Key ID** và **Secret Access Key** từ người dùng AWS IAM của bạn
- **Tên Bucket** — bucket S3 để tải lên các bản sao lưu
- **Khu vực** — khu vực AWS nơi bucket được đặt (ví dụ: `us-east-1`)
- Tùy chọn một **Tiền tố** (đường dẫn thư mục bên trong bucket, ví dụ: `spwig-backups/`)

Các dịch vụ tương thích S3 (Backblaze B2, Wasabi, MinIO, v.v.) hoạt động theo cách tương tự — nhập URL điểm cuối tùy chỉnh khi được yêu cầu.

### Google Drive

Nhấp vào **Kết nối với Google** ở bước thông tin xác thực. Spwig sẽ mở một cửa sổ Google OAuth — đăng nhập và cấp quyền tải lên tệp. Không cần sao chép thông tin xác thực thủ công.

### Dropbox

Nhấp vào **Kết nối với Dropbox** ở bước thông tin xác thực. Đăng nhập vào Dropbox và phê duyệt quyền truy cập. Các bản sao lưu sẽ được tải lên thư mục `Apps/Spwig` trong Dropbox của bạn.

### SFTP

Bạn sẽ cần:
- **Tên máy chủ** của máy chủ SFTP của bạn
- **Cổng** (mặc định: 22)
- **Tên người dùng** và **Mật khẩu** (hoặc khóa riêng tư SSH)
- **Đường dẫn từ xa** — thư mục trên máy chủ để tải lên các bản sao lưu

### Đặt vị trí đích làm mặc định

Trên trang **Lưu trữ từ xa**, nhấp vào công tắc bên cạnh bất kỳ vị trí đích nào để đặt nó làm **mặc định**. Vị trí đích mặc định sẽ tự động nhận mọi bản sao lưu — thủ công và theo lịch — mà không cần phải chọn nó mỗi lần.

## Mẹo

- Chạy một bản sao lưu thủ công trước mỗi thay đổi quan trọng: nhập sản phẩm, chỉnh sửa giao diện, nâng cấp nền tảng hoặc các chiến dịch giảm giá
- Lên lịch sao lưu hàng ngày vào thời điểm ít lưu lượng (ví dụ: 03:00 sáng) để giảm thiểu tác động hiệu năng
- Thiết lập ít nhất một vị trí lưu trữ từ xa để các bản sao lưu vẫn tồn tại ngay cả khi chính máy chủ gặp sự cố
- Cài đặt **Số ngày giữ lại** kiểm soát thời gian lưu giữ các bản sao lưu cục bộ — 30 ngày là mặc định hợp lý cho hầu hết các cửa hàng, nhưng hãy tăng lên nếu dung lượng lưu trữ cho phép
- Sau khi khôi phục, kiểm tra một vài đơn hàng và sản phẩm để xác nhận dữ liệu có vẻ chính xác