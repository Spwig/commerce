---
title: Mengelola Langganan Pelanggan
---

Bagian langganan pelanggan memberikan Anda tampilan lengkap dari semua langganan berulang yang aktif, dijeda, dan dibatalkan di toko Anda. Dari sini, Anda dapat memantau kesehatan penagihan, melihat detail langganan individual, dan mengambil tindakan ketika masalah muncul.

## Melihat langganan pelanggan

Navigasi ke **Subscriptions > Customer Subscriptions** untuk melihat daftar lengkap langganan di seluruh pelanggan.

![Daftar langganan pelanggan](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

Daftar tersebut menampilkan pelanggan, nama paket, status saat ini, tanggal penagihan berikutnya, dan jumlah siklus penagihan yang telah selesai untuk setiap langganan.

### Memfilter dan mencari

Gunakan panel filter di sebelah kanan untuk menyaring langganan berdasarkan:

- **Status** — Filter berdasarkan Active, Trial, Past Due, Paused, Canceled, atau Expired
- **Plan** — Lihat langganan untuk paket tertentu
- **Provider Mode** — Native (dikelola oleh Stripe/PayPal) atau Fallback (penagihan internal)
- **First order: Never paid** — Langganan yang pesanan pertamanya belum dibayar atau dibatalkan

Langganan dimulai ketika pesanan pertamanya dibayar. Untuk transfer bank atau tunai, itu adalah saat Anda menandai pesanan sebagai sudah dibayar. Sebelum versi 1.9.1, langganan dapat dimulai tanpa pembayaran. Periksa sekali setelah pembaruan untuk yang berstatus **Active** dengan **First order: Never paid**. Jika uang sudah diterima, misalnya melalui transfer bank, tandai pesanan sebagai sudah dibayar. Jika tidak, batalkan langganan tersebut, atau pembaruan berikutnya akan ditagihkan ke kartu tersimpan pelanggan.

Pengembalian dana atau pembatalan pesanan tidak mengakhiri langganan yang sudah dimulai. Batalkan juga langganan tersebut jika seharusnya diakhiri.

Gunakan bilah pencarian untuk menemukan langganan berdasarkan alamat email pelanggan.

## Status langganan

Memahami setiap status membantu Anda mengidentifikasi langganan yang memerlukan perhatian:

| Status | Artinya |
|--------|---------------|
| **Trial** | Pelanggan sedang dalam periode uji coba gratis atau harga diskon |
| **Active** | Langganan sehat — penagihan terkini dan akses aktif |
| **Past Due** | Percobaan pembayaran gagal — sistem sedang mencoba lagi. Pelanggan tetap memiliki akses selama periode tenggang |
| **Paused** | Langganan ditangguhkan sementara — tidak ada penagihan, tidak ada akses |
| **Canceled** | Pembatalan telah diminta. Pelanggan mungkin masih memiliki akses hingga tanggal akhir periode |
| **Expired** | Langganan telah sepenuhnya berakhir — uji coba kedaluwarsa, siklus penagihan maksimum tercapai, atau periode pembatalan telah berlalu |

Langganan yang berstatus **Past Due** memerlukan perhatian paling banyak — jika pembayaran terus gagal dan periode tenggang habis, langganan tersebut akan ditangguhkan.

## Melihat detail langganan

Klik pada langganan mana pun untuk membuka tampilan detail. Ini menampilkan:

### Periode penagihan saat ini

- **Current Period Start / End** — Tanggal jendela penagihan yang aktif
- **Next Billing Date** — Kapan tagihan berikutnya akan dicoba
- **Last Billing Date** dan **Last Billing Status** — Hasil dari upaya penagihan terbaru
- **Billing Cycle Count** — Berapa banyak siklus penagihan sukses yang telah selesai

### Informasi langganan

- **Plan** dan **Pricing Tier** — Paket dan frekuensi penagihan yang digunakan pelanggan
- **Product / Variant** — Produk katalog yang terkait dengan langganan ini (jika berlaku)
- **Quantity** — Jumlah kursi atau unit (untuk paket berbasis kuantitas)
- **Payment Token** — Metode pembayaran tersimpan yang digunakan untuk penagihan berulang

### Detail uji coba

Jika langganan sedang dalam uji coba, **Trial End Date** menunjukkan kapan uji coba pelanggan berakhir dan penagihan penuh dimulai.

### Detail pembatalan

Untuk langganan yang dibatalkan, Anda dapat melihat:

- **Cancellation Type** — Apakah pembatalan bersifat segera, di akhir periode, atau terjadwal
- **Canceled At** — Kapan pembatalan diminta
- **Cancellation Reason** — Catatan tentang alasan pelanggan membatalkan (jika dicatat)
- **Reactivation Deadline** — Tanggal terakhir pelanggan dapat mengaktifkan kembali tanpa berlangganan ulang dari awal

### Periode tenggang dan komitmen

- **Tanggal Akhir Masa Tenang** — Jika pembayaran gagal, ini menunjukkan tenggat waktu sebelum akses ditangguhkan
- **Tanggal Akhir Kewajiban Minimum** — Untuk rencana dengan kewajiban minimum, tanggal penghapusan tercepat

## Menonaktifkan langganan

Langganan yang ditangguhkan menghentikan pembayaran secara sementara sambil juga menangguhkan akses. Ini berguna bagi pelanggan yang ingin berhenti sejenak tanpa sepenuhnya membatalkannya.

Untuk melihat langganan yang ditangguhkan, filter dengan **Status: Ditangguhkan**. Tampilan detail menunjukkan:

- **Ditangguhkan Pada** — Kapan penangguhan dimulai
- **Alasan Penangguhan** — Catatan mengapa ditangguhkan
- **Tanggal Pemulihan Otomatis** — Jika diatur, tanggal langganan akan secara otomatis melanjutkan pembayaran dan akses

Langganan dilanjutkan pada tanggal pemulihan otomatis atau ketika pelanggan secara manual mengaktifkan kembali.

## Catatan siklus pembayaran

Setiap upaya pembayaran — berhasil atau gagal — dicatat dalam catatan siklus pembayaran. Navigasi ke **Langganan > Catatan Siklus Pembayaran** untuk melihat riwayat ini.

![Daftar catatan siklus pembayaran](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Membaca entri catatan siklus pembayaran

Setiap entri catatan mencatat:

- **Langganan** — Langganan pelanggan mana yang termasuk dalam upaya pembayaran ini
- **Nomor Siklus** — Siklus pembayaran berurutan (Siklus 1 = tagihan pertama setelah percobaan)
- **Tanggal Pembayaran** — Kapan tagihan dicoba
- **Status** — Tertunda, Sedang Diproses, Berhasil, Gagal, atau Sedang Diulang
- **Pemecahan Jumlah**:
  - **Jumlah Dasar** — Harga rencana sebelum penyesuaian apa pun
  - **Jumlah Jumlah** — Biaya tambahan untuk jumlah kursi/unit
  - **Jumlah Tambahan** — Total biaya tambahan aktif
  - **Jumlah Diskon** — Total diskon yang diterapkan
  - **Jumlah Total** — Jumlah yang dibebankan (atau dicoba)
- **Cara Pembayaran** — Kartu atau metode pembayaran yang digunakan
- **ID Transaksi Penyedia** — Nomor referensi penyedia pembayaran (berguna untuk pencarian refund)
- **Alasan Kegagalan** — Jika pembayaran gagal, mengapa gagal (misalnya, kartu ditolak, dana tidak cukup)

### Mendiagnosis kegagalan pembayaran

Jika pelanggan menghubungi Anda tentang masalah pembayaran, temukan langganan mereka dan periksa catatan siklus pembayaran. Kolom **Alasan Kegagalan** menjelaskan apa yang salah. Alasan kegagalan umum termasuk:

- **Kartu ditolak** — Kartu pelanggan ditolak oleh bank mereka
- **Dana tidak cukup** — Saldo rekening terlalu rendah saat pembayaran
- **Kartu kedaluwarsa** — Metode pembayaran yang disimpan telah kedaluwarsa
- **Kesalahan jaringan** — Masalah koneksi sementara dengan penyedia pembayaran — biasanya terselesaikan saat dicoba ulang

Untuk kegagalan yang berkelanjutan, arahkan pelanggan untuk memperbarui metode pembayaran mereka di pengaturan akun mereka.

## Bagaimana pembaruan dilengkapi

Setiap tagihan pembaruan yang berhasil menciptakan pesanan yang dibayar baru untuk siklus pembayaran tersebut — bukan hanya catatan pembayaran. Pesanan ini melewati proses penyelesaian normal Anda, persis seperti pesanan yang dipesan saat checkout:

- **Produk fisik** — Pesanan pembaruan masuk ke antrian penyelesaian biasa Anda untuk pemilihan, pengemasan, dan pengiriman. Tidak secara otomatis dialokasikan stok segera setelah kartu dicicil, jadi kekurangan stok sementara tidak pernah menghalangi tagihan yang berhasil — Anda akan melihat pesanan tersebut dan dapat memenuhinya sesuai dengan stok yang tersedia.
- **Produk digital** — Akses (tautan unduh, kunci lisensi) diberikan kembali secara otomatis segera setelah pesanan pembaruan dibuat, sama seperti untuk pembelian pertama.

Pesanan pembaruan menyalin detail pengiriman dan pembayaran dari pesanan yang memulai langganan, jadi Anda tidak perlu memasukkan apa pun lagi. Mereka tidak memiliki badge khusus di daftar **Pesanan** Anda, tetapi Anda selalu dapat melacak siklus tertentu kembali ke pesanannya: buka **Langganan > Catatan Siklus Pembayaran**, klik entri catatan untuk siklus tersebut, dan kolom **Pesanan** langsung mengarah ke pesanan tersebut.

## Email langganan otomatis

Spwig mengirim email siklus hidup langganan secara otomatis — Anda tidak perlu memicu ini secara manual. Email yang paling sering ditanyakan oleh pedagang:


| Email | Kapan dikirim |
|-------|----------------|
| **Pengingat perpanjangan** | Sebelum tagihan perpanjangan yang akan datang |
| **Uji coba berakhir** | Sebelum uji coba gratis atau harga khusus beralih ke penagihan penuh |
| **Pembayaran gagal** | Segera setelah tagihan perpanjangan gagal, dan sekali lagi sebagai pemberitahuan terakhir jika masa tenggang hampir habis (dunning) |
| **Konfirmasi pembatalan** | Ketika langganan dibatalkan |

Spwig juga mengirim email sambutan, pembayaran berhasil, jeda/lanjutkan, kedaluwarsa, aktivasi ulang, perubahan paket, dan metode pembayaran akan kedaluwarsa pada titik-titik yang relevan dalam siklus hidup langganan. Semua ini adalah template email biasa — lihat [Template Email](/help/email-templates) untuk meninjau atau menyesuaikan isinya dan memastikan mereka aktif.

## Layanan mandiri pelanggan

Pelanggan tidak perlu menghubungi Anda untuk perubahan langganan rutin — mereka dapat mengelola langganan mereka sendiri dari akun mereka: melihat detail dan riwayat penagihan, menjeda, melanjutkan, membatalkan, dan memperbarui metode pembayaran yang tersimpan. Ini mencakup sebagian besar hal yang biasanya masuk ke antrean dukungan Anda, jadi ketika pelanggan menghubungi Anda tentang langganan mereka, sebaiknya periksa terlebih dahulu apakah mereka sudah mencoba halaman akun mereka sebelum Anda melakukan perubahan untuk mereka di admin.

## Tips

- Periksa filter **Keterlambatan** secara mingguan untuk menangkap langganan yang berisiko berhenti berlangganan. Email singkat ke pelanggan sering kali menyelesaikan masalah pembayaran sebelum masa tenggang berakhir.
- Log siklus penagihan bersifat hanya-baca — dibuat secara otomatis dan tidak dapat dimodifikasi. Ini memastikan jejak audit yang andal.
- Jika langganan pelanggan menunjukkan **Keterlambatan** tetapi mereka sudah memperbarui metode pembayaran mereka, percobaan otomatis berikutnya akan mengambil kartu baru. Percobaan mengikuti jadwal masa tenggang yang dikonfigurasi dalam paket.
- Langganan **Kedaluwarsa** tidak dihapus — mereka tetap terlihat untuk pelaporan. Gunakan filter tanggal untuk berfokus pada langganan yang saat ini aktif.
- Untuk langganan dalam **Uji Coba**, periksa **Tanggal Akhir Uji Coba** untuk mengantisipasi tagihan pertama yang akan datang dan secara proaktif menangani masalah metode pembayaran apa pun.
- Jika pelanggan mengatakan perpanjangan fisik "belum dikirim", periksa antrean pemenuhan reguler Anda, bukan catatan langganan — pesanan perpanjangan dipenuhi dengan cara yang sama seperti pesanan lainnya dan tidak melompati antrean.