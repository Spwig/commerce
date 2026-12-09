---
title: Ortaklık Programı
---

Ortaklık programı, ürünlerinizi tanıtan ve oluşturdukları satışlar üzerinden komisyon kazanan ortaklar kazanmanızı sağlar. Ortaklar benzersiz yönlendirme bağlantıları paylaşır ve Spwig tıklamaları otomatik olarak izler, siparişleri atar ve komisyonları hesaplar.

![Ortaklık programları](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Nasıl Çalışır

1. Komisyon oranları ve kurallarıyla bir veya daha fazla **ortaklık programı** oluşturursunuz
2. Ortaklar, herkese açık bir portaldan **kayıt olur** veya manuel olarak eklenir
3. Her ortağa, izleme kodu içeren **benzersiz bir yönlendirme bağlantısı** verilir
4. Bir müşteri bağlantıya tıklayıp bir satın alma yaptığında, bir **komisyon** kaydedilir
5. Komisyonları inceleyip onaylarsınız, ardından **ödeme** işlemlerini gerçekleştirirsiniz

## Program Oluşturma

**Pazarlama > Ortaklık Programları** bölümüne gidin ve **Program Ekle**'ye tıklayın.

### Program Ayarları

| Ayar | Açıklama |
|---------|-------------|
| **Ad** | Ortakların göreceği program adı (ör. "Ortak Programı") |
| **Komisyon Türü** | Satış değerinin **Yüzdesi** veya satış başına **Sabit** tutar |
| **Komisyon Oranı** | Ortakların kazanacağı yüzde veya sabit tutar |
| **Çerez Ömrü** | Yönlendirme izleme çerezinin kaç gün boyunca geçerli olacağı (varsayılan: 30 gün) |
| **Minimum Ödeme** | Bir ortağın ödeme talep edebilmesi için gereken minimum kazanç |
| **Ortakları Otomatik Onayla** | Yeni ortak başvurularını otomatik olarak kabul edin veya manuel onay gerektirin |
| **Durum** | Aktif, duraklatıldı veya kapalı |

### Komisyon Türleri

- **Yüzde** — Ortaklar, tüm indirimler sonrası ve kargo ile vergi hariç olmak üzere, müşterinin mallar için ödediğinin yüzdesini kazanır (ör. 100 $'a satılan malların %10'u = 10 $ komisyon)
- **Sabit** — Ortaklar, sipariş değerinden bağımsız olarak satış başına sabit bir tutar kazanır (ör. satış başına 5 $)

## Ortak Yönetimi

Ortak hesaplarını görüntülemek ve yönetmek için **Pazarlama > Ortaklar** bölümüne gidin.

### Ortak Detayları

Her ortağın şunları vardır:
- **Ortak Kodu** — Yönlendirme URL'lerinde kullanılan benzersiz bir kod (otomatik oluşturulmuş veya özel)
- **Yönlendirme Bağlantısı** — Ortağın paylaştığı tam izleme URL'si (ör. `yourstore.com/?ref=CODE`)
- **Durum** — Beklemede, onaylandı veya reddedildi
- **Ödeme Yöntemi** — Ortağın ödemeleri nasıl aldığı (PayPal veya banka havalesi)
- **Program Üyeliği** — Ortağın ait olduğu programlar

### Ortakları Manuel Olarak Ekleme

1. **Ortak Ekle**'ye tıklayın
2. Mevcut bir müşteri hesabı seçin veya yeni bir tane oluşturun
3. Ortakı bir veya daha fazla programa atayın
4. Ortak kodunu ayarlayın (veya otomatik oluşturulması için boş bırakın)

### Ortak Portalı

Ortaklar, aşağıdakileri yapabildikleri herkese açık bir portala erişir:
- Kazanç ve tıklama istatistiklerini içeren panolarını görüntüleyin
- Yönlendirme bağlantılarını kopyalayın
- Komisyon geçmişini izleyin
- Ödeme talep edin

Portal URL'si mağazanıza otomatik olarak `/affiliate/` adresinde kullanılabilir.

## İzleme ve Komisyonlar

### İzleme Nasıl Çalışır

1. Bir müşteri, bir ortağın yönlendirme bağlantısına tıklar
2. Müşterinin tarayıcısına bir izleme çerezi ayarlanır (ayarlanan çerez ömrü boyunca geçerli)
3. Müşteri, çerez ömrü içinde bir sipariş verirse, sipariş ortağa atfedilir
4. Durumu **Beklemede** olan bir komisyon kaydı oluşturulur

### Komisyon Durumları

| Durum | Açıklama |
|--------|-------------|
| **Beklemede** | Komisyon kaydedildi, inceleme bekleniyor |
| **Onaylandı** | Doğrulandı ve ödeme için hazır |
| **Reddedildi** | Komisyon reddedildi (ör. sahte sipariş veya iade edilen ürün) |
| **Ödendi** | Komisyon, tamamlanmış bir ödemeye dahil edildi |

### Komisyonları İnceleme

Bekleyen komisyonları incelemek için **Pazarlama > Komisyonlar** bölümüne gidin:

1. Satışın meşru olduğunu doğrulamak için sipariş detaylarını kontrol edin
2. Onaylamak için **Onayla**'ya veya bir gerekçeyle **Reddet**'e tıklayın
3. Onaylanan komisyonlar, ortağın ödeme bakiyesine doğru birikir

## Ödemeler

Bir ortağın onaylanan komisyon bakiyesi minimum ödeme eşiğine ulaştığında, bir ödeme işlemi gerçekleştirebilirsiniz.

### Ödemeleri İşleme

1.

**Pazarlama > Ödemeler** bölümüne gidin
2.

Mevcut bakiyeye sahip ortakları seçin
3.

Ödeme yöntemini seçin:
   - **PayPal** — Fonları doğrudan ortağın PayPal e-posta adresine gönderin
   - **Banka Havalesi** — Manuel banka havalesini kaydedin
4.

Ödemeyi onaylayın ve işleyin
5.

Ödeme durumu **Tamamlandı** olarak güncellenir ve komisyonlar **Ödendi** olarak işaretlenir

### Ödeme Sağlayıcıları

Spwig, otomatik ödemeler için ödeme sağlayıcılarıyla entegre çalışır:
- **PayPal** — PayPal API üzerinden otomatik toplu ödemeler
- **Airwallex** — Rekabetçi döviz kurlarıyla uluslararası ödemeler
- **Manuel** — Spwig dışında işlenen ödemeleri kaydedin

## Tanıtım Bağlantıları

Her ortağın tanıtım bağlantısı şu kalıbı izler:

```
https://yourstore.com/?ref=AFFILIATE_CODE
```

Ortaklar ayrıca belirli ürünler veya kategorilere yönelik bağlantılar da oluşturabilir:

```
https://yourstore.com/products/shoe-name/?ref=AFFILIATE_CODE
```

`ref` parametresi herhangi bir sayfada çalışır — izleme çerezi, hedef sayfa ne olursa olsun ayarlanır.

## Program Analitiği

Ortaklık programı paneli şunları gösterir:
- **Toplam Tıklama** — Tanıtım bağlantılarının kaç kez tıklanmış olduğu
- **Toplam Sipariş** — Ortaklara atfedilen siparişler
- **Toplam Komisyon** — Tüm komisyonların toplamı (bekleyen, onaylanan ve ödenen)
- **Aktif Ortaklar** — Şu anda tanıtım üreten onaylanmış ortakların sayısı

## İpuçları

- **Yüzde bazlı komisyon** (5–15%) ile başlayın — sipariş değeriyle doğal olarak ölçeklenir ve ortaklar için anlaşılması kolaydır.
- Temel bir değer olarak **30 günlük çerez ömrü** belirleyin — bu, müşterilere alışverişlerini tamamlamak için zaman tanırken satışı ortağa atfetmeye devam eder.
- Sürtünmeyi azaltmak için herkese açık programlarda **otomatik onay** özelliğini etkinleştirin veya her ortağı denetlemek istediğiniz davetli programlarda manuel onay kullanın.
- Birçok küçük işlemi işlemekten kaçınmak için makul bir **minimum ödeme** (ör. 25–50 $) belirleyin.
- **Ortak portalını** markanıza uygun şekilde özelleştirin — deneyim profesyonel hissettirdiğinde ortaklar mağazanızı tanıtmaya daha yatkın olur.
- Kendi kendine tanıtım, olağandışı yüksek iade oranları veya şüpheli tıklama hacimleri gibi **dolandırıcılık kalıplarını** düzenli olarak izleyin.