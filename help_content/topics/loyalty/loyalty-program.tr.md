---
title: Sadakat Programı
---

Sadakat Programı, müşterilere satın alma ve etkileşim karşılığında puan tabanlı bir sistemle ödül vermenizi sağlar. Müşteriler puan kazanır, seviyelerde ilerler ve ödüllerini kullanır. Yönetici kenar çubuğunda **Pazarlama > Sadakat Programı** bölümüne gidin.

![Sadakat paneli](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Sadakat Paneli

Panel, sadakat programınızın kapsamlı bir genel bakışını sunar:

### Temel Metrikler

- **Toplam Üye** — Kayıtlı toplam müşteri sayısı
- **Aktif Üyeler (30g)** — Son 30 günde puan kazanan veya kullanan üyeler
- **Kullanılmamış Puanlar** — Tüm üyelere ait toplam kullanılmamış puan
- **Kullanım Oranı** — Kazanılan puanların kullanılmış yüzdesi
- **Kazanılan Puanlar (30g)** — Son 30 günde kazanılan puanlar
- **Kullanılan Puanlar (30g)** — Son 30 günde kullanılan puanlar
- **Ort. Puan/Üye** — Üye başına ortalama puan bakiyesi
- **Aktif Kurallar** — Şu anda aktif olan kazanım kuralı sayısı

### Hızlı İşlemler

Panelde, programın tüm yönlerini yönetmek için kısayol kartları bulunur:
- **Üyeler** — Sadakat üyelerini görüntüleyin ve yönetin
- **Seviyeler** — Üyelik seviyelerini yapılandırın
- **Ödüller** — Ödül kataloğunu oluşturun
- **Kullanımlar** — Kullanım geçmişini görüntüleyin
- **Kurallar** — Puanların nasıl kazanılacağını yapılandırın
- **Rozetler** — Başarı rozetlerini yönetin
- **Kampanyalar** — Özel sadakat kampanyaları yürütün
- **Segmentler** — Hedefleme için üye segmentleri oluşturun

### Grafikler ve Analitik

- **Üye Kayıt Eğilimi** — Zaman içindeki yeni üye kayıtları
- **Kazanılan ve Kullanılan Puanlar** — Puan akış dengesini izleyin
- **Seviye Dağılımı** — Üyelerin seviyeler arasında nasıl dağıldığını görün

## Programı Yapılandırma

### Adım 1: Seviyeler Oluşturma

Seviyeler, artan faydalarla üyelik düzeylerini tanımlar:

1. **Sadakat > Seviyeler** bölümüne gidin
2. Bronz, Gümüş, Altın, Platin gibi seviyeler oluşturun
3. Her seviye için şunları ayarlayın:
   - **Ad** — Seviye görüntüleme adı
   - **Sıra** — Sıralama sırası (düşük sıra = düşük seviye, örn. Bronz = 1, Gümüş = 2)
   - **Renk** — Üye rozetlerinde görüntülenen görsel vurgu rengi
   - **Min. Kazanılan Puan** — Bu seviye için nitelik kazanmak için ömür boyu kazanılan puan
   - **Min. Harcama** — Bu seviye için nitelik kazanmak için toplam harcama tutarı
   - **Min. Sipariş** — Bu seviye için nitelik kazanmak için sipariş sayısı
   - **Puan Çarpanı** — Bu seviyedeki üyeler için bonus kazanım oranı (örn. 2.0 = 2x puan)

Bir üye, üç eşiğin **herhangi birini** karşıladığında bir seviye için nitelik kazanır. Sadece bir eşik kullanabilir veya üçünü de birleştirebilirsiniz.

### Adım 2: Kazanım Kurallarını Yapılandırma

Kurallar, müşterilerin puanları nasıl kazandığını tanımlar:

1. **Sadakat > Kurallar** bölümüne gidin
2. Dört kural türünden birini kullanarak kurallar oluşturun:

| Kural Türü | Açıklama | Örnek |
|-----------|-------------|---------|
| **Harcama** | Harcanan tutar başına puan | 1 $ başına 1 puan |
| **Ürün** | Satın alınan ürün başına puan | Belirli bir kategorideki ürün başına 50 puan |
| **Eylem** | Belirli bir eylem için puan | Kayıt olmak için 200 puan |
| **Olay** | Takvim olayı için puan | Doğum günü bonus puanları |

3. Ek kural ayarlarını yapılandırın:
   - **Kapsam / Kapsam Filtreleri** — Kuralı belirli ürünler, kategoriler veya müşteri seviyeleriyle sınırlayın
   - **Min. Sipariş Tutarı** — Kuralın uygulanması için minimum sepet değeri
   - **İzin Verilen Seviyeler** — Kuralı belirli üyelik seviyeleriyle sınırlayın
   - **Özel** — Etkinleştirildiğinde, bu kural diğer kurallarla birleştirilemez
   - **Bekleyen Puan Günleri** — Kazanılan puanların kullanılabilir hale gelmeden önceki gün sayısı (iade sürelerini hesaba katmak için faydalıdır)
   - **Puan Son Kullanım Günleri** — Kazanıldıktan sonra puanların sona ermeden önceki gün sayısı (son kullanımı yoksa boş bırakın)
   - **Başlangıç / Bitiş Tarihi** — Kuralı bir tarih aralığıyla sınırlayın

### Adım 3: Ödülleri Yapılandırma

Ödüller, müşterilerin puanlarını kullanabilecekleri şeylerdir:

1. **Sadakat > Ödüller** bölümüne gidin
2. Şu türde ödüller oluşturun:
   - **5 $ İndirim Kuponu** — 500 puan
   - **Ücretsiz Kargo** — 300 puan
   - **%10 İndirim** — 1000 puan

> **Şuan anında indirim kodu ödülüne erişilemiyor.** **Ödül Türü**'nün **İndirim Kodu** olarak ayarlandığı bir ödül — yukarıdaki $5 İndirimli Fatura veya %10 İndirim örnekleri gibi — şu anda indirime uğramıyor.

Üye, net bir hata görüntüsüyle karşılaşıyor ve puanları otomatik olarak bakiyelerine döndürülüyor, bu yüzden hiçbir şey kaybolmuyor, ancak ödül hâlâ kullanılamaz durumda.

Bu, bilinçli bir düzeltmeyi ifade ediyor: indirime önce başarıyı bildirması ve aynı zamanda puanların çıkarılmasına ve hiçbir şey verilmemesine neden oluyordu.

Eğer üyeler bir indirimin "çalışmadığını" söylüyorlarsa, bu budur — yeni bir problem değildir.

İndirimli ödüller, gelecekteki bir sürümde tekrar çalışacaktır.

Bu, **Ücretsiz Kargo**, **Ücretsiz Ürün** veya **Deneyim/Avantaj** ödüllerini etkilemez.

### Adım 4: Badges Oluştur (Opsiyonel)

Badgeler, müşteri başarılarını belirtir:

1. **Loyallik > Badgeler** sayfasına gidin
2. Mihver noktalar için badgeler oluşturun:
   - **İlk Sipariş** — İlk siparişten sonra verilir
   - **Büyük Harcayıcı** — $500'den fazla harcama yaptıktan sonra verilir
   - **Sabit Müşteri** — 10 sipariş yaptıktan sonra verilir

Badgeler, kazanıldıklarında bonus puan ödülleri de içerebilir.

## Üyeleri Yönetme

### Üye Listesi

Şu bilgilerle tüm sadakat üyelerini görüntüleyin:
- Şu anki seviye ve durum
- Puan bakiyesi
- Kayıt tarihi
- Son aktivite

### En Çok Puan Kazananları

Dashboard, en aktif üyelerini bir liderlik tablosuyla gösterir ve bu tabloda sıralama, isim, seviye ve periyod içinde kazanılan puanlar yer alır.

### Son İşlemler

Bir işlem logu, tüm son puan aktivitesini gösterer. İşlem türleri şunları içerir:

| Tür | Anlamı |
|------|---------|
| **Kazan** | Uygun bir satın alma veya kuraldan puan kredilendirilir |
| **Kullan** | Bir ödüv için harcanan puanlar |
| **Bonus** | Bir badgeden, kampanyadan veya manuel ödülle ekstra puanlar |
| **Düzeltme** | Bir personel tarafından yapılan manuel puan düzeltmesi |
| **İptal** | Puanlar (örneğin, sipariş iptali sonrası) |
| **Süresi Doldu** | Süresi dolmuş puanlar |

### Manuel Puan Düzeltmeleri

Herhangi bir üyeye puan ekleyebilir ya da çıkarabilirsiniz:

1. Üye detay sayfasını açın
2. **Puanları Düzenle** butonuna tıklayın
3. Puan miktarını girin (eklemek için pozitif, çıkarmak için negatif)
4. Düzeltme için bir sebep girin
5. **Kaydet** butonuna tıklayın

Düzeltme, bir işlem olarak kaydedilir ve üyenin işlem geçmişinde görünür olur.

## Kampanyalar

Sadakat kampanyaları, özel promosyonlar yapmanıza olanak tanır:
- **Çift puan haftasonları** — Geçici olarak kazanma oranlarını artırır
- **Bonus puan etkinlikleri** — Belirli eylemler için ekstra puan verir
- **Seviye upgrade promosyonları** — Seviye ilerlemesi için threshold'u düşürür

## İpuçları

- İlk olarak basit kazanma kuralları (örneğin, $1 başına 1 puan) ile başlayın ve zamanla genişletin.
- Ödül eşiklerini elde edilebilir kılarak üyelerin aktif kalmasını sağlayın — eğer ödüller elde edilebilir gibi görünmüyorsa, üyeler ilgi kaybedebilir.
- Badgeleri kullanarak deneyimi oyunlaştırmak ve belirli davranışları teşvik etmek için kullanın.
- İndirime oranı izleyin — sağlıklı bir programın %10-30 arası bir indirime oranı olmalıdır.
- Etkinliği artırmak için azalan dönemlerde kampanyalar düzenleyin.
- Programınızın sürdürülebilir olduğundan emin olmak için Puan Kazanılan vs. Kullanılan grafiğini kullanın.