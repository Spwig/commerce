---
title: Mengatur Pengaturan Toko
---

Pengaturan Toko adalah tempat pusat untuk mengatur identitas, lokalitas, merek, dan preferensi operasional toko Anda. Navigasi ke **Pengaturan > Pengaturan Toko** untuk memulai.

![Tab Umum Pengaturan Toko](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Tab Umum

Tab **Umum** menyimpan pengaturan inti identitas toko Anda.

### Identitas Toko

- **Nama Toko** — nama tampilan yang ditampilkan di judul halaman, email, dan header admin.
- **Tagline** — deskripsi singkat toko Anda, digunakan dalam SEO dan berbagi media sosial.
- **URL Situs** — alamat web publik toko Anda. Digunakan dalam email, pembuatan peta situs, dan pembuatan tautan.
- **URL toko tanpa antarmuka pengguna** — hanya untuk toko yang pelanggannya berbelanja di situs terpisah yang terhubung melalui API Spwig. Masukkan alamat situs tersebut, misalnya `https://shop.example.com`. Ketika pelanggan meminta reset kata sandi di sana, tautan di email membuka situs tersebut. Biarkan kosong jika pelanggan berbelanja di toko Spwig Anda.

### Informasi Kontak

- **Email Kontak** — menerima pemberitahuan pesanan dan ditampilkan dalam komunikasi pelanggan.
- **Nomor Telepon** — nomor telepon dukungan opsional yang ditampilkan di bagian bawah halaman dan email.

### Alamat Perusahaan

Masukkan alamat lengkap Anda (jalan, kota, propinsi, kode pos, negara). Ini digunakan untuk:
- perhitungan asal pengiriman
- perhitungan pajak
- kebutuhan hukum dan faktur

## Pembrandanan

### Logo

Unggah logo toko Anda (PNG atau SVG direkomendasikan, ~200x50px dengan latar belakang transparan). Logo muncul di:
- bagian header toko
- template email
- panel admin

### Favicon

Unggah favicon persegi (ICO atau PNG, 32x32px). Muncul sebagai:
- ikon tab browser
- ikon tanda buku
- ikon layar utama ponsel

## Lokalisasi

### Bahasa Default

Pilih bahasa utama toko Anda dari 10 opsi yang didukung:

| Bahasa | Kode |
|----------|------|
| Inggris | en |
| Spanyol | es |
| Prancis | fr |
| Jerman | de |
| Portugis | pt |
| Jepang | ja |
| Cina Sederhana | zh-hans |
| Cina Tradisional | zh-hant |
| Rusia | ru |
| Arab | ar |

Bahasa default mengontrol bahasa antarmuka admin dan cadangan untuk konten toko.

### Zona Waktu

Pilih zona waktu toko Anda untuk jam timestamp pesanan yang akurat, promosi yang dijadwalkan, dan pelaporan.

### Mata Uang

- **Mata Uang Default** — mata uang utama untuk harga dan akuntansi.
- **Banyak Mata Uang** — aktifkan untuk memungkinkan pelanggan melihat harga dalam mata uang favorit mereka dengan konversi otomatis menggunakan tingkat pertukaran real-time.

Atur mata uang tambahan di **Pengaturan > Pengaturan Toko > Mata Uang**.

## Pengaturan E-Commerce

### Pemesanan Tanpa Akun

Izinkan pembelian tanpa membuat akun:
- alur checkout yang lebih cepat
- pengurangan hambatan bagi pembeli pertama kali
- mengumpulkan data pelanggan yang lebih sedikit

### Waktu Pembuatan Akun

Atur kapan pelanggan diminta membuat akun:

| Opsi | Deskripsi |
|--------|-------------|
| **Setelah Pembelian (Rekomendasi)** | Minta pembuatan akun setelah pesanan berhasil — memanfaatkan kebaikan pasca-pembelian untuk konversi terbaik |
| **Selama Checkout** | Buat akun sebelum pembayaran diproses |
| **Sebelum Checkout** | Wajibkan akun sebelum berbelanja (tidak direkomendasikan — mengurangi konversi) |

Anda juga dapat menyetel pesan **Pembuatan Akun** kustom untuk menjelaskan manfaat pendaftaran.

### Pengaturan Inventaris

- **Lacak Inventaris** — aktifkan pelacakan stok secara keseluruhan
- **Ambang Batas Stok Rendah** — tingkat stok di mana pemberitahuan stok rendah dikirim ke email admin (default: 10 unit)

### Kecerdasan Inventaris

![Kartu Kecerdasan Inventaris yang menunjukkan Default Reorder Lead Time, Safety Stock Multiplier, Velocity Calculation Window, Allow Backorders by Default, dan Frekuensi Pemberitahuan Stok Rendah](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Pengaturan ini menyetel perhitungan penyetelan kembali, stok aman, dan kecepatan penjualan, serta mengontrol bagaimana situasi kehabisan stok dan stok rendah ditangani.

- **Waktu Tunggu Pemesanan Ulang Default (Hari)** — Berapa hari yang biasanya dibutuhkan untuk menerima stok ulang dari pemasok setelah Anda melakukan pemesanan (default: 14).

Peramalan menggunakan ini untuk menandai produk yang perlu dipesan ulang *sekarang* untuk menghindari kekosongan stok sebelum stok baru tiba.
- **Pengali Stok Pengaman** — Bantalan yang diterapkan di atas permintaan yang diharapkan untuk menyerap lonjakan penjualan atau keterlambatan pemasok.

Sebagai contoh, pengali `1.5` membangun bantalan 50% di atas stok pengaman yang Anda hitung; `2.0` menggandakannya.

Naikkan ini untuk produk di mana kekosongan stok sangat merugikan (penjual terbaik, item musiman); turunkan untuk stok yang bergerak lambat yang tidak ingin Anda pesan berlebihan.
- **Jendela Perhitungan Kecepatan (Hari)** — Jendela tinjauan ke belakang yang digunakan Spwig untuk menghitung kecepatan penjualan setiap produk, yang pada gilirannya mendorong saran pemesanan ulang dan angka pasokan harian (default: 30).

Jendela yang lebih pendek bereaksi lebih cepat terhadap pergeseran permintaan terbaru; jendela yang lebih panjang meratakan lonjakan musiman sehingga satu minggu yang sibuk tidak akan menggeser peramalan.
- **Izinkan Pesanan Tertunda Secara Default** — Pengaturan pesanan tertunda awal yang diterapkan pada produk yang baru dibuat (nonaktif secara default).

Setiap produk masih dapat menimpanya secara individual di halaman produknya sendiri, dan produk yang sudah ada tetap mempertahankan pengaturan yang sudah mereka miliki — mengubah ini hanya mengubah default yang digunakan produk baru, tidak memperbarui katalog Anda secara retroaktif.
- **Frekuensi Peringatan Stok Rendah** — Seberapa sering aplikasi seluler Spwig Anda diberi tahu tentang stok rendah: **Waktu Nyata** mengirim notifikasi push sesaat setelah produk melewati ambang batas stok rendahnya; **Ringkasan Harian** dan **Ringkasan Mingguan** sebaliknya mengirim satu notifikasi push yang merangkum semua produk stok rendah saat ini pada jadwal tersebut.

Pengaturan ini hanya berlaku ketika **Peringatan Stok Rendah** (Pengaturan Email, di bawah) diaktifkan — dengan peringatan nonaktif, tidak ada notifikasi yang dikirim pada frekuensi apa pun.

### Dokumen & Penagihan

![Kartu Dokumen & Penagihan yang menunjukkan Nomor ID Pajak / PPN, Teks Kaki Faktur, Teks Kaki Slip Pengemasan, dan Lebar Logo Dokumen yang diisi dengan nilai contoh](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Bidang-bidang ini mengisi faktur dan slip pengemasan yang dihasilkan Spwig untuk pesanan — misalnya ketika pedagang mengunduh atau mengirim email faktur PDF, atau mencetak slip pengemasan untuk pengiriman.

- **Nomor ID Pajak / PPN** — Nomor identifikasi pajak bisnis Anda. Dicetak pada faktur yang dihasilkan agar memenuhi persyaratan dokumentasi pajak lokal.
- **Teks Kaki Faktur** — Teks bebas yang ditampilkan di bagian bawah setiap faktur yang dihasilkan. Penggunaan umum: syarat pembayaran ("Pembayaran jatuh tempo dalam 30 hari"), pesan terima kasih, atau detail transfer bank.
- **Teks Kaki Slip Pengemasan** — Teks bebas yang ditampilkan di bagian bawah setiap slip pengemasan yang dihasilkan. Penggunaan umum: instruksi pengembalian atau catatan untuk tim gudang/pengepakan.
- **Lebar Logo Dokumen (px)** — Lebar logo toko Anda seperti yang muncul pada faktur PDF dan slip pengemasan yang dihasilkan (default: 200px). Tinggi akan diskalakan secara otomatis agar sesuai, sehingga proporsi logo Anda dipertahankan. Gambar logo itu sendiri berasal dari **Logo** Anda (Branding, di atas) — logo SVG tidak digambar pada dokumen PDF, jadi unggah versi PNG atau JPG dari logo Anda jika Anda menggunakan seni vektor di storefront.

## Pengaturan Email

Konfigurasikan pengaturan pengiriman email di **Pengaturan > Akun Email** dan **Pengaturan > Templat Email**. Lihat [Konfigurasi Email](/help/email-configuration) untuk detail lengkap.

Pengaturan email utama yang tersedia di Pengaturan Toko:

- **Email Konfirmasi Pesanan** — Aktifkan atau nonaktifkan email konfirmasi otomatis
- **Email Notifikasi Pengiriman** — Aktifkan atau nonaktifkan notifikasi pembaruan pengiriman
- **Peringatan Stok Rendah** — Kirim peringatan ke email admin ketika stok turun di bawah ambang batas
- **Mode Pengiriman Email** — Langsung (pengiriman normal), Dijeda (tahan semua email), atau Hanya Log (catat tetapi tidak pernah kirim)
- **Email Pengalihan Uji** — Alihkan semua email keluar ke satu alamat untuk pengujian

## Pengaturan Keamanan

### Autentikasi Dua Faktor (2FA)

Atur apakah staf wajib menggunakan otentikasi dua faktor:

| Pengaturan | Deskripsi |
|---------|-------------|
| **Opsional** | Staf dapat memilih untuk mengaktifkan 2FA tetapi tidak wajib |
| **Dianjurkan** | Staf melihat pesan yang mendorong mereka untuk mendaftarkan 2FA |
| **Wajib** | Staf tidak dapat mengakses admin hingga 2FA diaktifkan |

- **Masa Percobaan (Hari)** — Berapa hari staf memiliki waktu untuk mendaftarkan 2FA setelah penerapan diaktifkan
- **Izinkan Perangkat Tepercaya** — Izinkan staf melewatkan verifikasi 2FA pada perangkat yang dikenali selama jangka waktu tertentu

Saat seseorang memiliki 2FA di akun mereka, kata sandi mereka sendiri tidak lagi menandatangani masuk. Hingga mereka memasukkan kode, atau menggunakan perangkat tepercaya, mereka tetap tidak terdaftar di mana pun, termasuk toko ritel dan aplikasi seluler. Ketika seseorang mengaktifkan 2FA, mereka tetap terdaftar di browser yang digunakan, dan harus masuk kembali dengan kode di browser lain dan aplikasi seluler.

Titik penjualan adalah pengecualian: staf masuk ke terminal POS hanya dengan kata sandi mereka, dan masuk ini hanya membuka POS, bukan admin.

## Persetujuan Cookie

Atur banner persetujuan cookie yang ditampilkan kepada pengunjung toko ritel:

- **Persetujuan Cookie Diaktifkan** — Tampilkan atau sembunyikan banner cookie
- **Posisi Banner** — Di mana banner muncul di layar (bilah bawah, kotak muncul di sudut, dll.)
- **Mode Persetujuan** — Pemberitahuan sederhana, opt-in, atau opt-out
- **Judul dan Teks Banner** — Judul dan deskripsi yang dapat disesuaikan yang ditampilkan kepada pengunjung
- **Deskripsi Kategori** — Deskripsi terpisah untuk cookie analitik, pemasaran, dan fungsional

Semua bidang teks banner mendukung terjemahan untuk toko berbahasa ganda.

## Komunikasi

Tab **Komunikasi** mengontrol bagaimana toko Anda memperoleh, memverifikasi, dan memungkinkan pelanggan mengelola persetujuan untuk email pemasaran dan SMS. Pengaturan ini membentuk posisi kepatuhan hukum Anda (GDPR untuk email, TCPA untuk SMS), jadi tinjau dengan penasihat hukum Anda sendiri sebelum peluncuran — Spwig menyediakan kontrolnya, bukan nasihatnya.

![Tab Komunikasi yang menunjukkan Kartu Persetujuan Email Pemasaran, Preferensi & Pembatalan Langganan, dan Kartu Persetujuan SMS](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Persetujuan Email Pemasaran

- **Aktifkan Double Opt-In untuk Email Pemasaran** — Ketika diaktifkan, pelanggan yang memilih untuk menerima email pemasaran akan menerima email konfirmasi dan harus mengklik tautan di dalamnya sebelum Spwig mengirimkan pesan pemasaran apa pun kepada mereka. Ketika dimatikan, mencantumkan kotak opt-in pemasaran cukup cukup.
- **Status Opt-In Pemasaran Default** — Status awal opt-in pemasaran yang diterapkan pada akun pelanggan yang baru dibuat. Mati secara default (GDPR opt-out), jadi pelanggan baru mulai tidak terdaftar dari email pemasaran hingga mereka secara aktif mendaftar.

Saat double opt-in diaktifkan, pendaftaran memicu email konfirmasi dengan tautan verifikasi. Hingga pelanggan mengkliknya, mereka dicatat sebagai yang mendaftar tetapi belum diverifikasi, dan pengiriman pemasaran melewatinya — email transaksional (konfirmasi pesanan, pembaruan pengiriman, reset kata sandi) tidak pernah terpengaruh oleh pengaturan ini.

### Preferensi & Pembatalan Langganan

- **Aktifkan Pusat Preferensi Pelanggan** — Ketika diaktifkan, pelanggan dapat mengelola preferensi email dan SMS mereka dari halaman layanan mandiri yang terhubung dari dashboard akun mereka. Ketika dimatikan, halaman tersebut dan API pendukungnya mengembalikan tidak tersedia dan tautan dashboard disembunyikan. Tautan pembatalan langganan satu klik dalam email Anda tetap berjalan baik — celah ini diperlukan untuk kepatuhan dan tidak terpengaruh oleh pengaturan ini.
- **Kumpulkan Alasan Pembatalan Langganan** — Ketika diaktifkan, halaman pembatalan langganan satu klik meminta pelanggan untuk memberikan alasan singkat sebelum mengonfirmasi: *Saya menerima terlalu banyak email*, *Isinya tidak relevan bagi saya*, *Saya tidak pernah mendaftar untuk ini*, *Saya tidak lagi tertarik*, atau *Lainnya*. Alasan yang dipilih pelanggan dicatat ke jejak audit persetujuan sehingga Anda dapat meninjau pola pembatalan langganan seiring waktu.

### Persetujuan SMS

Jaga semua format markdown, jalur gambar, blok kode, dan istilah teknis.

- **Harus Verifikasi SMS** — Ketika diaktifkan (default), pelanggan harus memverifikasi nomor telepon mereka dengan kode satu kali sebelum Spwig mengirimkan mereka pesan SMS apa pun, termasuk pesan pemasaran.

Jika dimatikan, mencantumkan kotak centang opt-in SMS sudah cukup untuk memulai pengiriman.

Default ini diubah menjadi **aktif** untuk keamanan TCPA — nonaktifkan hanya jika Anda memiliki langkah verifikasi lain dalam alur pendaftaran Anda.

## Mode Perawatan

Aktifkan mode perawatan untuk sementa waktu mengambil toko Anda offline:
- Menampilkan pesan perawatan kustom kepada pengunjung
- Anda dapat menghubungkan halaman **Mode Perawatan** yang dibuat di Page Builder untuk pengalaman perawatan yang sepenuhnya bermerk
- Membatasi akses hanya untuk pengguna admin
- Berguna selama pembaruan besar atau migrasi

## Media Sosial

Hubungkan profil media sosial toko Anda. Ini muncul di bagian bawah halaman dan template email:

- **URL Facebook**
- **URL Twitter**
- **URL Instagram**
- **URL LinkedIn**

## Pengaturan SEO

Atur tag meta default yang digunakan ketika halaman tidak memiliki pengaturan SEO sendiri:

- **Judul Meta** — Judul halaman default (maksimal 60 karakter)
- **Deskripsi Meta** — Deskripsi default yang ditampilkan dalam hasil pencarian (maksimal 160 karakter)
- **Kata Kunci Meta** — Kata kunci koma terpisah default

## Pengaturan Pajak

Atur pengumpulan pajak di **Pengaturan > Pengaturan Pajak**:

1. **Metode Perhitungan** — Berdasarkan alamat pengiriman, alamat tagihan, atau lokasi toko
2. **Tarif Pajak** — Tetapkan tarif berdasarkan wilayah dan kelas pajak produk
3. **Tampilan Harga Pajak** — Tunjukkan harga termasuk pajak, tanpa pajak, atau keduanya

## Tips

- Atur zona waktu dengan benar sebelum memproses pesanan apa pun — ini memengaruhi semua timestamp dan laporan.
- Aktifkan checkout sebagai tamu untuk meningkatkan tingkat konversi.
- Isi alamat bisnis Anda untuk perhitungan pengiriman dan pajak yang akurat.
- Unggah logo dan favicon untuk pengalaman yang profesional dan bermerk.
- Gunakan **Waktu Pembuatan Akun Setelah Pembelian** untuk tingkat pendaftaran terbaik.
- Aktifkan pemeriksaan dua faktor untuk staf untuk melindungi admin toko Anda.
- Uji alur email menggunakan pengaturan **Email Redirect Uji Coba** sebelum diluncurkan.
- Atur **Waktu Pemrosesan Kembali Standar** untuk mencocokkan pemasok terlambat tercepat Anda — peramalan pesanan kembali menerapkan nilai tunggal ini di seluruh katalog Anda, jadi beri tahu sisi yang terlambat dari produk dengan kecepatan terlambat terpanjang.
- Perpendek **Jendela Perhitungan Kecepatan** jika Anda memiliki promosi atau pemesanan ulang yang sering dan ingin peramalan merespons cepat terhadap penjualan beberapa hari terakhir; perpanjang jika Anda ingin melihat permintaan yang lebih stabil dan tidak mudah mengalami lonjakan.
- Jika Anda mengaktifkan **Izinkan Pesanan Tunda Secara Default**, ingat bahwa hanya menetapkan titik awal untuk produk yang dibuat *setelah* perubahan — kembalilah pada produk yang ada secara individual jika Anda ingin pesanan tunda diaktifkan di seluruh katalog saat ini juga.
- Sesuaikan **Frekuensi Pemberitahuan Stok Rendah** dengan seberapa aktifnya Anda mengelola stok: **Real-time** untuk katalog yang bergerak cepat di mana setiap risiko kehabisan stok perlu ditangani segera, **Ringkasan Harian** atau **Ringkasan Mingguan** untuk menghindari kelelahan pemberitahuan pada katalog yang lebih besar.
- Isi **ID Pajak / Nomor PPN** dan teks bagian bawah sebelum invoice nyata pertama Anda pergi ke pelanggan — kedua bidang ini kosong secara default.
- Jika **Logo** Anda berupa SVG, unggah versi PNG atau JPG juga — **Lebar Logo Dokumen** tidak berdampak pada PDF karena Spwig tidak bisa menggambar seni SVG pada faktur dan formulir pengiriman yang dibuat.
- Biarkan **Aktifkan Opt-In Ganda untuk Email Pemasaran** dalam keadaan aktif kecuali Anda memiliki alasan khusus untuk menonaktifkannya — ini adalah default yang lebih aman untuk GDPR dan melindungi reputasi pengirim Anda dengan menjaga alamat yang belum diverifikasi dari email pemasaran Anda.
- Biarkan **Status Opt-In Pemasaran Standar** dalam keadaan non-aktif.

Pemeriksaan awal persetujuan pemasaran untuk akun baru melemahkan persyaratan opt-in GDPR, bahkan jika pelanggan secara teknis dapat membatalkan centang tersebut.
- Jangan nonaktifkan **Aktifkan Pusat Preferensi Pelanggan** hanya untuk menyederhanakan dasbor akun Anda — tanpa pengaturan ini, pelanggan masih dapat berhenti berlangganan dari satu jenis pesan, tetapi mereka kehilangan kemampuan untuk menyesuaikan preferensi secara detail (misalnya, tetap menerima pembaruan pengiriman tetapi berhenti berlangganan buletin).
- Biarkan **Wajibkan Verifikasi SMS** tetap aktif kecuali alur pendaftaran Anda sudah mengonfirmasi nomor telepon dengan cara lain (misalnya, login berbasis SMS) — pengaturan ini ada secara khusus untuk memastikan Anda tetap mematuhi aturan TCPA.

## Pemecahan Masalah

**Perubahan tidak muncul di storefront:**
- Bersihkan cache browser Anda
- Jalankan pembersihan cache dari panel admin
- Periksa apakah mode pemeliharaan secara tidak sengaja diaktifkan

**Email tidak terkirim:**
- Verifikasi pengaturan penyedia email Anda di Konfigurasi Email
- Pastikan **Mode Pengiriman Email** diatur ke **Live**
- Pastikan **Email Pengalihan Uji** kosong jika Anda ingin email dikirim ke penerima asli

**Konversi mata uang tidak berfungsi:**
- Verifikasi bahwa penyedia kurs Anda terhubung
- Periksa kredensial API di pengaturan kurs
- Coba perbarui kurs secara manual

**Email pemasaran tidak sampai ke pelanggan yang telah memilih masuk (opt-in):**
- Periksa apakah **Aktifkan Double Opt-In untuk Email Pemasaran** menyala — jika ya, pelanggan harus mengklik tautan konfirmasi di email verifikasi sebelum pengiriman pemasaran dilanjutkan
- Minta pelanggan untuk memeriksa folder spam/junk untuk email konfirmasi
- Konfirmasi bahwa opt-in pemasaran pelanggan masih aktif di preferensi mereka — klik berhenti berlangganan akan mematikannya kembali

**Pelanggan mengatakan mereka tidak dapat menemukan pusat preferensi:**
- Periksa apakah **Aktifkan Pusat Preferensi Pelanggan** menyala — ketika nonaktif, tautan dasbor disembunyikan dan halaman tidak tersedia secara desain
- Tautan berhenti berlangganan di email pemasaran mana pun selalu berfungsi terlepas dari pengaturan ini, jadi arahkan pelanggan ke sana sebagai cadangan