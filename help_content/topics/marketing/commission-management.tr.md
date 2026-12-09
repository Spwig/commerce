---
title: Komisyon Yönetimi
---

Komisyon yönetimi, yalnızca meşru satışların kredi olarak eklenmesini sağlamak için ortak kazançlarının incelenmesi ve onaylanması sürecidir. Bu kılavuz, bekleyen komisyonları nasıl inceleyeceğinizi, geçerli olanları nasıl onaylayacağınızı, sahte veya iade edilen siparişleri nasıl reddedeceğinizi ve toplu işlemler kullanarak komisyonları verimli bir şekilde nasıl yöneteceğinizi gösterir.

## Komisyon Paneli

Komisyon yönetim paneline erişmek için **Pazarlama > Komisyonlar** bölümüne gidin.

Panel, tüm ortaklık programlarındaki komisyon faaliyetlerinin genel bir görünümünü sunar:

| İstatistik | Açıklama |
|-----------|-------------|
| **Bekleyen Komisyonlar** | İncelemenizi bekleyen komisyon sayısı |
| **Onaylanan Komisyonlar** | Onaylanmış ve ödeme için hazır komisyonlar |
| **Ödenen Komisyonlar** | Ortaklara ödenmiş komisyonlar |
| **Reddedilen Komisyonlar** | Dolandırıcılık, iade veya politika ihlalleri nedeniyle reddedilen komisyonlar |
| **Bekleyen Ödeme Tutarı** | Onaylanmış ancak henüz ödenmemiş komisyonların toplam değeri |

Bu istatistikler, inceleme iş yükünüzü takip etmenize ve ortaklık programınızın mali etkisini izlemenize yardımcı olur.

![Komisyon Paneli](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Komisyonları Görüntüleme

Komisyon listesi, tüm komisyon kayıtlarını kronolojik sırayla görüntüler.

### Liste Sütunları

| Sütun | Açıklama |
|--------|-------------|
| **Ortak** | Ortak adı ve benzersiz kodu |
| **Program** | Bu komisyonu üreten ortaklık programı |
| **Sipariş** | Sipariş numarası (tam sipariş detaylarını görüntülemek için tıklayın) |
| **Tutar** | Mağazanızın para birimi cinsinden komisyon değeri |
| **Durum** | Beklemede, Onaylandı, Reddedildi veya Ödendi |
| **Oluşturulma** | Komisyonun oluşturulma zamanı |

### Komisyonları Filtreleme

Komisyonları daraltmak için filtre kenar çubuğunu kullanın:

- **Duruma Göre** — Yalnızca beklemede, onaylanmış, reddedilmiş veya ödenmiş komisyonları göster
- **Müşterinin kendi tıklamasına göre** — Siparişi veren müşterinin kayıtlı tıklaması olan veya olmayan komisyonları göster
- **Ortaka Göre** — Belirli bir ortağa ait komisyonları görüntüle
- **Programa Göre** — Belirli bir ortaklık programından gelen komisyonları gör
- **Tarih Aralığına Göre** — Oluşturulma tarihine göre filtrele

### Komisyonlarda Arama

Belirli komisyonları bulmak için arama çubuğunu kullanın:

- Belirli bir satışa ait komisyonu bulmak için bir **sipariş numarası** girin
- Tek bir ortağa ait tüm komisyonları görmek için bir **ortak kodu** girin

## Komisyon Detayları

Listedeki herhangi bir komisyona tıklayarak tüm detaylarını görüntüleyin.

### Detay Alanları

Detay görünümü şunları gösterir:

- **Sipariş Bilgileri** — Ürünler, kargo adresi, ödeme durumu ve müşteri detayları dahil olmak üzere tam siparişi yeni bir sekmede görüntülemek için sipariş numarasına tıklayın
- **Ortak Bilgileri** — Ortak adı, kodu, ödeme e-postası ve program üyelik durumu
- **Program Detayları** — Program adı, komisyon türü (yüzde veya sabit) ve komisyon oranı
- **Zaman Damgaları** — Oluşturulma tarihi, onaylanma/red tarihleri ve ödeme tarihi
- **Notlar Bölümü** — Yalnızca satıcılara görünen dahili notlar (aşağıda açıklanmıştır)

Bu bilgiler, komisyonu onaylamadan önce meşruiyetini doğrulamanıza yardımcı olur.

## Komisyonları Onaylama

Bir komisyonu onaylamak, komisyonun geçerli olduğunu onaylar ve onu ortağın kullanılabilir bakiyesine ekleyerek ödeme için uygun hale getirir.

### Ne Zaman Onaylamalı

Aşağıdaki durumlarda komisyonları onaylayın:

- **Sipariş başarıyla yerine getirildi** — Ürün kargolandı veya dijital ürünler teslim edildi
- **İade veya iade yok** — Müşteri iade talep etmedi (yerine getirilmeden sonra 14-30 gün beklemeyi düşünün)
- **Kalite standartları karşılandı** — Satış, programınızın koşullarını karşılıyor (ör. kendi kendine yönlendirme değil, müşteri gerçek bir ödeme yöntemi kullandı)
- **Dolandırıcılık tespit edilmedi** — Sipariş, dolandırıcılık taramasından geçiyor (IP, fatura/kargo adresi uyumsuzluğu, alışılmadık sipariş kalıpları kontrol edin)

### Nasıl Onaylanır

**Tekil Komisyon Onayı:**

1.

**Pazarlama > Komisyonlar** bölümüne gidin
2.

Onaylamak istediğiniz komisyona tıklayın
3.

Detay sayfasının üstündeki **Onayla** düğmesine tıklayın
4.

İsteğe bağlı olarak bir not ekleyin (ör. "Başarılı teslimat sonrası onaylandı")
5.

Durum **Onaylandı** olarak değişir ve komisyon, ortağın bakiyesine eklenir

**Toplu Onaylama:**

1. **Pazarlama > Komisyonlar** bölümüne gidin
2. Onaylamak istediğiniz komisyonların yanındaki kutuları işaretleyin
3. **İşlemler** açılır menüsünden **Seçilenleri Onayla** seçeneğini seçin
4. **Git** düğmesine tıklayın
5. Seçilen tüm komisyonlar **Onaylandı** durumuna geçer

Onaylanan komisyonlar, ortağın panelinde kullanılabilir bakiye olarak görünür ve bir sonraki ödeme partisine dahil edilebilir.

## Komisyonları Reddetme

Bir komisyonu reddetmek, onu ortağın bakiyesinden çıkarır ve ödeme için uygun olmadığını belirtir.

### Ne Zaman Reddetmeli

Aşağıdaki durumlarda komisyonları reddedin:

- **Dolandırıcı sipariş** — Sipariş dolandırıcılık belirtileri gösteriyor (çalınmış ödeme yöntemi, IP uyuşmazlığı, ortağın kendi bağlantısını kullanması)
- **Müşteri ürünü iade etti** — Müşteri ürünleri tam iade için geri gönderdi
- **Kalite sorunları** — Satış, program koşullarını karşılamıyor (ör. ortağın reklam yönergelerini ihlal etmesi)
- **Koşul ihlali** — Ortağın yasaklanmış tanıtım yöntemleri kullandığı (spam, marka tescilli arama, çerez doldurma)
- **Sipariş iptal edildi** — Müşteri, siparişin işlenmesinden önce iptal etti

### Nasıl Reddedilir

**Tekil Komisyon Reddi:**

1. **Pazarlama > Komisyonlar** bölümüne gidin
2. Reddetmek istediğiniz komisyonun üzerine tıklayın
3. Detay sayfasının üst kısmındaki **Reddet** düğmesine tıklayın
4. Nedeni açıklayan bir **not ekleyin** (itiraz çözümünde son derece önerilir)
5. Durum **Reddedildi** olarak değişir

**Toplu Reddetme:**

1. **Pazarlama > Komisyonlar** bölümüne gidin
2. Reddetmek istediğiniz komisyonların yanındaki kutuları işaretleyin
3. **İşlemler** açılır menüsünden **Seçilenleri Reddet** seçeneğini seçin
4. **Git** düğmesine tıklayın
5. Seçilen tüm komisyonlar **Reddedildi** durumuna geçer

Reddedilen komisyonlar ortağın bakiyesinden çıkarılır ve ödenemez. Kayıt tutma amacıyla komisyon geçmişinde görünür kalmaya devam ederler.

### Müşterinin Kendi Tıklaması Olmayan Komisyonlar

1.9.1 sürümünden önce Spwig, bağlantılarını hiç kullanmamış bir müşterinin siparişi için bir ortağa kredi verebilirdi. Bu komisyonları bulmak için:

1. **Pazarlama > Komisyonlar** bölümünü açın
2. **Durum: Beklemede** ve **Müşterinin kendi tıklaması: Kaydedilmedi** olarak filtreleyin
3. Emin değilseniz, 1.9.1 sürümünden önceki gerçek yönlendirmelerin de kaydedilmiş bir tıklaması olmadığı için siparişleri ortağınızla kontrol edin
4. Ortağın hak etmediği komisyonları reddedin

Zaten onayladığınız veya ödediğiniz komisyonlar güncelleme tarafından değiştirilmez.

## Toplu İşlemler

Toplu işlemler, büyük partileri işlerken zaman tasarrufu sağlamak için birden fazla komisyonu aynı anda onaylamanıza veya reddetmenize olanak tanır.

### Toplu İşlemleri Kullanma

1. **Pazarlama > Komisyonlar** bölümüne gidin
2. Listeyi, işlemek istediğiniz komisyonları gösterecek şekilde filtreleyin (ör. **Beklemede** durumuna göre filtreleyin)
3. Her komisyonun yanındaki kutuyu işaretleyin veya geçerli sayfadaki tümünü seçmek için başlık kutusuna tıklayın
4. **İşlemler** açılır menüsünden bir işlem seçin:
   - **Seçilenleri Onayla** — Seçilen tüm komisyonları onaylı olarak işaretleyin
   - **Seçilenleri Reddet** — Seçilen tüm komisyonları reddedilmiş olarak işaretleyin
5. **Git** düğmesine tıklayın
6. Kaç komisyonun güncellendiğini gösteren onay mesajını inceleyin

### Verimli Toplu İşleme

- **Programa göre filtrele** — Güvenilir, yüksek performanslı bir ortağın tüm komisyonlarını bir seferde onaylayın
- **Tarih aralığına göre filtrele** — 14 günden eski komisyonları (iade pencerenizin ötesinde) işleyin
- **Yüksek değerli olanları ayrı inceleyin** — Küçük komisyonlar için toplu işlemleri kullanın, büyük olanları manuel olarak inceleyin

## Komisyon Notları

Notlar alanı, kararlarınızı belgelemenize ve ekibinizle iletişim kurmanıza olanak tanır.

### Not Ekleme

Notlar şu durumlarda eklenebilir:

- **Onaylama sırasında** — Komisyonun üzerine tıklayın, Notlar alanına bir not ekleyin, ardından **Onayla** düğmesine tıklayın
- **Reddetme sırasında** — Reddetme nedenini açıklayan bir not ekleyin
- **Herhangi bir zamanda** — Komisyonun üzerine tıklayın, Notlar alanına not ekleyin veya düzenleyin ve kaydedin

### Ne Zaman Not Kullanılmalı

Tüm markdown biçimlendirmesini, görsel yollarını, kod bloklarını ve teknik terimleri koruyun.

- **Reddedilen komisyonlar** — Her zaman nedeni belgeleyin ("Müşteri #12345 numaralı siparişi 2/10/26 tarihinde iade etti")
- **Yüksek değerli komisyonlar** — Alınan doğrulama adımlarını not edin ("#ABC123 takip numarası ile teslimat doğrulandı")
- **Uyuşmazlık içeren komisyonlar** — Ortakla yapılan iletişimi belgeleyin
- **Dolandırıcılık kalıpları** — Gelecek referanslar için şüpheli faaliyetleri not edin

Notlar **yalnızca iç kullanım içindir** — ortaklar bunları göremez. Bunlar kayıt tutma aracınız olarak hizmet verir.

## Komisyon Akışı

İşte tam komisyon yönetimi iş akışı:

```
Order Placed → Commission Created (Pending)
                      ↓
              Merchant Reviews
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Approved     Rejected
                ↓           ↓
        Ready for Payout  Not Payable
                ↓
        Included in Payout
                ↓
              Paid
```

**Zaman Çizelgesi Örneği:**

- **1. Gün:** Müşteri ortak bağlantısı üzerinden 100 $'lık sipariş verir → 10 $ komisyon oluşturulur (Beklemede)
- **15. Gün:** Sipariş tamamlanır ve iade süresi geçer → Satıcı komisyonu onaylar
- **20. Gün:** Satıcı aylık ödeme partisini işler → Komisyon durumu Ödendi olarak değişir
- **21. Gün:** Ortak, PayPal üzerinden ödeme alır

## En İyi Uygulamalar

### İnceleme Süresi

Tutarlı bir inceleme programı oluşturun:

- **Günlük incelemeler** — Beklemedeki komisyonları her sabah işleyin (yüksek hacimli programlar için önerilir)
- **Haftalık incelemeler** — Önceki haftanın komisyonlarını onaylamak için her pazartesi zaman ayırın
- **İki haftada bir incelemeler** — Ödeme programınızla hizalayın (komisyonları ayın ortasında onaylayın, ödemeleri ay sonunda işleyin)

### Kalite Kontrol Kontrolleri

Komisyonları onaylamadan önce doğrulayın:

1. **Sipariş tamamlandı** — Yönetim panelinde sipariş durumunu kontrol edin
2. **Ödeme onaylandı** — Ödeme yönteminin başarıyla işlendiğini doğrulayın
3. **İade süresi geçti** — İadeleri hesaba katmak için teslimattan sonra 14-30 gün bekleyin
4. **Dolandırıcılık işaretleri yok** — Şüpheli kalıplar için siparişi inceleyin (eşleşmeyen adresler, yüksek riskli ülkeler, aynı IP'den birden fazla sipariş)
5. **Ortak iyi durumda** — Önceki dolandırıcılık veya ihlaller için ortağın geçmişini kontrol edin

### Dolandırıcılığın Önlenmesi

Bu kırmızı bayraklara dikkat edin:

- **Kendine yönlendirmeler** — Ortağın kendi takip bağlantısını kullanarak sipariş vermesi
- **Çerez doldurma** — Düşük sipariş değerleriyle anormal derecede yüksek tıklama-dönüşüm oranı
- **Yinelenen siparişler** — Aynı müşteri/IP'den aynı ortak bağlantısı üzerinden birden fazla sipariş
- **Coğrafi konum uyuşmazlıkları** — A ülkesindeki ortağın yalnızca B ülkesinde satış yapması
- **İadeler (Chargeback)** — Ortak yönlendirmeli siparişlerde yüksek iade oranı

Dolandırıcılık tespit ederseniz, **komisyonları reddedin** ve ortağın program üyeliğini sonlandırmayı düşünün.

### Ortaklarla İletişim

- **Beklentileri belirleyin** — Komisyon onay politikasını program koşullarında açıkça belgeleyin
- **Şeffaf olun** — Komisyonları reddederseniz, nedenini açıklayan bir e-posta göndermeyi düşünün (referans olarak notları kullanın)
- **Uyuşmazlıklara yanıt verin** — Bir ortak bir reddi sorguluyorsa, notları ve sipariş detaylarını inceleyin
- **Kılavuzları yayınlayın** — Kafa karışıklığını önlemek için ortak portalınızda bir "Komisyon Onay Politikası" sayfası oluşturun

## İpuçları

- Komisyonları **iade pencerenizin kapanmasının ardından** onaylayın (genellikle 14-30 gün), böylece müşterilerin daha sonra iade ettiği siparişleri onaylamaktan kaçının
- Güvenilir ortaklardan gelen komisyonları verimli bir şekilde işlemek için **filtrelerle toplu işlemleri** kullanırken, yeni veya yüksek riskli ortakları manuel olarak inceleyin
- Reddetme nedenlerini **notlar alanına** belgeleyin — bu, bir ortağın kararı itiraz ederse sizi korur ve kalıpları belirlemenize yardımcı olur
- **Kendine yönlendirmelere** dikkat edin — bu, ortakların kişisel alışverişlerinde komisyon kazanmak için kendi bağlantılarını kullandığı yaygın bir ihlaldir
- **Asgari onay eşiği** belirleyin — örneğin, verimlilik ile riski dengelemek için 10 $'ın altındaki komisyonları otomatik olarak onaylayın ancak 50 $'ın üzerindeki her şeyi manuel olarak inceleyin
- **Dolandırıcılık kontrol listesi** oluşturun — incelemelerinizi, kırmızı bayrakların (IP uyuşmazlıkları, şüpheli sipariş kalıpları, yüksek riskli ödeme yöntemleri) listesiyle standartlaştırın
- **Ortak bazında reddetme oranlarını** izleyin — bir ortağın birçok reddi varsa, bu dolandırıcılığı veya program koşulları hakkında ek eğitime ihtiyaç duyulduğunu gösterebilir