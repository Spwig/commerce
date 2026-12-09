---
title: Pengantar Program Afiliasi
---

Fitur program afiliasi Spwig memungkinkan Anda merekrut mitra yang mempromosikan produk Anda sebagai imbalan komisi. Saluran pemasaran ini memperluas jangkauan Anda melalui influencer, blogger, pembuat konten, dan duta merek yang membagikan tautan pelacakan unik kepada audiens mereka. Ketika seseorang mengklik tautan afiliasi dan melakukan pembelian, afiliasi tersebut mendapatkan komisi dan Anda mendapatkan pelanggan.

Pengantar ini menjelaskan apa itu program afiliasi, siapa yang membutuhkannya, dan bagaimana pedagang menggunakan program ini untuk membangun jejaring mitra yang meningkatkan penjualan.

![Dashboard Merchant](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Konsep Kunci

Memahami istilah inti ini akan membantu Anda mengatur dan mengelola program afiliasi Anda:

| Istilah | Definisi |
|------|------------|
| **Afiliasi** | Seorang mitra yang mempromosikan produk Anda dan mendapatkan komisi atas penjualan yang direkomendasikan |
| **Program** | Struktur komisi dengan tingkat, aturan, dan pengaturan (Anda dapat membuat beberapa program) |
| **Tautan Pelacakan** | URL unik yang mengandung kode afiliasi (misalnya, `yourstore.com/?ref=CODE`) |
| **Komisi** | Pembayaran yang diterima afiliasi atas penjualan yang direkomendasikan, dihitung berdasarkan aturan program |
| **Masa Berlaku Kuki** | Berapa lama (dalam hari) kuki pelacakan bertahan setelah pelanggan mengklik tautan afiliasi |
| **Pembayaran** | Pembayaran massal yang menyelesaikan beberapa komisi yang disetujui sekaligus |
| **Dashboard Merchant** | Antarmuka admin Anda untuk mengelola program, afiliasi, komisi, dan pembayaran |
| **Portal Afiliasi** | Dashboard yang terbuka kepada publik di mana afiliasi melihat pendapatan, mendapatkan tautan pelacakan, dan meminta pembayaran |

## Cara Kerjanya

Alur kerja afiliasi mengikuti empat tahap utama:

### 1. Aplikasi

Afiliasi menemukan program Anda dan mengajukan aplikasi melalui portal afiliasi publik di `/affiliate/` pada toko Anda. Anda dapat mengaktifkan **persetujuan otomatis** untuk program terbuka atau **pemeriksaan manual** untuk kemitraan undangan saja.

### 2. Persetujuan

Anda meninjau aplikasi yang tertunda di **Pemasaran > Afiliasi**. Periksa situs web, kehadiran media sosial, dan keseuaian audiens setiap pendaftar sebelum menyetujui. Setelah disetujui, afiliasi menerima kredensial login dan dapat mengakses dashboard mereka.

### 3. Promosikan

Afiliasi yang disetujui mendapatkan tautan rujukan unik dari portal mereka. Mereka membagikan tautan ini dalam artikel blog, media sosial, newsletter email, atau di mana pun mereka berhubungan dengan audiens mereka. Spwig menetapkan kuki pelacakan ketika seseorang mengklik tautan tersebut.

### 4. Dapatkan

Ketika pelanggan memesan dalam masa berlaku kuki, di browser di mana mereka mengklik tautan tersebut, Spwig mengingat afiliasi dengan pesanan tersebut. Jika mereka mengklik tautan afiliasi yang berbeda, afiliasi terakhir yang diklik akan dihitung. Spwig membuat komisi ketika pesanan selesai. Penjualan di kasir, pembaruan langganan, dan pesanan yang Anda buat sendiri tidak mendapatkan komisi. Anda meninjau dan menyetujui komisi di **Pemasaran > Komisi**, lalu memproses pembayaran ketika afiliasi mencapai ambang batas pembayaran minimum.

## Ringkasan Alur Kerja Merchant

Sebagai pedagang, Anda mengelola seluruh siklus program dari panel admin Anda:

### Membuat Program

Mulai dengan membuat satu atau lebih program afiliasi di **Pemasaran > Program Afiliasi**. Setiap program memiliki struktur komisi, masa berlaku kuki, dan pengaturan persetujuan yang berbeda. Anda mungkin membuat program terpisah untuk influencer (komisi yang lebih tinggi) dibandingkan mitra umum (komisi yang lebih rendah).

### Meninjau Aplikasi

Aplikasi afiliasi baru muncul di **Pemasaran > Afiliasi** dengan status **Menunggu**. Tinjau setiap aplikasi untuk memverifikasi mitra tersebut cocok dengan merek Anda. Setujui untuk mengaktifkan akun mereka atau tolak dengan alasan.

### Menyetujui Komisi

Ketika afiliasi menghasilkan penjualan, komisi muncul di **Pemasaran > Komisi** dengan status **Menunggu**. Tinjau pesanan yang terkait untuk memverifikasi bahwa pesanan tersebut sah (bukan referensi diri, bukan pesanan yang dikembalikan), lalu setujui atau tolak sesuai kebutuhan.

### Pemrosesan Pembayaran
Setelah afiliasi mengumpulkan komisi yang disetujui di atas ambang batas pembayaran minimum Anda, proses pembayaran massal di **Marketing > Payouts**. Spwig terintegrasi dengan PayPal dan Airwallex untuk pembayaran otomatis, atau Anda dapat mencatat transfer bank manual.

## Gambaran Alur Kerja Afiliasi

Memahami bagaimana afiliasi mengalami program Anda membantu Anda merancang onboarding dan dukungan yang lebih baik:

### Mendaftar
Afiliasi mengunjungi portal afiliasi Anda, membaca detail program (tingkat komisi, masa berlaku cookie, syarat pembayaran), dan mengirimkan aplikasi dengan informasi kontak dan saluran promosi mereka.

### Membuat Tautan
Setelah disetujui, afiliasi masuk ke dasbor mereka untuk menghasilkan tautan pelacakan. Mereka dapat membuat tautan toko umum atau tautan ke produk/kategori tertentu yang ingin mereka promosikan.

### Mempromosikan
Afiliasi membagikan tautan pelacakan mereka di mana pun mereka terhubung dengan calon pelanggan — artikel blog, video YouTube, cerita Instagram, buletin email, atau situs perbandingan.

### Meminta Pembayaran
Afiliasi melacak penghasilan mereka secara real time melalui dasbor portal afiliasi. Ketika saldo yang disetujui mereka mencapai ambang batas pembayaran minimum, mereka dapat meminta pembayaran.

## Di Mana Menemukan Setiap Fitur

| Fitur | Lokasi Admin | Deskripsi |
|---------|---------------|-------------|
| **Programs** | Marketing > Affiliate Programs | Membuat dan mengonfigurasi struktur komisi |
| **Affiliates** | Marketing > Affiliates | Meninjau aplikasi, mengelola akun afiliasi |
| **Commissions** | Marketing > Commissions | Meninjau dan menyetujui komisi yang tertunda |
| **Payouts** | Marketing > Payouts | Memproses pembayaran massal ke afiliasi |
| **Settings** | Marketing > Affiliate Settings | Pengaturan global, penyedia pembayaran, kustomisasi portal |
| **Dashboard** | Marketing > Affiliate Dashboard | Gambaran analitik dengan klik, pesanan, dan total komisi |

Portal yang menghadap ke afiliasi secara otomatis tersedia di `/affiliate/` pada URL publik toko Anda.

## Kasus Penggunaan Umum

Berikut adalah empat cara terbukti yang digunakan pedagang untuk program afiliasi Spwig guna mengembangkan bisnis mereka:

### Kemitraan Influencer
Berkemitraan dengan influencer media sosial yang memiliki audiens yang terlibat di niche Anda. Tawarkan tingkat komisi yang lebih tinggi (15–20%) untuk menarik influencer berkualitas yang dapat menghasilkan lalu lintas yang signifikan. Gunakan tautan pelacakan untuk mengukur ROI untuk setiap kemitraan.

### Duta Merek
Bangun jaringan pelanggan setia yang menjadi pendukung merek. Tawarkan akun afiliasi kepada pelanggan berulang ini agar mereka dapat memperoleh komisi ketika mereka merekomendasikan teman dan keluarga. Ini sangat berhasil untuk produk niche dengan komunitas yang bersemangat.

### Kreator Konten
Rekrut blogger, YouTuber, dan podcaster yang membuat panduan pembelian, ulasan, atau konten perbandingan. Afiliasi dengan konten evergreen dapat menghasilkan rujukan yang konsisten dari bulan ke bulan.

### Jaringan Rujukan
Izinkan pelanggan yang ada untuk bergabung dengan program Anda dan memperoleh komisi dengan membagikan produk yang mereka sukai. Ini menciptakan loop viral di mana pelanggan yang puas menjadi promotor, membawa pelanggan baru yang mungkin juga menjadi afiliasi.

## Tips

- **Mulai dengan satu program** — Buat program mitra umum dengan tingkat komisi 10% dan masa berlaku cookie 30 hari.

Anda dapat menambahkan program khusus nanti setelah Anda memahami mitra mana yang kinerjanya terbaik.
- **Tetapkan ekspektasi yang jelas** — Dokumentasikan proses persetujuan, lini masa komisi, dan jadwal pembayaran di portal afiliasi.

Transparansi membangun kepercayaan dan mengurangi permintaan dukungan.
- **Pantau kecurangan** — Tinjau komisi dengan cermat untuk tanda-tanda bahaya seperti rujukan diri sendiri (afiliasi membeli dari tautan mereka sendiri), tingkat pengembalian yang tidak biasa tinggi, atau pola klik yang mencurigakan.

Tolak komisi yang curang segera.
- **Komunikasi secara teratur** — Kirimkan pembaruan bulanan ke afiliasi Anda dengan berita program, sorotan kalender promosi, dan pengakuan untuk penampil terbaik.


Komunikasi yang aktif menjaga afiliasi tetap terlibat dan terus mempromosikan.
- **Optimalkan untuk seluler** — Sebagian besar afiliasi membagikan tautan di media sosial, di mana sebagian besar klik berasal dari perangkat seluler.

Uji alur checkout Anda di ponsel untuk memastikan pengalaman yang lancar bagi pelanggan yang dirujuk.
- **Sediakan aset kreatif** — Kemudikan afiliasi dalam mempromosikan produk Anda dengan menyediakan gambar banner, foto produk, dan teks siap pakai yang dapat mereka gunakan dalam konten mereka.