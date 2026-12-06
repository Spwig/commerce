---
title: Menyetujui Permintaan Keanggotaan
---

Beberapa tingkatan (tier) paling efektif ketika Anda memilih siapa yang boleh bergabung: program perdagangan untuk bisnis yang terverifikasi, klub pendiri, atau area anggota yang ingin Anda jaga selektif. Tandai sebuah tingkatan sebagai **Memerlukan persetujuan untuk bergabung**, dan pelanggan akan meminta akses alih-alih bergabung langsung. Anda kemudian meninjau setiap permintaan.

## Mengaktifkan Persetujuan untuk Sebuah Tingkatan

![Bagian bergabung dan undangan pada formulir tingkatan](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Buka **Membership > Tiers** dan buka tingkatan tersebut (atau tambahkan yang baru).
2. Di bagian **Joining & invites**, centang **Requires approval to join**.
3. Klik **Save**.

Cara pelanggan bergabung dengan masing-masing jenis tingkatan:

| Pengaturan tingkatan | Apa yang dilihat pelanggan di My Membership |
|---|---|
| Gratis, tanpa persetujuan | **Join Free**, yang langsung menjadikan mereka anggota |
| Gratis, **Requires approval to join** | **Request access**, yang masuk ke antrean Anda |
| Berbayar | **Subscribe**, yang membawa mereka ke checkout langganan |

> **Catatan:** Tingkatan berbayar bergabung melalui langganan, sehingga **Requires approval to join** hanya memengaruhi tingkatan gratis. Tingkatan yang tidak diaktifkan tidak ditampilkan kepada pelanggan.

## Apa yang Dilakukan Pelanggan

Di **Account > My Membership**, pelanggan mengklik **Request access** pada tingkatan tersebut. Tombol tersebut kemudian berubah menjadi lencana **Request pending**, dan mereka tidak dapat mengajukan permintaan kedua untuk tingkatan yang sama selama permintaan pertama masih menunggu. Mereka bukan anggota, dan tidak mendapatkan harga anggota atau akses, sampai Anda menyetujuinya.

## Meninjau Permintaan

![Antrean permintaan](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Buka **Membership > Requests**. Setiap baris menampilkan pelanggan, tingkatan, status (**Pending**, **Approved** atau **Rejected**), kapan diajukan, dan siapa yang meninjunya. Saring berdasarkan **Status** untuk melihat hanya permintaan **Pending**, atau berdasarkan tingkatan jika Anda menjalankan beberapa tingkatan. Anda dapat mencari berdasarkan nama pengguna atau email pelanggan.

1. Centang permintaan yang ingin Anda putuskan.
2. Pilih tindakan dari dropdown **Action**:
   - **Approve selected requests (grants membership)** menjadikan setiap pelanggan sebagai anggota tingkatan tersebut dan mengirim email pemberitahuan kepada mereka.
   - **Reject selected requests** menolak permintaan tersebut dan mengirim email pemberitahuan penolakan kepada pelanggan.
3. Klik **Go**. Pesan akan memberitahu Anda berapa banyak permintaan yang disetujui atau ditolak.

Hanya permintaan **Pending** yang diproses. Jika Anda memilih permintaan yang sudah diputuskan, permintaan tersebut tidak akan diubah, sehingga dua staf yang meninjau secara bersamaan tidak akan memproses dua kali. Kolom **Reviewed by** dan **Reviewed at** mencatat siapa yang memutuskan dan kapan.

> **Catatan:** Anda memerlukan izin untuk mengubah keanggotaan agar dapat menyetujui atau menolak. Jika Anda tidak melihat tindakan tersebut, minta pemilik toko untuk memberikan akses peran Anda di bawah **Staff Roles > Membership** (lihat [Staff Roles](staff-roles)).

## Permintaan yang Berasal dari Undangan

Ketika seorang anggota mengundang teman ke tingkatan yang memerlukan persetujuan (atau ketika **Member invites require approval** dicentang), penerimaan teman tersebut juga masuk ke antrean ini sebagai permintaan yang menunggu. Catatan di atasnya berbunyi "Accepted a member invitation." Setujui dengan cara yang persis sama. Lihat [Mengundang Orang ke Tingkatan Keanggotaan](membership-invitations).

## Tips

- Periksa antrean secara teratur. Pelanggan hanya melihat lencana **Request pending** sampai Anda memutuskan, sehingga waktu respons yang cepat memberikan kesan pertama yang baik. Item **Requests** di grup sidebar **Membership** membawa Anda langsung ke sana.
- Saring daftar ke **Pending** terlebih dahulu, lalu pilih semua dan tinjau sisanya sekilas.
- Menolak tidak memblokir pelanggan secara permanen. Mereka dapat melihat **Request access** lagi setelahnya dan meminta lagi, jadi beri tahu mereka secara terpisah jika ada alasan mengapa mereka tidak boleh bergabung.
- Jika Anda ingin memasukkan orang tertentu tanpa permintaan apa pun, gunakan **Convert to member** di daftar Customers (lihat [Mengonversi Pelanggan Menjadi Anggota](managing-members)), atau kirim [undangan](membership-invitations).

Persetujuan dan penolakan dicatat dalam log audit admin.