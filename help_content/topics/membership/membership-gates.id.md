---
title: Gerbang Khusus Anggota
---

Gerbang mengontrol apa yang dapat dilihat atau dilakukan oleh non-anggota pada produk tertentu, secara independen dari harga. Gunakan gerbang ketika Anda ingin sebuah produk dikhususkan untuk anggota — baik itu berarti menyembunyikan harganya, memblokir tombol pembelian, atau menyembunyikan produknya sepenuhnya.

## Tiga Mode Gerbang

Navigasi ke **Keanggotaan > Gerbang Produk**, cari (atau tambahkan) produk yang ingin Anda batasi, dan pilih **Mode khusus anggota**:

| Mode | Yang dilihat oleh non-anggota |
|---|---|
| **Terbuka untuk semua** | Tidak ada pembatasan — bawaan untuk setiap produk |
| **Sembunyikan harga dari non-anggota** | Halaman produk dan daftar menampilkan produk, tetapi harga disembunyikan hingga pelanggan menjadi anggota yang memenuhi syarat |
| **Tampilkan harga, blokir pembelian oleh non-anggota** | Harga terlihat, tetapi tambah ke keranjang dan checkout diblokir untuk non-anggota |
| **Sembunyikan produk sepenuhnya dari non-anggota** | Produk tidak muncul di mana pun yang akan dilihat oleh non-anggota — daftar, pencarian, atau tautan langsung |

Secara opsional, atur **Tier yang diperlukan** — biarkan kosong untuk membiarkan *setiap* anggota aktif melewati gerbang, atau pilih tier tertentu (misalnya hanya VIP) sehingga anggota lainnya diperlakukan sama dengan non-anggota untuk produk ini.

## Memilih Mode: Pertimbangan SEO

**Sembunyikan harga** dan **Tampilkan harga, blokir pembelian** keduanya tetap membuat produk dapat ditemukan — diindeks oleh mesin pencari, muncul di sitemap dan feed produk Anda, dan dapat mendorong lalu lintas organik serta minat "pengantar" bahkan dari orang-orang yang belum menjadi anggota. Ini biasanya pilihan yang lebih baik jika Anda ingin eksklusivitas itu sendiri menjadi bagian dari pemasaran Anda.

**Sembunyikan produk sepenuhnya** menghapus produk dari daftar storefront, pencarian, dan (karena tidak dirender untuk pengunjung anonim) secara efektif juga dari pengindeksan mesin pencari. Pilih ini hanya ketika produk benar-benar tidak boleh dapat ditemukan oleh publik sama sekali — misalnya, katalog perdagangan internal, atau lini produk yang diembargo hingga peluncuran.

Jika Anda ragu, mulailah dengan **Sembunyikan harga** atau **Tampilkan harga, blokir pembelian** — Anda selalu dapat memperketat menjadi **Sembunyikan sepenuhnya** nanti, tetapi memulihkan visibilitas pencarian yang hilang setelah menyembunyikan produk lebih lambat.

## Bawaan Seluruh Toko

Secara bawaan, setiap produk adalah **Terbuka untuk semua**. Untuk membuat *seluruh toko* khusus anggota di satu tempat, atur **Mode khusus anggota seluruh toko** di bawah **Pengaturan Situs > E-Commerce** (secara opsional dipasangkan dengan **Tier yang diperlukan seluruh toko**). Setiap produk kemudian mewarisi gerbang tersebut — kecuali produk yang memiliki gerbangnya sendiri, yang selalu menimpa bawaan seluruh toko (termasuk mengatur produk individual kembali menjadi **Terbuka untuk semua**).

## Cara Kerja Kualifikasi

Seorang pengunjung "memenuhi syarat" untuk gerbang ketika mereka memiliki keanggotaan aktif (lihat [Ikhtisar Keanggotaan](membership-overview) untuk apa yang dihitung sebagai aktif) dan, jika gerbang menentukan **Tier yang diperlukan**, keanggotaan mereka berada di tier yang tepat tersebut. Pengunjung yang memenuhi syarat melihat produk persis seperti produk tanpa gerbang — harga penuh, sepenuhnya dapat dibeli, sepenuhnya terlihat.

## Contoh: Rilis Akses Awal

**Skenario:** Lini produk baru hanya harus terlihat dan dapat dibeli oleh tier VIP Anda selama dua minggu pertama.

1. Terbitkan produk secara normal.
2. Pergi ke **Keanggotaan > Gerbang Produk**, pilih produk, dan atur **Mode khusus anggota** menjadi **Sembunyikan produk sepenuhnya dari non-anggota**.
3. Atur **Tier yang diperlukan** menjadi `VIP`.
4. Setelah jendela akses awal berakhir, ubah mode kembali menjadi **Terbuka untuk semua** untuk membuatnya tersedia di seluruh toko.

## Tips

- Sebuah gate tidak tergantung pada [Harga Khusus Anggota](member-pricing) — Anda dapat menerapkan gate pada visibilitas produk tanpa memberinya diskon khusus anggota, dan sebaliknya.
- Jika sebuah produk tetap terlihat sepenuhnya tetapi hanya memberi harga yang lebih rendah kepada anggota, Anda tidak perlu menerapkan gate sama sekali — Harga Khusus Anggota menangani hal itu secara mandiri.
- Gabungkan **Tingkat Wajib** dengan tingkat tertinggi Anda untuk menciptakan rentang "eksklusif VIP" yang sejati, berbeda dengan tingkat bawah yang hanya mendapatkan diskon.
- Tinjau kembali produk yang terkunci secara berkala — sebuah produk yang tetap diatur pada **Sembunyikan sepenuhnya** setelah jangka promosi berakhir akan tidak terlihat oleh pelanggan yang mungkin sekarang ingin menjelajahinya.
- Gate diterapkan per produk, bukan per kategori — untuk menerapkan gate pada keseluruhan kategori, terapkan mode yang sama pada masing-masing produk di dalamnya.