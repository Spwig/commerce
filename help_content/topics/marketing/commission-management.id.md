---
title: Manajemen Komisi
---

Manajemen komisi adalah proses meninjau dan menyetujui pendapatan afiliasi untuk memastikan hanya penjualan sah yang dikreditkan. Panduan ini menunjukkan cara meninjau komisi yang tertunda, menyetujui yang valid, menolak pesanan yang penipuan atau dikembalikan, serta mengelola komisi secara efisien menggunakan tindakan massal.

## Dasbor Komisi

Beralih ke **Marketing > Commissions** untuk mengakses dasbor manajemen komisi.

Dasbor ini memberikan gambaran umum aktivitas komisi di seluruh program afiliasi:

| Statistik | Deskripsi |
|-----------|-------------|
| **Komisi Tertunda** | Jumlah komisi yang menunggu peninjauan Anda |
| **Komisi Disetujui** | Komisi yang dikonfirmasi dan siap dibayarkan |
| **Komisi Dibayar** | Komisi yang telah dibayarkan kepada afiliasi |
| **Komisi Ditolak** | Komisi yang ditolak karena penipuan, pengembalian, atau pelanggaran kebijakan |
| **Jumlah Pembayaran Tertunda** | Total nilai komisi yang disetujui tetapi belum dibayar |

Statistik ini membantu Anda melacak beban kerja peninjauan dan memantau dampak finansial dari program afiliasi Anda.

![Dasbor Komisi](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Menampilkan Komisi

Daftar komisi menampilkan semua catatan komisi dalam urutan kronologis.

### Kolom Daftar

| Kolom | Deskripsi |
|--------|-------------|
| **Afiliasi** | Nama dan kode unik afiliasi |
| **Program** | Program afiliasi yang menghasilkan komisi ini |
| **Pesanan** | Nomor pesanan (klik untuk melihat detail pesanan lengkap) |
| **Jumlah** | Nilai komisi dalam mata uang toko Anda |
| **Status** | Tertunda, Disetujui, Ditolak, atau Dibayar |
| **Dibuat** | Waktu komisi dibuat |

### Memfilter Komisi

Gunakan bilah filter untuk menyaring komisi:

- **Berdasarkan Status** — Tampilkan hanya komisi yang tertunda, disetujui, ditolak, atau dibayar
- **Berdasarkan klik pelanggan sendiri** — Tampilkan komisi dengan atau tanpa klik yang tercatat oleh pelanggan yang memesan
- **Berdasarkan Afiliasi** — Lihat komisi untuk mitra tertentu
- **Berdasarkan Program** — Lihat komisi dari program afiliasi tertentu
- **Berdasarkan Rentang Tanggal** — Saring berdasarkan tanggal pembuatan

### Mencari Komisi

Gunakan bilah pencarian untuk menemukan komisi tertentu:

- Masukkan **nomor pesanan** untuk menemukan komisi untuk penjualan tertentu
- Masukkan **kode afiliasi** untuk melihat semua komisi untuk satu mitra

## Detail Komisi

Klik komisi mana pun dalam daftar untuk melihat detail lengkapnya.

### Bidang Detail

Tampilan detail menunjukkan:

- **Informasi Pesanan** — Klik nomor pesanan untuk melihat pesanan lengkap di tab baru, termasuk item, alamat pengiriman, status pembayaran, dan detail pelanggan
- **Informasi Afiliasi** — Nama, kode, email pembayaran, dan status keanggotaan program afiliasi
- **Detail Program** — Nama program, jenis komisi (persentase atau tetap), dan tarif komisi
- **Cap Waktu** — Tanggal dibuat, tanggal disetujui/ditolak, dan tanggal dibayar
- **Bagian Catatan** — Catatan internal yang hanya terlihat oleh pedagang (dijelaskan di bawah)

Informasi ini membantu Anda memverifikasi keabsahan komisi sebelum menyetujuinya.

## Menyetujui Komisi

Menyetujui komisi mengonfirmasi bahwa komisi tersebut valid dan menambahkannya ke saldo tersedia afiliasi, sehingga memenuhi syarat untuk dibayarkan.

### Kapan Menyetujui

Setujui komisi ketika:

- **Pesanan berhasil dipenuhi** — Produk dikirim atau barang digital diserahkan
- **Tidak ada pengembalian atau pengembalian dana** — Pelanggan tidak meminta pengembalian (pertimbangkan untuk menunggu 14-30 hari setelah pemenuhan)
- **Standar kualitas terpenuhi** — Penjualan memenuhi syarat program Anda (misalnya, bukan rujukan diri sendiri, pelanggan menggunakan metode pembayaran yang sah)
- **Tidak ada penipuan terdeteksi** — Pesanan lolos penyaringan penipuan (periksa IP, ketidakcocokan alamat penagihan/pengiriman, pola pesanan yang tidak biasa)

### Cara Menyetujui

**Persetujuan Komisi Tunggal:**

1.

Beralih ke **Marketing > Commissions**
2.

Klik komisi yang ingin Anda setujui
3.

Klik tombol **Approve** di bagian atas halaman detail
4.

Secara opsional tambahkan catatan (misalnya, "Disetujui setelah pengiriman berhasil")
5.

Status berubah menjadi **Disetujui** dan komisi ditambahkan ke saldo afiliasi

**Persetujuan Massal:**

1. Buka **Marketing > Commissions**
2. Centang kotak di samping komisi yang ingin Anda setujui
3. Pilih **Approve Selected** dari dropdown **Actions**
4. Klik **Go**
5. Semua komisi yang dipilih berubah menjadi status **Disetujui**

Komisi yang disetujui muncul di dasbor afiliasi sebagai saldo yang tersedia dan dapat dimasukkan ke dalam batch pembayaran berikutnya.

## Menolak Komisi

Menolak komisi akan menghapusnya dari saldo afiliasi dan menandainya sebagai tidak memenuhi syarat untuk pembayaran.

### Kapan Menolak

Tolak komisi ketika:

- **Pesanan penipuan** — Pesanan menunjukkan tanda-tanda penipuan (metode pembayaran curian, ketidakcocokan IP, afiliasi menggunakan tautan mereka sendiri)
- **Pelanggan mengembalikan produk** — Pelanggan mengembalikan barang untuk pengembalian dana penuh
- **Masalah kualitas** — Penjualan tidak memenuhi syarat program (misalnya, afiliasi melanggar pedoman periklanan)
- **Pelanggaran syarat** — Afiliasi menggunakan metode promosi yang dilarang (spam, bidding merek dagang, cookie stuffing)
- **Pesanan dibatalkan** — Pelanggan membatalkan sebelum pemenuhan pesanan

### Cara Menolak

**Penolakan Komisi Tunggal:**

1. Buka **Marketing > Commissions**
2. Klik komisi yang ingin Anda tolak
3. Klik tombol **Reject** di bagian atas halaman detail
4. **Tambahkan catatan** yang menjelaskan alasannya (sangat disarankan untuk penyelesaian sengketa)
5. Status berubah menjadi **Ditolak**

**Penolakan Massal:**

1. Buka **Marketing > Commissions**
2. Centang kotak di samping komisi yang ingin Anda tolak
3. Pilih **Reject Selected** dari dropdown **Actions**
4. Klik **Go**
5. Semua komisi yang dipilih berubah menjadi status **Ditolak**

Komisi yang ditolak dihapus dari saldo afiliasi dan tidak dapat dibayar. Komisi tersebut tetap terlihat dalam riwayat komisi untuk keperluan pencatatan.

### Komisi Tanpa Klik Sendiri Pelanggan

Sebelum versi 1.9.1, Spwig dapat memberikan kredit kepada afiliasi untuk pesanan dari pelanggan yang tidak pernah menggunakan tautan mereka. Untuk menemukan komisi ini:

1. Buka **Marketing > Commissions**
2. Saring berdasarkan **Status: Pending** dan **Customer's own click: Not recorded**
3. Periksa pesanan dengan afiliasi Anda jika Anda tidak yakin, karena rujukan asli dari sebelum versi 1.9.1 juga tidak memiliki klik yang tercatat
4. Tolak yang tidak diperoleh oleh afiliasi

Komisi yang sudah Anda setujui atau bayar tidak diubah oleh pembaruan.

## Aksi Massal

Aksi massal memungkinkan Anda untuk menyetujui atau menolak beberapa komisi sekaligus, menghemat waktu saat memproses batch besar.

### Menggunakan Aksi Massal

1. Buka **Marketing > Commissions**
2. Saring daftar untuk hanya menampilkan komisi yang ingin Anda proses (misalnya, saring berdasarkan status **Pending**)
3. Centang kotak di samping setiap komisi, atau klik kotak centang header untuk memilih semua di halaman saat ini
4. Pilih aksi dari dropdown **Actions**:
   - **Approve Selected** — Tandai semua komisi yang dipilih sebagai disetujui
   - **Reject Selected** — Tandai semua komisi yang dipilih sebagai ditolak
5. Klik **Go**
6. Tinjau pesan konfirmasi yang menunjukkan berapa banyak komisi yang diperbarui

### Pemrosesan Massal yang Efisien

- **Saring berdasarkan program** — Setujui semua komisi dari afiliasi berkinerja tinggi yang tepercaya sekaligus
- **Saring berdasarkan rentang tanggal** — Proses komisi yang lebih dari 14 hari (melewati jendela pengembalian Anda)
- **Tinjau nilai tinggi secara terpisah** — Gunakan aksi massal untuk komisi kecil, tinjau yang besar secara manual

## Catatan Komisi

Bidang catatan memungkinkan Anda untuk mendokumentasikan keputusan Anda dan berkomunikasi dengan tim Anda.

### Menambahkan Catatan

Catatan dapat ditambahkan:

- **Saat persetujuan** — Klik komisi, tambahkan catatan di bidang Notes, lalu klik **Approve**
- **Saat penolakan** — Tambahkan catatan yang menjelaskan alasan penolakan
- **Kapan saja** — Klik komisi, tambahkan atau edit catatan di bidang Notes, dan simpan

### Kapan Menggunakan Catatan



- **Komisi ditolak** — Selalu catat alasan ("Pelanggan mengembalikan pesanan #12345 pada 2/10/26")
- **Komisi bernilai tinggi** — Catat langkah verifikasi yang dilakukan ("Pengiriman diverifikasi melalui nomor pelacakan #ABC123")
- **Komisi dipersengketai** — Catat komunikasi dengan afiliasi
- **Pola penipuan** — Catat aktivitas mencurigakan untuk referensi masa depan

Catatan ini bersifat **hanya internal** — afiliasi tidak dapat melihatnya. Mereka berfungsi sebagai alat pencatatan Anda.

## Alur Komisi

Berikut ini adalah alur kerja manajemen komisi lengkap:

```
Pesanan Dibuat → Komisi Dibuat (Menunggu)
                      ↓
              Pemeriksaan Oleh Penjual
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Disetujui     Ditolak
                ↓           ↓
        Siap Dibayarkan  Tidak Dibayarkan
                ↓
        Termasuk Dalam Pembayaran
                ↓
              Lunas
`

**Contoh Timeline:**

- **Hari 1:** Pelanggan memesan pesanan senilai $100 melalui tautan afiliasi → $10 komisi dibuat (Menunggu)
- **Hari 15:** Pesanan selesai dan masa pengembalian berlalu → Penjual menyetujui komisi
- **Hari 20:** Penjual memproses batch pembayaran bulanan → Status komisi berubah menjadi Lunas
- **Hari 21:** Afiliasi menerima pembayaran melalui PayPal

## Praktik Terbaik

### Jadwal Pemeriksaan

Tetapkan jadwal pemeriksaan yang konsisten:

- **Pemeriksaan harian** — Proses komisi yang menunggu setiap pagi (direkomendasikan untuk program berjumlah besar)
- **Pemeriksaan mingguan** — Siapkan waktu setiap Senin untuk menyetujui komisi minggu lalu
- **Pemeriksaan dua mingguan** — Sesuaikan dengan jadwal pembayaran Anda (setujui komisi pertengahan bulan, proses pembayaran akhir bulan)

### Pemeriksaan Kualitas

Sebelum menyetujui komisi, pastikan:

1. **Pesanan selesai** — Periksa status pesanan di admin
2. **Pembayaran dikonfirmasi** — Pastikan metode pembayaran telah diproses dengan sukses
3. **Masa pengembalian berlalu** — Tunggu 14-30 hari setelah pengiriman untuk mengakomodasi pengembalian
4. **Tidak ada tanda-tanda penipuan** — Periksa pesanan untuk pola mencurigakan (alamat yang tidak sesuai, negara berisiko tinggi, pesanan berulang dari IP yang sama)
5. **Afiliasi dalam kondisi baik** — Periksa riwayat afiliasi untuk penipuan atau pelanggaran sebelumnya

### Pencegahan Penipuan

Perhatikan tanda-tanda merah berikut:

- **Pengacauan sendiri** — Afiliasi memesan menggunakan tautan pelacak mereka sendiri
- **Penyisipan kue** — Rasio klik-ke-konversi yang tidak biasa dengan nilai pesanan yang rendah
- **Pesanan ganda** — Beberapa pesanan dari pelanggan yang sama/IP melalui tautan afiliasi yang sama
- **Perbedaan geolokasi** — Afiliasi di Negara A yang mengarahkan penjualan eksklusif ke Negara B
- **Pemulihan dana** — Tingkat pemulihan dana yang tinggi pada pesanan yang direkomendasikan afiliasi

Jika Anda mendeteksi penipuan, **tolak komisi tersebut** dan pertimbangkan untuk mengakhiri keanggotaan program afiliasi tersebut.

### Komunikasi dengan Afiliasi

- **Atur ekspektasi** — Dokumentasikan secara jelas kebijakan persetujuan komisi dalam ketentuan program
- **Jujur** — Jika Anda menolak komisi, pertimbangkan untuk mengirim email ke afiliasi menjelaskan alasannya (gunakan catatan sebagai referensi)
- **Respons terhadap perselisihan** — Jika afiliasi mempertanyakan penolakan, tinjau catatan dan detail pesanan
- **Terbitkan panduan** — Buat halaman "Kebijakan Persetujuan Komisi" di portal afiliasi Anda untuk menghindari kebingungan

## Tips

Jaga semua format markdown, jalur gambar, blok kode, dan istilah teknis.

- Setujui komisi **setelah periode pengembalian Anda berakhir** (biasanya 14-30 hari) untuk menghindari persetujuan pesanan yang kemudian dikembalikan oleh pelanggan
- Gunakan **aksi massal dengan filter** untuk memproses komisi dari afiliasi tepercaya secara efisien sambil meninjau secara manual mitra baru atau berisiko tinggi
- Dokumentasikan alasan penolakan di **kolom catatan** — ini melindungi Anda jika seorang afiliasi memprotes keputusan tersebut dan membantu Anda mengidentifikasi pola
- Waspada terhadap **referensi diri sendiri** — ini adalah pelanggaran umum di mana afiliasi menggunakan tautan mereka sendiri untuk mendapatkan komisi atas pembelian pribadi
- Tetapkan **ambang batas persetujuan minimum** — misalnya, setujui secara otomatis komisi di bawah $10 tetapi tinjau secara manual apa pun di atas $50 untuk menyeimbangkan efisiensi dengan risiko
- Buat **daftar periksa penipuan** — standarkan proses peninjauan Anda dengan daftar tanda bahaya (ketidakcocokan IP, pola pesanan yang mencurigakan, metode pembayaran berisiko tinggi)
- Pantau **tingkat penolakan per afiliasi** — jika satu afiliasi memiliki banyak penolakan, hal itu mungkin menunjukkan penipuan atau kebutuhan akan pelatihan tambahan tentang ketentuan program