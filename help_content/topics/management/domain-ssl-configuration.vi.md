---
title: Cấu hình tên miền & SSL
---

Hướng dẫn này giải thích cách kết nối tên miền tùy chỉnh với cửa hàng Spwig của bạn và thiết lập chứng chỉ SSL để truy cập HTTPS an toàn. Bạn có thể cấu hình tên miền trong quá trình cài đặt hoặc thêm sau đó.

> **Ai có thể thay đổi điều này:** Tên miền & SSL kiểm soát địa chỉ web và chứng chỉ bảo mật của cửa hàng bạn, vì vậy chỉ tài khoản superuser (chủ cửa hàng) mới có thể quản lý. Không có vai trò nhân viên nào được cấp quyền truy cập, và nhân viên sẽ không nhìn thấy tab **Tên miền & SSL** trong Cài đặt trang web.

## Thêm tên miền sau khi cài đặt

Nếu bạn đã cài đặt Spwig mà không có tên miền (sử dụng địa chỉ IP của máy chủ), bạn có thể thêm một tên miền bất kỳ lúc nào.

### Bước 1: Thiết lập DNS

Với nhà đăng ký tên miền hoặc nhà cung cấp DNS của bạn:

1. Tạo một **bản ghi A** trỏ tên miền (hoặc tên miền con) của bạn đến địa chỉ IP của máy chủ
2. Nếu sử dụng tên miền con như `shop.example.com`, hãy tạo bản ghi A cho `shop`
3. Chờ DNS lan truyền — điều này thường mất từ 5 đến 60 phút

Kiểm tra xem bản ghi DNS có hoạt động không:

```bash
dig +short shop.example.com
```

Điều này nên trả về địa chỉ IP của máy chủ của bạn.

### Bước 2: Chạy script cấu hình tên miền

SSH vào máy chủ của bạn và điều hướng đến thư mục cài đặt Spwig:

```bash
./configure-domain.sh
```

Script sẽ:

1. Yêu cầu nhập tên miền của bạn
2. Xác minh DNS đang trỏ đến máy chủ của bạn
3. Cập nhật cấu hình của cửa hàng
4. Lấy chứng chỉ SSL miễn phí từ Let's Encrypt
5. Cấu hình máy chủ web để sử dụng HTTPS
6. Khởi động lại các dịch vụ liên quan

Cửa hàng của bạn giờ có thể truy cập tại `https://yourdomain.com`.

### Bước 3: Cập nhật cài đặt cửa hàng

Sau khi thêm tên miền, đăng nhập vào bảng quản trị của bạn và chuyển đến **Cài đặt cửa hàng**. Xác minh rằng **URL cửa hàng** khớp với tên miền mới của bạn. Điều này đảm bảo rằng email, hóa đơn và liên kết sử dụng địa chỉ chính xác.

## Chứng chỉ SSL

### SSL tự động (Let's Encrypt)

Trong **chế độ độc lập**, trình cài đặt tự động lấy chứng chỉ SSL miễn phí từ Let's Encrypt. Những chứng chỉ này:

- Được tất cả các trình duyệt chính thống tin tưởng
- Có hiệu lực trong 90 ngày
- Được gia hạn tự động — một kiểm tra gia hạn được chạy hàng ngày, và chứng chỉ sẽ được gia hạn khi còn ít hơn 30 ngày
- Bao phủ chính xác tên miền của bạn (ví dụ: `shop.example.com`)

Bạn không cần phải quản lý việc gia hạn thủ công.

### Chứng chỉ tự ký

Trong một số trường hợp, Spwig sử dụng chứng chỉ tự ký thay thế:

- Cài đặt ở **chế độ cục bộ** (phát triển/kiểm thử)
- Khi Let's Encrypt không thể tiếp cận máy chủ của bạn (tường lửa chặn cổng 80, DNS chưa lan truyền)
- Khi không có tên miền nào được cấu hình (truy cập chỉ bằng IP)

Chứng chỉ tự ký mã hóa lưu lượng dữ liệu nhưng không được trình duyệt tin tưởng — khách truy cập sẽ thấy cảnh báo bảo mật. Điều này có thể chấp nhận được cho việc kiểm thử nhưng không nên được sử dụng trong môi trường sản xuất.

### SSL ở chế độ Sidecar

Trong **chế độ sidecar**, máy chủ web hiện có của bạn (Apache, Nginx, Caddy, v.v.) xử lý việc kết thúc SSL. Spwig chạy trên một cổng HTTP phía sau proxy của bạn. Hãy cấu hình SSL trên máy chủ web chính của bạn như bình thường.

Trình cài đặt tạo ra một khối cấu hình proxy mà bạn có thể thêm vào máy chủ web của mình. Đối với Nginx, nó trông tương tự như:

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Thay đổi tên miền của bạn

Để chuyển sang một tên miền khác:

1. Thiết lập DNS cho tên miền mới (bản ghi A trỏ đến máy chủ của bạn)
2. Chạy `./configure-domain.sh` một lần nữa với tên miền mới
3. Script sẽ cập nhật tất cả cấu hình, lấy chứng chỉ mới và khởi động lại các dịch vụ
4. Cập nhật **Cài đặt cửa hàng** trong bảng quản trị với URL mới

Tên miền cũ của bạn sẽ ngừng hoạt động một khi cấu hình được cập nhật.

## Khắc phục sự cố

### "Xác minh DNS thất bại"

Script configure-domain kiểm tra xem tên miền của bạn có trỏ đến máy chủ của bạn trước khi yêu cầu chứng chỉ. Nếu kiểm tra này thất bại:

- Xác minh bản ghi A chính xác bằng lệnh `dig +short yourdomain.com`
- Chờ thêm vài phút để DNS được cập nhật
- Kiểm tra xem bạn có đang cấu hình đúng tên miền hoặc tên miền con (không phải tên miền toàn cục) hay không

### "Đã đạt giới hạn yêu cầu chứng chỉ của Let's Encrypt"

Let's Encrypt giới hạn số lượng yêu cầu chứng chỉ cho mỗi tên miền mỗi tuần là 5. Nếu bạn đạt giới hạn này:

- Chờ 7 ngày trước khi thử lại
- Sử dụng một tên miền con khác trong thời gian chờ
- Cửa hàng vẫn có thể truy cập được qua HTTP hoặc với chứng chỉ tự ký kết trong khi bạn chờ

### "Cổng 80 không thể truy cập được"

Let's Encrypt phải kết nối đến máy chủ của bạn trên cổng 80 để xác minh quyền sở hữu tên miền. Đảm bảo rằng:

- Bộ lọc tường lửa của bạn cho phép kết nối TCP đầu vào trên cổng 80
- Không có ứng dụng nào khác chặn cổng 80
- Nhóm bảo mật hoặc tường lửa mạng của nhà cung cấp đám mây của bạn cho phép cổng 80

### Lỗi tái cấp chứng chỉ

Nếu việc tái cấp tự động thất bại, chứng chỉ sẽ hết hạn sau 90 ngày. Để tái cấp thủ công:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Kiểm tra nhật ký tái cấp để biết chi tiết nếu quá trình này thất bại. Lý do phổ biến nhất là cổng 80 bị chặn bởi tường lửa sau khi cài đặt ban đầu.