---
title: Program Kepuasan
---

Program Kepuasan memungkinkan Anda memberi hadiah kepada pelanggan atas pembelian dan partisipasi mereka dengan sistem poin. Pelanggan memperoleh poin, naik ke tingkatan yang lebih tinggi, dan menukarkan hadiah. Navigasi ke **Pemasaran > Program Kepuasan** di sidebar admin.

![Laman utama kepribadian](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Laman Utama Kepuasan

Laman ini memberikan gambaran menyeluruh tentang program kepribadian Anda:

### Metrik Utama

- **Total Anggota** — Jumlah pelanggan yang mendaftar
- **Anggota Aktif (30 hari terakhir)** — Anggota yang memperoleh atau menukar poin dalam 30 hari terakhir
- **Poin yang Tertunda** — Total poin yang belum ditukarkan seluruhnya
- ** Tingkat Penukaran** — Persentase poin yang telah ditukarkan dari total poin yang diperoleh
- **Poin Diperoleh (30 hari terakhir)** — Jumlah poin yang diperoleh dalam 30 hari terakhir
- **Poin Diturunkan (30 hari terakhir)** — Jumlah poin yang diturunkan dalam 30 hari terakhir
- **Rata-rata Poin/Pengguna** — Rata-rata jumlah poin per pengguna
- **Aturan Aktif** — Jumlah aturan pemberian poin yang sedang aktif

### Tindakan Cepat

Laman ini memiliki kartu pintas untuk mengelola seluruh aspek program:
- **Anggota** — Lihat dan kelola anggota kepribadian
- **Tingkatan** — Atur tingkatan keanggotaan
- **Hadiah** — Atur katalog hadiah
- **Penukaran** — Lihat riwayat penukaran
- **Aturan** — Atur bagaimana poin diperoleh
- **Lencana** — Kelola lencana pencapaian
- **Kampanye** — Jalankan kampanye kepribadian khusus
- **Segmentasi** — Buat segmentasi anggota untuk penargetan

### Grafik dan Analisis

- **Tren Pendaftaran Anggota** — Jumlah anggota baru yang mendaftar seiring waktu
- **Poin Diperoleh vs Diturunkan** — Lacak keseimbangan alur poin
- **Distribusi Tingkatan** — Lihat bagaimana anggota didistribusikan ke berbagai tingkatan

## Menyiapkan Programnya

### Langkah 1: Buat Tingkatan

Tingkatan menentukan tingkat keanggotaan dengan manfaat yang meningkat:

1. Navigasi ke **Kepuasan > Tingkatan**
2. Buat tingkatan seperti Perak, Perunggu, Emas, Platina
3. Untuk setiap tingkatan, atur:
   - **Nama** — Nama tampilan tingkatan
   - **Peringkat** — Urutan pengurutan (peringkat yang lebih rendah = tingkatan yang lebih rendah, misalnya, Perak = 1, Perunggu = 2)
   - **Warna** — Warna aksen visual yang ditampilkan pada lencana anggota
   - **Poin Minimum Diperoleh** — Jumlah poin seumur hidup yang diperlukan untuk memenuhi syarat tingkatan ini
   - **Pembelian Minimum** — Jumlah total pembelian yang diperlukan untuk memenuhi syarat tingkatan ini
   - **Jumlah Pesanan Minimum** — Jumlah pesanan yang diperlukan untuk memenuhi syarat tingkatan ini
   - **Pengganda Poin** — Tingkat pemberian bonus untuk anggota di tingkatan ini (misalnya, 2.0 = 2x poin)

Seorang anggota memenuhi syarat untuk tingkatan jika **salah satu** dari tiga ambang batas terpenuhi. Anda dapat menggunakan satu ambang batas atau menggabungkan ketiganya.

### Langkah 2: Atur Aturan Pemberian Poin

Aturan menentukan bagaimana pelanggan memperoleh poin:

1. Navigasi ke **Kepuasan > Aturan**
2. Buat aturan menggunakan salah satu dari empat jenis aturan berikut:

| Jenis Aturan | Deskripsi | Contoh |
|-----------|-------------|---------|
| **Pengeluaran** | Poin per jumlah pengeluaran | 1 poin per $1 |
| **Barang** | Poin per barang yang dibeli | 50 poin per produk dalam kategori tertentu |
| **Tindakan** | Poin untuk tindakan tertentu | 200 poin untuk pendaftaran |
| **Acara** | Poin untuk acara kalender | Poin bonus ulang tahun |

3. Atur pengaturan aturan tambahan:
   - **Lingkup / Filter Lingkup** — Batasi aturan untuk produk, kategori, atau tingkatan pelanggan tertentu
   - **Jumlah Pesanan Minimum** — Jumlah nilai keranjang minimum agar aturan berlaku
   - **Tingkatan yang Diperbolehkan** — Batasi aturan untuk tingkatan keanggotaan tertentu
   - **Eksklusif** — Ketika diaktifkan, aturan ini tidak dapat dijumlahkan dengan aturan lainnya
   - **Hari Poin Tertunda** — Jumlah hari sebelum poin yang diperoleh tersedia (berguna untuk mengakui jendela pengembalian)
   - **Hari Poin Berakhir** — Jumlah hari setelah memperoleh poin sebelum poin berakhir (kosongkan untuk tidak ada masa berlaku)
   - **Tanggal Mulai / Akhir** — Batasi aturan untuk rentang tanggal tertentu

### Langkah 3: Atur Hadiah

Hadiah adalah sesuatu yang dapat ditukarkan oleh pelanggan dengan poin mereka:

1. Navigasi ke **Kepuasan > Hadiah**
2. Buat hadiah seperti:
   - **Kupon $5 Off** — 500 poin
   - **Pengiriman Gratis** — 300 poin
   - **Diskon 10%** — 1000 poin

> **Hadiah Kode Diskon tidak dapat ditukarkan saat ini.** Hadiah dengan **Jenis Hadiah** yang diatur menjadi **Kode Diskon** — seperti contoh Kupon $5 Off atau Diskon 10% di atas — saat ini gagal ditukarkan.

Anggota melihat pesan kesalahan yang jelas dan poin mereka dikembalikan ke saldo mereka secara otomatis, jadi tidak ada yang hilang, tetapi hadiah tersebut belum bisa digunakan.

Ini adalah perbaikan yang sengaja dilakukan: dulu penyelesaian hadiah dilaporkan berhasil sambil secara diam-diam mengurangi poin dan memberi sesuatu yang tidak ada.

Jika anggota menyebutkan penyelesaian "tidak berfungsi," itulah masalahnya — bukan masalah baru.

Hadiah berupa diskon akan kembali berfungsi dalam rilis mendatang.

Ini tidak memengaruhi hadiah Pengiriman Gratis, Produk Gratis, atau Pengalaman/Manfaat.

### Langkah 4: Buat Lencana (Opsional)

Lencana mengakui prestasi pelanggan:

1. Navigasi ke **Loyalitas > Lencana**
2. Buat lencana untuk milestone:
   - **Pembelian Pertama** — Diberikan setelah pesanan pertama
   - **Pengeluar Besar** — Diberikan setelah menghabiskan $500+
   - **Pelanggan Loyal** — Diberikan setelah 10 pesanan

Lencana dapat mencakup penambahan poin saat diperoleh.

## Pengelolaan Anggota

### Daftar Anggota

Lihat semua anggota loyalitas dengan:
- Tingkat dan status saat ini
- Saldo poin
- Tanggal pendaftaran
- Aktivitas terbaru

### Pemegang Poin Teratas

Dashboard menyoroti anggota paling aktif Anda dengan leaderboard yang menunjukkan peringkat, nama, tingkat, dan poin yang diperoleh selama periode tersebut.

### Riwayat Transaksi Terbaru

Log transaksi menunjukkan aktivitas poin terbaru. Jenis transaksi termasuk:

| Jenis | Makna |
|------|---------|
| **Diperoleh** | Poin yang ditambahkan dari pembelian atau aturan yang memenuhi syarat |
| **Ditukarkan** | Poin yang digunakan untuk hadiah |
| **Bonus** | Poin tambahan dari lencana, kampanye, atau penilaian manual |
| **Penyesuaian** | Koreksi poin manual yang dilakukan oleh staf |
| **Batalkan** | Poin yang dikurangi (misalnya, setelah pembatalan pesanan) |
| **Kadaluarsa** | Poin yang telah melewati tanggal kedaluarsanya |

## Penyesuaian Poin Manual

Anda dapat menambah atau mengurangi poin secara manual untuk setiap anggota:

1. Buka halaman detail anggota tersebut
2. Klik **Sesuaikan Poin**
3. Masukkan jumlah poin (positif untuk menambah, negatif untuk mengurangi)
4. Masukkan alasan penyesuaian tersebut
5. Klik **Simpan**

Penyesuaian tersebut dicatat sebagai transaksi dan terlihat dalam riwayat transaksi anggota tersebut.

## Kampanye

Program loyalitas memungkinkan Anda menjalankan promosi khusus:
- **Akhir pekan poin ganda** — Meningkatkan tingkat penerimaan sementara
- **Acara poin tambahan** — Memberi poin tambahan untuk tindakan tertentu
- **Promosi peningkatan tingkat** — Menurunkan ambang batas untuk peningkatan tingkat

## Tips

- Mulailah dengan aturan penerimaan yang sederhana (1 poin per $1 yang dihabiskan) dan perluas seiring waktu.
- Tetapkan ambang batas hadiah yang dapat dicapai untuk menjaga keterlibatan anggota — jika hadiah terasa tidak tercapai, anggota kehilangan minatnya.
- Gunakan lencana untuk mempermainkan pengalaman dan mendorong perilaku tertentu.
- Pantau Tingkat Penyelesaian — program yang sehat memiliki tingkat penyelesaian 10-30%.
- Jalankan kampanye selama masa sepi untuk meningkatkan keterlibatan.
- Gunakan grafik Poin yang Diperoleh vs Ditetapkan untuk memastikan program Anda berkelanjutan.