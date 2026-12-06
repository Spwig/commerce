---
title: Mengubah Pelanggan Menjadi Anggota
---

Seorang pelanggan menjadi anggota dengan salah satu dari lima cara: Anda memberikannya dari daftar Pelanggan, mereka bergabung dengan tier gratis secara mandiri, mereka berlangganan rencana tier berbayar, mereka menerima undangan, atau mereka meminta akses dan Anda menyetujui permintaan tersebut. Panduan ini menjelaskan tiga cara pertama secara rinci dan merangkum yang lainnya, plus bagaimana membaca status keanggotaan.

## Memberikan Keanggotaan Dari Admin

Navigasi ke **Pelanggan > Semua Pelanggan**, pilih satu atau beberapa pelanggan menggunakan kotak centang, pilih **Ubah Menjadi Anggota** dari dropdown **Tindakan**, lalu klik **Lanjutkan**.

![Ubah pelanggan menjadi anggota](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Pada layar konfirmasi, pilih **Tier keanggotaan** yang akan diberikan dan klik **Berikan Keanggotaan**. Beberapa hal yang perlu diketahui:

- **Tier berbayar dapat diberikan sebagai kompensasi.** Memilih tier berbayar di sini memberikannya langsung, tanpa pelanggan melalui proses checkout atau langganan — ini ditandai di pemilih tier sebagai "berikan sebagai kompensasi." Gunakan ini untuk keanggotaan promosi, contoh media, atau tindakan baik.
- **Anggota yang sudah aktif di tier yang dipilih akan dilewati.** Jika Anda memilih pelanggan yang sudah memiliki keanggotaan aktif di tier yang Anda pilih, Spwig tidak mengubah catatan mereka, daripada menyalin atau mengatur ulang — Anda akan melihat ringkasan berapa yang diberikan dan berapa yang dilewati.
- **Pemberian tier yang berbeda memindahkan pelanggan ke tier tersebut.** Jika pelanggan yang dipilih sudah termasuk ke dalam tier yang berbeda, tindakan ini memindahkan mereka ke tier yang baru dipilih.

Setiap pemberian yang dilakukan dengan cara ini dicatat dalam log audit admin, termasuk siapa yang memberikannya dan kapan.

## Keanggotaan Mandiri

Pelanggan mengelola keanggotaan mereka sendiri di **Akun > Keanggotaan Saya** (`/account/membership/`), yang dapat diakses dari dashboard akun mereka setelah mereka masuk.

- **Tier gratis** menampilkan tombol **Gabung Gratis**. Klik tombol ini langsung mengaktifkan keanggotaan — tidak ada langkah persetujuan, tidak ada pembayaran.
- **Tier gratis yang memerlukan persetujuan** menampilkan tombol **Permintaan akses** alih-alih. Setelah menekan tombol tersebut, pelanggan melihat **Permintaan tertunda** hingga Anda memutuskan. Lihat [Menyetujui Permintaan Keanggotaan](membership-requests).
- **Tier berbayar** menampilkan tombol **Langganan**, yang membawa pelanggan ke produk yang terkait dengan rencana langganan tier tersebut. Mereka menyelesaikan langganan biasa; ketika Spwig menandai langganan tersebut sebagai **Aktif** (atau **Coba-cobaan**), keanggotaan diberikan secara otomatis — Anda tidak perlu melakukan apa pun di sisi Anda.
- Jika pelanggan sudah memiliki keanggotaan, halaman tersebut menampilkan tier saat ini dan badge **Rencana Saat Ini** alih-alih tombol bergabung/langganan untuk tier tersebut.
- Anggota yang tier-nya memiliki kuota undangan dan memiliki undangan yang tersisa juga melihat kotak **Undang teman**. Lihat [Mengundang Seseorang ke Tier Keanggotaan](membership-invitations).

## Undangan

Anda juga dapat mengundang seseorang melalui email dari **Keanggotaan > Undangan**. Mereka menerima tautan satu kali pakai (berlaku selama 14 hari) ke halaman terima di **Akun > Keanggotaan Saya**, dan menjadi anggota ketika mereka menerimanya. Lihat [Mengundang Seseorang ke Tier Keanggotaan](membership-invitations).

## Bagaimana Keanggotaan Berbayar Tetap Sinkron Dengan Langganan

Keanggotaan tier berbayar adalah cerminan dari status langganan yang terkait:

- Langganan menjadi **Aktif** atau memasuki **Coba-cobaan** → keanggotaan diberikan (atau diaktifkan kembali) secara otomatis.
- Langganan **Dibatalkan** atau **Kadaluarsa** → keanggotaan berakhir secara otomatis.

Proses penyesuaian ini berjalan setiap kali catatan langganan disimpan, jadi tidak ada langkah terpisah untuk "menyetarakan" keanggotaan — pembatalan langganan menghentikan harga anggota dan akses yang diatur sebagai segera pembatalan berlaku.

## Memahami Status Keanggotaan

Setiap keanggotaan (**Keanggotaan > Anggota**, atau tautan **Anggota** di dashboard) menunjukkan salah satu dari lima status:


| Status | Makna |
|---|---|
| **Gratis** | Tidak ada tingkatan yang diberikan — keadaan bawaan pelanggan |
| **Menunggu** | Dipesan; tidak ada yang saat ini menghasilkan status ini. Pelanggan yang menunggu persetujuan memiliki *permintaan* (lihat **Keanggotaan > Permintaan**), bukan keanggotaan yang menunggu. Mereka menjadi **Aktif** setelah Anda menyetujui |
| **Aktif** | Keanggotaan aktif — pelanggan mendapatkan harga anggota dan lolos ambang batas untuk tingkatannya |
| **Kadaluarsa** | Tanggal kedaluarsa keanggotaan telah lewat, atau langganan yang terkait berakhir |
| **Dibatalkan** | Keanggotaan secara eksplisit dibatalkan |

Hanya keanggotaan **Aktif** (yang belum melewati tanggal kedaluarsanya) yang dihitung dalam harga anggota dan ambang batas — pelanggan dengan status lainnya diperlakukan persis seperti non-anggota.

## Tips

- Gunakan **Ubah Menjadi Anggota** untuk onboarding massal — misalnya, memberikan keanggotaan VIP komersial kepada pelanggan top Anda secara bersamaan dengan memfilter daftar Pelanggan terlebih dahulu, lalu memilih semua hasilnya.
- Keanggotaan berbayar yang dikomersialkan bersifat sama dengan keanggotaan yang berlangganan untuk tujuan harga dan ambang batas — satu-satunya perbedaannya adalah tidak ada langganan yang menggerakkan kedaluarsanya, jadi tetap aktif hingga Anda ubah.
- Arahkan pelanggan ke **Akun > Keanggotaan Saya** dalam email onboarding Anda atau banner situs — satu-satunya tempat mereka dapat melihat status mereka dan bergabung atau berlangganan tanpa menghubungi Anda.
- Jika seorang pelanggan mengatakan harga anggota tidak muncul, periksa statusnya di **Keanggotaan > Anggota** terlebih dahulu — catatan **Kadaluarsa** atau **Dibatalkan** adalah penyebab paling umum.
- Serahkan area ini kepada staf dukungan tanpa membuat mereka menjadi admin penuh — berikan kategori izin **Keanggotaan** di bawah **Peran Staf**.