---
title: Envanter ve Depolar
---

Depo sistemi, envanteri birden fazla konumda yönetmenize, teslimat önceliklerini belirlemenize ve stok seviyelerini gerçek zamanlı olarak takip etmenize olanak tanır. Depo konumlarınızı yönetmek için yönetim kenar çubuğunda **Ürünler > Depolar** bölümüne gidin.

![Depo listesi](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Depolar

### Depo Listesi

Depo sayfası, tüm envanter konumlarınızı aşağıdaki bilgileri içeren kartlar halinde gösterir:

- **Ad ve kod** — Depo tanımlayıcısı (örn., "Ana Depo", kod "MAIN-WH")
- **Satış bölgesi** — Coğrafi bölge ataması
- **Durum rozetleri** — Aktif/pasif, perakende konumu
- **İstatistikler** — Stoktaki ürünler, teslimat önceliği, stok tampon yüzdesi
- **Konum** — Şehir ve ülke
- **Son güncelleme** — Stok seviyelerinin son değiştirildiği zaman

### Depo oluşturma

1. **+ Depo Ekle** düğmesine tıklayın
2. **Temel Bilgiler** bölümünü doldurun:
   - **Ad** — Açıklayıcı etiket (örn., "ABD Doğu Deposu")
   - **Kod** — Kısa benzersiz tanımlayıcı (örn., "US-EAST") — tüm depolar arasında benzersiz olmalıdır
   - **Satış Bölgesi** — Teslimat yönlendirmesi için coğrafi bir bölgeye atayın
   - **Aktif** — Teslimata dahil etmek için etkinleştirin
3. **Adres** bölümünü tam depo adresiyle doldurun
4. **Teslimat Ayarlarını** yapılandırın:
   - **Teslimat Önceliği** — Daha yüksek sayılar = sipariş teslimatı için daha yüksek öncelik
   - **Stok Tampon Yüzdesi** — Güvenlik tamponu olarak ayırmak için stok yüzdesi (0–100)
   - **Sevkiyat Konumu** — Bu depo müşteri teslimatını destekliyorsa, bir teslimat noktasına isteğe bağlı olarak bağlayın
5. **Müşteri Görünümünü** yapılandırın (isteğe bağlı):
   - **Görünen Ad** — Müşteriye yönelik etiket (örn., "Avustralya'dan gönderilir"). Depo adını kullanmak için boş bırakın.
   - **Ön Yüzde Göster** — Bu depoyun menşeini ürün sayfalarında müşterilere göster
6. **POS / Perakende Mağaza** ayarlarını yapılandırın (isteğe bağlı):
   - **Perakende Konumu** — Bu deponun POS terminalleri olan fiziksel bir mağaza olarak da hizmet verip vermediğini işaretleyin
   - **POS Görünen Adı** — POS arayüzünde gösterilen kısa ad
   - **Mağaza Grubu** — Ayarların devralınması için bir POS mağaza grubuna atayın
7. Gerekirse **İletişim Bilgilerini** ekleyin (ad, e-posta, telefon)
8. **Kaydet** düğmesine tıklayın

### Teslimat Önceliği

Bir sipariş geldiğinde, sistem en uygun depoyu aşağıdaki kriterlere göre seçer:

1. **Öncelik değeri** — Daha yüksek öncelikli depolar tercih edilir
2. **Stok mevcudiyeti** — Yeterli stoka sahip olmalıdır
3. **Bölge eşleşmesi** — Müşterinin bölgesindeki depolar tercih edilir

Örneğin, bir ABD deposunuz (öncelik 100) ve bir AB deposunuz (öncelik 60) varsa, ABD siparişleri önce ABD deposundan karşılanır.

### Stok Tamponu

Stok tamponu, çevrimiçi olarak satılmayacak envanterin bir yüzdesini ayırır. Bu, aşağıdaki durumlar için faydalıdır:
- Raf stoğuna ihtiyaç duyan fiziksel perakende mağazaları
- Aşırı satışı önlemek için güvenlik stoğu
- Toptan siparişler için ayrılmış envanter

100 birimlik stok üzerinde %10 tampon, çevrimiçi siparişler için yalnızca 90 birimin kullanılabilir olduğu anlamına gelir.

## Stok Kalemleri

Stok kalemleri, belirli bir ürünün belirli bir depodaki gerçek envanterini temsil eder.

### Stok Seviyelerini Görüntüleme

1. Stok kalemlerini görmek için herhangi bir depo kartındaki **stok simgesine** tıklayın
2. Veya tüm depolardaki stoku görmek için bir ürünün **Envanter** sekmesine gidin

Her stok kalemi şunları gösterir:
- **Ürün adı** ve varyant (varsa)
- **Elde mevcut** — Toplam fiziksel envanter
- **Ayrılmış** — Bekleyen siparişler için ayrılan miktar
- **Kullanılabilir** — Elde mevcut eksi ayrılmış (satılabilir miktar)

### Siparişler stokunuzu nasıl değiştirir

Spwig, bu sayıları her siparişin durumuyla uyumlu tutar:

| Ne olur | Elde mevcut | Ayrılmış | Kullanılabilir |
|---|---|---|---|
| Bir müşteri sipariş verir | Aynı kalır | Artar | Azalır |
| Siparişi Sevkedildi veya Teslim Edildi olarak işaretlersiniz | Azalır | Azalır | Aynı kalır |
| Sevketmeden önce siparişi iptal edersiniz | Aynı kalır | Azalır | Artar |
| Sevkedilmiş bir siparişi İşleniyor olarak geri ayarlarsınız | Artar | Artar | Aynı kalır |

Siparişi kargolanmadan sonra iptal ederseniz, ürünler stokta geri alınmaz.

Stoktaki ürünlerin tekrar alınması için kendiniz ekleyin.

Stok sayısını sayarken, henüz kargalanmamış siparişlerin ürünlerini de sayın. Hâlâ **elde** varlar.

### Stok Ekleme

1. **Ürünler > Stok Ürünleri**'ne gidin ve **+ Stok Ürünü Ekle**'ye basın, veya
2. Bir ürünün düzenleme formunu açın ve en alttaki **Stok Ürünleri** inline bölümünü kullanın
3. **ürün** ve **depo** seçin (depolu ürünler için isteğe bağlı bir **varyant** seçimi)
4. **elde** miktarını girin
5. **stokta azalma eşiği**'ni ayarlayın — bu ürün için geçerli olan bu eşik, stok azalması uyarısı tetikler
6. Kaydet

### Stok Hareketleri

Stoktaki her değişim bir **stok hareketi** olarak kaydedilir:

| Hareket Türü | Açıklama |
|--------------|-------------|
| **Alış** | Satıcıdan alınan yeni stok |
| **Satış** | Tamamlanmış bir sipariş için stok azaltılması |
| **İade** | Bir müşteri tarafından stoka geri dönen stok |
| **Düzeltme** | Manuel düzeltme (sayım tutarsızlığı) |
| **Taşıma** | Depolar arası taşınım |
| **Rezervasyon** | Aktif bir sepet için geçici olarak saklanan stok |
| **Hasar** | Hasarlı veya kaybolmuş olarak kabul edilen stok |
| **Yeniden Sayım** | Fiziksel stok sayımına göre düzeltilen stok |

Stok hareketleri, stok değişimlerine dair tam bir denetim izi sunar. **Stok seviyelerini** ayarlamakla birlikte, Spwig, Stok Ürünleri listesindeki çoklu eylemleri destekler. Bu sayede birden fazla stok ürünü arasında stok taşınabilir, yazılabilir ve yeniden sayılabilir — [Çoklu Stok Eylemleri](/help/stock-bulk-actions) sayfasına bakın.

## Ürünlerde Stok Takibi

### Stok takibini etkinleştirme

Bir ürünün **Stok** bölümünde:

1. Bu ürün için stok yönetimi için **Stok Takibini Aç** butonunu kapatın
2. Herhangi bir depoda stok seviyesi bu eşiğin altına düştüğünde dashboard uyarıları tetikleyecek **Stokta Azalma Eşiği**'ni ayarlayın
3. Stokta kalmadığında sipariş almak istiyorsanız **Gerçekten Sipariş Al** ayarını yapılandırın
4. Bu ürün için site genelinde veya kategori davranışını geçersiz kılacak şekilde isteğe bağlı bir **Stokta Kalmadığında Eylemi** ayarlayın

Takip etkinleştirildikten sonra, ürün formunun en altındaki **Stok Ürünleri** inline bölümünü kullanarak gerçek stok miktarlarını yönetin, ya da **Ürünler > Stok Ürünleri**'ne gidin.

### Çoklu Depo Stokları

Stok takibi etkinleştirildiğinde, Stok sekmesi tüm depolar arasındaki stok seviyelerini gösterir:

- Tüm lokasyonlardaki toplam eldeki stok
- Her depo için ayrı ayrı analiz
- Rezervasyonlar ve tahsisler sonrası kalan miktarlar

## Stokta Azalma Uyarıları

Sistem, stok seviyelerini otomatik olarak takip eder ve şunlarda uyarı verir:

- Bir ürün **stokta azalma eşiğinin** altına düserse
- Bir ürün **sıfır stok** seviyesine ulaşır.

Stokta azalma uyarıları şunlarda görünür:

- **Mağaza Dashboard**'ında Eylem Gerektirir bölümünde
- Ürün listesinde görsel bir uyarı ile

## İpuçları

- İşiniz büyüdükçe daha fazla depo eklemek için tek bir depodan başlayın.
- Her bölgeye olan kargo hızı ve maliyetine göre tamamlama önceliklerini belirleyin.
- Satış noktaları için stok yuvası kullanarak zemin stoklarının mevcut olduğundan emin olun.
- Stok hareketlerini düzenli olarak inceleyerek, eksilme veya tutarsızlıkları belirleyin.
- Stok seviyelerini yeniden sipariş süresine göre ayarlayın — 2 hafta içinde tedarik edilebiliyorsa, eşik 2 haftalık satışları kaplayacak şekilde ayarlayın.
- Stok takibini etkinleştirmeyi unutmayın, eksik stok satışını önlemek için.