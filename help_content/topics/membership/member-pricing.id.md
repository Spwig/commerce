---
title: Harga Khusus Anggota
---

Harga khusus anggota berarti anggota yang telah masuk ke akun dengan tier yang memenuhi syarat akan melihat — dan membayar — harga yang lebih rendah daripada orang lain untuk produk yang memenuhi syarat. Cara harga yang lebih rendah tersebut dihitung bergantung pada **Mode Penetapan Harga** tier, yang diatur pada [tier keanggotaan](membership-tiers) itu sendiri.

## Dua Mode Penetapan Harga

**Persentase dari harga reguler** — diatur sekali pada tier (misalnya `15` untuk diskon 15%) dan diterapkan secara otomatis pada harga reguler setiap produk yang memenuhi syarat. Ini adalah opsi paling sederhana: tidak diperlukan pengaturan per produk.

**Daftar harga per produk** — Anda mengatur harga anggota yang eksplisit untuk setiap produk (atau bahkan setiap varian) secara individual, di bawah **Keanggotaan > Harga Anggota**. Gunakan ini ketika persentase tetap tidak sesuai — misalnya, harga grosir/niaga yang bervariasi berdasarkan margin produk, bukan berdasarkan satu tingkat diskon.

## Mengatur Daftar Harga

Jika mode penetapan harga tier adalah **Daftar harga per produk**, navigasikan ke **Keanggotaan > Harga Anggota** dan tambahkan baris untuk setiap produk yang ingin Anda tetapkan harganya untuk tier tersebut:

| Bidang | Deskripsi |
|---|---|
| **Tier** | Tier mana harga ini berlaku |
| **Produk** | Produk yang ditetapkan harganya |
| **Varian** | Kosongkan untuk menetapkan harga seluruh produk; atur untuk menetapkan harga satu varian tertentu |
| **Harga anggota** | Harga yang dibayar oleh anggota tier ini |
| **Aktif** | Hapus centang untuk menonaktifkan baris ini tanpa menghapusnya |

Sebuah produk dapat memiliki maksimal satu baris daftar harga per tier (ditambah, secara opsional, baris tambahan untuk varian tertentu) — Spwig mencegah duplikasi untuk kombinasi tier/produk/varian yang sama. **Harga anggota** harus dimasukkan dalam mata uang dasar toko Anda (diatur di Pengaturan Situs); Spwig akan mengonversinya secara otomatis ketika anggota berbelanja dalam mata uang yang berbeda.

Jika tier daftar harga tidak memiliki baris untuk suatu produk, produk tersebut secara sederhana tidak didiskon untuk tier tersebut — tidak ada diskon cadangan.

## Aturan yang Melindungi Margin dan Penjualan Anda

Terlepas dari mode penetapan harga yang digunakan oleh tier, anggota hanya akan dikenakan **harga terendah antara harga promo reguler dan harga anggota** — diskon anggota tidak pernah ditumpuk di atas promo yang sedang berlangsung, dan anggota tidak pernah dirugikan dibandingkan non-anggota. Secara konkret:

- Jika produk tidak sedang dalam promo, anggota melihat dan membayar harga diskon mereka.
- Jika produk sedang dalam promo yang lebih dalam daripada diskon anggota, anggota secara sederhana mendapatkan harga promo — sama seperti orang lain.
- Jika promo produk lebih dangkal daripada diskon anggota, anggota tetap mendapatkan harga anggota mereka.

Perbandingan ini — dan harga yang sebenarnya dikenakan kepada anggota saat checkout — diselesaikan dengan cara yang sama di mana pun ditampilkan: halaman produk, keranjang, checkout, dan konfirmasi pesanan selalu konsisten.

## Produk Mana yang Mendapatkan Harga Anggota

Harga anggota berlaku untuk produk **Sederhana**, **Variabel**, dan **Digital**. Hal ini **tidak** berlaku untuk Bundel Produk, Kartu Hadiah, Produk yang Dapat Dikustomisasi, Produk yang Dapat Dikonfigurasi, atau Produk Pemesanan — jenis produk tersebut dikenakan biaya melalui jalur penetapan harga mereka sendiri yang saat ini tidak mendukung diskon anggota. Jika Anda membutuhkan manfaat khusus anggota untuk salah satu jenis produk tersebut, pertimbangkan untuk membatasi aksesnya (lihat [Gerbang Khusus Anggota](membership-gates)) daripada mengandalkan harga diskon.

## Contoh: Tier Niaga dengan Penetapan Harga Daftar Harga

**Skenario:** Tier "Niaga" Anda mendapatkan harga grosir yang bervariasi per produk, bukan persentase tetap.

1. Pada tier Niaga, atur **Mode Penetapan Harga** ke **Daftar harga per produk**.
2. Buka **Keanggotaan > Harga Anggota** dan tambahkan baris: Tier = `Trade`, Produk = `Ceramic Planter — Large`, Harga anggota = `18.00`.
3. Ulangi untuk setiap produk yang ingin Anda jual secara grosir. Produk yang tidak Anda tambahkan barisnya akan mempertahankan harga reguler mereka untuk anggota Niaga.

## Contoh: Tier VIP dengan Diskon Tetap

**Skenario:** Tier "VIP" Anda mendapatkan diskon 15% untuk semua produk, tanpa pengaturan per produk.

1.

Pada tier VIP, atur **Mode Penetapan Harga** ke **Persentase dari harga reguler**.
2.

Atur **Persentase Diskon** ke `15`.
3.

Setiap produk sederhana, variabel, dan digital di katalog Anda sekarang mendapat diskon 15% untuk anggota VIP, kecuali jika ada promo langsung yang sudah menawarkan diskon lebih besar.

## Tips

- Gunakan daftar harga untuk set produk kecil dan terkurasi yang Anda kelola secara aktif (seperti katalog grosir); gunakan persentase untuk keuntungan luas di seluruh toko yang mudah dipahami.
- Harga anggota untuk varian memungkinkan Anda menetapkan harga, misalnya, ukuran kecil berbeda dari ukuran besar — setel baris tingkat produk sebagai cadangan dan tambahkan baris varian hanya di mana harga benar-benar berbeda.
- Ingat bahwa harga anggota dan promo langsung tidak dapat digabungkan — jika Anda tidak melihat diskon anggota yang diharapkan, periksa apakah harga promo aktif sudah lebih rendah.
- Uji harga anggota dengan masuk (atau menyamar sebagai) anggota sungguhan dan melihat halaman produk — ini adalah cara tercepat untuk memastikan baris daftar harga terhubung dengan benar.
- Produk bundel, kartu hadiah, dapat dikustomisasi, dapat dikonfigurasi, dan pemesanan tidak akan menampilkan harga anggota — jangan habiskan waktu untuk memecahkan masalah entri daftar harga pada salah satu dari produk ini; tambahkan Gerbang Khusus Anggota jika Anda ingin membatasi siapa yang dapat membelinya.