---
title: Konfigurasi Domain & SSL
---

Panduan ini menjelaskan cara menghubungkan domain kustom ke toko Spwig Anda dan menyiapkan sertifikat SSL untuk akses HTTPS yang aman. Anda dapat mengatur domain selama instalasi atau menambahkannya nanti.

> **Siapa yang dapat mengubah ini:** Kontrol Domain & SSL mengelola alamat web toko Anda dan sertifikat keamanannya, jadi hanya akun superuser (pemilik toko) yang dapat mengelolanya. Tidak ada peran staf yang memberi akses, dan staf tidak melihat tab **Domain & SSL** dalam Pengaturan Situs.

## Menambahkan domain setelah instalasi

Jika Anda menginstal Spwig tanpa domain (dengan alamat IP server), Anda dapat menambahkannya kapan saja.

### Langkah 1: Atur DNS

Dengan pendaftar domain atau penyedia layanan DNS Anda:

1. Buat **A record** yang mengarahkan domain (atau subdomain) Anda ke alamat IP server Anda
2. Jika menggunakan subdomain seperti `shop.example.com`, buat A record untuk `shop`
3. Tunggu penyebaran DNS — ini biasanya memakan waktu 5–60 menit

Pastikan catatan DNS berjalan dengan baik:

```bash

dig +short shop.example.com
```

Ini seharusnya mengembalikan alamat IP server Anda.

### Langkah 2: Jalankan skrip konfigurasi domain

SSH ke server Anda dan navigasi ke direktori instalasi Spwig Anda:

```bash

./configure-domain.sh
```

Skrip ini akan:

1. Menanyakan nama domain Anda
2. Memverifikasi DNS mengarah ke server Anda
3. Memperbarui konfigurasi toko
4. Mendapatkan sertifikat SSL gratis dari Let's Encrypt
5. Mengatur server web untuk menggunakan HTTPS
6. Memulai ulang layanan yang relevan

Toko Anda sekarang dapat diakses di `https://yourdomain.com`.

### Langkah 3: Perbarui pengaturan toko

Setelah menambahkan domain, masuklah ke panel admin Anda dan buka **Pengaturan Toko**. Pastikan **URL Toko** sesuai dengan domain baru Anda. Hal ini memastikan email, faktur, dan tautan menggunakan alamat yang benar.

## Sertifikat SSL

### SSL otomatis (Let's Encrypt)

Dalam mode **statis**, instalasi secara otomatis mendapatkan sertifikat SSL gratis dari Let's Encrypt. Sertifikat ini:

- Diketahui oleh semua browser utama
- Berlaku selama 90 hari
- Diperbarui secara otomatis — pengecekan pembaruan berjalan setiap hari, dan sertifikat diperbarui ketika tersisa kurang dari 30 hari
- Menutup domain Anda yang tepat (misalnya `shop.example.com`)

Anda tidak perlu mengelola pembaruan secara manual.

### Sertifikat sendiri dicetak

Dalam beberapa situasi, Spwig menggunakan sertifikat sendiri dicetak alih-alih:

- **Instalasi mode lokal** (pengembangan/pengujian)
- Ketika Let's Encrypt tidak dapat mencapai server Anda (api firewall yang memblokir port 80, DNS belum tersebar)
- Ketika tidak ada domain yang dikonfigurasi (akses hanya dengan IP)

Sertifikat sendiri dicetak mengenkripsi lalu lintas tetapi tidak dipercaya oleh browser — pengunjung akan melihat peringatan keamanan. Hal ini dapat diterima untuk pengujian tetapi tidak boleh digunakan dalam produksi.

### Mode samping SSL

Dalam **mode samping**, server web Anda yang sudah ada (Apache, Nginx, Caddy, dll.) menangani pengakhiran SSL. Spwig berjalan pada port HTTP di belakang proxy Anda. Konfigurasikan SSL pada server web utama Anda seperti biasanya.

Installer menghasilkan blok konfigurasi proxy yang dapat Anda tambahkan ke server web Anda. Untuk Nginx, itu mirip dengan:

```nginx

location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Mengganti domain Anda

Untuk beralih ke domain yang berbeda:

1. Atur DNS untuk domain baru (A record yang mengarah ke server Anda)
2. Jalankan kembali `./configure-domain.sh` dengan domain baru
3. Skrip ini memperbarui semua konfigurasi, mendapatkan sertifikat baru, dan memulai ulang layanan
4. Perbarui **Pengaturan Toko** di panel admin dengan URL baru

Domain lama Anda akan berhenti bekerja setelah konfigurasi diperbarui.

## Pemecahan Masalah

### "Validasi DNS gagal"

Skrip configure-domain memeriksa apakah domain Anda mengarah ke server Anda sebelum memesan sertifikat. Jika pemeriksaan ini gagal:


- Pastikan A record benar dengan `dig +short yourdomain.com`
- Tunggu beberapa menit lagi untuk penyebaran DNS
- Pastikan Anda mengatur domain atau subdomain yang tepat (bukan wildcard)

### "Batasan rate Let's Encrypt telah tercapai"

Let's Encrypt membatasi permintaan sertifikat menjadi 5 per domain per minggu. Jika Anda mencapai batasan ini:

- Tunggu 7 hari sebelum mencoba kembali
- Gunakan subdomain berbeda di antara waktu tersebut
- Toko tetap dapat diakses melalui HTTP atau dengan sertifikat sendiri sementara Anda menunggu

### "Port 80 tidak dapat diakses"

Let's Encrypt harus terhubung ke server Anda pada port 80 untuk memverifikasi kepemilikan domain. Pastikan:

- Firewall Anda mengizinkan TCP masuk pada port 80
- Tidak ada aplikasi lain yang memblokir port 80
- Kelompok keamanan atau firewall jaringan penyedia layanan cloud Anda mengizinkan port 80

### Gagal memperbarui sertifikat

Jika pembaruan otomatis gagal, sertifikat akan kedaluwarsa setelah 90 hari. Untuk memperbarui secara manual:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Periksa log pembaruan untuk detailnya jika ini gagal. Penyebab paling umum adalah port 80 yang diblokir oleh perubahan firewall setelah pemasangan awal.