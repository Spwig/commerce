---
title: Mengundang Orang ke Tier Keanggotaan
---

Undangan memungkinkan Anda (atau anggota Anda) membawa orang tertentu ke dalam tier keanggotaan melalui email. Ini adalah cara terbaik untuk membangun lingkaran eksklusif, seperti klub VIP yang hanya bisa diikuti jika seseorang diundang. Penerima akan menerima email dengan tautan pribadi, masuk ke akun mereka, dan menerima undangan.

## Cara Kerja Undangan

![Daftar undangan](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Setiap undangan terikat pada satu **alamat email** dan satu **tier**.
- Email tersebut berisi **tautan sekali pakai** yang **kedaluwarsa setelah 14 hari**.
- Tautan hanya berfungsi untuk akun yang menggunakan **alamat email yang sama** dengan alamat tujuan undangan. Jika seseorang meneruskan email tersebut, penerima tidak dapat mengklaim undangan kecuali mereka masuk dengan alamat email yang diundang.
- Setelah diterima, undangan tidak dapat digunakan lagi.

## Mengirim Undangan dari Admin

![Formulir undangan baru](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Buka **Membership > Invitations** dan klik **Add Membership Invitation**.
2. Masukkan **Email** orang tersebut. **First name** dan **Last name** bersifat opsional, tetapi nama depan membuat email terasa lebih personal.
3. Pilih **Tier** yang diundang.
4. Klik **Save**.

Spwig akan membuat undangan dan langsung mengirim tautan melalui email, dan Anda akan melihat konfirmasi, "Invitation sent to ...". Jika email tidak dapat diproses dalam antrean, Anda akan melihat peringatan sebagai gantinya. Dalam hal itu, periksa pengaturan email Anda sebelum mencoba lagi.

Daftar **Invitations** menampilkan email, tier, sumber (**Admin** atau **Member**), apakah undangan telah diterima, dan kapan kedaluwarsanya. Gunakan filter untuk menemukan undangan yang telah diterima, atau untuk melihat hanya undangan yang dikirim oleh anggota. Buka undangan untuk melihat siapa pengirimnya, kapan diterima, dan tanggal kedaluwarsanya. Detail ini bersifat hanya-baca.

> **Catatan:** Undangan yang dikirim oleh admin dihitung sebagai persetujuan. Bahkan jika tier diatur ke **Requires approval to join**, orang yang diundang akan menjadi anggota segera setelah mereka menerima. Mengundang seseorang ke tier berbayar memberikan akses langsung tanpa langganan, sama seperti comp (lihat [Converting Customers to Members](managing-members)).

## Membiarkan Anggota Mengundang Orang Lain

Anda dapat membiarkan anggota Anda mengundang teman-teman mereka. Buka tier (**Membership > Tiers**) dan, di bagian **Joining & invites**, atur **Member invite quota** ke jumlah undangan yang dapat dimiliki oleh setiap anggota tier tersebut secara bersamaan. Nilai default `0` menonaktifkan undangan anggota untuk tier tersebut.

- Undangan dihitung terhadap kuota anggota hingga undangan tersebut **diterima** atau **kedaluwarsa**. Setelah itu, anggota mendapatkan kembali undangan tersebut dan dapat mengirim undangan lain.
- Anggota hanya dapat mengundang orang ke **tier mereka sendiri**.
- Hanya anggota dengan keanggotaan aktif yang dapat mengirim undangan.

Anggota mengirim undangan dari **Account > My Membership**. Jika mereka masih memiliki sisa undangan, kotak **Invite a friend** akan muncul, memberitahu mereka berapa banyak yang tersisa. Mereka mengetik email teman mereka dan klik **Send invitation**.

### Apakah Undangan Anggota Membutuhkan Persetujuan Anda?

Di bagian **Joining & invites** yang sama, centang **Member invites require approval** jika Anda ingin meninjau teman-teman sebelum mereka masuk. Ketika teman yang diundang menerima, mereka tidak langsung menjadi anggota. Sebaliknya, penerimaan mereka akan muncul di [antrean persetujuan](membership-requests) Anda untuk disetujui atau ditolak. Tanpa pengaturan ini, undangan anggota memberikan keanggotaan segera setelah diterima. Satu-satunya pengecualian adalah tier yang diatur ke **Requires approval to join**, di mana undangan dari sumber anggota juga masuk ke antrean.

## Apa yang Dilihat oleh Penerima Undangan

1.

Mereka membuka tautan di email.

Jika mereka belum masuk, mereka harus masuk ke akun mereka terlebih dahulu (atau membuat akun dengan alamat email yang diundang).
2.

Sebuah halaman akan menampilkan "You're invited" dan menyebutkan nama tier.

Mereka klik **Accept invitation**, atau **Not now** untuk menunda untuk nanti.
3.

Mereka melihat pesan selamat datang, atau 'Keanggotaan Anda sedang menunggu persetujuan' jika undangan perlu disetujui oleh Anda.

Jika tautan telah kedaluwarsa atau sudah digunakan, penerima undangan akan melihat pesan 'Undangan ini tidak lagi valid'. Jika mereka sudah masuk dengan alamat surel yang berbeda, halaman ini meminta mereka untuk masuk dengan alamat yang sesuai dengan undangan yang dikirimkan.

Seorang penerima undangan yang sudah menjadi anggota aktif dari tingkat yang sama (atau yang lebih tinggi) tidak akan diturunkan tingkatannya. Undangan tersebut hanya ditandai sebagai sudah digunakan.

## Tips

- Undangan akan kedaluwarsa setelah 14 hari. Jika seseorang melewatkan undangan mereka, kirimkan yang baru dari **Keanggotaan > Undangan**.
- Minta penerima undangan untuk masuk dengan alamat surel yang sama yang Anda undang. Sebagian besar laporan seperti 'undangan ini tidak berfungsi' berasal dari ketidaksesuaian alamat pada akun mereka.
- Pastikan toko Anda dapat mengirim email sebelum mengundang seseorang (lihat pengaturan akun email Anda). Tanpa ini, undangan admin tidak dapat dikirimkan.
- Kuota anggota yang kecil (seperti 3 undangan) membuat keanggotaan terasa eksklusif dan menjaga komunitas tetap terkelola dengan baik.
- Setiap undangan yang dikirimkan atau diterima dicatat dalam log audit admin.