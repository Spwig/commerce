---
title: Müşteri Hesaplarını Yönetme
---

Müşteri hesapları, satıcıların müşteri bilgilerini, sipariş geçmişini ve tercihlerini takip etmesine olanak tanır. Müşteri hesaplarını yönetmek için yönetim kenar çubuğunda **Müşteriler > Tüm Müşteriler** bölümüne gidin.

![Müşteri Ekle](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Müşteri Hesapları ile Müşteri Profillerini Anlama

**Müşteri Hesapları**, User modelinde saklanan giriş bilgilerini (e-posta/şifre) ifade eder. **Müşteri Profilleri** ise telefon numarası, doğum tarihi, tercihler ve analitik gibi ek müşteri bilgilerini saklar. Her müşteri hesabı, bu genişletilmiş verileri saklayan bir profile karşılık gelir.

Yönetim panelinde müşterileri yönetirken, arka planda User hesaplarına bağlanan Müşteri Profilleri üzerinde çalışırsınız.

## Tüm Müşterileri Görüntüleme

Müşteri listesi, kayıtlı tüm müşterileri temel metriklerle birlikte gösterir:

| Sütun | Açıklama |
|--------|-------------|
| **Kullanıcı** | Müşteri adı ve e-posta adresi |
| **Ortaklık Durumu** | Müşterinin aynı zamanda bir ortaklık ortağı olup olmadığı |
| **Müşteri Değeri** | Müşterinin harcadığı toplam tutar (renk kodlu) |
| **Müşteri Segmenti** | RFM segmenti (Şampiyon, Sadık, Risk Altında vb.) |
| **Toplam Sipariş** | Tamamlanan sipariş sayısı |
| **Son Siparişten Geçen Gün** | Son alışverişin yakınlığı |
| **VIP Müşteri** | Müşteri VIP olarak işaretlendiyse rozet |

### Müşterileri Filtreleme

Listeyi daraltmak için filtre kenar çubuğunu kullanın:

- **Hesap Türü** — Misafir veya Kayıtlı
- **Ortaklık Durumu** — Ortak, Ortak Değil, Ortaklık Beklemede, Aktif, Askıya Alınmış, Reddedildi
- **Panel Düzeni** — Müşterinin tercih ettiği panel düzeni
- **Oluşturulma Tarihi** — Kayıt tarihine göre filtreleme

### Müşterileri Arama

Müşterileri bulmak için arama çubuğunu kullanın:
- Kullanıcı adı
- E-posta adresi
- Ad
- Soyad
- Telefon numarası

### Toplu İşlemler

Bir veya daha fazla müşteri seçin ve toplu işlemleri uygulamak için **İşlem** açılır menüsünü kullanın:

- **Müşteri metriklerini yenile** — Seçilen müşteriler için analitik, LTV ve RFM puanlarını yeniden hesaplar
- **Müşteri verilerini dışa aktar** — Profil, sipariş ve analitik verilerini içeren bir CSV dosyası indirir
- **Ortaklığa Dönüştür** — Seçilen müşteriler için bir ortaklık profili oluşturur (inceleme bekleniyor)
- **Aktivasyon davet e-postası gönder** — Seçilen misafir hesaplarına misafirten kayıtlıya geçiş e-postası gönderir

## Müşteri Detaylarını Görüntüleme

Tam profillerini görüntülemek için bir müşterinin adına tıklayın. Müşteri detay sayfası şunları gösterir:

![Müşteri Detayı](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Müşteri Bilgileri Bölümü

Temel iletişim bilgileri ve hesap durumu:
- **Kullanıcı** — Altta yatan User hesabına bağlantı
- **Telefon** — Müşterinin telefon numarası
- **Doğum Tarihi** — Yaş doğrulaması ve doğum günü promosyonları için

### B2B / Şirket Bilgileri

İşletme müşterileri için şunları kaydedebilirsiniz:
- **Şirket Adı** — İşletme veya şirket adı
- **Vergi No / KDV Numarası** — İşletme vergi veya KDV kayıt numarası
- **İşletme Müşterisi** — Hesabı B2B olarak sınıflandırmak için bunu işaretleyin

Bu alanlar, toptan ve ticari müşterileri perakende müşterilerden ayrı yönetmenize yardımcı olur.

### Panel Tercihleri

Müşterinin hesap panelini nasıl özelleştirdiği:
- **Panel Düzeni** — Izgara, liste veya kompakt görünüm
- **Sipariş Geçmişini Göster** — Sipariş geçmişinin panelde görünip görünmediği
- **İstek Listesini Göster** — İstek listesinin panelde görünip görünmediği
- **Son Ürünleri Göster** — Son görüntülenen ürünlerin görünip görünmediği
- **Önerileri Göster** — Ürün önerilerinin görünip görünmediği

### İletişim Tercihleri

Müşterinin çeşitli iletişim türleri için katılım durumu:
- **Bülten Aboneliği** — Genel bültenlere katıldı
- **Pazarlama E-postaları** — Promosyonel e-postalara katıldı
- **Sipariş Bildirimleri** — Sipariş durumu güncellemelerine katıldı

### Müşteri Analitiği

Müşteri davranışı ve değerine ilişkin salt okunur özetler:
- **Müşteri Analitik Özeti** — RFM puanları, segment, yaşam boyu değer
- **Satın Alma Davranışı Özeti** — Sipariş sıklığı, ortalama sipariş değeri, tercih edilen kategoriler
- **Etkileşim Özeti** — Son giriş, e-posta açılma oranları, site etkinliği

Bu analitik alanlar otomatik olarak hesaplanır ve manuel olarak düzenlenemez. Ayrıntılar için [Müşteri Analitiğini Anlama](customer-analytics.md) bölümüne bakın.

## Müşteri Hesabı Oluşturma

Satıcılar, telefonla gelen siparişler, mağazadan teslimat veya toptan müşterileri önceden kaydetmek için müşteri hesaplarını manuel olarak oluşturabilir.

1. Sağ üstteki **+ Müşteri Profili Ekle** seçeneğine tıklayın
2. Zorunlu ve isteğe bağlı alanları doldurun:

| Alan | Zorunlu | Açıklama |
|-------|----------|-------------|
| **Kullanıcı** | Evet | Mevcut bir Kullanıcı hesabı seçin veya yeni bir tane oluşturun |
| **Telefon** | Hayır | Müşterinin telefon numarası |
| **Doğum Tarihi** | Hayır | Yaş doğrulama ve doğum günü kampanyaları için |
| **Şirket Adı** | Hayır | B2B müşterileri için işletme adı |
| **Vergi Kimlik No / KDV Numarası** | Hayır | İşletme vergi kimlik numarası |
| **İşletme Müşterisi** | Hayır | B2B hesabı olarak işaretlemek için seçin |

### Profil Eklerken Yeni Kullanıcı Oluşturma

Eğer müşterinin henüz bir Kullanıcı hesabı yoksa:
1. Kullanıcı alanının yanındaki **+** simgesine tıklayın
2. Müşterinin **e-posta adresini** girin (bu, kullanıcı adı olarak kullanılır)
3. İsteğe bağlı olarak **ad** ve **soyad** girin
4. İsteğe bağlı olarak bir **şifre** belirleyin
5. Şifre belirlemediyseniz **Şifre sıfırlama e-postası gönder** seçeneğini işaretleyin
6. Kullanıcı hesabını kaydedin
7. Müşteri Profili alanlarını tamamlayın
8. **Kaydet** düğmesine tıklayın

### Karşılama E-postaları

Bir müşteri hesabı oluşturduktan sonra:
- Şifre belirlediyseniz, müşteri bu şifreyle hemen giriş yapabilir
- Şifre belirlemediyseniz, sistem müşterinin kendi şifresini belirleyebilmesi için bir şifre sıfırlama e-postası gönderir
- Karşılama e-postasını **Pazarlama > E-posta Kampanyaları** bölümünden manuel olarak tetikleyebilirsiniz

## Müşteri Bilgilerini Düzenleme

Müşteri detaylarını güncellemek için:
1. **Müşteriler > Tüm Müşteriler** bölümüne gidin
2. Müşterinin adına tıklayın
3. Güncellemek istediğiniz alanları değiştirin
4. **Kaydet** düğmesine tıklayın

### Düzenleyebileceğiniz Alanlar

**İletişim Bilgileri:**
- Ad (Kullanıcı hesabı üzerinden)
- E-posta adresi (Kullanıcı hesabı üzerinden)
- Telefon numarası
- Doğum tarihi

**B2B Bilgileri:**
- Şirket adı
- Vergi Kimlik No / KDV numarası
- İşletme müşterisi işareti

**Tercihler:**
- Panel düzeni ve görünürlük ayarları

### Düzenleyemeyeceğiniz Alanlar

Bu alanlar, müşteri davranışına dayalı olarak otomatik olarak hesaplanır:
- Toplam harcama / Müşteri değeri
- Sipariş sayısı
- Müşteri segmenti (Şampiyon, Sadık, Risk Altında vb.)
- RFM puanları
- Yaşam boyu değer tahminleri
- Son sipariş tarihi
- Analitik özetleri

Bu alanlar hatalı görünüyorsa, alttaki sipariş verilerini kontrol edin veya **Müşteriler > Analitik** → **Metrikleri Yeniden Hesapla** bölümünden manuel bir yeniden hesaplama tetikleyin.

## Müşteri Notları

Destek sorunlarını, VIP taleplerini veya takip görevlerini izlemek için müşteriler hakkında dahili notlar ekleyin.

### Not Ekleme

1. Bir müşterinin profilini açın
2. **Müşteri Notları** bölümüne kaydırın (ayrı bir sekme olabilir)
3. **+ Not Ekle** düğmesine tıklayın
4. Not detaylarını doldurun:

| Alan | Açıklama |
|-------|-------------|
| **Not Türü** | Genel, Destek Sorunu, Şikayet, Övgü, VIP Hizmet, Takip Gerekli, Ödeme Sorunu, Kargo Sorunu |
| **Başlık** | Notun kısa özeti |
| **İçerik** | Detaylı not içeriği |
| **Takip Gerekli** | Eylem gerektiriyorsa işaretleyin |
| **Takip Tarihi** | Takip edilmesi gereken tarih |
| **Tamamlandı** | Takip tamamlandığında işaretleyin |

### Not Türleri

| Tür | Kullanım Alanı |
|------|----------|
| **Genel Not** | Müşteri hakkında herhangi bir genel gözlem |
| **Destek Sorunu** | Bir destek talebi veya sorunun kaydı |
| **Şikayet** | Takip ve çözüm için müşteri şikayeti |
| **Tebrik** | Müşteri hakkında olumlu geri bildirim veya sizin hakkınızdaki geri bildirimleri |
| **VIP Hizmet** | VIP müşteriler için özel işlem talepleri |
| **Takip Gerekli** | Belirli bir tarihe kadar işlem gerektiren görevler |
| **Ödeme Sorunu** | Ödeme sorunları veya anlaşmazlıkları hakkında notlar |
| **Kargo Sorunu** | Kargo sorunları veya özel teslimat talepleri hakkında notlar |

### Not Geçmişini Görüntüleme

Tüm notlar, müşterinin profilinde kronolojik sırayla görünür. Her not şunları gösterir:
- Oluşturulma tarihi ve saati
- Oluşturan (personel adı)
- Not türü rozeti
- Başlık ve içerik
- Uygulanabilirse takip durumu

### Dahili ve Müşteriye Görünür Notlar

Tüm müşteri notları varsayılan olarak **yalnızca dahili**dir — müşteriler bu notları asla görmez. Bunlar yalnızca satıcı ekibi iletişimi içindir.

Müşteriyle iletişim kurmanız gerekiyorsa, **Pazarlama > E-posta Kampanyaları** adresindeki e-posta sistemini kullanın veya ilgili siparişe bir sipariş yorumu ekleyin.

## Misafir Müşteriyi Kayıtlı Müşteriye Dönüştürme

Misafir müşteriler, bir kişi hesap oluşturmadan ödeme işlemini tamamladığında otomatik olarak oluşturulur. Kullanıcı adları, numaranın benzersiz bir kimlik olduğu `guest_10374` kalıbını izler.

Bir misafiri kayıtlı müşteriye dönüştürmek için:

1. **Müşteriler > Tüm Müşteriler** bölümüne gidin
2. Misafiri sipariş e-posta adresiyle arayın
3. Misafir müşteri profiline tıklayın
4. Altta yatan Kullanıcı hesabını düzenlemek için **Kullanıcı** bağlantısına tıklayın
5. **Kullanıcı adını** `guest_10374`'ten müşterinin gerçek e-posta adresine değiştirin
6. **E-posta** alanını buna uygun şekilde değiştirin
7. İsteğe bağlı olarak **ad** ve **soyad** ekleyin
8. Müşterinin bir şifre ayarlayabilmesi için **Şifre sıfırlama e-postası gönder** seçeneğini işaretleyin
9. **Kaydet**'e tıklayın

Müşteri artık e-posta adresiyle giriş yapabilir ve sipariş geçmişinde geçmiş misafir siparişlerini görebilir.

### Neden Misafir Müşterileri Dönüştürmelisiniz?

- Misafir siparişleri müşteri analitiği veya segmentlerine dahil edilmez
- Misafirler siparişlerini takip edemez veya sipariş geçmişine erişemez
- Misafirleri dönüştürmek kayıtlı müşteri sayısını artırır ve analitik doğruluğunu iyileştirir
- Kayıtlı müşteriler tekrar satın alma yapma olasılığı daha yüksektir

## Hesapları Devre Dışı Bırakma ve Silme

### Müşteri Hesabını Devre Dışı Bırakma

Devre dışı bırakma, tüm verileri korurken giriş yapmayı engeller:

1. Müşterinin profilini açın
2. Kullanıcı hesabını düzenlemek için **Kullanıcı** bağlantısına tıklayın
3. **"Aktif"** seçeneğini işaretlemeyin
4. **Kaydet**'e tıklayın

**Ne olur:**
- Müşteri giriş yapamaz
- Sipariş geçmişi korunur
- Müşteri, "Aktif" seçeneğini tekrar işaretleyerek daha sonra yeniden etkinleştirilebilir
- Analitik ve metrikler olduğu gibi kalır

**Devre dışı bırakmayı şunlar için kullanın:**
- Ödeme anlaşmazlıkları nedeniyle hesapları geçici olarak askıya almak
- Kötüye kullanan müşterileri engellemek
- Erişimi durdurmak isteyen ancak verilerini silmek istemeyen müşteriler

### Müşteri Hesabını Silme

Silme, hesabı kaldırır ve sipariş geçmişini yetim bırakabilir:

1. Müşterinin profilini açın
2. En alta kaydırın ve **Sil**'e tıklayın
3. Silmeyi onaylayın

**Ne olur:**
- Müşteri hesabı kalıcı olarak kaldırılır
- Müşteri Profili silinir
- Sipariş geçmişi yetim kalabilir (siparişler var ama bir müşteriye bağlı değil)
- Geri alınamaz

**Silme işlemini şunlar için kullanın:**
- GDPR/CCPA veri silme talepleri (önce verileri dışa aktarın)
- Hiç var olmaması gereken test hesapları
- Yanlışlıkla oluşturulan yinelenen hesaplar

### GDPR Uyumluluğu

Bir GDPR talebine yanıt olarak bir müşteri hesabını silmeden önce:

1. **Müşteriler > Tüm Müşteriler** bölümüne gidin
2. Müşteriyi seçin
3. Tam bir veri dışa aktarımı oluşturmak için **Verileri Dışa Aktar** eylemini kullanın
4. Müşteri talep ettiyse dışa aktarmayı müşteriye gönderin
5. Ardından silme işlemine devam edin

Dışa aktarma şunları içerir: müşteri profili, sipariş geçmişi, adresler, notlar ve analitik verileri.

## İpuçları


- **Yüksek değerli müşterileri belirlemek için filtreleri kullanın** — Şampiyonlar ve VİPLerini bulmak için Müşteri Değerini by'le filtreleyin
- **Müşteri notlarını düzenli olarak inceleyin** — En az haftada bir kez açık takip görevlerini kontrol edin
- **Analizleri elle düzenlemeyin** — Sistemin RFM puanlarını ve segmentlerini otomatik olarak hesalamasını sağlayın
- **Ziyaretçiyi aktif şekilde dönüştürün** — Bir ziyaretçi ikinci satın alım yaptıktan sonra, bir hesap oluşturmak için teklif edin
- **Silmek yerine devre dışı bırakın** — Devre dışı bırakma verileri korur ve gerekirse tersine döndürülebilir
- **Destek görüşmeleri sırasında not ekleyin** — Diğer ekiplerin bağlamı olmasına olanak tanıyarak destek etkileşimlerini belgeleyin
- **Takip tarihlerini ayarlayın** — Hiçbir şeyin kırılmaması için notlarda takip görevleri sistemini kullanın
- **İletişim tercihlerini saygılarken** — Kullanıcılar kampanya e-postalarına opt-out ettiyse asla pazarlama e-postası göndermeyin