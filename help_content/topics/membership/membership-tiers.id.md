---
title: Mengatur Tingkatan Keanggotaan
---

Tingkatan adalah komponen dasar dari program keanggotaan Anda. Tingkatan ini menentukan apa yang dibayar oleh anggota pada tingkatan tersebut, apakah bergabung memerlukan biaya, apakah pelanggan bergabung secara instan atau memerlukan persetujuan Anda, dan berapa banyak undangan yang dapat diberikan oleh seorang anggota. Panduan ini membahas setiap kolom pada formulir tingkatan.

Buka **Membership > Tiers** dan klik **Add Membership Tier** (atau **New Tier** dari dasbor).

![Membership tier form](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Detail Dasar

| Kolom | Deskripsi |
|---|---|
| **Name** | Nama tingkatan, ditampilkan kepada pelanggan (mis. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | Pengenal yang ramah URL, terisi otomatis dari nama |
| **Description** | Catatan opsional yang ditampilkan kepada pelanggan di halaman My Membership |
| **Rank** | Angka yang lebih tinggi memiliki prioritas — lihat [Membership Overview](membership-overview) untuk mengapa ini penting |
| **Icon** | Kelas ikon Font Awesome (mis. `fa-crown`) yang digunakan pada lencana tingkatan |
| **Color** | Warna heksadesimal (mis. `#C9A227`) yang digunakan untuk lencana tingkatan |
| **Enabled** | Hapus centang untuk menjeda tingkatan — anggota tetap mempertahankan status mereka, tetapi tidak ada yang dapat bergabung baru dan diskonnya berhenti ditawarkan |

## Harga

Kolom **Pricing mode** menentukan bagaimana (dan apakah) tingkatan ini mendapatkan harga yang lebih baik daripada yang lain:

| Mode | Fungsinya |
|---|---|
| **No member pricing** | Tingkatan ini ada murni untuk akses terbatas — tidak ada perubahan harga |
| **Percentage off regular price** | Setiap produk yang memenuhi syarat didiskontokan sebesar **Discount percentage** yang Anda atur (0–100) |
| **Per-product price list** | Anda mengatur harga eksplisit untuk setiap produk secara individual, di bawah **Membership > Member Prices** |

Jika Anda memilih **Percentage off regular price**, isi **Discount percentage** — misalnya, `15` untuk diskon 15%. Jika Anda memilih **Per-product price list**, kolom persentase diskon diabaikan; sebaliknya, buka [Members-Only Pricing](member-pricing) untuk mengatur harga per produk.

Sebuah tingkatan mengontrol **harga** dan siapa yang memenuhi syarat — ia tidak memiliki pengaturan visibilitas sendiri. Apakah non-anggota dapat melihat atau membeli produk diatur secara terpisah, per produk (atau seluruh toko) di bawah **Membership > Product Gates**, dan dapat secara opsional memerlukan tingkatan tertentu — lihat [Members-Only Gates](membership-gates).

## Keanggotaan Berbayar

Centang **Paid membership** untuk menjual tingkatan ini sebagai langganan berulang alih-alih memberikannya secara gratis. Setelah dicentang, pilih **Subscription plan** dari menu dropdown — ini adalah mesin rencana langganan yang sama yang digunakan di tempat lain di Spwig (lihat [Subscription Plans](subscription-plans)). Pelanggan bergabung dengan tingkatan berbayar dengan berlangganan rencana tersebut; Spwig kemudian memberikan dan mencabut keanggotaan secara otomatis seiring perubahan status langganan — Anda tidak perlu melakukan apa pun lagi untuk menjaga sinkronisasi. Lihat [Converting Customers to Members](managing-members) untuk mengetahui persis bagaimana cara kerjanya, dan bagaimana cara tetap memberikan tingkatan berbayar secara manual kepada pelanggan.

Biarkan **Paid membership** tidak dicentang untuk tingkatan gratis — pelanggan dapat bergabung sendiri dengan satu klik.

## Bergabung & Undangan

Bagian ini mengontrol bagaimana pelanggan masuk ke dalam tingkatan.

| Kolom | Deskripsi |
|---|---|
| **Requires approval to join** | Pelanggan tidak dapat bergabung langsung dengan tingkatan gratis. Mereka klik **Request access** dan Anda menyetujui atau menolak mereka di bawah **Membership > Requests**. Biarkan tidak dicentang untuk memungkinkan pelanggan bergabung dengan tingkatan gratis secara instan. Ini tidak berpengaruh pada tingkatan berbayar, yang bergabung melalui langganan. |
| **Member invite quota** | Berapa banyak undangan yang dapat dimiliki oleh setiap anggota dari tingkatan ini secara bersamaan. `0` (default) berarti anggota tidak dapat mengundang siapa pun. |
| **Member invites require approval** | Ketika dicentang, teman yang menerima undangan anggota akan masuk ke antrean persetujuan Anda alih-alih menjadi anggota secara langsung. |

Lihat [Approving Membership Requests](membership-requests) dan [Inviting People to a Membership Tier](membership-invitations) untuk alur kerja lengkapnya.

## Tautan dan Meta

Bagian **Tautan** yang terlipat menyimpan **Tingkat loyalitas terkait** — referensi silang ke tingkat dalam program poin loyalitas Anda, hanya untuk pencatatan internal Anda sendiri; tidak disinkronkan secara otomatis.

Bagian **Meta** yang terlipat menampilkan UUID referensi internal tingkat dan stempel waktu, yang biasanya tidak perlu Anda ubah.

## Tips

- Berikan interval penagihan pada rencana langganan tingkat berbayar yang sesuai dengan cara Anda sebenarnya ingin mempertahankan anggota — bulanan adalah yang paling mudah untuk dimulai dan paling mudah dibatalkan jika harga perlu disesuaikan.
- Tingkat dengan **Mode harga** diatur ke **Tanpa harga anggota** tetap berguna dengan sendirinya — gunakan untuk tingkat akses murni, seperti "Akses Awal", yang dikendalikan melalui Gerbang Produk (Product Gates) alih-alih melalui harga.
- Pilih angka peringkat dengan jarak (10, 20, 30) alih-alih angka berurutan, sehingga Anda dapat menyisipkan tingkat baru di antara dua tingkat yang sudah ada nanti tanpa harus menomori ulang semuanya.
- Mengubah mode harga atau persentase diskon suatu tingkat berlaku segera untuk setiap anggota yang sudah ada pada tingkat tersebut — tidak perlu menyimpan ulang keanggotaan individu.
- Anggota yang sudah ada pada tingkat yang dinonaktifkan tetap mempertahankan status keanggotaan mereka, tetapi [Harga Khusus Anggota](member-pricing) dan [Gerbang Khusus Anggota](membership-gates) keduanya berhenti memperlakukan mereka sebagai memenuhi syarat — nonaktifkan tingkat hanya ketika Anda siap untuk konsekuensi tersebut.