---
title: Ödeme Kurulumu
---

Ödeme sağlayıcıları, mağazanızı ödeme ağ geçitlerine bağlayarak ödeme sırasında kredi kartları, dijital cüzdanlar ve diğer ödeme yöntemlerini kabul etmenizi sağlar. Spwig, aynı anda birden fazla sağlayıcıyı destekleyerek müşterilerinize esnek ödeme seçenekleri sunar.

![Ödeme sağlayıcıları](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Kullanılabilir Sağlayıcılar

| Sağlayıcı | Açıklama |
|----------|-------------|
| **Stripe** | Kredi kartları, Apple Pay, Google Pay ve 135+ para birimi |
| **PayPal** | PayPal bakiyesi, kredi/banka kartları ve Sonra Öde seçenekleri |
| **Airwallex** | Sınır ötesi ticaret için optimize edilmiş çoklu para birimi ödemeleri |
| **Square** | Entegre POS desteği ile yüz yüze ve çevrimiçi ödemeler |
| **Revolut** | Rekabetçi döviz kurlarıyla hızlı Avrupa ödemeleri |

## Bir Sağlayıcıyı Bağlama

**Ayarlar > Ödeme Sağlayıcıları** bölümüne gidin ve kurulum sihirbazını başlatmak için **Sağlayıcı Bağla**'ya tıklayın.

### Adım 1: Sağlayıcı Seçimi

Kullanılabilir ödeme sağlayıcılarından birini seçin. Her kart, sağlayıcının desteklediği özellikleri ve bölgeleri gösterir.

### Adım 2: Kurulum Talimatları

Sağlayıcıya özel kurulum kılavuzunu inceleyin. Bu şunları içerir:
- Sağlayıcıyla hesap oluşturma (eğer hesabınız yoksa)
- API kimlik bilgilerinizi sağlayıcının panelinde nerede bulacağınız
- Ön koşullar (ör. iş doğrulaması)

### Adım 3: Kimlik Bilgilerini Girme

API kimlik bilgilerinizi girin:
- **API Anahtarı / Gizli Anahtar** — Sağlayıcının panelinden aldığınız kimlik doğrulama bilgileriniz
- **Ödeme Modu** — Müşterilerin ödeme formuyla nasıl etkileşime gireceğini seçin:

| Mod | Açıklama |
|------|-------------|
| **Hosted** | Müşteriler sağlayıcının ödeme sayfasına yönlendirilir (ör. Stripe Checkout). En basit kurulum, PCI uyumluluğu sağlayıcı tarafından yönetilir. |
| **Integrated** | Ödeme formu doğrudan ödeme sayfanıza gömülür. Sorunsuz deneyim, ancak sağlayıcının JavaScript SDK'sı gerektirir. |

- **Test Modu** — Test anahtarlarıyla başlayın veya test modunu kapatıp canlı anahtarlarınızı girin. Yalnızca açık olan mod için anahtarlara ihtiyacınız vardır.
- **Webhook Gizli Anahtarı** — Burada isteğe bağlıdır. Daha sonra ekleyebilirsiniz, bkz. [Webhooks](#webhooks).

### Adım 4: Bağlantıyı Test Etme

Kimlik bilgilerinizin geçerli olduğunu doğrulamak için **Bağlantıyı Test Et**'e tıklayın. Sihirbaz şunları kontrol eder:
- API anahtarı kimlik doğrulaması
- Hesap izinleri

### Adım 5: Yapılandırma ve Kaydetme

Sağlayıcı ayarlarını tamamlayın:
- **Aktif** — Sağlayıcıyı etkinleştirin veya devre dışı bırakın
- **Varsayılan Sağlayıcı** — Ödeme sırasında birincil ödeme yöntemi olarak ayarlayın
- **Görünen Ad** — Müşterilere ödeme sırasında gösterilen ad
- **Sıralama Sırası** — Sağlayıcıların ödeme sırasında göründüğü sırayı kontrol eder (düşük sayılar önce görünür)

## Bir Hesabın Anahtarlarını Değiştirme

Bağlı bir sağlayıcıyı istediğiniz zaman değiştirebilirsiniz, örneğin bir anahtarı yenilemek, bir webhook gizli anahtarı eklemek veya testten canlı ödemelere geçmek için:

1. **Ayarlar > Ödeme Sağlayıcıları** bölümüne gidin ve hesabı açın
2. **Kimlik Bilgilerini Yeniden Yapılandır**'a tıklayın
3. Değişen bilgileri girin. Kaydedilmiş anahtarlar gösterilmez. Kaydedilmiş anahtarı korumak için bir alanı boş bırakın.
4. **Devam Et**'e tıklayın, bağlantıyı test edin ve değişikliklerinizi kaydedin

Siparişler, iadeler ve seçtiğiniz ödeme yöntemleri hesapla birlikte kalır.

> **Not:** Yalnızca aynı sağlayıcı hesabının anahtarlarını kullanın. Farklı bir hesaba geçmek için onu yeni bir sağlayıcı olarak bağlayın ve eski olanı kapatın. Daha sonra eski siparişleri hâlâ iade edebilirsiniz.

## Ödeme Paneli

Ödeme etkinliğinizin genel görünümü için **Ayarlar > Ödeme Paneli** bölümüne gidin:

### Gerekli İşlemler

Üstteki uyarı kartları, dikkat gerektiren sorunları vurgular:
- **Başarısız İşlemler** — İşlenemeyen ödemeler
- **Bekleyen Yakalamalar** — Yakalama bekleyen onaylanmış ödemeler
- **Bağlantı Hataları** — Bağlantı sorunları olan sağlayıcılar

### Gelir Analitiği

- **Gelir Grafiği** — Zamanla ödeme miktarının görsel analizi, gün, hafta veya ay olarak gruplandırılır
- **Performans Metrikleri** — Toplam gelir, başarı oranı, ortalama işlem değeri ve iade oranı
- **Sağlayıcı Karşılaştırması** — Her bir bağlı sağlayıcı için yan yana performans kartları

### İşlem Açıklaması

- **Durum Dağılımı** — Tamamlanan, bekleyen, başarısız ve iade edilen işlem sayıları
- **Ödeme Yöntemi Karışımı** — Müşterilerin en çok kullandığı ödeme yöntemleri (kredi kartı, PayPal, dijital cüzdan)

## Ödeme Yöntemlerini Yönetme

Her bir sağlayıcı farklı ödeme yöntemlerini destekler. Ülke bazında belirli yöntemleri etkinleştirebilir ya da devre dışı bırakabilirsiniz:

1. Bir sağlayıcının yapılandırma sayfasına gidin
2. **Ödeme Yöntemleri** bölümünü bulun ve aşağıya doğru kaydırın
3. Bireysel yöntemleri açıp kapatabilirsiniz
4. Yöntemleri belirli pazarlara sınırlamak için ülke düzeyi kontrolleri kullanın

Bu, bir ödeme yöntemini bir bölgede popüler hale getirirken diğerinde popüler hale getirmemek için yararlıdır (örneğin, Hollanda'da iDEAL, Belçika'da Bancontact).

## Webhook'lar

Webhook'lar, ödeme sağlayıcınızla mağazanızızı gerçek zamanlı senkronize eder. Aşağıdaki olayları işler:
- Ödeme tamamlandı veya başarısız oldu
- İade işlemlerinin yapılması
- Müzakere ve geri ödeme açıldı
- Abonelik yenilemeleri

### Webhook Kurulumu

Webhook'u sağlayıcınızın dashboardsında kurarız:

1. Kurulum sihirbazının son adımının gösterdiği **webhook URL**'sini kopyalayın
2. Sağlayıcınızın dashboardsında bir webhook oluşturun ve URL'yi yapıştırın
3. Sağlayıcınız bir imza anahtarı verdiyse, onu kopyalayın
4. **Ayarlar > Ödeme Sağlayıcıları** altındaki hesapta, **Güvenlik Anahtarını Yeniden Yapılandır**'a tıklayıp, **webhook anahtarını** olarak girin

Test modu ve canlı ödemeler için ayrı ayrı webhook'lar gerekir.

### Webhook İzleme

Her bir gelen webhook aşağıdaki bilgilerle kaydedilir:
- **Olay türü** (örneğin, payment_intent.succeeded)
- **Zaman damgası** ve işleme durumu
- Hata ayıklaması için **veri**

Eğer bir webhook işlenemezse, hata olarak kaydedilir ve inceleyebilirsiniz.

## Birden Fazla Sağlayıcı Kullanma

Birden fazla ödeme sağlayıcısını aynı anda bağlayabilirsiniz:

- **Varsayılan Sağlayıcı** — Ödeme sırasında varsayılan olarak seçilen sağlayıcı. Yapılandırmasında bir sağlayıcıyı varsayılan olarak belirleyin.
- **Sıralama Sırası** — Ödeme sırasında görüntülenme sırasını kontrol eder. Müşteriler tüm aktif sağlayıcıları görür ve tercih edilenini seçebilir.
- **Yedekleme** — Bir sağlayıcı arızaya uğradığında, müşteriler alternatif bir sağlayıcı ile ödeme yapmaya devam edebilir.

## İpuçları

- **Stripe** veya **PayPal** ile başlayın — en geniş ödeme yöntemleri ve bölgelerini kapsar.
- Canlıya geçmeden önce test işlemlerini işlemek için **sandbox/test modu**'nu kullanın. Her bir sağlayıcının dokümantasyonunda test kart numaraları vardır.
- Müşterilerin bir sağlayıcı sorun olduğunda alternatif bir ödeme seçeneği olmak üzere **birden fazla sağlayıcı** etkinleştirin.
- Tercih edilen sağlayıcınız için **düşük sıralama sırası** ayarlayın, böylece ödeme sırasında ilk sırada görünür.
- Başarısız işlemleri ve bağlantı sorunlarını erken yakalamak için ödeme dashboardsunu haftada bir kez izleyin.
- API kimlik bilgilerinizi güvenli tutun — veritabanında şifrelenmiştir ancak asla paylaşılmamalıdır.