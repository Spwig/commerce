---
title: Mengelola Akun Pelanggan
---

Akun pelanggan memungkinkan penjual untuk melacak informasi pelanggan, riwayat pesanan, dan preferensi. Navigasi ke **Pelanggan > Semua Pelanggan** di bilah sisi admin untuk mengelola akun pelanggan.

![Tambah Pelanggan](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Memahami Akun Pelanggan vs Profil Pelanggan

**Akun Pelanggan** adalah kredensial login (email/kata sandi) yang disimpan dalam model User. **Profil Pelanggan** menyimpan informasi pelanggan tambahan seperti nomor telepon, tanggal lahir, preferensi, dan analitik. Setiap akun pelanggan memiliki profil yang sesuai yang menyimpan data ekstensi ini.

Ketika Anda mengelola pelanggan di admin, Anda bekerja dengan Profil Pelanggan yang terhubung ke akun User di belakang layar.

## Menampilkan Semua Pelanggan

Daftar pelanggan menampilkan semua pelanggan terdaftar dengan metrik utama:

| Kolom | Deskripsi |
|--------|-------------|
| **User** | Nama dan alamat email pelanggan |
| **Status Afiliasi** | Apakah pelanggan juga merupakan mitra afiliasi |
| **Nilai Pelanggan** | Total jumlah yang telah dibelanjakan pelanggan (berkode warna) |
| **Segmen Pelanggan** | Segmen RFM (Champion, Loyal, At Risk, dll.) |
| **Total Pesanan** | Jumlah pesanan yang selesai |
| **Hari Sejak Pesanan Terakhir** | Kekinian pembelian terakhir |
| **Pelanggan VIP** | Lencana jika pelanggan ditandai sebagai VIP |

### Memfilter Pelanggan

Gunakan bilah sisi filter untuk menyempitkan daftar:

- **Jenis Akun** — Tamu atau Terdaftar
- **Status Afiliasi** — Afiliasi, Bukan Afiliasi, Afiliasi Menunggu, Aktif, Ditangguhkan, Ditolak
- **Tata Letak Dasbor** — Tata letak dasbor yang diutamakan pelanggan
- **Dibuat Pada** — Filter berdasarkan tanggal pendaftaran

### Mencari Pelanggan

Gunakan bilah pencarian untuk menemukan pelanggan berdasarkan:
- Nama pengguna
- Alamat email
- Nama depan
- Nama belakang
- Nomor telepon

### Aksi Massal

Pilih satu atau lebih pelanggan dan gunakan dropdown **Aksi** untuk menerapkan operasi massal:

- **Segarkan metrik pelanggan** — Menghitung ulang analitik, LTV, dan skor RFM untuk pelanggan yang dipilih
- **Ekspor data pelanggan** — Mengunduh file CSV dengan data profil, pesanan, dan analitik
- **Konversi ke Afiliasi** — Membuat profil afiliasi untuk pelanggan yang dipilih (menunggu peninjauan)
- **Kirim email undangan aktivasi** — Mengirim email konversi dari tamu ke terdaftar ke akun tamu yang dipilih

## Menampilkan Detail Pelanggan

Klik pada nama pelanggan untuk melihat profil lengkap mereka. Halaman detail pelanggan menampilkan:

![Detail Pelanggan](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Bagian Informasi Pelanggan

Detail kontak dasar dan status akun:
- **User** — Tautan ke akun User yang mendasarinya
- **Telepon** — Nomor telepon pelanggan
- **Tanggal Lahir** — Untuk verifikasi usia dan promosi ulang tahun

### Informasi B2B / Perusahaan

Untuk pelanggan bisnis, Anda dapat mencatat:
- **Nama Perusahaan** — Nama bisnis atau perusahaan
- **NPWP / Nomor VAT** — Nomor pendaftaran pajak atau VAT bisnis
- **Pelanggan Bisnis** — Centang ini untuk mengklasifikasikan akun sebagai B2B

Bidang-bidang ini membantu Anda mengelola pelanggan grosir dan perdagangan secara terpisah dari pelanggan ritel.

### Preferensi Dasbor

Bagaimana pelanggan telah menyesuaikan dasbor akun mereka:
- **Tata Letak Dasbor** — Tampilan grid, daftar, atau ringkas
- **Tampilkan Riwayat Pesanan** — Apakah riwayat pesanan muncul di dasbor
- **Tampilkan Daftar Keinginan** — Apakah daftar keinginan muncul di dasbor
- **Tampilkan Produk Terbaru** — Apakah produk yang baru dilihat muncul
- **Tampilkan Rekomendasi** — Apakah rekomendasi produk muncul

### Preferensi Komunikasi

Status opt-in pelanggan untuk berbagai komunikasi:
- **Berlangganan Buletin** — Berlangganan buletin umum
- **Email Pemasaran** — Berlangganan email promosi
- **Notifikasi Pesanan** — Berlangganan pembaruan status pesanan

### Analitik Pelanggan

Ringkasan hanya-baca tentang perilaku dan nilai pelanggan:
- **Ringkasan Analitik Pelanggan** — Skor RFM, segmen, nilai seumur hidup
- **Ringkasan Perilaku Pembelian** — Frekuensi pesanan, nilai rata-rata pesanan, kategori yang disukai
- **Ringkasan Keterlibatan** — Login terakhir, tingkat pembukaan email, aktivitas situs

Bidang analitik ini dihitung secara otomatis dan tidak dapat diedit secara manual. Lihat [Memahami Analitik Pelanggan](customer-analytics.md) untuk detailnya.

## Membuat Akun Pelanggan

Penjual dapat membuat akun pelanggan secara manual untuk pesanan telepon, pengambilan di toko, atau untuk praregistrasi pelanggan grosir.

1. Klik **+ Tambahkan Profil Pelanggan** di kanan atas
2. Isi bidang wajib dan opsional:

| Bidang | Wajib | Deskripsi |
|-------|----------|-------------|
| **Pengguna** | Ya | Pilih akun Pengguna yang sudah ada atau buat yang baru |
| **Telepon** | Tidak | Nomor telepon pelanggan |
| **Tanggal Lahir** | Tidak | Untuk verifikasi usia dan kampanye ulang tahun |
| **Nama Perusahaan** | Tidak | Nama bisnis untuk pelanggan B2B |
| **NPWP / Nomor PPN** | Tidak | Nomor identifikasi pajak bisnis |
| **Pelanggan Bisnis** | Tidak | Centang untuk menandai sebagai akun B2B |

### Membuat Pengguna Baru Saat Menambahkan Profil

Jika pelanggan belum memiliki akun Pengguna:
1. Klik ikon **+** di samping bidang Pengguna
2. Masukkan **alamat email** pelanggan (ini akan menjadi nama pengguna mereka)
3. Secara opsional masukkan **nama depan** dan **nama belakang**
4. Secara opsional atur **kata sandi**
5. Centang **Kirim email reset kata sandi** jika Anda tidak mengatur kata sandi
6. Simpan akun Pengguna
7. Lengkapi bidang Profil Pelanggan
8. Klik **Simpan**

### Email Selamat Datang

Setelah membuat akun pelanggan:
- Jika Anda mengatur kata sandi, pelanggan dapat masuk segera dengan kata sandi tersebut
- Jika Anda tidak mengatur kata sandi, sistem akan mengirim email reset kata sandi agar pelanggan dapat mengatur kata sandi mereka sendiri
- Anda dapat memicu email selamat datang secara manual melalui sistem email di **Pemasaran > Kampanye Email**

## Mengedit Informasi Pelanggan

Untuk memperbarui detail pelanggan:
1. Navigasi ke **Pelanggan > Semua Pelanggan**
2. Klik nama pelanggan
3. Ubah bidang yang ingin Anda perbarui
4. Klik **Simpan**

### Yang Dapat Anda Edit

**Detail Kontak:**
- Nama (melalui akun Pengguna)
- Alamat email (melalui akun Pengguna)
- Nomor telepon
- Tanggal lahir

**Informasi B2B:**
- Nama perusahaan
- NPWP / Nomor PPN
- Penanda pelanggan bisnis

**Preferensi:**
- Tata letak dasbor dan pengaturan visibilitas

### Yang Tidak Dapat Anda Edit

Bidang-bidang ini dihitung secara otomatis berdasarkan perilaku pelanggan:
- Total belanja / Nilai pelanggan
- Jumlah pesanan
- Segmen pelanggan (Champion, Loyal, At Risk, dll.)
- Skor RFM
- Prediksi nilai seumur hidup
- Tanggal pesanan terakhir
- Ringkasan analitik

Jika bidang-bidang ini tampak salah, periksa data pesanan yang mendasarinya atau pemicu penghitungan ulang manual di **Pelanggan > Analitik** → **Hitung Ulang Metrik**.

## Catatan Pelanggan

Tambahkan catatan internal tentang pelanggan untuk melacak masalah dukungan, permintaan VIP, atau tugas tindak lanjut.

### Menambahkan Catatan

1. Buka profil pelanggan
2. Gulir ke bagian **Catatan Pelanggan** (mungkin berupa tab terpisah)
3. Klik **+ Tambahkan Catatan**
4. Isi detail catatan:

| Bidang | Deskripsi |
|-------|-------------|
| **Jenis Catatan** | Umum, Masalah Dukungan, Keluhan, Pujian, Layanan VIP, Perlu Tindak Lanjut, Masalah Pembayaran, Masalah Pengiriman |
| **Judul** | Ringkasan singkat dari catatan |
| **Isi** | Isi detail catatan |
| **Perlu Tindak Lanjut** | Centang jika ini memerlukan tindakan |
| **Tanggal Tindak Lanjut** | Tanggal batas untuk tindak lanjut |
| **Selesai** | Centang ketika tindak lanjut selesai |

### Jenis Catatan


| Tipe | Kasus Penggunaan |
|------|----------|
| **Catatan Umum** | Pengamatan umum apa pun tentang pelanggan |
| **Masalah Dukungan** | Catatan tiket atau masalah dukungan |
| **Keluhan** | Keluhan pelanggan untuk pelacakan dan penyelesaian |
| **Pujian** | Umpan balik positif tentang pelanggan atau umpan balik mereka tentang Anda |
| **Layanan VIP** | Permintaan penanganan khusus untuk pelanggan VIP |
| **Perlu Tindak Lanjut** | Tugas yang memerlukan tindakan pada tanggal tertentu |
| **Masalah Pembayaran** | Catatan tentang masalah pembayaran atau sengketa |
| **Masalah Pengiriman** | Catatan tentang masalah pengiriman atau permintaan pengiriman khusus |

### Menampilkan Riwayat Catatan

Semua catatan muncul dalam urutan kronologis pada profil pelanggan. Setiap catatan menampilkan:
- Tanggal dan waktu dibuat
- Dibuat oleh (nama anggota staf)
- Lencana tipe catatan
- Judul dan konten
- Status tindak lanjut jika berlaku

### Catatan Internal vs Terlihat oleh Pelanggan

Semua catatan pelanggan bersifat **hanya internal** secara default — pelanggan tidak pernah melihat catatan ini. Catatan ini hanya untuk komunikasi tim merchant.

Jika Anda perlu berkomunikasi dengan pelanggan, gunakan sistem email di **Marketing > Email Campaigns** atau tambahkan komentar pesanan pada pesanan tertentu.

## Mengubah Pelanggan Tamu Menjadi Pelanggan Terdaftar

Pelanggan tamu dibuat secara otomatis ketika seseorang menyelesaikan checkout tanpa membuat akun. Nama pengguna mereka mengikuti pola `guest_10374` di mana angkanya adalah ID unik.

Untuk mengubah tamu menjadi pelanggan terdaftar:

1. Navigasi ke **Customers > All Customers**
2. Cari tamu berdasarkan alamat email pesanan mereka
3. Klik pada profil pelanggan tamu
4. Klik tautan **User** untuk mengedit akun User yang mendasarinya
5. Ubah **username** dari `guest_10374` menjadi alamat email asli pelanggan
6. Ubah **email** agar sesuai
7. Secara opsional tambahkan **first name** dan **last name**
8. Centang **Send password reset email** agar pelanggan dapat mengatur kata sandi
9. Klik **Save**

Pelanggan sekarang dapat masuk dengan alamat email mereka dan akan melihat pesanan tamu mereka di masa lalu dalam riwayat pesanan mereka.

### Mengapa Mengubah Pelanggan Tamu?

- Pesanan tamu tidak dihitung dalam analitik atau segmen pelanggan
- Tamu tidak dapat melacak pesanan atau mengakses riwayat pesanan
- Mengubah tamu meningkatkan jumlah pelanggan terdaftar dan meningkatkan akurasi analitik
- Pelanggan terdaftar lebih mungkin melakukan pembelian berulang

## Menonaktifkan vs Menghapus Akun

### Menonaktifkan Akun Pelanggan

Penonaktifan mencegah login sambil mempertahankan semua data:

1. Buka profil pelanggan
2. Klik tautan **User** untuk mengedit akun User
3. **Hilangkan centang "Active"**
4. Klik **Save**

**Apa yang terjadi:**
- Pelanggan tidak dapat masuk
- Riwayat pesanan dipertahankan
- Pelanggan dapat diaktifkan kembali nanti dengan mencentang "Active" lagi
- Analitik dan metrik tetap utuh

**Gunakan penonaktifan untuk:**
- Menggantung akun sementara karena sengketa pembayaran
- Memblokir pelanggan yang menyalahgunakan
- Pelanggan yang meminta untuk berhenti menerima akses tetapi tidak menghapus data

### Menghapus Akun Pelanggan

Penghapusan menghapus akun dan dapat mengorbankan riwayat pesanan:

1. Buka profil pelanggan
2. Gulir ke bawah dan klik **Delete**
3. Konfirmasi penghapusan

**Apa yang terjadi:**
- Akun pelanggan dihapus secara permanen
- Customer Profile dihapus
- Riwayat pesanan dapat menjadi yatim piatu (pesanan ada tetapi tidak terhubung ke pelanggan)
- Tidak dapat dibatalkan

**Gunakan penghapusan untuk:**
- Permintaan penghapusan data GDPR/CCPA (ekspor data terlebih dahulu)
- Akun uji yang seharusnya tidak pernah ada
- Akun duplikat yang dibuat secara tidak sengaja

### Kepatuhan GDPR

Sebelum menghapus akun pelanggan sebagai tanggapan atas permintaan GDPR:

1. Navigasi ke **Customers > All Customers**
2. Pilih pelanggan
3. Gunakan tindakan **Export Data** untuk menghasilkan ekspor data lengkap
4. Kirimkan ekspor ke pelanggan jika mereka memintanya
5. Kemudian lanjutkan dengan penghapusan

Ekspor mencakup: profil pelanggan, riwayat pesanan, alamat, catatan, dan data analitik.

## Tips

Pertahankan semua format markdown, jalur gambar, blok kode, dan istilah teknis.

- **Gunakan filter untuk mengidentifikasi pelanggan bernilai tinggi** — Filter berdasarkan Nilai Pelanggan untuk menemukan Champion dan VIP Anda
- **Tinjau catatan pelanggan secara teratur** — Periksa tugas tindak lanjut yang terbuka setidaknya seminggu sekali
- **Jangan sunting analitik secara manual** — Biarkan sistem menghitung skor RFM dan segmentasi secara otomatis
- **Ubah pengunjung secara proaktif** — Setelah seorang pengunjung melakukan pembelian kedua, hubungi dan tawarkan untuk membuat akun yang sesungguhnya
- **Gunakan nonaktifkan alih-alih menghapus** — Nonaktifkan mempertahankan data dan dapat dibatalkan jika diperlukan
- **Tambahkan catatan selama panggilan dukungan** — Dokumentasikan interaksi dukungan sehingga rekan tim lain memiliki konteks
- **Atur tanggal tindak lanjut** — Gunakan sistem tugas tindak lanjut dalam catatan untuk memastikan tidak ada yang terlewat
- **Hormati preferensi komunikasi** — Jangan mengirim email pemasaran kepada pelanggan yang telah menolak