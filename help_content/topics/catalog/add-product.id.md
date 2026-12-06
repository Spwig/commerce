---
title: Menambahkan Produk
---

Panduan ini akan memandu Anda dalam membuat produk baru di toko Anda. Formulir produk diatur ke dalam bagian-bagian yang mencakup informasi dasar, media, harga, inventaris, SEO, dan lainnya — sehingga Anda dapat mengisi semuanya sekaligus atau kembali untuk melengkapi bagian-bagian nanti.

## Memulai

Dari bilah sisi, navigasikan ke **Produk > Semua Produk** untuk melihat katalog produk Anda. Klik tombol **+ Tambah Produk** di sudut kanan atas untuk membuka formulir pembuatan produk.

![Halaman daftar produk](/static/core/admin/img/help/add-product/product-list-page.webp)

## Informasi dasar

Bagian **Informasi Dasar** adalah tempat Anda mendefinisikan identitas inti produk Anda.

![Formulir tambah produk](/static/core/admin/img/help/add-product/add-product-form.webp)

### Field wajib

- **Nama** — Nama produk yang ditampilkan kepada pelanggan. Klik ikon globe untuk menambahkan terjemahan untuk bahasa lain.
- **Slug** — Versi nama yang ramah URL (dibuat secara otomatis). Sesuaikan jika diperlukan.
- **SKU** — Kode unit penyimpanan stok internal Anda.
- **Jenis Produk** — Pilih dari: Sederhana, Variabel, Digital, Bundel, Kartu Hadiah, Dapat Dikustomisasi, Dapat Dikonfigurasi, atau Pemesanan.
- **Kategori** — Tetapkan produk ke kategori untuk organisasi dan navigasi storefront.

### Status dan visibilitas

Ditemukan di bagian **Status** di bagian bawah formulir:

- **Status** — Atur ke **Draf** saat bekerja, **Diterbitkan** saat siap dijual, atau **Dihentikan** untuk produk yang tidak lagi Anda tawarkan.
- **Unggulan** — Centang untuk menyorot produk ini di storefront Anda.
- **Produk Digital** — Centang jika produk ini mencakup unduhan digital (file, lisensi). Dapat dikombinasikan dengan jenis produk apa pun.
- **Sembunyikan dari Storefront** — Menyembunyikan produk dari daftar katalog sambil tetap menjadikannya tersedia sebagai opsi konfigurator atau komponen bundel.

### Field opsional

- **Merek** — Kaitkan dengan merek jika berlaku.
- **Tag** — Tetapkan satu atau lebih tag di kartu **Tag** lebih jauh di tab ini. Tag berbeda dari Koleksi — mereka adalah label bebas cepat untuk mengorganisasi dan memfilter produk, bukan pengelompokan merchandising. Mulai mengetik untuk mencari tag yang ada, atau ketik nama baru untuk membuatnya secara langsung. Lihat topik bantuan **Tag Produk** untuk membuat, mengganti nama, dan menghapus tag secara massal secara langsung.

![Kartu Tag di tab Info Dasar, dengan dua tag yang diterapkan di pemilih tag](/static/core/admin/img/help/add-product/tags-card.webp)

### Deskripsi produk

- **Deskripsi Singkat** — Muncul di daftar produk dan kartu. Jaga agar singkat dan menarik.
- **Deskripsi Lengkap** — Deskripsi produk terperinci yang ditampilkan di halaman detail produk. Gunakan editor teks kaya untuk menambahkan format, gambar, video, dan tabel.

Kedua field deskripsi mendukung fitur terjemahan — klik ikon globe untuk menyediakan konten dalam bahasa lain.

### Fitur dan spesifikasi

Bagian **Detail Produk** berisi dua field data terstruktur:

- **Fitur** — Pasangan kunci-nilai untuk sorotan produk (misalnya, "Umur Baterai: 20 jam").
- **Spesifikasi** — Detail teknis untuk tab spesifikasi di halaman produk (misalnya, "Prosesor: Intel i7").

## Media

Bagian **Media** memungkinkan Anda mengelola gambar produk menggunakan Perpustakaan Media terintegrasi.

![Tab Media](/static/core/admin/img/help/add-product/media-tab.webp)

1. Klik **+ Tambah Gambar dari Perpustakaan Media** untuk membuka pemilih media.
2. Pilih gambar yang ada atau unggah yang baru secara langsung.
3. Seret gambar untuk mengatur ulang urutan — **gambar pertama** menjadi gambar produk utama yang ditampilkan di daftar dan kartu.

Field **Jenis Galeri**, di kartu **Pengaturan Galeri** di bawah daftar gambar, mengontrol bagaimana gambar ditampilkan di storefront: Galeri Standar, Karusel, Tata Letak Grid, Galeri Zoom, atau Tampilan 360°.

## Harga

Atur harga produk Anda dan konfigurasikan penjualan.

![Tab Harga](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Harga reguler

- **Harga Reguler** — Harga ritel standar yang akan dilihat pelanggan.

Mata uang diatur bersama dengan jumlah harga.
- **Biaya** — Biaya barang Anda, digunakan untuk perhitungan laba.

Ini tidak per maih ditampilkan kepada pelanggan.

### Pengaturan Penjualan

Atur diskon sementara:

- **Jenis Penjualan** — Pilih dari: Tidak Ada Penjualan, Harga Jual Tetap, Jumlah Diskon, atau Persentase Diskon.
- **Nilai Penjualan** — Jumlah diskon atau persentase.
- **Tanggal Mulai Penjualan / Tanggal Berakhir Penjualan** — Jadwalkan kapan penjualan aktif dan berakhir. Biarkan kosong untuk mulai segera atau tidak ada tanggal berakhir.

### Harga Berbagai Mata Uang

Jika fitur multi-mata uang diaktifkan di toko Anda, bidang **Strategi Harga** muncul:

- **Harga Dinamis** — Harga dalam mata uang lain dihitung otomatis menggunakan tingkat tukar yang Anda konfigurasi.
- **Harga Tetap** — Tetapkan harga spesifik untuk setiap mata uang secara terpisah menggunakan bagian **Harga Berbagai Mata Uang** yang muncul di bawahnya.

## Inventaris

Kelola tingkat stok, perilaku pengiriman, dan atribut produk fisik.

![Tab Inventaris](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Pengelolaan Stok

- **Lacak Inventaris** — Aktifkan untuk melacak jumlah stok (aktif secara default).
- **Ambang Batas Stok Rendah** — Terima peringatan ketika stok turun di bawah angka ini (default: 5).
- **Izinkan Pemesanan Kembali** — Aktifkan untuk menerima pesanan bahkan ketika kehabisan stok. Produk baru mulai dengan nilai **Izinkan Pemesanan Kembali Secara Default** dari **Pengaturan > Pengaturan Toko > E-commerce**, tetapi Anda dapat menimpanya per produk di sini kapan pun.
- **Tindakan Stok Habis** — Menimpa perilaku situs atau kategori ketika produk ini kehabisan stok: sembunyikan, tampilkan sebagai tidak tersedia, tampilkan tombol "Beri Tahu Saya", atau izinkan pemesanan kembali.

Jumlah stok dikelola per gudang. Setelah menyimpan produk, gunakan bagian **Barang Stok** di bagian bawah formulir (atau navigasi ke **Produk > Barang Stok**) untuk menyetel jumlah di setiap lokasi gudang.

### Atribut Fisik

Masukkan berat produk (kg) dan dimensi (panjang, lebar, tinggi dalam cm) untuk perhitungan pengiriman yang akurat.

### Pengiriman

- **Membutuhkan Pengiriman** — Apakah produk ini perlu dikirimkan ke pelanggan. Aktif secara default untuk produk fisik; toko Anda dan proses checkout menggunakannya untuk menentukan apakah mengumpulkan alamat pengiriman dan menawarkan biaya pos untuk pesanan. Spwig secara otomatis menonaktifkannya untuk produk Digital, Pemesanan, dan Kartu Hadiah, karena produk-produk ini tidak per maih dikirimkan — Anda tidak perlu (dan tidak bisa) mengaktifkannya kembali untuk jenis produk ini. Biarkan dicentang untuk produk fisik yang tampaknya mirip digital, seperti kartu hadiah cetak yang dikirim dalam kotak.
- **Kemasan Pengiriman Favorit** — Pilih salah satu kemasan pengiriman yang telah dikonfigurasi secara opsional. Ketika diatur, dimensi kemasan sendiri digunakan untuk perhitungan tarif pengiriman alih-alih berat dan dimensi produk di atas — berguna ketika produk selalu dikirim dalam kotak standar yang sama atau amplop. Biarkan kosong untuk menggunakan atribut fisik produk sendiri. Kelola kemasan yang tersedia di bawah **Pengiriman > Kemasan**.

### Pemesanan Awal

Gunakan kartu **Pemesanan Awal** untuk menjual produk sebelum memiliki stok sama sekali — berguna untuk rilisan mendatang yang ingin Anda mulai menerima pesanan sebelum peluncuran:

- **Apakah Pemesanan Awal** — Aktifkan untuk memungkinkan pelanggan membeli produk ini bahkan ketika kehabisan stok.
- **Tanggal Rilis Pemesanan Awal** — Tanggal ketersediaan yang diharapkan, ditampilkan kepada pelanggan.
- **Pesan Pemesanan Awal** — Pesan khusus singkat yang ditampilkan kepada pelanggan, hingga 200 karakter (misalnya, "Dikirim Maret 2026").

### Identifikasi Produk

Kode produk standar untuk daftar pasar dan sistem inventaris:

- **GTIN** — Nomor Barang Perdagangan Global
- **EAN** — European Article Number
- **UPC** — Universal Product Code (AS)
- **ISBN** — Untuk buku-buku
- **ASIN** — Identifikasi Amazon
- **MPN** — Nomor Bagian Pabrikan

### Pengiriman Internasional / Kepabeanan

Dibutuhkan untuk pengiriman internasional (perluas bagian **Pengiriman Internasional / Kepabeanan**):

- **Kode HS** — Kode klasifikasi Sistem Harmonisasi
- **Negara Asal** — Dimana produk diproduksi
- **Harga Satuan Kepabeanan** — Nilai yang dinyatakan per unit untuk kepabeanan
- **Nomor Izin Ekspor** — Dibutuhkan hanya untuk barang yang dikendalikan atau dibatasi
- **Tanggal Kadaluarsa Izin Ekspor** — Tanggal kadaluarsa izin ekspor

## SEO

Optimalkan visibilitas mesin pencari produk Anda.

![Tab SEO](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Judul Meta** — Judul yang ditampilkan dalam hasil mesin pencari. Klik ikon dunia untuk menerjemahkan.
- **Deskripsi Meta** — Deskripsi ringkas untuk hasil pencarian (maksimal 160 karakter). Klik ikon dunia untuk menerjemahkan.
- **Buat SEO Otomatis** — Centang untuk secara otomatis membuat konten SEO ketika produk disimpan.

Pratinjau **Hasil Pencarian** secara langsung menunjukkan bagaimana produk Anda akan terlihat dalam hasil pencarian Google.

## Pengaturan halaman produk

Pada tab **Lanjutan**, kartu **Pengaturan Halaman Produk** memungkinkan Anda mengontrol bagaimana tampilan halaman toko produk ini:

- **Template Halaman** — Menimpa tata letak halaman produk situs default untuk produk ini: Klasik, Lebar Penuh, Fokus Galeri, atau Digital. Biarkan setel ke **Gunakan Default Situs** untuk mewarisi tata letak apa pun yang ditentukan oleh pengaturan Desain — kebanyakan produk sebaiknya tetap pada default sehingga perubahan template di sana diterapkan secara otomatis.
- **Tampilkan Produk Terkait** — Menampilkan produk terkait di bagian bawah halaman.
- **Tampilkan Ulasan** — Menampilkan ulasan pelanggan.
- **Tampilkan Spesifikasi** — Menampilkan tab spesifikasi.

Bidang **Jenis Galeri** — yang mengontrol bagaimana gambar produk ditampilkan (Galery Standar, Carousel, Tata Letak Grid, Galeri Zoom, atau Tampilan 360°) — diatur secara terpisah, pada tab **Media**.

![Tab Lanjutan menunjukkan kartu Pengaturan Halaman Produk dengan dropdown Template Halaman, dan kartu Detail Teknis di bawahnya](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Saluran Penjualan

Bidang **Saluran Penjualan** (pada bagian Status) mengontrol di mana produk dapat dijual:

- **Semua Saluran** — Tersedia secara online dan di toko (POS).
- **Hanya Online** — Tidak tersedia melalui terminal POS.
- **Hanya Di Toko** — Tidak terdaftar secara online; hanya tersedia di toko fisik Anda.

Bidang **Barcode** juga tersedia untuk pemindaian barcode POS.

## Menyimpan produk Anda

Ketika Anda siap, gunakan tombol simpan di sudut kanan atas. Produk Anda akan terlihat di toko setelah statusnya diatur menjadi **Terbitkan**.

## Tips

- Mulai dengan status **Draf** sehingga Anda dapat menyempurnakan produk sebelum pelanggan melihatnya.
- Unggah beberapa gambar — produk dengan beberapa foto akan lebih baik dalam konversi.
- Isi bidang **SEO** untuk meningkatkan keterlihatan dalam mesin pencari.
- Gunakan **Kategori**, **Merek**, dan **Tag** untuk membantu pelanggan menavigasi katalog Anda.
- Untuk produk variabel (misalnya, ukuran atau warna berbeda), pilih jenis **Produk Variabel** dan tambahkan variasi setelah menyimpan.
- Gunakan **Fitur** dan **Spesifikasi** untuk menambahkan data produk yang terstruktur yang ditampilkan dalam tab khusus di halaman produk.
- Jika **Membutuhkan Pengiriman** tidak bisa dicentang, lihat **Jenis Produk** — Spwig menonaktifkan pengiriman secara otomatis untuk produk Digital, Pemesanan, dan Kartu Hadiah, karena ketiga jenis tersebut tidak pernah dikirim secara fisik.
- Tetapkan **Kemasan Pengiriman Favorit** untuk produk yang selalu dikirim dalam kotak yang sama — ini menghemat Anda dari harus terus-menerus menyesuaikan berat dan dimensi produk tersebut dengan kotak yang sebenarnya Anda gunakan.