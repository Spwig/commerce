---
title: Ortaklık Programları Oluşturma
---

Ortaklık programları, ortaklarınızın müşterileri mağazanıza yönlendirdiğinde komisyonları nasıl kazanacaklarını tanımlar. Her programın kendi komisyon yapısı, izleme kuralları ve ödeme eşikleri vardır. Farklı ortaklık segmentlerine — örneğin influencerlar, içerik üreticileri veya toplu yönlendirme ortakları — hizmet vermek için birden fazla program oluşturabilirsiniz.

![Programlar Listesi](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Program Bileşenleri

Her ortaklık programı şunlardan oluşur:

- **Ad ve Açıklama** — Programı tanımlar ve ortaklara açıklar
- **Komisyon Yapısı** — Ortakların satış başına ne kadar kazanacağı (yüzde veya sabit tutar)
- **Çerez Ömrü** — Bir tıklamadan sonra yönlendirme izlemesinin ne kadar süreyle geçerli olacağı (1-365 gün)
- **Otomatik Onay** — Yeni ortakların otomatik olarak katılıp katılmayacağı veya manuel inceleme gerektirip gerektirmeyeceği
- **Minimum Ödeme Eşiği** — Ortakların ödeme talep etmeden önce kazanması gereken tutar
- **Durum** — Aktif, duraklatıldı veya arşivlendi

## Komisyon Türleri

Programınızı oluştururken iki komisyon modeli arasından seçim yapın:

| Tür | Nasıl Çalışır | Ne Zaman Kullanılır | Örnek Hesaplama |
|------|-------------|-------------|---------------------|
| **Yüzde** | Ortak, tüm indirimler sonrası müşterinin mallar için ödediğinin yüzdesini kazanır | Sipariş değeriyle birlikte büyüyen ölçeklenebilir ödüller | 150 $'lık siparişin %10'u = 15 $ komisyon |
| **Sabit Tutar** | Ortak, satış başına sabit bir tutar kazanır | Öngörülebilir maliyetler; yüksek hacimli, düşük marjlı ürünler için ideal | Sipariş değerinden bağımsız olarak satış başına 25 $ |

**Yüzde komisyonları** doğal olarak ölçeklenir — ortaklar, yüksek değerli müşterileri yönlendirdiklerinde daha fazla kazanır. Bu, teşviklerinizi sizinle hizalar ve en yaygın modeldir (genellikle %5–15).

Yüzde, perakende fiyat üzerinden değil, satış değeri üzerinden hesaplanır: satış fiyatları, üye fiyatları ve kuponlar sonrası; siparişteki kargo, vergi ve hediye kartları hariç. Örneğin, bir müşteri 150 $'lık malı %50 kuponla satın alır. %10 komisyon o zaman 7,50 $ olur. Hediye kartı veya mağaza kredisiyle ödeme yapmak komisyonu değiştirmez.

**Sabit komisyonlar**, satış başına öngörülebilir maliyetler istediğiniz hizmetler, abonelikler veya toplu yönlendirme programları için iyi çalışır. Anlaması ve bütçelemesi kolaydır, ancak büyük siparişler getiren ortakları yetersiz tazmin edebilir.

## Program Oluşturma

**Pazarlama > Ortaklık Programları** bölümüne gidin ve **+ Program Ekle**'ye tıklayın.

### Adım Adım Kurulum

1. **Program Adı**
   Ortakların görebileceği açıklayıcı bir ad girin (ör. "Ortak Programı" veya "Influencer Kademesi").

2. **Slug**
   Adan otomatik olarak oluşturulan, URL uyumlu bir tanımlayıcı. URL'lerde ve iç referanslarda kullanılır. Gerekirse özelleştirebilirsiniz.

3. **Açıklama**
   Programın faydalarını ve koşullarını açıklayan isteğe bağlı metin. Ortaklar, katılabilecekleri programları incelerken bunu görür.

4. **Komisyon Türü**
   **Yüzde** veya **Sabit Tutar** seçin.

5. **Komisyon Değeri**
   - Yüzde için: 0 ile 100 arasında bir değer girin (ör. %10 için `10`)
   - Sabit tutar için: Satış başına dolar tutarını girin (ör. 25 $ için `25.00`)

6. **Çerez Ömrü Günleri**
   İzleme çerezinin kaç gün boyunca geçerli olacağı (1–365). Rehberlik için aşağıdaki bölüme bakın.

7. **Ortakları Otomatik Onayla**
   - **İşaretli** — Yeni ortaklar otomatik olarak katılır
   - **İşaretlenmemiş** — Her başvuruyu manuel olarak inceleyip onaylarsınız

8. **Minimum Ödeme**
   Bir ortağın ödeme talep etmeden önce biriktirmesi gereken minimum bakiye (ör. 50 $ için `50.00`).

9. **Durum**
   Yeni ortakları kabul etmek ve yönlendirmeleri izlemek için **Aktif** olarak ayarlayın.

10. Programı **Kaydet**.

## Çerez Ömrü Açıklaması

Çerez ömrü, Spwig'in bir müşterinin bir ortağın yönlendirme bağlantısına tıkladığını ne kadar süre hatırlayacağını belirler.

### Nasıl Çalışır

1.

Bir müşteri bir ortağın bağlantısına tıklar
2.

Spwig, müşterinin tarayıcısında bir izleme çerezi ayarlar
3.

Müşteri **çerez ömrü içinde** bir satın alma işlemini tamamlarsa, sipariş ortağa atfedilir
4.

Eğer çerez, satın alma işleminden önce sona ererse, ortağı komisyon kazanmaz

### Süre Seçimi

| Süre | Kullanım Alanı | Tipik Senaryo |
|----------|----------|------------------|
| **1–7 gün** | Anlık satın alımlar, flaş indirimler | Hızlı tüketim malları, sınırlı süreli teklifler |
| **30 gün** | Standart e-ticaret | Genel çevrimiçi perakende, varsayılan öneri |
| **60–90 gün** | Düşünülmüş satın alımlar | Yüksek bütçeli ürünler, B2B, hizmetler |
| **180+ gün** | Uzun satış döngüleri | Kurumsal yazılım, abonelikler, lüks ürünler |

**Sektör standardı 30 gündür.** Bu, ortaklar için adil atfı ile pratik izleme sınırları arasında denge sağlar. Daha kısa ömürler, hızlı dönüşüm yapan müşterileri; daha uzun ömürler ise araştırma yapma ve satın almayı tamamlamak için geri dönen müşterileri destekler.

### Teknik Not

Çerez ömrü yalnızca **atfı** etkiler. Onaylanan komisyonlar süresiz olarak geçerli kalır — çerez ömrü, bir siparişin ortağa atfedilip atfedilmeyeceğini belirler.

## Otomatik Onay Ayarları

Otomatik onay ayarı, yeni ortak başvurularının manuel inceleme gerektirip gerektirmediğini kontrol eder.

### Otomatik Onayın Ne Zaman Etkinleştirileceği

- **Açık programlar** — Ortak tabanınızı darboğazlar olmadan hızla büyütmek istiyorsanız
- **Düşük riskli ürünler** — Dolandırıcılık veya marka riski minimalse
- **Yüksek hacimli programlar** — Çok sayıda başvuru bekliyorsanız ve her birini manuel olarak inceleyemiyorsanız

### Manuel İncelemenin Ne Zaman Gerekli Olacağı

- **Yalnızca davetle programlar** — Sadece önceden değerlendirilmiş ortakları kabul ediyorsanız
- **Premium programlar** — Yüksek komisyon oranları veya özel avantajlar varsa
- **Marka hassasiyeti olan ürünler** — Ortakların marka değerlerinizle uyumlu olup olmadığını doğrulamanız gerekiyorsa
- **Dolandırıcılık önleme** — Şüpheli hesapları taramak istiyorsanız

### Güvenlik Düşünceleri

Ortakları manuel olarak incelemek şunları önlemeye yardımcı olur:
- Kendi kendine yönlendirme şemaları (komisyon kazanmak için sahte hesaplar oluşturan ortaklar)
- Marka ihlalleri (ücretli aramada markanızın terimlerine teklif veren ortaklar)
- Marka uyumsuzluğu (ürünlerinizi uygunsuz bağlamlarda tanıtan ortaklar)

Çoğu mağaza için, başlangıçta **manuel onay** kullanmak daha güvenlidir. Güven kalıplarını oluşturduktan sonra istediğiniz zaman otomatik onayı etkinleştirebilirsiniz.

## Minimum Ödeme Eşiği

Minimum ödeme eşiği, birçok küçük ödemenin işlenmesinden kaynaklanan idari yükü önler.

### Neden Minimum Belirlenmeli

- **İşlem ücretlerini azaltır** — Ödeme işlemcileri işlem başına ücret aldığından, ödemeleri toplu halde yapmak para tasarrufu sağlar
- **Muhasebeyi basitleştirir** — Daha az ödeme olayı, daha az mutabakat işi anlamına gelir
- **Sektör standardı** — Çoğu ortaklık programının minimumları vardır (25$–100$)

### Tipik Eşikler

| Eşik | Kullanım Alanı |
|-----------|----------|
| **25$–50$** | Ortakların minimuma hızla ulaştığı yüksek hacimli programlar |
| **50$–100$** | Çoğu program için standart eşik |
| **100$–200$** | Premium programlar veya yüksek işlem ücretli uluslararası ödemeler |

### Ortak Memnuniyetini Dengeleme

Eşiği **çok yüksek** ayarlamak, ilk ödemelerini almak için aylarca bekleyebilecek ortakları hayal kırıklığına uğratır. **Çok düşük** ayarlamak ise idari yük oluşturur ve ücretlerle marjlarınızı eritir.

**Öneri:** 50$ ile başlayın. Bu, aktif ortakların ilk birkaç satışlarında ulaşabileceği kadar düşük, ancak ödemeleri verimli bir şekilde toplu halde işleyebileceğiniz kadar yüksektir.

### Maksimum Yok

Maksimum bakiye yoktur — ortaklar, ödeme talep etmeden önce kazançlarını süresiz olarak biriktirebilir. Bazı ortaklar, vergi planlaması için taleplerini çeyreklik veya yıllık olarak toplu halde yapmayı tercih eder.

## Program Durumu Yönetimi

Programlar üç durumdan birinde olabilir:

| Durum | Açıklama | Davranış |
|--------|-------------|----------|
| **Aktif** | Program çalışmaktadır | Yeni afiliyatlara izin verir, referansları takip eder, komisyonları hesaplar |
| **Duraklatılmış** | Geçici olarak devre dışı | Mevcut afiliyatlara devam eder ancak yeni kayıt alınmaz; mevcut referans çerezleri hâlâ çalışır |
| **Arşivlenmiş** | Kalıcı olarak kapatılmış | Yeni afiliyatlara izin verilmez, yeni referanslar takip edilmez; tarihsel veri raporlama için korunur |

### Programı Duraklatmanın Uygun Olduğu Durumlar

- Komisyon oranlarını veya şartları güncelliyorsunuz
- Bu çeyrekte afiliyatlara ödeme için bütçeyi aştınız
- Yeni bir program yapısı test ediyor ve eski programa yeni afiliyatlara izin vermiyorsunuz

Duraklatılmış programlar, mevcut takip çerezlerini ve bekleyen komisyonları hâlâ kabul eder — sadece yeni afiliyatlara izin vermiyorsunuz.

### Programı Arşivleme Zamanı

- Programı yeni bir yapı ile değiştirdiğinizde
- Program zaman sınırlı (örneğin, sezonluk kampanya)
- Birden fazla programı tek bir programa birleştirdiğinizde

Arşivlenmiş programlar, tarihsel raporlama için veritabanında kalır ancak aktif yönetim görünümlerinden kaldırılır.

## Örnek Programlar

### Örnek 1: Influencer Programı (Yüzde Oranı)

| Alan | Değer |
|-------|-------|
| İsim | Influencer Programı |
| Komisyon Türü | Yüzde |
| Komisyon Değeri | 10 |
| Çerez Süresi Gün | 30 |
| Otomatik Onayla | İşaretsiz (el ile inceleme) |
| En Az Ödeme | 50.00 |
| Durum | Aktif |

**Kullanım Durumu:** Sosyal medya influencer'larını ve içerik yaratıcılarını işinize alın. 10% komisyon, sipariş değerine göre ölçeklenir ve yüksek harcama yapan müşterileri çeken afiliyatlara teşekkür eder. El ile onay, her bir influencer'in hedef kitlesini ve marka uyumunu incelemenizi sağlar.

### Örnek 2: Toplu Referans Programı (Sabit Miktar)

| Alan | Değer |
|-------|-------|
| İsim | Referans Ortaklık Programı |
| Komisyon Türü | Sabit Miktar |
| Komisyon Değeri | 25.00 |
| Çerez Süresi Gün | 7 |
| Otomatik Onayla | İşaretli |
| En Az Ödeme | 100.00 |
| Durum | Aktif |

**Kullanım Durumu:** Düşük fiyatlı siteler, kupon toplayıcıları ve referans ağları gibi yüksek hacim yapan ortaklıklarla birlikte çalışın. $25'lik sabit komisyon maliyetleri tahmin edilebilir kılar ve kısa çerez süresi (7 gün) hızlı dönüşüm yapanları hedefler. Bu tür ortaklıklar genellikle kendi başlarına çalıştığı için otomatik onay etkinleştirilir.

### Örnek 3: Premium Ortak (Yüksek Yüzde)

| Alan | Değer |
|-------|-------|
| İsim | Premium Ortak Seviyesi |
| Komisyon Türü | Yüzde |
| Komisyon Değeri | 15 |
| Çerez Süresi Gün | 90 |
| Otomatik Onayla | İşaretsiz |
| En Az Ödeme | 200.00 |
| Durum | Aktif |

**Kullanım Durumu:** En iyi performans sergileyen afiliyatlara veya stratejik ortaklara özel bir program. Daha yüksek komisyon (15%) kaliteli trafiği olan bu ortaklara teşekkür eder ve uzun bir değerlendirme süresi olan 90 günlük çerez süresi, uzun bir değerlendirme süresine sahip olanları destekler. Sadece el ile onay — bu, davetli bir seviyedir.

## İpuçları

- Çoğu program için **yüzde komisyonu** (5-15%) başlatın — afiliyatlara açıklaması kolaydır ve sipariş değerine göre doğal olarak ölçeklenir.
- **30 günlük çerez süresini** temel alarak kullanın — endüstri standardıdır ve adil atama ile pratik izleme sınırlarını dengeler.
- Başlangıçta **el ile onay** kullanarak afiliyatlara bakanlık yapın, ardından güven patterns'ı ve dolandırıcılık kontrolünü kurduktan sonra otomatik onay ile değiştirin.
- **En az ödeme** değerini $50-$100 arası olarak ayarlayın, afiliyatlara ulaşmak için çok yüksek olmamasını ve idari etkinlik için çok fazla küçük ödeme yapmamak için dengeler.
- Farklı afiliyat segment'leri (influencer'lar, içerik siteleri, kupon toplayıcıları) için **ayrı programlar** oluşturun, bu sayede performansı takip edebilir ve komisyonları ayrı ayrı ayarlayabilirsiniz.
- **Analiz panosunu** düzenli olarak izleyerek, en iyi performans sergileyen afiliyatlara ve komisyon oranlarını artırarak en iyi ortakları koruyabilirsiniz.