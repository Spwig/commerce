---
title: Program Afiliasi
---

Program afiliasi memungkinkan Anda merekrut mitra yang mempromosikan produk Anda dan mendapatkan komisi atas penjualan yang mereka hasilkan. Afiliasi berbagi tautan rujukan unik, dan Spwig secara otomatis melacak klik, mengatribusikan pesanan, dan menghitung komisi.

![Program afiliasi](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Cara Kerjanya

1. Anda membuat satu atau lebih **program afiliasi** dengan tingkat komisi dan aturan
2. Afiliasi **daftar** melalui portal publik atau ditambahkan secara manual
3. Setiap afiliasi mendapatkan **tautan rujukan unik** dengan kode pelacakan
4. Ketika pelanggan mengklik tautan tersebut dan melakukan pembelian, **komisi** dicatatkan
5. Anda meninjau dan menyetujui komisi, lalu memproses **pembayaran**

## Membuat Program

Navigasi ke **Pemasaran > Program Afiliasi** dan klik **Tambahkan Program**.

### Pengaturan Program

| Pengaturan | Keterangan |
|---------|-------------|
| **Nama** | Nama program yang terlihat oleh afiliasi (misalnya, "Program Mitra") |
| **Jenis Komisi** | **Persentase** dari nilai penjualan atau **Jumlah Tetap** per penjualan |
| **Tarif Komisi** | Persentase atau jumlah tetap yang diperoleh afiliasi |
| **Lama Kuki** | Berapa hari kuki pelacakan rujukan bertahan (default: 30 hari) |
| **Pembayaran Minimum** | Penghasilan minimum sebelum afiliasi dapat meminta pembayaran |
| **Penerimaan Afiliasi Otomatis** | Menerima aplikasi afiliasi baru secara otomatis, atau memerlukan persetujuan manual |
| **Status** | Aktif, jeda, atau ditutup |

### Jenis Komisi

- **Persentase** — Afiliasi mendapatkan persentase dari apa yang dibayar pelanggan atas barang tersebut, setelah semua diskon dan tanpa ongkos kirim dan pajak (misalnya, 10% dari barang yang terjual seharga $100 = $10 komisi)
- **Tetap** — Afiliasi mendapatkan jumlah tetap per penjualan terlepasai dari nilai pesanan (misalnya, $5 per penjualan)

## Mengelola Afiliasi

Navigasi ke **Pemasaran > Afiliasi** untuk melihat dan mengelola akun afiliasi.

### Detail Afiliasi

Setiap afiliasi memiliki:
- **Kode Afiliasi** — Kode unik yang digunakan dalam URL rujukan (dibuat secara otomatis atau disesuaikan)
- **Tautan Rujukan** — URL pelacakan lengkap yang dibagikan afiliasi (misalnya, `yourstore.com/?ref=CODE`)
- **Status** — Menunggu, disetujui, atau ditolak
- **Cara Pembayaran** — Bagaimana afiliasi menerima pembayaran (PayPal atau transfer bank)
- **Keanggotaan Program** — Program mana yang dimiliki afiliasi

### Menambahkan Afiliasi Secara Manual

1. Klik **Tambahkan Afiliasi**
2. Pilih akun pelanggan yang sudah ada atau buat yang baru
3. Tetapkan afiliasi ke satu atau beberapa program
4. Tetapkan kode afiliasi (atau kosongkan untuk dibuat otomatis)

### Portal Afiliasi

Afiliasi mengakses portal yang terbuka bagi publik di mana mereka dapat:
- Lihat dashboard mereka dengan pendapatan dan statistik klik
- Salin tautan rujukan mereka
- Lacak sejarah komisi
- Meminta pembayaran

URL portal tersedia secara otomatis di `/affiliate/` pada toko Anda.

## Pelacakan dan Komisi

### Bagaimana Cara Kerja Pelacakan

1. Pelanggan mengklik tautan rujukan afiliasi
2. Kuki pelacakan diatur di browser pelanggan (bertahan selama jangka waktu kuki yang dikonfigurasi)
3. Jika pelanggan memesan pesanan dalam jangka waktu kuki, pesanan tersebut dikaitkan dengan afiliasi
4. Catatan komisi dibuat dengan status **Menunggu**

### Status Komisi

| Status | Keterangan |
|--------|-------------|
| **Menunggu** | Komisi dicatatkan, menunggu tinjauan |
| **Disetujui** | Diverifikasi dan siap dibayarkan |
| **Ditolak** | Komisi ditolak (misalnya, pesanan yang mencurigakan atau barang yang dikembalikan) |
| **Dibayarkan** | Komisi termasuk dalam pembayaran yang selesai |

### Meninjau Komisi

Navigasi ke **Pemasaran > Komisi** untuk meninjau komisi yang menunggu:

1. Periksa detail pesanan untuk memverifikasi penjualan sah
2. Klik **Setujui** untuk mengonfirmasi, atau **Tolak** dengan alasan
3. Komisi yang disetujui menumpuk menuju keseimbangan pembayaran afiliasi

## Pembayaran

Ketika keseimbangan komisi yang disetujui afiliasi mencapai ambang batas pembayaran minimum, Anda dapat memproses pembayaran.

### Memproses Pembayaran

1.

Navigasi ke **Pemasaran > Pembayaran**
2.

Simpan semua format markdown, jalur gambar, blok kode, dan istilah teknis.

Pilih afiliasi dengan saldo yang tersedia
3.

Pilih metode pembayaran:
   - **PayPal** — Kirim dana langsung ke email PayPal afiliasi
   - **Transfer Bank** — Catat transfer bank manual
4.

Konfirmasi dan proses pembayaran
5.

Status pembayaran diperbarui menjadi **Selesai** dan komisi ditandai sebagai **Dibayar**

### Penyedia Pembayaran

Spwig terintegrasi dengan penyedia pembayaran untuk pembayaran otomatis:
- **PayPal** — Pembayaran massal otomatis melalui PayPal API
- **Airwallex** — Pembayaran internasional dengan kurs yang kompetitif
- **Manual** — Catat pembayaran yang diproses di luar Spwig

## Tautan Referensi

Tautan referensi setiap afiliasi mengikuti pola berikut:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Afiliasi juga dapat membuat tautan ke produk atau kategori tertentu:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

Parameter `ref` berfungsi di halaman mana pun — cookie pelacakan diatur terlepas dari halaman pendaratan.

## Analitik Program

Dasbor program afiliasi menampilkan:
- **Total Klik** — Berapa kali tautan referensi telah diklik
- **Total Pesanan** — Pesanan yang diatribusikan ke afiliasi
- **Total Komisi** — Jumlah semua komisi (menunggu, disetujui, dan dibayar)
- **Afiliasi Aktif** — Jumlah afiliasi yang disetujui saat ini menghasilkan referensi

## Tips

- Mulai dengan **komisi berbasis persentase** (5–15%) — ini berkembang secara alami dengan nilai pesanan dan mudah dipahami oleh afiliasi.
- Atur **umur cookie 30 hari** sebagai garis dasar — ini memberi pelanggan waktu untuk kembali dan menyelesaikan pembelian mereka sambil tetap mengatribusikan penjualan ke afiliasi.
- Aktifkan **setujui otomatis** untuk program publik untuk mengurangi hambatan, atau gunakan persetujuan manual untuk program khusus undangan di mana Anda ingin memverifikasi setiap afiliasi.
- Atur **payout minimum** yang wajar (misalnya, $25–$50) untuk menghindari pemrosesan banyak transaksi kecil.
- Sesuaikan **portal afiliasi** agar sesuai dengan merek Anda — afiliasi lebih mungkin mempromosikan toko Anda ketika pengalaman terasa profesional.
- Pantau komisi secara teratur untuk **pola penipuan** seperti referensi diri sendiri, tingkat pengembalian yang tidak biasa tinggi, atau volume klik yang mencurigakan.