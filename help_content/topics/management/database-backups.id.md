---
title: Cadangan Basis Data
---

Cadangan berkala melindungi data toko Anda — pesanan, pelanggan, produk, dan konfigurasi — dari kerusakan perangkat keras, penghapusan yang salah, dan kejadian tak terduga lainnya. Sistem cadangan Spwig memungkinkan Anda membuat cadangan secara on-demand, menetapkan jadwal otomatis, mengunduh cadangan secara lokal, memulihkan dari setiap cadangan yang tersimpan, dan menyalin cadangan ke tujuan penyimpanan jarak jauh seperti Amazon S3 atau Google Drive.

Navigasi ke **Manajemen > Metrik Sistem** dan gunakan tautan toolbar untuk mengakses alat cadangan.

![Dashboard Sistem dengan alat cadangan](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Membuat cadangan manual

 Jalankan cadangan kapan saja sebelum membuat perubahan signifikan — seperti impor produk, pembaruan tema, atau peningkatan platform.

1. Navigasi ke **Manajemen > Metrik Sistem**
2. Klik **Buat Cadangan Lengkap** dari toolbar
3. Masukkan **Nama** yang deskriptif untuk cadangan (misalnya, `sebelum-impor-juli`)
4. Pilih **Jenis Cadangan**:
   - **Sistem Lengkap** — basis data, semua file media, dan file produk yang dapat diunduh (direkomendasikan). Jika terenkripsi, juga termasuk pengaturan dan kunci server
   - **Hanya Basis Data** — data toko saja, tanpa gambar dan file yang diunggah. Gunakan ini jika toko Anda menyimpan file media di S3, cadangan lain tidak termasuk file tersebut
5. Secara opsional aktifkan **Enkripsi Cadangan** (lihat [Mengenkripsi cadangan](#mengenkripsi-cadangan))
6. Klik **Mulai Cadangan**

Spwig membuat cadangan di latar belakang. Indikator proses menunjukkan tahap saat ini. Ketika selesai, cadangan muncul di halaman **Pulihkan** dengan ukuran file-nya. Jika tidak cukup ruang disk, cadangan berhenti sebelum memulai dan memberi tahu Anda seberapa banyak yang dibutuhkan.

## Mengunduh cadangan

Anda dapat mengunduh setiap cadangan yang selesai untuk menyimpan salinan lokal di komputer Anda.

1. Navigasi ke **Manajemen > Metrik Sistem**
2. Klik **Pulihkan** dari toolbar
3. Klik tombol unduh di sebelah cadangan

File cadangan diunduh sebagai arsip yang dikompresi. Simpan di tempat yang aman — pada perangkat terpisah atau penyimpanan awan — sehingga Anda memiliki salinan yang terpisah dari server Anda. File ini berisi detail pelanggan Anda, jadi jaga kerahasiaannya.

## Menjadwalkan cadangan otomatis

Cadangan otomatis berjalan di latar belakang tanpa tindakan dari Anda, sehingga data Anda dilindungi bahkan jika Anda lupa membuat cadangan manual.

1. Navigasi ke **Manajemen > Metrik Sistem**
2. Klik **Jadwal Cadangan**
3. Centang **Aktifkan Cadangan Otomatis**
4. Tetapkan **Frekuensi**:
   - **Harian** — berjalan sekali sehari pada waktu yang Anda tentukan
   - **Mingguan** — berjalan sekali seminggu pada hari yang Anda pilih
   - **Bulanan** — berjalan pada hari tertentu setiap bulan
5. Tetapkan **Waktu** kapan cadangan harus berjalan (waktu server, biasanya UTC — 03:00 AM adalah waktu rendah lalu lintas yang baik)
6. Pilih **Jenis Cadangan** (Sistem Lengkap atau Hanya Basis Data)
7. Tetapkan **Hari Retensi** — cadangan yang lebih tua dari hari ini akan dihapus secara otomatis (default: 30 hari). Cadangan terbaru yang baik selalu disimpan. Cadangan lengkap sebesar file media Anda, jadi 30 darinya bisa memenuhi server kecil
8. Secara opsional centang **Enkripsi Cadangan** untuk mengenkripsi file cadangan saat ini
9. Jika Anda memiliki tujuan penyimpanan jarak jauh yang dikonfigurasi, pilih di bawah **Tujuan Jarak Jauh** untuk secara otomatis mengunggah cadangan yang dijadwalkan
10. Klik **Simpan Jadwal**

**Waktu Berikutnya** diperbarui secara langsung dan menunjukkan kapan cadangan otomatis berikutnya akan terjadi.

## Mengenkripsi cadangan

Cadangan yang dienkripsi hanya dapat dibuka dengan kata sandi cadangan Anda. Kami menyarankannya, terlebih jika Anda mengunduh cadangan atau mengirimkannya ke penyimpanan jarak jauh. Hanya cadangan yang dienkripsi yang berisi pengaturan dan kunci server, yang dibutuhkan server baru untuk membaca kata sandi pembayaran dan email yang tersimpan.

1.

Tambahkan baris ke file `.env` di server Anda: `BACKUP_PASSPHRASE=` diikuti oleh kata sandi panjang
2.

Terapkan perubahan tersebut.

Di folder yang memiliki file `.env`, biasanya `/opt/spwig`, jalankan `docker compose up -d && docker compose restart nginx`.

Hanya menghidupkan kembali toko tidak cukup, karena tidak membaca file .env lagi.

Toko tidak tersedia selama satu atau dua menit
3. **Simpan salinan kata sandi di tempat lain selain server.** Tanpa itu, tidak ada yang bisa membuka cadangan yang dienkripsi Anda, termasuk dukungan Spwig

Anda dapat membuka cadangan yang dienkripsi tanpa Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Memulihkan dari cadangan

Memulihkan mengganti data toko saat ini dengan isi cadangan. Gunakan ini untuk memulihkan kehilangan data atau mengembalikan perubahan yang tidak diinginkan.

> **Penting:** Memulihkan akan mengganti semua data saat ini dengan data cadangan. Toko Anda akan dimasukkan ke mode perawatan selama pemulihan. Beri tahu tim Anda sebelum menjalankan pemulihan.

1. Navigasi ke **Manajemen > Metrik Sistem**
2. Klik **Pulihkan** dari bilah alat
3. Daftar pemulihan menunjukkan semua cadangan yang tersedia dengan tanggal dan ukurannya
4. Klik **Pulihkan** di sebelah cadangan yang ingin Anda gunakan
5. Pilih apakah ingin melewatkan database atau file media
6. Ketik `RESTORE`, lalu klik **Mulai Pemulihan**

Spwig menutup toko, termasuk API-nya dan pekerjaan latar belakang, agar tidak ada pesanan atau pembayaran baru yang masuk. Ia membuat cadangan aman dari toko saat ini, sehingga Anda dapat membatalkan pemulihan. Lalu, memuat cadangan Anda ke database kedua dan hanya beralih kepadanya ketika itu berhasil. Jika sesuatu gagal sebelum beralih, data toko Anda tidak berubah, dan toko akan kembali terbuka.

Sesuatu yang baik diketahui:

- Pesanan yang dipesan setelah cadangan dibuat tidak ada di toko yang dipulihkan. Mereka ada di cadangan aman
- Pembayaran yang diambil sejak cadangan tidak ada di toko yang dipulihkan juga, dan penyedia pembayaran Anda tidak akan melaporkannya lagi. Bandingkan pembayaran di dashboard penyedia Anda dengan pesanan Anda, mulai dari tanggal cadangan
- Gambar yang ditambahkan setelah cadangan disimpan
- Semua orang harus masuk kembali
- **Pekerjaan otomatis tetap tertunda** sampai Anda melanjutkannya: pembayaran langganan, pembayaran, kampanye yang dijadwalkan, perjalanan pelanggan, email kartu hadiah, dan pengingat. Toko yang dipulihkan tidak tahu apa yang dilakukannya setelah cadangan dibuat, dan akan melakukannya lagi. Setiap halaman admin menunjukkan peringatan dengan tautan yang memberi tahu Anda apa yang harus diperiksa terlebih dahulu. Langganan tetap seperti hari ini, bukan seperti yang ada di cadangan: satu yang telah dibayar, dihentikan, atau dibatalkan sejak itu tidak akan dikenakan biaya lagi. Peringatan tersebut mendaftar yang dibatalkan atau dihentikan, sehingga Anda dapat mengaktifkan kembali yang sempat dihentikan secara salah. Jika pelanggan mengganti kartu atau tambahan mereka setelah cadangan, periksa langganan mereka sebelum Anda melanjutkan pekerjaan otomatis
- Beberapa email bisa terkirim dua kali: yang menunggu untuk dikirim saat cadangan dibuat, dan pesan kembali stok
- Pengaturan server di cadangan tidak diterapkan. Mereka ada untuk menyiapkan server baru
- Database yang diganti tetap tersimpan di server selama 7 hari, dalam hal apa pun yang hilang. Dukungan Spwig dapat membantu Anda mencarinya
- Halaman Pemulihan menunjukkan bagaimana akhir dari pemulihan terakhir. Jika menunjukkan untuk menghidupkan kembali toko, jalankan `docker compose restart` di folder toko

### Memulihkan di server baru

1. Pasang versi Spwig yang sama, atau versi yang lebih baru
2. Jika cadangan dienkripsi, buka dan temukan `config/keys.env`. Gunakan baris-barisnya untuk mengganti baris yang sama di `.env` server baru, lalu jalankan `docker compose up -d && docker compose restart nginx`. Tanpa mereka, kata sandi pembayaran dan email yang disimpan tidak dapat dibaca
3. Salin file cadangan ke dalam container `celery`, misalnya `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Jalankan `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Langganan yang dihapus setelah cadangan dibuat aktif kembali: batalkan sebelum Anda melanjutkan pekerjaan otomatis
5. Hidupkan kembali toko dengan `docker compose restart`
6. Bandingkan pembayaran, pengembalian dana, dan pembayaran sejak cadangan dengan penyedia pembayaran Anda, lalu lanjutkan pekerjaan otomatis di admin
7. Aktifkan kembali lisensi Anda, dan pasang kembali tambahan pembayaran, pengiriman, dan tema dari pasar


Hanya pulihkan file cadangan yang Anda percaya.

File yang dibuat oleh orang lain dapat mengubah apa pun di toko Anda.

## Mengatur penyimpanan jarak jauh

Penyimpanan jarak jauh secara otomatis menyalin cadangan Anda ke tujuan eksternal — Amazon S3, Google Drive, Dropbox, atau server SFTP. Ini melindungi Anda dari kegagalan tingkat server.

1. Navigasi ke **Management > System Metrics**
2. Klik **Remote Storage**
3. Klik **Add Destination**
4. Wizard pengaturan memandu Anda melalui tiga langkah:
   - **Step 1**: Pilih jenis penyimpanan Anda (S3, Google Drive, Dropbox, atau SFTP)
   - **Step 2**: Masukkan kredensial untuk penyedia yang Anda pilih (lihat detail di bawah)
   - **Step 3**: Beri nama tujuan dan uji koneksi
5. Setelah uji koneksi berhasil, klik **Save**

### Amazon S3 (dan layanan yang kompatibel dengan S3)

Anda akan membutuhkan:
- **Access Key ID** dan **Secret Access Key** dari pengguna AWS IAM Anda
- **Bucket Name** — bucket S3 untuk mengunggah cadangan
- **Region** — region AWS tempat bucket berada (misalnya, `us-east-1`)
- Secara opsional, **Prefix** (jalur folder di dalam bucket, misalnya, `spwig-backups/`)

Layanan yang kompatibel dengan S3 (Backblaze B2, Wasabi, MinIO, dll.) bekerja dengan cara yang sama — masukkan URL endpoint kustom saat diminta.

### Google Drive

Klik **Connect with Google** pada langkah kredensial. Spwig membuka jendela Google OAuth — masuk dan berikan izin untuk mengunggah file. Tidak perlu menyalin kredensial secara manual.

### Dropbox

Klik **Connect with Dropbox** pada langkah kredensial. Masuk ke Dropbox dan setujui akses. Cadangan diunggah ke folder `Apps/Spwig` di Dropbox Anda.

### SFTP

Anda akan membutuhkan:
- **Hostname** server SFTP Anda
- **Port** (default: 22)
- **Username** dan **Password** (atau kunci privat SSH)
- **Remote Path** — direktori di server untuk mengunggah cadangan

### Menetapkan tujuan sebagai default

Di halaman **Remote Storage**, klik toggle di sebelah tujuan mana pun untuk menjadikannya **default**. Tujuan default secara otomatis menerima setiap cadangan — manual dan terjadwal — tanpa perlu memilihnya setiap kali.

## Tips

- Jalankan cadangan manual sebelum setiap perubahan penting: impor produk, edit tema, peningkatan platform, atau kampanye diskon
- Jadwalkan cadangan harian pada waktu lalu lintas rendah (misalnya, 03:00 pagi) untuk meminimalkan dampak kinerja
- Setel setidaknya satu tujuan penyimpanan jarak jauh agar cadangan tetap aman bahkan jika server itu sendiri bermasalah
- Pengaturan **Retention Days** mengontrol berapa lama cadangan lokal disimpan — 30 hari adalah default yang wajar untuk sebagian besar toko, tetapi tingkatkan jika ruang penyimpanan mengizinkan
- Setelah pemulihan, periksa beberapa pesanan dan produk untuk memastikan data terlihat benar