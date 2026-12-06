---
title: Ringkasan Keanggotaan
---

Keanggotaan memungkinkan Anda menjalankan klub anggota di atas toko Anda. Buat satu atau lebih **tingkatan** — seperti tingkatan gratis "Keluarga & Teman" atau tingkatan "VIP" berbayar — dan beri pengguna di setiap tingkatan harga yang lebih rendah, akses eksklusif ke produk tertentu, atau keduanya. Berbeda dengan program loyalitas (yang pelanggan peroleh dengan berbelanja), keanggotaan adalah **pemberian**: oleh Anda, melalui pendaftaran mandiri, atau dengan berlangganan rencana berbayar.

![Dashboard keanggotaan](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Di Mana Mencari Keanggotaan

Keanggotaan memiliki kelompok tersendiri di bilah sisi admin, dengan enam area di bawahnya:

| Item bilah sisi | Untuk apa itu |
|---|---|
| **Keanggotaan** (kelompok itu sendiri) | Membuka dashboard — tampilan cepat dari program keanggotaan Anda |
| **Anggota** | Daftar setiap pelanggan yang pernah memiliki keanggotaan, dan status saat ini mereka |
| **Tingkatan** | Membuat dan mengatur tingkatan yang dapat dimiliki pelanggan |
| **Harga Anggota** | Harga per-produk eksplisit untuk tingkatan yang menggunakan daftar harga alih-alih diskon persentase |
| **Pintu Produk** | Aturan per-produk untuk apa yang tidak anggota bisa lihat atau beli |
| **Undangan** | Undang orang ke tingkatan melalui email, dan lihat undangan yang telah dikirim oleh anggota Anda |
| **Permintaan** | Antrian persetujuan untuk pelanggan yang meminta masuk ke tingkatan yang memerlukan persetujuan |
| |

Klik **Keanggotaan** di bilah sisi untuk sampai ke dashboard yang ditunjukkan di atas. Empat kartu stat menunjukkan jumlah anggota total Anda, berapa yang saat ini **Aktif**, berapa yang **Menunggu**, dan berapa tingkatan yang telah Anda aktifkan. Di bawahnya, bagian **Tingkatan** mendaftar setiap tingkatan dengan mode harga dan jumlah anggota, dan **Anggota Terbaru** menunjukkan pemberian terbaru dengan statusnya. Tombol **Buat Tingkatan Baru** dan **Semua Anggota** di bagian atas adalah pintasan menuju dua daftar admin yang paling sering Anda gunakan.

## Bagaimana Tingkatan Dipilih

Seorang pelanggan hanya bisa memiliki satu keanggotaan sekaligus, tetapi tingkatan Anda sendiri saling terpisah — Anda mungkin memiliki tingkatan gratis dan beberapa tingkatan berbayar. Setiap tingkatan memiliki **Peringkat**: jika Anda pernah merancang skenario di mana seorang pelanggan bisa memenuhi syarat untuk lebih dari satu tingkatan, tingkatan dengan peringkat yang lebih tinggi adalah yang Spwig anggap otoritatif. Dalam praktiknya, karena seorang pelanggan memiliki catatan keanggotaan tunggal, peringkat terutama penting untuk perencanaan Anda sendiri — beri tingkatan terbaik, paling eksklusif dengan angka peringkat tertinggi.

Efek keanggotaan pada harga dan visibilitas tidak per mai berdasarkan bendera "apakah seorang anggota" yang disimpan — Spwig selalu memeriksa kembali catatan hidup (statusnya dan tanggal kedaluwarsanya, serta langganan yang terkait untuk tingkatan berbayar) pada saat harga ditampilkan atau pembelian dilakukan. Artinya, langganan yang kedaluwarsa atau keanggotaan yang dibatalkan langsung menghilangkan harga anggota, tanpa sisa yang perlu dibersihkan.

## Empat Hal yang Dikendalikan Program Keanggotaan

1. **Harga** — anggota dapat membayar lebih sedikit dari harga publik. Lihat [Mengatur Tingkatan Keanggotaan](membership-tiers) untuk cara mengkonfigurasi ini per tingkatan, dan [Harga Khusus Anggota](member-pricing) untuk bagaimana diskon sebenarnya dihitung dan dikenakan biaya.
2. **Visibilitas dan akses pembelian** — Anda dapat menyembunyikan harga, mencegah pembelian, atau menyembunyikan produk sepenuhnya dari non-anggota. Lihat [Pintu Khusus Anggota](membership-gates).
3. **Siapa yang menjadi anggota** — Anda memberi dari daftar Pelanggan, pelanggan mendaftar sendiri, Anda atau anggota Anda mengirim undangan, atau pelanggan meminta masuk dan Anda menyetujui. Lihat [Mengubah Pelanggan Menjadi Anggota](managing-members), [Mengundang Seseorang ke Tingkatan Keanggotaan](membership-invitations) dan [Menyetujui Permintaan Keanggotaan](membership-requests).
4. **Keanggotaan berbayar melalui langganan** — sebuah tingkatan dapat dijual sebagai rencana langganan berulang, dengan keanggotaan diberikan dan dicabut secara otomatis saat status langganan berubah.

## Tips

Jaga semua format markdown, jalur gambar, blok kode, dan istilah teknis.

- Mulai dengan satu tier gratis sebelum membangun tier berbayar — ini adalah cara tercepat untuk memastikan pilihan harga dan pembatasan Anda terlihat tepat bagi pelanggan nyata sebelum ada uang yang berpindah tangan.
- Ingin membuat klub selektif?

Centang **Memerlukan persetujuan untuk bergabung** pada sebuah tier dan tinjau pemohon di bawah **Keanggotaan > Permintaan**, atau undang orang secara langsung di bawah **Keanggotaan > Undangan**.
- Menonaktifkan tier (mencentang **Diaktifkan**) dapat dibalikkan dan segera menghentikan tier tersebut dari pemberian diskon atau pembatasan — gunakan ini untuk menjeda tier tanpa menghapus sejarahnya.
- Jika Anda juga menjalankan program poin loyalitas, field **Tier loyalitas terkait** yang opsional pada tier keanggotaan hanyalah referensi silang untuk catatan Anda sendiri; ini tidak menyinkronkan poin atau status secara otomatis.
- Berikan akses ke seluruh area ini kepada anggota staf tertentu melalui **Peran Staf**, di bawah kategori izin **Keanggotaan**, tanpa membuat mereka menjadi admin penuh.