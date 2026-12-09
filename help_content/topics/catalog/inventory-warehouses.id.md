---
title: Inventaris & Gudang
---

Sistem gudang memungkinkan Anda mengelola inventaris di berbagai lokasi, mengatur prioritas pemenuhan pesanan, dan memantau tingkat stok secara real-time. Navigasi ke **Produk > Gudang** di bilah samping admin untuk mengelola lokasi gudang Anda.

![Daftar gudang](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Gudang

### Daftar Gudang

Halaman gudang menampilkan semua lokasi inventaris Anda sebagai kartu dengan:

- **Nama dan kode** — Identitas gudang (misalnya, "Gudang Utama", kode "MAIN-WH")
- **Wilayah penjualan** — Penugasan wilayah geografis
- **Lencana status** — Aktif/nonaktif, lokasi ritel
- **Statistik** — Produk yang disimpan, prioritas pemenuhan, persentase buffer stok
- **Lokasi** — Kota dan negara
- **Terakhir diperbarui** — Kapan tingkat stok terakhir diubah

### Membuat gudang

1. Klik **+ Tambah Gudang**
2. Isi **Informasi Dasar**:
   - **Nama** — Label deskriptif (misalnya, "Gudang US East")
   - **Kode** — Identitas unik singkat (misalnya, "US-EAST") — harus unik di semua gudang
   - **Wilayah Penjualan** — Tunjuk ke wilayah geografis untuk rute pemenuhan
   - **Aktif** — Aktifkan untuk disertakan dalam pemenuhan
3. Isi bagian **Alamat** dengan alamat lengkap gudang
4. Konfigurasikan **Pengaturan Pemenuhan**:
   - **Prioritas Pemenuhan** — Angka lebih tinggi = prioritas lebih tinggi untuk pemenuhan pesanan
   - **Persentase Buffer Stok** — Persentase stok yang akan disimpan sebagai buffer keamanan (0–100)
   - **Lokasi Pengiriman** — Secara opsional tautkan ke lokasi pengambilan jika gudang ini mendukung pengambilan oleh pelanggan
5. Konfigurasikan **Tampilan Pelanggan** (opsional):
   - **Nama Tampilan** — Label yang ditampilkan ke pelanggan (misalnya, "Dikirim dari Australia"). Kosongkan untuk menggunakan nama gudang.
   - **Tampilkan di Frontend** — Tampilkan asal gudang ini kepada pelanggan di halaman produk
6. Konfigurasikan **POS / Toko Ritel** (opsional):
   - **Lokasi Ritel** — Centang jika gudang ini juga berfungsi sebagai toko fisik dengan terminal POS
   - **Nama Tampilan POS** — Nama singkat yang ditampilkan di antarmuka POS
   - **Grup Toko** — Tunjuk ke grup toko POS untuk pewarisan pengaturan
7. Tambahkan **Informasi Kontak** jika diperlukan (nama, email, telepon)
8. Klik **Simpan**

### Prioritas Pemenuhan

Ketika pesanan masuk, sistem memilih gudang terbaik berdasarkan:

1. **Nilai prioritas** — Gudang dengan prioritas lebih tinggi lebih diutamakan
2. **Ketersediaan stok** — Harus memiliki stok yang cukup
3. **Kecocokan wilayah** — Gudang di wilayah pelanggan lebih diutamakan

Sebagai contoh, jika Anda memiliki gudang AS (prioritas 100) dan gudang UE (prioritas 60), pesanan dari AS akan dipenuhi dari gudang AS terlebih dahulu.

### Buffer Stok

Buffer stok menyimpan persentase inventaris yang tidak akan dijual secara online. Ini berguna untuk:
- Toko ritel fisik yang membutuhkan stok di lantai
- Stok keamanan untuk mencegah penjualan berlebih
- Inventaris yang dicadangkan untuk pesanan grosir

Buffer 10% pada 100 unit berarti hanya 90 unit yang tersedia untuk pesanan online.

## Item Stok

Item stok mewakili inventaris aktual dari produk tertentu di gudang tertentu.

### Melihat Tingkat Stok

1. Klik **ikon stok** di kartu gudang mana pun untuk melihat item stoknya
2. Atau navigasi ke tab **Inventaris** produk untuk melihat stok di semua gudang

Setiap item stok menampilkan:
- **Nama produk** dan varian (jika berlaku)
- **On hand** — Total inventaris fisik
- **Allocated** — Jumlah yang dicadangkan untuk pesanan yang tertunda
- **Available** — On hand dikurangi allocated (yang dapat dijual)

### Bagaimana pesanan mengubah stok Anda

Spwig menyelaraskan angka-angka ini dengan status setiap pesanan:

| Apa yang terjadi | On hand | Allocated | Available |
|---|---|---|---|
| Pelanggan memesan | Tetap sama | Naik | Turun |
| Anda menandai pesanan sebagai Dikirim atau Diterima | Turun | Turun | Tetap sama |
| Anda membatalkan pesanan sebelum dikirim | Tetap sama | Turun | Naik |
| Anda mengatur pesanan yang dikirim kembali ke Pemrosesan | Naik | Naik | Tetap sama |

Jika Anda membatalkan pesanan setelah pengiriman, barang tidak dikembalikan ke stok.

Tambahkan kembali secara manual saat barang kembali dan dapat dijual lagi.

Saat Anda menghitung stok, hitung juga barang dari pesanan yang belum dikirim. Barang tersebut masih **tersedia**.

### Menambahkan stok

1. Buka **Produk > Item Stok** dan klik **+ Tambah Item Stok**, atau
2. Buka formulir edit produk dan gunakan bagian inline **Item Stok** di bagian bawah
3. Pilih **produk** dan **gudang** (dan opsional **varian** untuk produk variabel)
4. Masukkan kuantitas **tersedia**
5. Atur **ambang batas stok rendah** — ambang batas per item ini memicu peringatan stok rendah
6. Simpan

### Pergerakan Stok

Setiap perubahan inventaris dilacak sebagai **pergerakan stok**:

| Jenis Pergerakan | Deskripsi |
|--------------|-------------|
| **Penerimaan** | Stok baru diterima dari pemasok |
| **Penjualan** | Stok dikurangi untuk pesanan yang telah dipenuhi |
| **Pengembalian** | Stok dikembalikan dari pelanggan |
| **Penyesuaian** | Koreksi manual (selisih hitungan) |
| **Transfer** | Dipindahkan antar gudang |
| **Reservasi** | Ditahan sementara untuk keranjang aktif |
| **Rusak** | Dihapus karena rusak atau hilang |
| **Hitung Ulang** | Dikoreksi agar sesuai dengan hitungan stok fisik |

Pergerakan stok menyediakan jejak audit lengkap dari perubahan inventaris. Di luar tindakan **Sesuaikan level stok**, Spwig juga menawarkan tindakan massal pada daftar Item Stok untuk mentransfer, menghapus, dan menghitung ulang stok di banyak item sekaligus — lihat [Tindakan Stok Massal](/help/stock-bulk-actions).

## Pelacakan Inventaris pada Produk

### Mengaktifkan pelacakan inventaris

Pada bagian **Inventaris** produk:

1. Aktifkan **Lacak Inventaris** untuk mengaktifkan manajemen stok untuk produk ini
2. Atur **Ambang Batas Stok Rendah** — memicu peringatan dasbor saat stok di gudang mana pun turun di bawah level ini
3. Konfigurasikan **Izinkan Pesanan Lanjutan** jika Anda ingin menerima pesanan saat stok habis
4. Opsional, atur **Tindakan Stok Habis** untuk menimpa perilaku situs atau kategori untuk produk spesifik ini

Setelah pelacakan diaktifkan, kelola kuantitas stok aktual menggunakan bagian inline **Item Stok** di bagian bawah formulir produk, atau melalui **Produk > Item Stok**.

### Stok Multi-Gudang

Saat pelacakan inventaris diaktifkan, tab Inventaris menampilkan level stok di semua gudang dalam tabel ringkasan:

- Total tersedia di semua lokasi
- Rincian per gudang
- Kuantitas tersedia setelah reservasi dan alokasi

## Peringatan Stok Rendah

Sistem secara otomatis memantau level stok dan memberi tahu Anda ketika:
- Produk turun di bawah **ambang batas stok rendah**
- Produk mencapai **stok tersedia nol**

Peringatan stok rendah muncul di:
- **Dasbor Toko** di bagian Tindakan yang Diperlukan
- Daftar produk dengan indikator visual

## Tips

- Mulailah dengan satu gudang dan tambahkan lebih banyak seiring pertumbuhan bisnis Anda.
- Atur prioritas pemenuhan berdasarkan kecepatan dan biaya pengiriman ke setiap wilayah.
- Gunakan buffer stok untuk lokasi ritel untuk memastikan ketersediaan stok di lantai toko.
- Tinjau pergerakan stok secara berkala untuk mengidentifikasi penyusutan atau selisih.
- Atur ambang batas stok rendah berdasarkan waktu tunggu pemesanan ulang Anda — jika membutuhkan 2 minggu untuk mengisi ulang stok, atur ambang batas untuk mencakup penjualan 2 minggu.
- Aktifkan pelacakan inventaris sebelum meluncurkan situs untuk menghindari penjualan berlebih.