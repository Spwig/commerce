---
title: Pengaturan Pembayaran
---

Penyedia pembayaran menghubungkan toko Anda ke gerbang pembayaran sehingga Anda dapat menerima kartu kredit, dompet digital, dan metode pembayaran lainnya saat checkout. Spwig mendukung beberapa penyedia secara bersamaan, memberikan pelanggan Anda opsi pembayaran yang fleksibel.

![Penyedia pembayaran](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Penyedia yang Tersedia

| Penyedia | Deskripsi |
|----------|-------------|
| **Stripe** | Kartu kredit, Apple Pay, Google Pay, dan 135+ mata uang |
| **PayPal** | Saldo PayPal, kartu kredit/debit, dan opsi Pay Later |
| **Airwallex** | Pembayaran multi-mata uang yang dioptimalkan untuk perdagangan lintas batas |
| **Square** | Pembayaran langsung dan online dengan dukungan POS terintegrasi |
| **Revolut** | Pembayaran Eropa yang cepat dengan kurs FX yang kompetitif |

## Menghubungkan Penyedia

Buka **Settings > Payment Providers** dan klik **Connect Provider** untuk memulai wizard pengaturan.

### Langkah 1: Pilih Penyedia

Pilih dari penyedia pembayaran yang tersedia. Setiap kartu menampilkan fitur dan wilayah yang didukung oleh penyedia tersebut.

### Langkah 2: Instruksi Pengaturan

Tinjau panduan pengaturan khusus penyedia. Ini mencakup:
- Cara membuat akun dengan penyedia (jika Anda belum memilikinya)
- Di mana menemukan kredensial API Anda di dasbor penyedia
- Prasyarat apa pun (misalnya, verifikasi bisnis)

### Langkah 3: Masukkan Kredensial

Masukkan kredensial API Anda:
- **API Key / Secret Key** — Kredensial autentikasi Anda dari dasbor penyedia
- **Checkout Mode** — Pilih bagaimana pelanggan berinteraksi dengan formulir pembayaran:

| Mode | Deskripsi |
|------|-------------|
| **Hosted** | Pelanggan diarahkan ke halaman pembayaran penyedia (misalnya, Stripe Checkout). Pengaturan paling sederhana, kepatuhan PCI ditangani oleh penyedia. |
| **Integrated** | Formulir pembayaran disematkan langsung di halaman checkout Anda. Pengalaman yang mulus, tetapi memerlukan JavaScript SDK dari penyedia. |

- **Test Mode** — Mulai dengan kunci uji, atau matikan mode uji dan masukkan kunci live Anda. Anda hanya memerlukan kunci untuk mode yang diaktifkan.
- **Webhook Secret** — Opsional di sini. Anda dapat menambahkannya nanti, lihat [Webhooks](#webhooks).

### Langkah 4: Uji Koneksi

Klik **Test Connection** untuk memverifikasi bahwa kredensial Anda valid. Wizard memeriksa:
- Autentikasi kunci API
- Izin akun

### Langkah 5: Konfigurasi dan Simpan

Selesaikan pengaturan penyedia:
- **Active** — Aktifkan atau nonaktifkan penyedia
- **Default Provider** — Atur sebagai metode pembayaran utama saat checkout
- **Display Name** — Nama yang ditampilkan kepada pelanggan selama checkout
- **Sort Order** — Mengontrol urutan penyedia yang muncul saat checkout (angka yang lebih kecil muncul lebih dulu)

## Mengubah Kunci Akun

Anda dapat mengubah penyedia yang terhubung kapan saja, misalnya untuk memperbarui kunci, menambahkan webhook secret, atau beralih dari pembayaran uji ke live:

1. Buka **Settings > Payment Providers** dan buka akunnya
2. Klik **Reconfigure Credentials**
3. Masukkan apa yang telah berubah. Kunci yang disimpan tidak ditampilkan. Biarkan kolom kosong untuk mempertahankan kunci yang disimpan.
4. Klik **Continue**, uji koneksi, dan simpan perubahan Anda

Pesanan, pengembalian dana, dan metode pembayaran yang telah Anda pilih tetap terkait dengan akun tersebut.

> **Catatan:** Hanya gunakan kunci dari akun penyedia yang sama. Untuk beralih ke akun lain, hubungkan sebagai penyedia baru dan matikan yang lama. Anda masih dapat memproses pengembalian dana untuk pesanan yang lebih lama.

## Dasbor Pembayaran

Buka **Settings > Payment Dashboard** untuk ringkasan aktivitas pembayaran Anda:

### Tindakan yang Diperlukan

Kartu peringatan di bagian atas menyoroti masalah yang memerlukan perhatian:
- **Failed Transactions** — Pembayaran yang tidak dapat diproses
- **Pending Captures** — Pembayaran yang telah diotorisasi dan menunggu penangkapan
- **Connection Errors** — Penyedia dengan masalah konektivitas

### Analisis Pendapatan

- **Grafik Pendapatan** — Rincian visual volume pembayaran seiring waktu, dikelompokkan per hari, minggu, atau bulan
- **Metrik Kinerja** — Total pendapatan, tingkat keberhasilan, nilai transaksi rata-rata, dan tingkat pengembalian dana
- **Perbandingan Penyedia** — Kartu kinerja berdampingan untuk setiap penyedia yang terhubung

### Rincian Transaksi

- **Distribusi Status** — Jumlah transaksi yang selesai, tertunda, gagal, dan dikembalikan
- **Kombinasi Metode Pembayaran** — Metode pembayaran mana yang paling sering digunakan pelanggan (kartu kredit, PayPal, dompet digital)

## Mengelola Metode Pembayaran

Setiap penyedia mendukung metode pembayaran yang berbeda. Anda dapat mengaktifkan atau menonaktifkan metode tertentu per negara:

1. Buka halaman konfigurasi penyedia
2. Gulir ke bagian **Metode Pembayaran**
3. Aktifkan atau nonaktifkan metode individual
4. Gunakan kontrol tingkat negara untuk membatasi metode ke pasar tertentu

Ini berguna ketika suatu metode pembayaran populer di satu wilayah tetapi tidak di wilayah lain (misalnya, iDEAL di Belanda, Bancontact di Belgia).

## Webhooks

Webhooks menjaga toko Anda tetap tersinkronisasi dengan penyedia pembayaran secara real time. Mereka menangani peristiwa seperti:
- Pembayaran selesai atau gagal
- Pengembalian dana diproses
- Sengketa dan chargeback dibuka
- Perpanjangan langganan

### Mengatur Webhook

Anda mengatur webhook di dasbor penyedia Anda:

1. Salin **URL webhook** yang ditampilkan pada langkah terakhir dari wizard pengaturan
2. Buat webhook di dasbor penyedia Anda dan tempelkan URL tersebut
3. Jika penyedia memberikan rahasia penandatanganan (signing secret), salin itu
4. Buka akun di bawah **Pengaturan > Penyedia Pembayaran**, klik **Konfigurasi Ulang Kredensial** dan masukkan sebagai **rahasia webhook**

Mode uji dan pembayaran langsung masing-masing memerlukan webhook sendiri.

### Pemantauan Webhook

Setiap webhook yang masuk dicatat dengan:
- **Jenis peristiwa** (misalnya, payment_intent.succeeded)
- **Stempel waktu** dan status pemrosesan
- **Payload** untuk debugging

Jika webhook gagal diproses, hal itu dicatat sebagai kesalahan agar Anda dapat menyelidiki.

## Menggunakan Beberapa Penyedia

Anda dapat menghubungkan beberapa penyedia pembayaran secara bersamaan:

- **Penyedia Default** — Penyedia yang dipilih secara default saat checkout. Tandai satu penyedia sebagai default dalam konfigurasinya.
- **Urutan Pengurutan** — Mengontrol urutan tampilan saat checkout. Pelanggan melihat semua penyedia yang aktif dan dapat memilih yang mereka inginkan.
- **Failover** — Jika suatu penyedia mengalami gangguan, pelanggan masih dapat membayar menggunakan penyedia alternatif.

## Tips

- Mulai dengan **Stripe** atau **PayPal** — mereka mencakup rentang metode pembayaran dan wilayah yang paling luas.
- Gunakan **mode sandbox/ujian** untuk memproses transaksi uji sebelum mulai beroperasi. Setiap penyedia memiliki nomor kartu uji dalam dokumentasi mereka.
- Aktifkan **beberapa penyedia** agar pelanggan memiliki opsi pembayaran cadangan jika satu penyedia bermasalah.
- Atur **urutan pengurutan rendah** untuk penyedia yang Anda inginkan agar muncul pertama saat checkout.
- Pantau Dasbor Pembayaran secara mingguan untuk mendeteksi transaksi gagal dan masalah koneksi sedini mungkin.
- Jaga kredensial API Anda tetap aman — mereka disimpan terenkripsi di database tetapi tidak boleh pernah dibagikan.