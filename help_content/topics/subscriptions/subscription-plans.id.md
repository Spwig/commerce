---
title: Paket Langganan
---

Paket langganan memungkinkan Anda menawarkan penagihan berulang untuk produk Anda — ideal untuk barang habis pakai, layanan, kotak kurasi, atau produk apa pun yang dibeli berulang kali oleh pelanggan. Panduan ini menjelaskan cara membuat dan mengonfigurasi paket, mengatur tingkatan harga, menambahkan periode uji coba, dan melampirkan tambahan opsional.

## Memulai

Navigasikan ke **Subscriptions > Subscription Plans** di bilah samping admin. Daftar paket menampilkan semua paket Anda beserta model harga, jumlah pelanggan aktif, dan status visibilitas.

![Daftar paket langganan](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Untuk membuat paket baru, klik tombol **Create with Wizard** — ini membuka wizard pembuatan paket, yang memandu Anda melalui pengaturan langkah demi langkah. Tombol **+ Add Plan** di sebelahnya membuka formulir kosong untuk pedagang yang lebih memilih untuk mengonfigurasi semuanya secara manual.

Paket secara sendiri-sendiri tidak dapat dibeli — ini adalah template. Setelah Anda membuatnya di sini, lampirkan ke satu atau lebih produk dari tab **Subscriptions** produk tersebut (hanya produk Simple, Variable, dan Digital) agar pelanggan benar-benar dapat berlangganan. Lihat [Menjual Produk sebagai Langganan](/help/selling-products-as-subscriptions) untuk langkah tersebut.

## Editor paket

Membuka paket yang sudah ada (klik namanya, atau ikon pensil, dari daftar) akan membawa Anda ke editor paket. Header menampilkan nama paket, model harganya, lencana status **Active**/**Inactive** dan **Public**/**Private**, serta tanggal pembuatannya. Dua tombol di sudut kanan atas header menyimpan perubahan Anda — ikon lingkaran centang menyimpan dan kembali ke daftar, ikon centang polos menyimpan dan tetap di halaman agar Anda dapat melanjutkan pengeditan.

Di bawah header, strip statistik merangkum paket sekilas: **Active Subscriptions**, **Pricing Tiers**, **Add-ons**, dan **Total Revenue**.

Sisa formulir diatur ke dalam lima tab:

| Tab | Isinya |
|-----|-------------------|
| **General** | Informasi Paket (nama, slug, deskripsi) dan Status (aktif/publik) |
| **Pricing** | Konfigurasi Harga, Periode Uji Coba, dan Batasan & Pembatasan |
| **Tiers & Add-ons** | Editor Tingkatan Harga dan Tambahan |
| **Lifecycle** | Kebijakan Pembatalan dan Perilaku Perubahan Paket |
| **Advanced** | Integrasi Penyedia dan Statistik |

Bagian di bawah ini membahas pengaturan setiap tab. Ketika Anda membuat paket baru langsung dari **+ Add Plan** (bukan dari wizard), bidang yang sama muncul dalam satu formulir yang dapat digulir alih-alih tab — simpan paket sekali dan buka kembali untuk mendapatkan editor bertab lengkap.

## Informasi paket (tab General)

Kartu **Plan Information** menangkap identitas inti paket Anda.

- **Plan Name** — Nama yang dilihat pelanggan saat berlangganan. Klik ikon globe untuk menambahkan terjemahan untuk bahasa toko lainnya.
- **Slug** — Pengenal yang ramah URL yang dibuat secara otomatis dari nama (misalnya, `premium-plan`). Ini digunakan secara internal dan dalam integrasi.
- **Description** — Teks opsional yang menjelaskan apa yang termasuk dalam paket. Mendukung terjemahan.

Kartu **Status** di tab yang sama mengontrol toggle **Active** dan **Public** — lihat [Visibilitas dan status](#visibility-and-status) di bawah.

![Tab General dari editor paket](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Model harga (tab Pricing)

Kartu **Pricing Configuration** mengontrol bagaimana harga disusun untuk paket ini:

| Model Harga | Paling Cocok Untuk |
|---------------|----------|
| **Tiered Pricing** | Menawarkan opsi komitmen bulanan, kuartalan, dan tahunan dengan diskon untuk jangka waktu lebih lama |
| **Quantity-Based** | Harga per kursi atau per pengguna di mana totalnya meningkat seiring kuantitas (misalnya, lisensi tim) |
| **Flat Rate** | Satu harga tetap tanpa variasi |

Untuk paket **Quantity-Based**, centang **Allow Quantity** dan atur **Minimum Quantity** (jumlah kursi minimum yang diperlukan) dan opsional **Maximum Quantity** untuk membatasi berapa banyak kursi yang dapat dibeli pelanggan.

Jaga semua format markdown, jalur gambar, blok kode, dan istilah teknis.

[![Pricing tab of the plan editor](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Tingkatan Harga (tab Tingkatan & Tambahan)

Tingkatan harga menentukan frekuensi pembayaran dan opsi diskon yang tersedia bagi pelanggan pada rencana ini. Tambahkan di kartu **Tingkatan Harga** pada tab **Tingkatan & Tambahan**, bersama dengan editor tambahan.

Setiap tingkatan memiliki bidang-bidang berikut:

- **Nama Tingkatan** — Label yang ditampilkan kepada pelanggan (misalnya, `Bulanan`, `Tahunan — Hemat 20%`). Mendukung terjemahan.
- **Siklus Pembayaran** — Seberapa sering pelanggan dibebankan: Harian, Mingguan, Bulanan, Kuartalan, Semi-Annual, atau Tahunan.
- **Interval Pembayaran** — Pengali untuk siklus pembayaran. Atur ke `2` dengan Bulanan untuk membebankan setiap 2 bulan.
- **Persentase Diskon** — Diskon yang diterapkan pada harga produk untuk tingkatan ini. Atur ke `0` untuk harga penuh, atau `20` untuk memberi diskon 20%. Diskon ini berlaku tambahan di atas harga penjualan apa pun pada produk itu sendiri.
- **Tingkatan Default** — Tandai satu tingkatan sebagai default untuk memilihnya secara otomatis bagi pelanggan ketika mereka melihat opsi langganan.

Diskon berlaku sejak siklus pembayaran pertama pelanggan, bukan hanya pada pembaruan — tingkatan dengan diskon 20% membebankan 20% lebih sedikit sejak hari pertama (atau dari pembayaran pertama setelah percobaan, jika rencana memiliki satu).

### Contoh: rencana berlapis dengan tiga opsi

Untuk rencana langganan "Kopi Club":

| Nama Tingkatan | Siklus Pembayaran | Diskon |
|-----------|---------------|----------|
| Bulanan | Bulanan | 0% |
| Kuartalan — Hemat 10% | Kuartalan | 10% |
| Tahunan — Hemat 20% | Tahunan | 20% |

## Tambahan Rencana (tab Tingkatan & Tambahan)

Tambahan adalah ekstra opsional yang dapat ditambahkan pelanggan ke rencana mereka. Tambahkan di kartu **Tambahan**, langsung di bawah Tingkatan Harga pada tab yang sama:

- **Nama Tambahan** — Nama yang ditampilkan kepada pelanggan. Mendukung terjemahan.
- **Deskripsi** — Apa yang ditawarkan tambahan tersebut.
- **Harga** — Biaya tambahan tersebut.
- **Frekuensi Pembayaran** — Apakah tambahan ini dibebankan **Per Siklus Pembayaran** (berulang) atau **Satu Kali** saat memulai langganan.
- **Izinkan Jumlah** — Aktifkan untuk memungkinkan pelanggan membeli beberapa unit tambahan.
- **Wajib** — Centang ini untuk secara otomatis menyertakan tambahan pada semua langganan baru. Tambahan wajib tidak dapat dihapus oleh pelanggan.

[![Tab Tingkatan & Tambahan dari editor rencana](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Masa Percobaan (tab Harga)

Masa percobaan memungkinkan pelanggan mencoba langganan sebelum pembayaran penuh pertama mereka. Atur ini di kartu **Masa Percobaan**, di bawah Konfigurasi Harga:

- **Masa Percobaan (Hari)** — Jumlah hari percobaan gratis. Atur ke `0` untuk menonaktifkan percobaan. Maksimal 365 hari.
- **Harga Percobaan** — Harga berkurang secara opsional selama masa percobaan (misalnya, $1 untuk bulan pertama). Biarkan kosong untuk uji coba sepenuhnya gratis.

## Batasan dan pembatasan (tab Harga)

Kartu **Batasan & Pembatasan**, juga pada tab Harga, berisi:

- **Jumlah Siklus Pembayaran Maksimum** — Jumlah total siklus pembayaran sebelum langganan berakhir secara otomatis. Biarkan kosong untuk pembayaran berulang tak terbatas. Berguna untuk rencana cicilan atau langganan berbatas waktu.

**Biaya Pemasangan** dan **Urutan Pemesanan** bukan bagian dari kartu ini — mereka diatur sekali, ketika Anda membuat rencana pertama melalui alur **Buat dengan Wizard**, dan tidak dapat diubah dari layar sunting setelahnya. Jika Anda perlu menyesuaikan salah satu nilai tersebut, nonaktifkan rencana tersebut dan buat ulang dengan wizard daripada mengedit yang ada. Catatan bahwa biaya pemasangan belum dikenakan secara otomatis saat checkout dalam rilis ini — anggaplah kolom ini sebagai cadangan untuk pembaruan masa depan daripada biaya yang berfungsi.

## Kebbijakan Pembatalan (tab Siklus Hidup)

Atur bagaimana pelanggan dapat membatalkan langganan mereka di kartu **Kebbijakan Pembatalan**:

| Kebijakan | Deskripsi |
|--------|-------------|
| **Batalkan Kapan Saja** | Pelanggan dapat membatalkan segera kapan saja |
| **Batalkan di Akhir Periode** | Pembatalan berlaku di akhir periode yang dibayar — pelanggan tetap memiliki akses hingga kedaluwarsa |
| **Komitmen Minimum Diperlukan** | Pelanggan harus menyelesaikan jumlah minimum siklus penagihan sebelum membatalkan |

Pengaturan tambahan:

- **Komitmen Minimum (Siklus)** — Saat menggunakan kebijakan komitmen, atur jumlah siklus penagihan yang diperlukan (misalnya, `3` untuk minimum 3 bulan).
- **Periode Anugerah (Hari)** — Hari akses lanjutan setelah kegagalan pembayaran sebelum langganan ditangguhkan. Atur ke `0` untuk penangguhan segera.
- **Periode Reaktivasi (Hari)** — Hari setelah pembatalan di mana pelanggan dapat mengaktifkan kembali langganan mereka tanpa berlangganan ulang dari awal.

## Perilaku perubahan paket (Tab Siklus Hidup)

Kartu **Perilaku Perubahan Paket**, di bawah Kebijakan Pembatalan, mengontrol apa yang terjadi ketika pelanggan meningkatkan atau menurunkan kelas antar paket:

- **Perilaku Peningkatan** — Atur ke **Segera** (tagih jumlah prorata sekarang) atau **Saat Pembaruan** (beralih di tanggal penagihan berikutnya).
- **Perilaku Penurunan** — Atur ke **Segera** (terapkan kredit ke tagihan berikutnya) atau **Saat Pembaruan** (beralih di tanggal penagihan berikutnya).

![Tab siklus hidup dari editor paket](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Tab Lanjutan

Tab **Lanjutan** menyimpan pengaturan yang jarang Anda butuhkan sehari-hari:

- **Integrasi Penyedia** — Petakan paket ini ke ID paket/harga dari penyedia pembayaran Anda (misalnya, `{"stripe": "price_xxx", "paypal": "P-xxx"}`), untuk toko yang mengelola langganan secara native melalui penyedia alih-alih mesin penagihan Spwig sendiri.
- **Statistik** — Angka hanya-baca: **Langganan Aktif**, **Total Pendapatan**, dan timestamp **Dibuat Pada** / **Diperbarui Pada** paket. Ini mencerminkan strip statistik di bagian atas halaman.

![Tab lanjutan dari editor paket](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Visibilitas dan status (Tab Umum)

- **Aktif** — Hapus centang untuk menonaktifkan paket sehingga tidak ada langganan baru yang dapat dibuat. Langganan yang ada tidak terpengaruh.
- **Publik** — Hapus centang untuk menyembunyikan paket dari halaman yang menghadap pelanggan (berguna untuk paket internal atau lama yang masih digunakan oleh pelanggan langganan yang ada).

## Tips

- Gunakan **periode percobaan** untuk mengurangi keraguan — bahkan percobaan gratis 7 hari yang singkat dapat secara signifikan meningkatkan tingkat konversi pada produk langganan.
- Atur **tiga tingkatan harga** (bulanan, triwulanan, tahunan) dengan diskon yang meningkat untuk mendorong komitmen tahunan dan meningkatkan arus kas Anda.
- Untuk langganan berbasis layanan, atur **Kebijakan Pembatalan** ke **Batalkan di Akhir Periode** agar pelanggan tetap memiliki akses selama periode yang dibayar — ini terasa adil dan mengurangi chargeback.
- Pertahankan **Periode Anugerah** pada 3–7 hari untuk kegagalan pembayaran. Ini memberi pelanggan waktu untuk memperbarui metode pembayaran mereka sebelum kehilangan akses.
- Gunakan bendera **Wajib** pada add-on secara hemat — hanya gunakan untuk hal-hal yang benar-benar wajib (misalnya, perjanjian layanan), bukan sebagai cara untuk menggelembungkan harga.
- Nonaktifkan paket tanpa pelanggan alih-alih menghapusnya — ini melestarikan data historis untuk pelanggan yang sebelumnya berlangganan.