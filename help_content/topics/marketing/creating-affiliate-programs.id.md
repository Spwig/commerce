---
title: Membuat Program Afiliasi
---

Program afiliasi mendefinisikan bagaimana mitra Anda memperoleh komisi ketika mereka merekomendasikan pelanggan ke toko Anda. Setiap program memiliki struktur komisi, aturan pelacakan, dan ambang batas pembayaran yang berbeda. Anda dapat membuat beberapa program untuk melayani segmen afiliasi yang berbeda — seperti influencer, kreator konten, atau mitra rujukan massal.

![Daftar Program](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Komponen Program

Setiap program afiliasi terdiri dari:

- **Nama dan Deskripsi** — Mengidentifikasi program dan menjelaskannya kepada afiliasi
- **Struktur Komisi** — Berapa banyak yang diperoleh afiliasi per penjualan (persentase atau jumlah tetap)
- **Masa Hidup Cookie** — Berapa lama pelacakan rujukan berlangsung setelah klik (1-365 hari)
- **Setujui Otomatis** — Apakah afiliasi baru bergabung secara otomatis atau memerlukan tinjauan manual
- **Ambang Batas Pembayaran Minimum** — Berapa banyak yang harus diperoleh afiliasi sebelum meminta pembayaran
- **Status** — Aktif, dijeda, atau diarsipkan

## Jenis Komisi

Pilih antara dua model komisi saat membuat program Anda:

| Jenis | Cara Kerjanya | Kapan Digunakan | Contoh Perhitungan |
|------|-------------|-------------|---------------------|
| **Persentase** | Afiliasi memperoleh persentase dari apa yang dibayarkan pelanggan untuk barang, setelah semua diskon | Hadiah yang dapat diskalakan yang tumbuh seiring nilai pesanan | 10% dari pesanan $150 = komisi $15 |
| **Jumlah Tetap** | Afiliasi memperoleh jumlah tetap per penjualan | Biaya yang dapat diprediksi; terbaik untuk produk bervolume tinggi dengan margin rendah | $25 per penjualan terlepas dari nilai pesanan |

**Komisi persentase** berskala secara alami — afiliasi memperoleh lebih banyak ketika mereka merekomendasikan pelanggan bernilai tinggi. Ini menyelaraskan insentif mereka dengan Anda dan merupakan model yang paling umum (biasanya 5–15%).

Persentase dihitung berdasarkan nilai penjualan, bukan harga eceran: setelah harga penjualan, harga anggota, dan voucher, dan tanpa pengiriman, pajak, dan kartu hadiah dalam pesanan. Misalnya, seorang pelanggan membeli barang seharga $150 dengan voucher 50%. Komisi 10% kemudian menjadi $7,50. Membayar dengan kartu hadiah atau kredit toko tidak mengubah komisi.

**Komisi tetap** bekerja dengan baik untuk layanan, langganan, atau program rujukan massal di mana Anda ingin biaya per penjualan yang dapat diprediksi. Mudah dipahami dan dianggarkan, tetapi mungkin kurang mengompensasi afiliasi yang membawa pesanan besar.

## Membuat Program

Navigasi ke **Marketing > Affiliate Programs** dan klik **+ Add Program**.

### Pengaturan Langkah demi Langkah

1. **Nama Program**
   Masukkan nama deskriptif yang terlihat oleh afiliasi (misalnya, "Partner Program" atau "Influencer Tier").

2. **Slug**
   Pengidentifikasi yang ramah URL yang dibuat secara otomatis dari nama. Digunakan dalam URL dan referensi internal. Anda dapat menyesuaikannya jika diperlukan.

3. **Deskripsi**
   Teks opsional yang menjelaskan manfaat dan syarat program. Afiliasi melihat ini saat meninjau program yang dapat mereka ikuti.

4. **Jenis Komisi**
   Pilih **Percentage** atau **Fixed Amount**.

5. **Nilai Komisi**
   - Untuk persentase: Masukkan nilai antara 0 dan 100 (misalnya, `10` untuk 10%)
   - Untuk jumlah tetap: Masukkan jumlah dolar per penjualan (misalnya, `25.00` untuk $25)

6. **Masa Hidup Cookie (Hari)**
   Berapa hari cookie pelacakan berlaku (1–365). Lihat bagian di bawah untuk panduan.

7. **Setujui Afiliasi Otomatis**
   - **Dicentang** — Afiliasi baru bergabung secara otomatis
   - **Tidak dicentang** — Anda meninjau dan menyetujui setiap aplikasi secara manual

8. **Pembayaran Minimum**
   Saldo minimum yang harus dikumpulkan afiliasi sebelum meminta pembayaran (misalnya, `50.00` untuk $50).

9. **Status**
   Atur ke **Active** untuk menerima afiliasi baru dan melacak rujukan.

10. **Simpan** program.

## Penjelasan Masa Hidup Cookie

Masa hidup cookie menentukan berapa lama Spwig mengingat bahwa pelanggan telah mengklik tautan rujukan afiliasi.

### Cara Kerjanya

1.

Seorang pelanggan mengklik tautan afiliasi
2.

Spwig mengatur cookie pelacakan di browser pelanggan
3.

Jika pelanggan menyelesaikan pembelian **dalam masa hidup cookie**, pesanan tersebut diatribusikan kepada afiliasi
4.

Jaga semua format markdown, jalur gambar, blok kode, dan istilah teknis.

Jika kue cookie habis sebelum pembelian, afiliasi tidak mendapatkan komisi

### Memilih Durasi

| Durasi | Penggunaan | Skenario Khas |
|----------|----------|------------------|
| **1–7 hari** | Pembelian impulsif, penawaran cepat | Barang kebutuhan konsumen cepat, tawaran terbatas waktu |
| **30 hari** | E-commerce standar | Penjualan online umum, rekomendasi bawaan |
| **60–90 hari** | Pembelian yang dipertimbangkan | Barang bernilai tinggi, B2B, layanan |
| **180+ hari** | Siklus penjualan panjang | Perangkat lunak perusahaan, langganan, barang mewah |

**Standar industri adalah 30 hari.** Hal ini menyeimbangkan penentuan yang adil bagi afiliasi dengan batasan pelacakan yang praktis. Masa hidup yang lebih singkat menguntungkan pelanggan yang segera melakukan pembelian; masa hidup yang lebih panjang memberi waktu kepada pelanggan untuk meneliti dan kembali untuk menyelesaikan pembelian mereka.

### Catatan Teknis

Hanya masa hidup kue yang memengaruhi **penentuan**. Komisi yang disetujui tetap valid selamanya — masa hidup kue hanya menentukan apakah pesanan tersebut diberi kredit kepada afiliasi secara keseluruhan.

## Pengaturan Persetujuan Otomatis

Pengaturan persetujuan otomatis mengontrol apakah aplikasi afiliasi baru memerlukan tinjauan manual.

### Kapan Mengaktifkan Persetujuan Otomatis

- **Program publik** — Anda ingin memperluas basis afiliasi dengan cepat tanpa hambatan
- **Produk berisiko rendah** — Penipuan atau risiko merek sangat minimal
- **Program bervolume tinggi** — Anda mengharapkan banyak aplikasi dan tidak bisa meninjau masing-masing secara manual

### Kapan Membutuhkan Tinjauan Manual

- **Program undangan** — Anda hanya menerima mitra yang sudah diverifikasi terlebih dahulu
- **Program premium** — Tingkat komisi tinggi atau manfaat eksklusif
- **Produk yang sensitif terhadap merek** — Anda perlu memastikan afiliasi selaras dengan nilai merek Anda
- **Pencegahan penipuan** — Anda ingin meninjau akun yang mencurikan

### Pertimbangan Keamanan

Mengaudit afiliasi secara manual membantu mencegah:
- Skema referensi sendiri (afiliasi membuat akun palsu untuk memperoleh komisi)
- Pelanggaran merek (afiliasi menawar kata kunci merek Anda dalam pencarian berbayar)
- Ketidakselarasan merek (afiliasi mempromosikan produk Anda dalam konteks yang tidak tepat)

Untuk sebagian besar toko, mulai dengan **persetujuan manual** lebih aman. Anda dapat selalu mengaktifkan persetujuan otomatis nanti setelah Anda membangun pola kepercayaan.

## Ambang Batas Pembayaran Minimum

Ambang batas pembayaran minimum mencegah beban administrasi dari memproses banyak pembayaran kecil.

### Mengapa Menetapkan Ambang Batas

- **Mengurangi biaya transaksi** — Pemroses pembayaran mengenakan biaya per transaksi, jadi pembulatan pembayaran menghemat uang
- **Menyederhanakan akuntansi** — Jumlah acuan pembayaran yang lebih sedikit berarti pekerjaan penyelesaian yang lebih sedikit
- **Standar industri** — Sebagian besar program afiliasi memiliki ambang batas ($25–$100)

### Ambang Batas Khas

| Ambang Batas | Penggunaan |
|-----------|----------|
| **$25–$50** | Program bervolume tinggi di mana afiliasi mencapai ambang batas dengan cepat |
| **$50–$100** | Ambang batas standar untuk sebagian besar program |
| **$100–$200** | Program premium atau pembayaran internasional dengan biaya pemrosesan tinggi |

### Menyeimbangkan Kepuasan Afiliasi

Menetapkan ambang batas **terlalu tinggi** menyebabkan ketidakpuasan afiliasi yang mungkin menunggu berbulan-bulan untuk menerima pembayaran pertama mereka. Menetapkan ambang batas **terlalu rendah** menciptakan beban administrasi dan menggerogoti margin Anda dengan biaya-biaya tersebut.

**Rekomendasi:** Mulai dari $50. Ini cukup rendah sehingga afiliasi aktif mencapai ambang batas dalam penjualan pertama mereka, tetapi cukup tinggi untuk memastikan pembulatan pembayaran secara efisien.

### Tidak Ada Batas Maksimum

Tidak ada batas maksimum — afiliasi dapat mengumpulkan pendapatan selamanya sebelum meminta pembayaran. Beberapa afiliasi lebih suka membatalkan permintaan mereka secara kuartalan atau tahunan untuk perencanaan pajak.

## Pengelolaan Status Program

Program dapat memiliki salah satu dari tiga status:

Simpan semua format markdown, jalur gambar, blok kode, dan istilah teknis.

| Status | Deskripsi | Perilaku |
|--------|-------------|----------|
| **Aktif** | Program sedang berjalan | Menerima afiliasi baru, melacak rujukan, menghitung komisi |
| **Dijeda** | Dinonaktifkan sementara | Afiliasi yang sudah ada tetap ada tetapi tidak ada pendaftaran baru; cookie rujukan yang sudah ada masih berfungsi |
| **Diarsipkan** | Ditutup secara permanen | Tidak ada afiliasi baru, tidak ada rujukan baru yang dilacak; data historis disimpan untuk pelaporan |

### Kapan Harus M menjeda Program

- Anda sedang merevisi tarif komisi atau syarat
- Anda melebihi anggaran untuk pembayaran afiliasi kuartal ini
- Anda sedang menguji struktur program baru dan ingin mencegah afiliasi baru bergabung ke program lama

Program yang dijeda tetap menghormati cookie pelacakan yang sudah ada dan komisi yang tertunda — Anda hanya mencegah afiliasi baru bergabung.

### Kapan Harus Mengarsipkan Program

- Anda telah mengganti program dengan struktur baru
- Program tersebut memiliki batas waktu (misalnya, kampanye musiman)
- Anda sedang mengonsolidasikan beberapa program menjadi satu

Program yang diarsipkan tetap ada di database untuk pelaporan historis tetapi dihapus dari tampilan manajemen aktif.

## Contoh Program

### Contoh 1: Program Influencer (Persentase)

| Bidang | Nilai |
|-------|-------|
| Nama | Program Influencer |
| Jenis Komisi | Persentase |
| Nilai Komisi | 10 |
| Masa Berlaku Cookie (Hari) | 30 |
| Setujui Otomatis | Tidak dicentang (tinjauan manual) |
| Pembayaran Minimum | 50.00 |
| Status | Aktif |

**Kasus Penggunaan:** Merekrut influencer media sosial dan kreator konten. Komisi 10% meningkat seiring nilai pesanan, memberikan imbalan kepada afiliasi yang menarik pelanggan dengan pengeluaran tinggi. Persetujuan manual memastikan Anda memverifikasi audiens dan keselarasan merek setiap influencer.

### Contoh 2: Program Rujukan Massal (Tetap)

| Bidang | Nilai |
|-------|-------|
| Nama | Program Mitra Rujukan |
| Jenis Komisi | Jumlah Tetap |
| Nilai Komisi | 25.00 |
| Masa Berlaku Cookie (Hari) | 7 |
| Setujui Otomatis | Dicentang |
| Pembayaran Minimum | 100.00 |
| Status | Aktif |

**Kasus Penggunaan:** Bekerja sama dengan situs promo, agregator kupon, dan jaringan rujukan yang menghasilkan volume tinggi. Komisi tetap $25 menjaga biaya tetap dapat diprediksi, dan masa berlaku cookie yang singkat (7 hari) menargetkan konverter cepat. Setujui otomatis diaktifkan karena mitra ini biasanya melayani diri sendiri.

### Contoh 3: Mitra Premium (Persentase Tinggi)

| Bidang | Nilai |
|-------|-------|
| Nama | Tier Mitra Premium |
| Jenis Komisi | Persentase |
| Nilai Komisi | 15 |
| Masa Berlaku Cookie (Hari) | 90 |
| Setujui Otomatis | Tidak dicentang |
| Pembayaran Minimum | 200.00 |
| Status | Aktif |

**Kasus Penggunaan:** Program eksklusif untuk afiliasi berkinerja terbaik atau mitra strategis. Komisi yang lebih tinggi (15%) memberikan imbalan atas lalu lintas berkualitas mereka, dan masa berlaku cookie 90 hari mengakomodasi siklus pertimbangan yang lebih panjang. Hanya persetujuan manual — ini adalah tier yang hanya diundang.

## Tips

- Mulailah dengan **komisi persentase** (5–15%) untuk sebagian besar program — lebih mudah dijelaskan kepada afiliasi dan meningkat secara alami seiring nilai pesanan.
- Gunakan **masa berlaku cookie 30 hari** sebagai garis dasar — ini adalah standar industri dan menyeimbangkan atribusi yang adil dengan batas pelacakan praktis.
- Aktifkan **persetujuan manual** pada awalnya untuk memverifikasi afiliasi, lalu beralih ke setujui otomatis setelah Anda membangun pola kepercayaan dan kontrol penipuan.
- Tetapkan **pembayaran minimum** Anda ke $50–$100 untuk menyeimbangkan kepuasan afiliasi (tidak terlalu tinggi untuk dicapai) dengan efisiensi administrasi (tidak terlalu banyak pembayaran kecil).
- Buat **program terpisah** untuk segmen afiliasi yang berbeda (influencer, situs konten, agregator promo) agar Anda dapat melacak kinerja dan menyesuaikan komisi secara independen.
- Pantau **dasbor analitik** secara teratur untuk menemukan afiliasi berkinerja tinggi dan menyesuaikan tarif komisi untuk mempertahankan mitra terbaik.