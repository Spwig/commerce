---
title: Peran & Izin Staf
---

Peran staf memungkinkan Anda mengontrol secara tepat apa yang dapat dilihat dan dilakukan oleh setiap anggota tim — baik di panel admin maupun di terminal POS. Definisikan peran dengan izin spesifik, lalu tetapkan ke anggota staf. Seorang pengguna dapat memiliki beberapa peran, dan izin efektif mereka adalah gabungan dari semua peran yang ditetapkan.

![Peran staf](/static/core/admin/img/help/staff-roles/role-list.webp)

## Cara Kerjanya

1. Anda membuat **peran** yang mendefinisikan seperangkat izin (misalnya, "Manajer Pesanan", "Kasir")
2. Setiap peran mengontrol dua jenis akses: **izin panel admin** dan **izin POS**
3. Anda **menetapkan peran** ke anggota staf dari halaman profil mereka
4. Izin efektif anggota staf adalah **gabungan** dari semua peran mereka — jika ada peran yang memberikan akses, pengguna tersebut memilikinya
5. Izin **di-cache** untuk performa dan diperbarui secara otomatis ketika peran berubah

## Peran Pra-Definisi

Spwig menyertakan 7 peran bawaan yang mencakup struktur tim yang paling umum. Peran ini tidak dapat dihapus, tetapi Anda dapat membuat peran kustom untuk kebutuhan yang lebih spesifik.

| Peran | Akses | Deskripsi |
|------|--------|-------------|
| **Pemilik Toko** | Admin + POS | Akses penuh ke semua hal. Untuk administrator toko utama. |
| **Manajer Toko** | Admin + POS | Operasional sehari-hari — akses penuh ke produk, pesanan, pelanggan, pemasaran, dan pencarian. Hanya lihat untuk desain, email, pembayaran, dan pengaturan. |
| **Editor Konten** | Admin | Mengelola halaman, artikel blog, desain, dan media. Hanya lihat untuk produk. |
| **Manajer Pesanan** | Admin | Menangani pesanan, pengiriman, pengembalian, dan layanan pelanggan. Hanya lihat untuk produk. |
| **Manajer Pemasaran** | Admin | Mengelola promosi, voucher, afiliasi, loyalitas, dan program rujukan. Hanya lihat untuk produk, pelanggan, dan media. |
| **Kasir** | Hanya POS | Staf POS lini depan. Dapat memproses penjualan dan memeriksa saldo kartu hadiah. Tidak ada diskon, pengembalian dana, atau manajemen kas. |
| **Kasir Senior** | Hanya POS | Staf POS berpengalaman. Dapat memproses pengembalian dana, menerapkan diskon (hingga 25%), mengelola kas, dan menutup shift. |

## Membuat Peran Kustom

Navigasi ke **Pengaturan > Peran Staf** dan klik **Tambah Peran**.

### Pengaturan Umum

| Pengaturan | Deskripsi |
|---------|-------------|
| **Nama Tampilan** | Nama peran yang ditampilkan di admin (misalnya, "Staf Gudang") |
| **Deskripsi** | Penjelasan singkat tentang tujuan peran ini |
| **Urutan Penyortiran** | Mengontrol urutan tampilan dalam daftar peran |
| **Ikon** | Pilih dari 20 ikon untuk mengidentifikasi peran secara visual |
| **Warna Lencana** | Warna yang digunakan untuk lencana peran (Biru, Hijau, Oranye, Merah, Teal, Abu-abu) |
| **Panel Admin** | Aktifkan apakah peran ini memberikan akses backend admin |
| **Terminal POS** | Aktifkan apakah peran ini memberikan akses terminal POS |

### Kategori Izin Admin

Tab izin admin mengorganisasi semua fitur platform ke dalam 13 kategori. Untuk setiap kategori, Anda mengatur salah satu dari tiga tingkat akses:

- **Tidak Ada** — Tidak ada akses ke area ini (item menu disembunyikan)
- **Lihat** — Akses hanya-baca (dapat melihat data tetapi tidak dapat mengubahnya)
- **Penuh** — Akses lengkap (dapat melihat, membuat, mengedit, dan menghapus)

![Kategori izin](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Kategori | Yang Dikendalikan |
|----------|-----------------|
| **Katalog Produk** | Produk, kategori, merek, atribut, stok, gudang, aset digital |
| **Pesanan & Pemenuhan** | Pesanan, pengembalian dana, retur, pengiriman, konfigurasi pengiriman |
| **Pelanggan** | Profil pelanggan, segmen, analitik |
| **Konten & Halaman** | Halaman, artikel blog, pengumuman, formulir |
| **Desain & Tema** | Tema, template header/footer, menu, token desain, CSS kustom |
| **Pemasaran & Promosi** | Promosi, voucher, afiliasi, loyalitas, rujukan, feed produk |
| **Perpustakaan Media** | Gambar, video, folder, tag |
| **Sistem Email** | Akun email, template, antrean pengiriman |
| **Pembayaran & Penagihan** | Penyedia pembayaran, transaksi, webhook, langganan, kurs |
| **Pencarian** | Pengaturan pencarian, sinonim, pengalihan, analitik |
| **Pengaturan Toko** | Pengaturan situs, geolokasi, pemetaan negara, aturan bisnis |
| **Manajemen POS** | Terminal POS, shift, pergerakan kas, template struk |
| **Pengguna & Peran** | Akun pengguna staf, peran, token API |

Jika pengguna memiliki beberapa peran, tingkat akses **tertinggi** yang berlaku. Misalnya, jika Peran A memberikan "Lihat" untuk Produk dan Peran B memberikan "Penuh", pengguna akan mendapatkan akses "Penuh".

### Flag Izin POS

Jika peran memberikan akses POS, tab Izin POS memungkinkan Anda menyesuaikan secara tepat apa yang dapat dilakukan operator POS. Ini terpisah dari izin admin dan diperiksa di terminal POS.

![Izin POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grup | Izin | Deskripsi |
|-------|-----------|-------------|
| **Umum** | Akses POS | Dapat menggunakan sistem POS sama sekali |
| **Penjualan & Diskon** | Diskon Manual | Dapat menerapkan diskon manual per item atau tingkat keranjang |
| | Persentase Diskon Maksimum | Persentase diskon tertinggi yang diizinkan (0–100) |
| | Penggantian Harga | Dapat mengganti harga produk di kasir |
| **Pengembalian & Pembatalan** | Proses Pengembalian Dana | Dapat memproses pengembalian dana pada pesanan POS |
| | Batalkan Pesanan | Dapat membatalkan pesanan POS dari shift saat ini |
| **Kartu Hadiah** | Terbitkan Kartu Hadiah | Dapat menerbitkan kartu hadiah baru di kasir |
| | Cek Saldo Kartu Hadiah | Dapat melihat saldo kartu hadiah |
| **Manajemen Kas** | Manajemen Kas | Dapat melakukan operasi masuk dan keluar kas |
| | Buka Laci Kas | Dapat membuka laci kas tanpa penjualan |
| | Tutup Shift | Dapat menutup shift dan melakukan rekonsiliasi kas |
| **Pelaporan** | Lihat Laporan POS | Dapat melihat laporan shift dan ringkasan penjualan |
| **Inventaris** | Penyesuaian Stok | Dapat menyesuaikan tingkat stok (penerimaan, kerusakan, hitung ulang, retur) |

Untuk izin boolean, jika **salah satu** peran pengguna mengaktifkannya, pengguna memilikinya. Untuk Persentase Diskon Maksimum, nilai **tertinggi** di antara semua peran yang berlaku.

## Mengelola Anggota Staf

Beralih ke **Pengaturan > Manajemen Staf** untuk melihat dan mengelola tim Anda.

### Daftar Staf

Daftar staf menampilkan semua pengguna dengan akses staf. Untuk setiap anggota, Anda dapat melihat:
- **Nama dan email**
- **Peran yang ditugaskan** (ditampilkan sebagai lencana berwarna)
- **Jenis akses** — Hanya Admin, Hanya POS, atau Keduanya
- **Status 2FA** — Apakah autentikasi dua faktor diaktifkan
- Status **Aktif/Nonaktif**

Gunakan filter untuk menyaring berdasarkan peran, jenis akses, atau status 2FA.

### Menugaskan Peran ke Staf

1. Klik pada anggota staf untuk membuka profil mereka
2. Di bagian **Peran**, Anda akan melihat kartu untuk setiap peran yang tersedia
3. Klik toggle pada kartu peran mana pun untuk menugaskan atau menghapusnya
4. Perubahan berlaku segera — tidak perlu tombol simpan
5. Ringkasan **Izin Efektif** di bawahnya menunjukkan hasil gabungan dari semua peran yang ditugaskan

### Menambahkan Anggota Staf Baru

1. Beralih ke **Pengaturan > Manajemen Staf** dan klik **Tambah Anggota Staf**
2. Masukkan email, nama depan, dan nama belakang pengguna
3. Atur kata sandi sementara
4. Tugaskan satu atau lebih peran
5. Pengguna sekarang dapat masuk dengan akses yang diberikan oleh peran mereka

## Mengkloning Peran

Untuk membuat peran baru berdasarkan peran yang sudah ada:

1.

Buka peran yang ingin Anda salin
2.

Klik **Salin Peran** di bagian bawah halaman
3.

Sebuah peran baru dibuat dengan izin yang sama
4.

Berinama ulah dan sesuaikan izinnya sesuai kebutuhan
5.

Simpan peran baru tersebut

Ini berguna ketika Anda membutuhkan peran yang mirip dengan yang ada tetapi dengan perbedaan kecil — misalnya, "Manajer Junior" berdasarkan "Manajer Toko" tetapi dengan izin yang lebih sedikit.

## Bagaimana Izin Diterapkan

### Panel Admin

- **Visibilitas Menu** — Bagian sisi kiri tersembunyi untuk kategori di mana pengguna memiliki akses "Tidak ada"
- **Akses Halaman** — Mencoba mengakses halaman yang dibatasi akan menampilkan kesalahan izin
- **Batasan Tindakan** — Dengan akses "Lihat", tombol sunting dan hapus disembunyikan dan tindakan simpan diblokir
- **Bypass Superuser** — Akun superuser selalu memiliki akses penuh terlepasai dari penugasan peran
- **Pengaturan Hanya Pemilik** — Hanya akun superuser yang dapat menggunakan ini, apa pun yang diperbolehkan oleh peran:
  - Domain & SSL (alamat web toko Anda dan sertifikat keamanan)
  - Browser basis data, pelaksana query, cadangan dan tujuan cadangan
  - Manajer file dan log sistem
  - Migrasi data dan sinkronisasi toko
  - Alamat server pembaruan
- **Akun Pemilik Dilindungi** — Staf dengan akses "Penuh" ke Pengguna & Peran dapat mengelola staf lain dan menetapkan peran, tetapi mereka tidak dapat mengedit akun superuser atau membuat seseorang menjadi superuser
- **Perpustakaan Media** — Setiap staf dapat menjelajahi gambar. Mengunggah memerlukan akses "Penuh" ke area yang menggunakan gambar, seperti Katalog atau Konten. Mengedit atau menghapus gambar memerlukan akses "Penuh" ke Media.
- **Wizard Pemasangan** — Membutuhkan akses "Penuh" ke Pengaturan. Staf tanpa ini tidak akan melihat banner atau tautan menu wizard.

### Peran yang Hanya Diberikan Kepada Orang yang Anda Percayai

Beberapa kategori kuat pada "Penuh", karena apa yang bisa dilakukan seseorang:

- **Pengguna & Peran** — Dapat membuat peran dan menetapkan mereka ke siapa pun, termasuk diri mereka sendiri, sehingga mencakup setiap kategori lainnya
- **Konten** dan **Desain** — Dapat menambahkan HTML dan JavaScript kustom ke toko Anda, yang berjalan bagi setiap pengunjung, termasuk Anda sendiri
- **Sistem & Pembaruan** — Dapat menginstal komponen dan pembaruan platform

Untuk semua orang lain, berikan tingkat terendah yang memungkinkan mereka melakukan pekerjaan mereka.

### Terminal POS

- **Pintu Masuk** — Hanya pengguna dengan setidaknya satu peran yang memiliki "Terminal POS" yang diaktifkan yang dapat masuk ke POS
- **Pengaturan Fitur** — Tombol dan tindakan POS (pembatalan, diskon, pembatalan, dll.) ditampilkan atau disembunyikan berdasarkan izin POS gabungan pengguna
- **Batas Diskon** — Persentase Diskon Maksimum memberlakukan batas ketat pada seberapa besar diskon yang dapat diterapkan operator POS
- **Pelaksanaan API** — Semua izin POS diperiksa di lapisan API di sisi server, bukan hanya di antarmuka pengguna

## Tips

- **Mulai dengan peran yang sudah ditentukan** — 7 peran bawaan mencakup struktur tim sebagian besar. Buat peran kustom hanya ketika Anda membutuhkan kontrol akses yang lebih spesifik.
- **Gunakan fitur salin** — Ketika Anda membutuhkan peran yang mirip dengan yang ada, salin dan sesuaikan daripada membangun dari awal.
- **Tetapkan beberapa peran ketika diperlukan** — Staf yang menangani pesanan dan pemasaran dapat diberi peran "Manajer Pesanan" dan "Manajer Pemasaran". Izin secara otomatis digabungkan.
- **pisahkan akses admin dan POS** — Kasir biasanya tidak memerlukan akses admin, dan staf kantor tidak memerlukan akses POS. Gunakan pengatur alih-alih mempertahankan hal-hal yang bersih.
- **Atur batas diskon untuk staf POS** — Persentase Diskon Maksimum mencegah kasir menerapkan diskon berlebihan. Atur menjadi 0 untuk tidak ada diskon, atau batas wajar seperti 10-25% untuk staf senior.
- **Tinjau ulang peran secara berkala** — Seiring pertumbuhan tim Anda, audit penugasan peran untuk memastikan staf memiliki akses minimum yang diperlukan untuk pekerjaan mereka. Hapus peran ketika seseorang berpindah posisi.
- **Aktifkan 2FA untuk peran yang sensitif** — Staf dengan akses pembayaran, pengaturan, atau manajemen pengguna harus memiliki otentikasi dua faktor yang diaktifkan untuk keamanan.