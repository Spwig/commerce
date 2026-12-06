---
title: Üyelik Taleplerini Onaylama
---

Bazı seviyeler, kimsenin girmesini seçtiğinizde en iyi şekilde çalışır: doğrulanmış şirketler için bir ticaret programı, kurucuların bir club'ı veya seçkin bir üye alanı. Seviyeyi **Katılmaya Onay Gerekir** olarak işaretle, ve müşteriler kendi başlarına katılmak yerine erişim istesin. Daha sonra her talebi inceleyin.

## Bir Seviye İçin Onayın Açılıp Açılmadığını Ayarlama

![Seviye formunun Katılım ve davetler bölümü](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. **Üyelik > Seviyeler**'e gidin ve seviyeyi açın (veya yeni bir tane ekleyin).
2. **Katılım & Davetler** bölümünde, **Katılmaya Onay Gerekir**'i seçin.
3. **Kaydet**'e tıklayın.

Her tür seviye için bir müşterinin nasıl katıldığını gösteren tablo:

| Seviye kurulumu | Kullanıcının "Üyeliklerim" de gördüğü | 
|---|---| 
| Ücretsiz, onay gerekmez | **Ücretsiz Katıl**, bireyin hemen bir üye olması | 
| Ücretsiz, **Katılmaya Onay Gerekir** | **Erişim Talebi**, senin sıranı beklemesine neden olur | 
| Ücretli | **Abone Ol**, abonelik ödeme sayfasına gider |

> **Not:** Ücretli seviyeler abone olma yoluyla katılır, bu yüzden **Katılmaya Onay Gerekir** sadece ücretsiz seviyeleri etkiler. Etkin olmayan seviyeler, müşterilere gösterilmez.

## Müşterilerin Neler Yaptığını Gösterme

**Hesap > Üyeliklerim**'de, müşteri seviye üzerinde **Erişim Talebi**'ni tıklar. Daha sonra buton **Erişim Talebi Bekliyor** etiketi ile değiştirilir ve ilk talep beklerken aynı seviye için ikinci bir talepte bulunamaz. Onaylamadan önce üye olmazlar ve üyelik fiyatlarına veya erişimlerine sahip olmazlar.

## Talepleri İnceleme

![Talep sırası](/static/core/admin/img/help/membership-requests/requests-queue.webp)

**Üyelik > Talepler**'i açın. Her satır, müşteri, seviye, durum (**Bekliyor**, **Onaylandı** veya **Reddedildi**), ne zaman gönderildiği ve kimin incelediğini gösterir. Birden fazla seviye varsa, seviyeye göre filtreleyin. Kullanıcının kullanıcı adı veya e-postasına göre arama yapabilirsiniz.

1. Karar vermek için talepleri seçin.
2. **Eylem** menüsünden bir eylem seçin:
   - **Seçilen talepleri onayla (üyelik ver)**, her müşteriyi seviye üyesi yapar ve bunu bildirir.
   - **Seçilen talepleri reddet** onları reddeder ve müşteriye bir reddetme bildirimi yollar.
3. **Git**'e tıklayın. Kaç talebin onandığını veya reddedildiğini gösteren bir mesaj olur.

Yalnızca **Bekleyen** talemler işlenir. Zaten karar verilmiş bir talemi seçerseniz, değişiklik yapılmaz, bu yüzden iki personel aynı anda inceleme yaparsa, hiçbir şey iki kez işlenmez. **İnceleyen** ve **İnceleme zamanı** sütunları, kimin karar verdiğini ve ne zaman verdiğini kaydeder.

> **Not:** Onaylamak veya reddetmek için üyelikleri değiştirmek için izne ihtiyacınız vardır. Eylemleri görmezseniz, mağaza sahibine **Personel Rolleri > Üyelik** altında rolünüze erişim vermesini isteyin (bkz. [Personel Rolleri](staff-roles)).

## Davetlerden Gelen Talepler

Bir üye, onay gerektiren bir seviyeye bir arkadaşını davet eder (veya **Üye davetleri onay gerektiriyorsa** seçiliyse), o arkadaşı seviyeye girmek için kabul ettiğinde, bu sıraya bir talep olarak girer. Notu "Bir üyenin davetini kabul etti" diye yazar. Aynı şekilde onaylayabilirsin. [Bir Üyelik Seviyesine İnsanlar Davet Etme](membership-invitations) konusuna bakın.

## İpuçları

- Sırayı düzenli olarak kontrol edin. Müşteriler, karar verilene kadar sadece **Erişim Talebi Bekliyor** etiketine sahip olur, bu yüzden hızlı bir dönüş iyi bir ilk izlenimdir. **Üyelik** yan çubuğu grubundaki **Talepler** öğesi doğrudan oraya gidersiniz.
- Listeyi **Bekleyen** olarak filtreleyin, daha sonra tümünü seçin ve kolayca inceleyin.
- Reddetmek, müşteriye kalıcı olarak engel koymaz. Daha sonra **Erişim Talebi**'ni görebilir ve tekrar talep edebilir, bu yüzden nedeni varsa ayrı bir şekilde onları bilgilendirin.
- Herhangi bir talep olmadan özel birini almak istiyorsanız, [Müşterileri Üyeye Dönüştürme](managing-members) konusuna bakarak **Müşteriler listesinde** **Üyeye Dönüştür** kullanın, veya bir [davet](membership-invitations) gönderin.
- Onaylamalar ve reddetmeler, yönetici denetim logunda kaydedilir.

Unutma: Tüm markdown formatlamalarını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.