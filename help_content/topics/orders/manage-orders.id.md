---
title: Mengelola Pesanan
---

Panduan ini mencakup semua yang Anda butuhkan untuk mengelola pesanan pelanggan — dari meninjau pesanan baru hingga memproses pengiriman dan menangani pengembalian dana.

## Daftar Pesanan

Buka **Pesanan > Semua Pesanan** di bilah samping untuk melihat semua pesanan. Daftar menampilkan nomor, status, pelanggan, total, dan tanggal untuk setiap pesanan.

![Daftar pesanan](/static/core/admin/img/help/manage-orders/order-list.webp)

Gunakan filter di bagian atas untuk menyaring pesanan berdasarkan status, rentang tanggal, atau cari berdasarkan nomor pesanan atau nama pelanggan.

## Detail Pesanan

Klik pesanan mana pun untuk membuka halaman detailnya. Di sini Anda akan menemukan semua informasi tentang pesanan yang diatur ke dalam bagian-bagian yang jelas.

![Detail pesanan](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Informasi Pesanan

Bagian atas menampilkan:

- **Nomor Pesanan** — Pengidentifikasi unik untuk pesanan ini
- **Status** — Status pesanan saat ini (Menunggu, Diproses, Dikirim, Diterima, Dibatalkan, Dikembalikan)
- **Pembayaran** — Status pembayaran (Belum Dibayar, Sebagian Dibayar, Dibayar, Dikembalikan, Sebagian Dikembalikan, Gagal, Menunggu)
- **Sumber** — Cara pelanggan datang: Langsung, Rujukan, Email, Media Sosial, Program Loyalitas, Pencarian Organik, Kampanye UTM
- **Tes** — Lencana TEST muncul pada pesanan yang dibuat melalui akun pembayaran sandbox/tes
- **Pelanggan** — Nama dan email pelanggan yang membuat pesanan
- **Dibuat** — Kapan pesanan dibuat

### Item Pesanan

Bagian item mencantumkan semua yang dipesan oleh pelanggan:

- Nama produk dan SKU
- Jumlah yang dipesan
- Harga satuan dan total baris
- Diskon yang diterapkan

### Detail Pembayaran

Menampilkan metode pembayaran yang digunakan, ID transaksi, dan status pembayaran. Untuk pesanan yang menunggu pembayaran, Anda dapat melacak status gerbang pembayaran di sini.

#### Pesanan yang dibayar sebagian

Sebuah pesanan berstatus **Sebagian Dibayar** ketika pembayaran diterima tetapi tidak mencakup total. Ini biasanya berarti bahwa kartu hadiah atau kredit toko yang dihitung untuk pesanan tidak lagi tersedia untuknya, misalnya karena pelanggan mengubah keranjang mereka dan menggunakannya untuk pesanan yang lebih baru. **Jumlah Dibayar** menunjukkan berapa yang telah Anda terima.

Jangan kirimkan pesanan tersebut dulu. Buka catatannya untuk melihat berapa yang masih tertunggak, lalu lakukan salah satu dari berikut ini:

- **Kumpulkan sisanya** — Atur jumlah yang kurang dengan pelanggan. Ketika Anda menerimanya, klik **Tandai sebagai Dibayar** dan catat bagaimana pembayarannya dilakukan.
- **Kembalikan pembayarannya** — Kembalikan dana tersebut di aplikasi Spwig Merchant.

Anda akan menemukan pesanan-pesanan ini di bawah **Menunggu pembayaran** di bagian atas daftar pesanan.

#### Catatan tentang pembayaran yang tidak biasa

Spwig menambahkan catatan pribadi ke pesanan ketika pembayaran memerlukan perhatian Anda. Pelanggan tidak dapat melihat catatan ini. Anda akan menerimanya ketika:

- sebuah pesanan hanya dibayar sebagian
- pembayaran diterima untuk pesanan yang sudah dibatalkan
- pembayaran diterima untuk pesanan yang telah diganti pelanggan dengan pesanan yang lebih baru
- pembayaran kedua diterima untuk pesanan yang sudah dibayar. Kembalikan yang ini di dasbor penyedia pembayaran Anda, karena itu bukan bagian dari pembayaran pesanan di Spwig.

### Alamat Pengiriman

Alamat pengiriman pelanggan. Jika alamat penagihan berbeda, keduanya ditampilkan.

Metode pengiriman yang dipilih pelanggan, seperti pengiriman ekspres atau pengambilan lokal, ditampilkan di sebelah biaya pengiriman dalam total pesanan. Pesanan yang dibuat sebelum Spwig 1.9.1 tidak menampilkannya.

## Siklus Hidup Pesanan

Pesanan biasanya melewati status-status berikut:

1. **Menunggu** — Pesanan baru diterima, menunggu konfirmasi pembayaran
2. **Diproses** — Pembayaran dikonfirmasi, sedang disiapkan untuk pengiriman
3. **Dikirim** — Pesanan dikirim dengan informasi pelacakan
4. **Diterima** — Pelanggan telah menerima pesanan
5. **Dibatalkan** — Pesanan dibatalkan sebelum pemenuhan
6. **Dikembalikan** — Pesanan telah dikembalikan dananya

## Memproses Pesanan

### 1. Tinjau Pesanan

Periksa bahwa:

- Item dan jumlah sudah benar
- Alamat pengiriman lengkap
- Pembayaran telah diterima
- Catatan pelanggan telah ditangani

### 2. Buat Pengiriman

Untuk mengirim pesanan:

1.

Klik **Buat Pengiriman** di halaman detail pesanan
2.

Pilih item mana yang akan disertakan (untuk pengiriman sebagian, pilih hanya beberapa item)
3.

Pilih kurir pengiriman dan layanan
4.

Masukkan nomor pelacakan
5.

Klik **Simpan Pengiriman**

Status pesanan secara otomatis diperbarui menjadi **Dikirim** dan pelanggan menerima email notifikasi pengiriman dengan informasi pelacakan.

### 3. Tandai sebagai Diterima

Setelah pelanggan mengonfirmasi penerimaan atau pelacakan menunjukkan telah diterima, perbarui status menjadi **Diterima**.

## Tindakan Pesanan

### Menambahkan Catatan

Tambahkan catatan internal atau pesan yang terlihat oleh pelanggan:

1. Gulir ke bagian **Catatan** di halaman detail pesanan
2. Ketik pesan Anda
3. Pilih apakah itu catatan internal (hanya staf) atau notifikasi pelanggan
4. Klik **Tambah Catatan**

Catatan yang terlihat oleh pelanggan memicu notifikasi email.

### Memproses Pengembalian Dana

Anda dapat mengembalikan dana pesanan di tiga tempat:

- **Di aplikasi Spwig Merchant** — Buka pesanan dan kembalikan semuanya atau sebagian. Uang dikembalikan sesuai cara pembayaran: pertama ke kartu hadiah dan kredit toko, lalu ke kartu atau penyedia pembayaran.
- **Di kasir** — Kembalikan seluruh pesanan atau item tunggal. Kasir dapat memberikan uang tunai, atau mengirim uang kembali ke kartu, kartu hadiah, atau penyedia pembayaran asalnya.
- **Di admin** — Pergi ke **Pesanan > Pengembalian Dana**. Gunakan ini untuk menyelesaikan pengembalian dana, dan untuk mencatat yang telah Anda bayarkan sendiri.

Spwig menghitung semuanya bersama, sehingga Anda tidak dapat mengembalikan lebih dari yang dibayarkan pelanggan. Pelanggan menerima email untuk setiap pengembalian dana. Jika Anda mengembalikan seluruh pesanan sebelum dikirim, statusnya berubah menjadi **Dikembalikan** dan itemnya dapat dijual kembali.

Kembalikan pembayaran online di Spwig, bukan di dasbor penyedia pembayaran Anda. Spwig tidak melihat pengembalian dana yang Anda lakukan di sana.

#### Mencatat pengembalian dana yang Anda bayarkan sendiri

Lakukan ini jika Anda telah mengembalikan dana kepada pelanggan di luar Spwig, misalnya melalui transfer bank atau di terminal kartu terpisah:

1. Pergi ke **Pesanan > Pengembalian Dana** dan klik **Tambah Pengembalian Dana**
2. Pilih pesanan, alasan, dan jumlahnya
3. Atur status menjadi **Selesai**
4. Simpan

#### Jika penyedia pembayaran tidak merespons

Terkadang tidak jelas apakah penyedia telah membayar pengembalian dana, misalnya karena koneksi terputus. Pengembalian dana tersebut tetap dalam status **Diproses**, dan Spwig memberi tahu Anda apa yang harus dilakukan:

- **Kembalikan jumlah yang sama lagi.** Spwig menyelesaikan pengembalian dana yang sama, dan pelanggan tidak dibayar dua kali. Ini berlaku selama 20 jam untuk sebagian besar penyedia.
- **Atau lihat di dasbor penyedia.** Lalu pergi ke **Pesanan > Pengembalian Dana**, pilih pengembalian dana tersebut, dan pilih tindakan yang menyatakan apakah penyedia telah membayarnya.

Sampai saat itu, Anda tidak dapat membuat pengembalian dana lain untuk pesanan ini.

### Membatalkan Pesanan

Untuk membatalkan:

1. Klik **Batalkan Pesanan**
2. Pilih alasan pembatalan
3. Pilih apakah akan mengisi ulang stok item
4. Konfirmasi

Pelanggan akan diberi tahu secara otomatis dan pengembalian dana dimulai jika pembayaran sudah diambil.

Item yang belum dikirim dapat dijual kembali segera. Jika Anda membatalkan secara keliru, kembalikan pesanan ke **Menunggu** atau **Diproses**, dan Spwig akan memesan ulang itemnya. Jika stok yang tersisa terlalu sedikit saat itu, pesanan akan mendapat catatan privat.

Jika pesanan belum dibayar, Spwig juga membatalkan pembayaran dengan penyedia pembayaran Anda, sehingga pelanggan tidak dapat membayarnya lagi. Item kembali ke stok, dan kartu hadiah dapat digunakan lagi. Kode voucher dapat digunakan lagi setelah penyedia mengonfirmasi bahwa pembayaran telah dibatalkan. Jika pembayaran tiba tepat sebelum Anda membatalkan, Spwig memberi tahu Anda dan menyimpan pesanan tersebut.

### Pesanan yang Tidak Pernah Dibayar

Beberapa pelanggan memulai pembayaran online dan tidak menyelesaikannya. Spwig membatalkan pesanan-pesanan ini sekitar 24 jam setelah pembayaran dimulai, sehingga item dan kode voucher menjadi bebas lagi. Hal ini hanya dilakukan ketika penyedia pembayaran mengonfirmasi bahwa pesanan tidak dapat lagi dibayar. Pesanan yang menunggu pembayaran tunai atau transfer bank tidak pernah dibatalkan secara otomatis.

## Tindakan Massal

Dari daftar pesanan, Anda dapat memilih beberapa pesanan dan menerapkan tindakan massal:


- **Tandai sebagai Sedang Diproses / Terkirim / Selesai / Dibatalkan** — Alihkan pesanan ke status yang dipilih secara bersamaan
- **Tandai sebagai Lunas / Belum Lunas / Menunggu Pembayaran** — Perbarui status pembayaran pada beberapa pesanan secara bersamaan
- **Buat surat jalan** — Buat surat jalan yang bisa dicetak untuk pesanan yang dipilih
- **Buat faktur komersial** — Buat faktur komersial (berguna untuk pengiriman internasional)
- **Buat formulir kenavigasian** — Buat formulir pernyataan kenavigasian untuk pesanan lintas batas
- **Buat lisensi** — Aktifkan pembuatan kunci lisensi secara manual untuk produk digital

## Dokumen Pengiriman

Setelah pengiriman dibuat untuk pesanan, dokumen pengiriman tersedia di bagian **Dokumen** pada halaman detail pesanan:

- **Surat jalan** — Daftar item dalam pengiriman yang bisa dicetak
- **Faktur komersial** — Dibutuhkan untuk pesanan internasional
- **Formulir kenavigasian** — Pernyataan kenavigasian untuk pengiriman lintas batas

Dokumen dapat diunduh dalam bentuk PDF dari halaman detail pesanan, atau dibuat secara massal dari daftar pesanan.

## Pemberitahuan Pesanan

Pelanggan menerima email secara otomatis pada tahap kunci:

- **Konfirmasi pesanan** — Langsung setelah memesan
- **Penerimaan pembayaran** — Ketika pembayaran dikonfirmasi
- **Pemberitahuan pengiriman** — Ketika pengiriman dibuat (termasuk tautan pelacakan)
- **Konfirmasi penerimaan** — Ketika ditandai sebagai selesai

Atur template email di **Pengaturan > Konfigurasi Email**.

## Kiat-kiat

- Proses pesanan setiap hari untuk menjaga kecepatan pengiriman.
- Gunakan filter status untuk fokus pada pesanan yang memerlukan perhatian (Tertunda dan Sedang Diproses).
- Tambahkan catatan internal untuk melacak kebutuhan penanganan khusus.
- Untuk periode berjumlah besar, gunakan tindakan massal untuk memperbarui beberapa pesanan sekaligus.
- Atur aturan pengiriman untuk mengotomatisasi pemilihan penyedia layanan berdasarkan berat pesanan dan tujuan.