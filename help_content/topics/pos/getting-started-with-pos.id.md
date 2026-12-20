---
title: Memulai dengan POS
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

Spwig POS mengubah tablet atau browser apa pun menjadi kasir toko lengkap — terhubung ke katalog produk, inventaris, dan riwayat pesanan Anda. Daftar periksa ini memandu Anda dari instalasi baru hingga penjualan pertama Anda. Setiap langkah memiliki tautan ke topik khusus jika Anda ingin detail lengkap.

![Dasbor POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Langkah 1: Aktifkan POS untuk lokasi toko

Terminal POS terhubung ke lokasi toko fisik. Di Spwig, lokasi toko adalah gudang yang ditandai sebagai lokasi ritel.

1. Navigasi ke **Katalog > Gudang** di bilah sisi admin Anda.
2. Buka gudang yang ingin Anda gunakan sebagai toko, atau buat yang baru.
3. Centang pengalih **Lokasi ritel** dan masukkan **nama tampilan POS** (misalnya, "Toko High Street"). Nama ini muncul pada struk dan pemilih terminal.
4. Simpan gudang.

Jika Anda memiliki beberapa toko atau ingin mengelompokkannya untuk pelaporan regional, buat **Grup Toko** terlebih dahulu di **POS > Grup Toko**, lalu tetapkan setiap gudang ke grup tersebut. Grup toko memungkinkan Anda mengatur mata uang, zona waktu, dan template struk bersama yang diwarisi oleh semua lokasi dalam grup.

## Langkah 2: Buat atau verifikasi setidaknya satu akun staf dengan akses POS

Staf Anda masuk ke POS menggunakan kredensial yang sama yang mereka gunakan untuk admin Spwig. Akun staf apa pun dengan status **Aktif** dan setidaknya izin `pos_admin` dapat mengakses POS.

Untuk memeriksa atau memberikan akses, pergi ke **Pengaturan > Manajemen Staf**, buka akun anggota staf, dan pastikan mereka memiliki peran POS yang sesuai. Tidak diperlukan akun POS terpisah.

> **Masuk dua faktor di kasir:** jika akun menggunakan masuk dua faktor, kasir akan meminta kode dari aplikasi autentikator setelah kata sandi. Kode pemulihan juga berfungsi.

## Langkah 3: Daftarkan terminal POS pertama Anda

Terminal mewakili satu kasir atau perangkat. Anda mendaftarkannya di admin, lalu memasangkan perangkat fisik ke terminal tersebut menggunakan kode pemasangan sekali pakai.

1. Navigasi ke **POS > Terminal POS** dan klik **+ Tambah Terminal POS**.
2. Beri nama terminal (misalnya, "Kasir Depan") dan tetapkan ke lokasi toko yang Anda aktifkan di Langkah 1.
3. Simpan terminal. Spwig menghasilkan **kode pemasangan 8 karakter** — Anda akan melihatnya di halaman detail terminal.
4. Pada perangkat yang ingin Anda gunakan sebagai kasir, buka browser dan pergi ke `/pos/`.
5. Masukkan kode pemasangan saat diminta. Perangkat sekarang terhubung ke terminal ini.

Kode pemasangan hanya sekali pakai. Jika Anda perlu memasangkan ulang perangkat, buka terminal di admin dan klik **Buat ulang kode pemasangan**.

Untuk opsi konfigurasi perangkat keras (pencetak struk, pemindai barcode, laci kas), lihat [Pengaturan Terminal POS](pos-terminal-setup).

## Langkah 4: Konfigurasikan penyedia pembayaran

Penyedia pembayaran menghubungkan pembaca kartu Anda ke jaringan pembayaran seperti Stripe Terminal atau Square. Gunakan wizard pengaturan 5 langkah untuk memasukkan kredensial Anda.

1. Navigasi ke **POS > Penyedia Pembayaran** dan klik **Konfigurasi penyedia**.
2. Wizard terbuka di `/admin/pos/terminal-provider/wizard/step1/`.

![Wizard Penyedia Pembayaran](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Pilih penyedia Anda (misalnya, **Stripe Terminal**) dan ikuti instruksi di layar melalui kelima langkah: pilih penyedia → instruksi pengaturan → masukkan kredensial → uji koneksi → konfigurasikan lokasi.
4.

Lencana **Terhubung** berwarna hijau mengonfirmasi bahwa integrasi sudah aktif.

Jika Anda hanya membutuhkan pembayaran tunai dan entri kartu manual, pilih **Manual** sebagai penyedia — tidak diperlukan kredensial.

Untuk detail bidang kredensial untuk setiap penyedia yang didukung, lihat [Pengaturan Penyedia Pembayaran POS](pos-payment-provider-setup).

## Langkah 5: Pasangkan pembaca kartu

Dengan penyedia pembayaran yang terhubung, Anda dapat memasangkan pembaca kartu fisik ke salah satu terminal Anda menggunakan wizard pembaca 3 langkah.

1. Navigasi ke **POS > Card Readers** dan klik **Add reader**.
2. Wizard pembaca dimulai di `/admin/pos/reader/wizard/step1/`.
3. Pilih penyedia Anda, lalu pilih **Register new device** (masukkan kode yang ditampilkan di layar pembaca) atau **Discover existing** (Spwig mengambil pembaca yang sudah terdaftar dengan penyedia).
4. Pada langkah terakhir, tetapkan pembaca ke terminal yang Anda buat di Langkah 3.

Setiap terminal mendukung satu pembaca kartu yang ditugaskan. Anda dapat menugaskan ulang pembaca kapan saja dari daftar Card Readers.

## Langkah 6: Desain struk Anda (opsional untuk hari pertama)

Spwig membuat template struk secara otomatis. Anda dapat mulai menjual segera tanpa menyentuhnya — template default mencetak nama toko, alamat, penjualan terperinci, metode pembayaran, dan footer "Terima kasih atas pembelian Anda!".

Ketika Anda siap untuk menyesuaikan, pergi ke **POS > Receipt Templates**. Opsi termasuk logo Anda, nomor ID pajak, promosi kode QR, kebijakan pengembalian, dan lebar kertas (58mm atau 80mm untuk printer termal). Anda dapat membuat template terpisah per toko atau per grup toko.

## Langkah 7: Buka shift pertama Anda

Shift melacak siapa yang memproses penjualan dan berapa banyak uang tunai yang seharusnya ada di laci. Kasir membuka dan menutup shift di POS itu sendiri.

1. Pada perangkat yang dipasangkan, pergi ke `/pos/` dan masuk dengan kredensial staf Anda.
2. Pilih terminal dan lokasi toko.
3. Spwig meminta Anda untuk **menghitung uang muka pembukaan** — masukkan jumlah uang tunai yang sudah ada di laci (masukkan `0` jika laci kosong).
4. Ketuk **Open Shift**. Kasir sekarang siap untuk menjual.

Untuk penjelasan lengkap tentang shift, pergerakan kas, dan laporan rekonsiliasi, lihat [Mengelola Shift POS](pos-shifts).

## Langkah 8: Proses penjualan pertama Anda

Setelah shift dibuka, menjual sangat mudah:

1. Cari produk berdasarkan nama, pindai barcode, atau jelajahi kategori untuk menambahkan item ke keranjang.
2. Terapkan diskon atau kode voucher jika diperlukan.
3. Ketuk **Charge** untuk memulai pembayaran. Pilih metode pembayaran (tunai, kartu melalui pembaca, atau pembayaran terbagi).
4. Untuk pembayaran kartu, pembaca meminta pelanggan untuk menepuk atau memasukkan kartu mereka.
5. Struk dicetak secara otomatis (atau menampilkan opsi struk digital). Pesanan disimpan ke riwayat pesanan Anda secara real time.

## Langkah 9: Tutup shift di akhir hari

Menutup shift mengunci kasir dan menghasilkan ringkasan rekonsiliasi.

1. Dari menu POS, ketuk **Close Shift**.
2. Hitung uang tunai di laci dan masukkan totalnya saat diminta.
3. Spwig menghitung uang tunai yang diharapkan berdasarkan uang muka pembukaan, penjualan tunai, dan pergerakan kas apa pun selama shift, dan menunjukkan selisihnya kepada Anda.
4. Konfirmasi untuk menutup. Laporan shift disimpan dan terlihat di **POS > Shifts** di admin Anda.

Catat setiap uang tunai yang dikeluarkan dari atau ditambahkan ke laci selama hari sebagai **pergerakan kas** (melalui menu shift) daripada menyesuaikan jumlah penutupan — ini menjaga rekonsiliasi Anda tetap akurat.

## Tips

- Selesaikan Langkah 1 hingga 5 sebelum hari pertama perdagangan Anda.

Langkah 6 hingga 9 dapat dilakukan pada hari yang sama.
- Gunakan kata sandi staf yang kuat namun mudah diingat — staf POS mengetik kredensial mereka di kasir, sehingga kata sandi yang terlalu kompleks akan memperlambat mereka.
- Jika pembaca kartu tidak muncul secara online, klik **Sinkronkan pembaca** di halaman Pembaca Kartu untuk menarik status terbaru dari penyedia Anda.
- Uji alur lengkap (buka shift → penjualan → struk → tutup shift) dengan transaksi uji $0,01 sebelum periode perdagangan sibuk Anda.
- POS berfungsi secara offline untuk penjualan tunai dasar.

Pembayaran terminal kartu memerlukan koneksi internet untuk otorisasi.
- Anda dapat memiliki beberapa terminal di satu lokasi toko — tambahkan catatan terminal baru di admin dan kaitkan dengan perangkat yang berbeda.