---
title: Siparişleri Yönetme
---

Bu kılavuz, bir müşteri siparişini yönetmek için ihtiyacınız olan tüm bilgileri içerir: yeni siparişleri incelemekten, kargo işlemlerini işlemeye ve iade işlemlerini yönetmeye kadar.

## Sipariş Listesi

Sidenav'de **Siparişler > Tüm Siparişler**'e giderek tüm siparişleri görün. Liste, her bir siparişin numarası, durumu, müşteri, toplamı ve tarihini gösterir.

![Sipariş listesi](/static/core/admin/img/help/manage-orders/order-list.webp)

Üstteki filtreleri kullanarak, duruma, tarih aralığına göre siparişleri daraltabilir ya da sipariş numarası ya da müşteri adı ile arama yapabilirsiniz.

## Sipariş Detayı

Herhangi bir siparişi tıklayarak detay sayfasını açabilirsiniz. Burada, sipariş hakkında tüm bilgiler açık bölümler halinde bulunur.

![Sipariş detayı](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Sipariş Bilgisi

Üst bölüm şu bilgileri gösterir:

- **Sipariş Numarası** — Bu sipariş için benzersiz kimlik numarası
- **Durum** — Mevcut sipariş durumu (Beklemede, İşleniyor, Kargoda, Teslim Edildi, İptal Edildi, İade Edildi)
- **Ödeme** — Ödeme durumu (Ödenmedi, Kısmen Ödendi, Ödendi, İade Edildi, Kısmen İade Edildi, Başarısız, Beklemede)
- **Kaynak** — Müşterinin nereden geldiğini gösterir: Direk, Davet, E-posta, Sosyal Medya, Loyalty Programı, Organik Arama, UTM Kampanyası
- **Test** — Sandbox/test ödeme hesaplarından sipariş edilen siparişlerde bir **TEST** etiketi görünür
- **Müşteri** — Siparişi veren müşterinin adı ve e-posta adresi
- **Oluşturulma Zamanı** — Siparişin alındığı zaman

### Sipariş Ürünleri

Ürünler bölümü, müşterinin sipariş ettiği tüm ürünleri gösterir:

- Ürün adı ve SKU
- Sipariş edilen miktar
- Birim fiyatı ve satır toplamı
- Uygulanan herhangi bir indirim

### Ödeme Detayları

Kullanılan ödeme yöntemi, işlem kimliği ve ödeme durumu gösterilir. Ödeme bekleyen siparişler için buradan ödeme gateway durumunu izleyebilirsiniz.

#### Kısmen ödenmiş siparişler

Bir ödeme geldiğinde toplamı karşılamayan bir sipariş **Kısmen Ödenmiş** olarak adlandırılır. Genellikle, bir hediye kartı veya mağaza kredisi sipariş için kullanılmış ve artık bu sipariş için kullanılamaz hale gelmiştir, çünkü müşteri sepetini değiştirmiş ve yeni bir sipariş için kullanmıştır. **Ödenen Miktar** ne kadar alındığını gösterir.

Siparişi henuz kargalamayın. Eksik olan miktarı görmek için notlara bakın ve aşağıdaki seçeneklerden birini yapın:

- **Kalanı topla** — Müşteriden eksik miktarı alın. Aldıktan sonra **Ödendi olarak işaretle** butonuna tıklayın ve nasıl ödendiğini kaydedin.
- **Ödemeyi iade et** — Spwig İş sahibi uygulamasında iade edin.

Bu tür siparişleri, sipariş listesinin üst kısmındaki **Ödeme Bekleniyor** başlığı altında bulacaksınız.

#### Özel ödemeler hakkında notlar

Spwig, bir ödemeye dikkatinizi çekmesi durumunda bir siparişe özel bir not ekler. Müşteriler bu notlara erişemez. Aşağıdaki durumlarda bir tane alırsınız:

- bir sipariş sadece kısmen ödenmişse
- bir sipariş zaten iptal edildikten sonra bir ödeme gelirse
- bir müşteri daha yeni bir sipariş için kullanmak üzere eski bir siparişle değiştirdiğinde bir ödeme gelirse
- bir sipariş zaten ödenmiş olsa da ikinci bir ödeme gelirse. Bu ödemeyi, Spwig'deki siparişlerinizin bir parçası değil, ödeme sağlayıcınızın dashboard'ında iade edin.

### Kargo Adresi

Müşterinin teslim adresi. Fatura adresi farklıysa, her ikisi de gösterilir.

Müşterinin seçtiği kargo yöntemi, örneğin hızlı kargo veya yerel teslim alma, sipariş toplamlarındaki kargo ücretiyle birlikte gösterilir. Spwig 1.9.1'den önceki siparişlerde gösterilmez.

## Sipariş Yaşam Döngüsü

Siparişler genellikle şu durumlara sahiptir:

1. **Beklemede** — Ödeme onaylanmadan önce alınan yeni bir sipariş
2. **İşleniyor** — Ödeme onaylandı, kargolanmaya hazırlanıyor
3. **Kargoda** — Takip bilgisiyle gönderilen sipariş
4. **Teslim Edildi** — Müşteri siparişi aldı
5. **İptal Edildi** — Tamamlanmadan önce iptal edilen sipariş
6. **İade Edildi** — Sipariş iade edildi

## Siparişi İşleme Alma

### 1. Siparişi İnceleme

Aşağıdakileri kontrol edin:

- Ürünler ve miktarlar doğru mu?
- Kargo adresi tam mı?
- Ödeme alındı mı?
- Herhangi bir müşteri notu var mı?

### 2. Kargo Oluşturma

Siparişi kargalamak için:

1.

Sipariş detay sayfasında **Kargo Oluştur** butonuna tıklayın
2.

Hangi ürünleri içereceğini seçin (kısmi kargo için sadece bazı ürünleri seçin)
3.

Tüm markdown formatlamalarını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.

Kargo sağlayıcısını ve hizmeti seçin
4.

İzleme numarasını girin
5.

**Kargo Kaydını Kaydet**'e tıklayın

Sipariş durumu otomatik olarak **Kargoda** olarak güncellenir ve müşteri, izleme bilgileriyle birlikte bir kargo bildirimi e-postası alır.

### 3. Teslim Edildi Olarak İşaretle

Müşteri teslimi onayladığında veya izleme, teslim edildiğinde durumu **Teslim Edildi** olarak güncelle.

## Sipariş Eylemleri

### Not Ekle

İç notlar veya müşteriye görünür mesajlar ekleyin:

1. Sipariş detay sayfasındaki **Notlar** bölümünü bulun
2. Mesajınızı yazın
3. İçerik olarak mı yoksa müşteriye bildirim olarak mı olduğunu seçin
4. **Not Ekle**'ye tıklayın

Müşteriye görünür notlar, bir e-posta bildirimi tetikler.

### Bir İade İşlemini Gerçekleştirin

Bir siparişi üç yerden iade edebilirsiniz:

- **Spwig İş sahibi uygulamasında** — Siparişi açın ve tümünü ya da bir miktarı iade edin. Para, ödeme yoluyla geri dönecek: önce hediye kartlarına ve mağaza kredilerine, ardından kart veya ödeme sağlayıcısına.
- **Kasa konsolunda** — Siparişin tümünü ya da tek seferde tek bir ürünü iade edin. Kasiyer, nakit verebilir ya da parayı kart, hediye kartı ya da ödeme sağlayıcısına geri gönderebilir.
- **Yönetim panelinde** — **Siparişler > İadeler** sayfasına gidin. Bu, iadeleri tamamlamak ve kendi başınıza gerçekleştirdiğiniz iadeleri kaydetmek için kullanılır.

Spwig, bunları birlikte sayar, bu yüzden müşteri tarafından ödenen miktarın ötesine geçemezsiniz. Her iade için müşteriye bir e-posta gönderir. Siparişi kargalamadan önce tümünü iade ederseniz, durumu **İade Edildi** olarak değişir ve ürünler tekrar satılabilir.

Spwig'de çevrimiçi ödemeleri iade edin, ödeme sağlayıcınızın dashboardsında değil. Spwig, burada yaptığınız iadeyi göremez.

#### Kendiniz tarafından yapılan bir iadeyi kaydedin

Örneğin banka hesabına para yatırılması veya ayrı bir kart terminalinde ödeme yapılması gibi Spwig dışında müşteriye para iadesinde bulunursanız bu işlemi yapın:

1. **Siparişler > İadeler** sayfasına gidin ve **İade Ekle**'ye tıklayın
2. Siparişi, nedeni ve miktarı seçin
3. Durumu **Tamamlandı** olarak ayarlayın
4. Kaydedin

#### Ödeme sağlayıcısı cevap vermiyorsa

Bazen, bağlantı koparsa gibi nedenlerle sağlayıcının iadeyi ödediğine dair net bir bilgi yoktur. Bu durumda iade **İşlemde** olarak kalır ve Spwig'in ne yapmanı gerektiğini size söyler:

- **Aynı miktarı tekrar iade edin.** Spwig aynı iadeyi tamamlayacak ve müşteri iki kez ödeme almayacak. Bu, çoğu sağlayıcı için 20 saat geçerlidir.
- **Veya sağlayıcının dashboardsında kontrol edin.** Daha sonra **Siparişler > İadeler** sayfasına gidin, iadeyi seçin ve sağlayıcının bunu ödediğini belirtmek için ne yapmanız gerektiğini seçin.

Bununla birlikte, bu sipariş için başka bir iade yapamazsınız.

### Bir Siparişi İptal Etme

İptal etmek için:

1. **Siparişi İptal Et**'e tıklayın
2. Bir iptal nedeni seçin
3. Ürünleri tekrar stoklamayı seçin
4. Onaylayın

Müşteri otomatik olarak bildirilir ve ödeme zaten alındıysa bir iade başlatılır.

Kargolanmamış ürünler, hemen tekrar satılabilir. Eğer yanlışlıkla iptal ettiyseniz, siparişi **Beklemede** veya **İşlemde** olarak geri alın, Spwig ürünleri tekrar rezerve eder. O sırada yeterince ürün kalmazsa, siparişe özel bir not eklenir.

Eğer sipariş ödenmemişse, Spwig, ödeme sağlayıcınızla birlikte ödeme iptal eder, bu yüzden müşteri daha fazla ödeme yapamaz. Ürünler stoklara döner ve hediye kartları tekrar kullanılabilir. Voucher kodları, ödeme sağlayıcısının ödeme iptalini onaylamasıyla birlikte tekrar kullanılabilir. Ödeme, iptal etmeden önce gelmişse, Spwig size bildirir ve siparişi korur.

### Ödenmeyen Siparişler

Bazı müşteriler çevrimiçi bir ödemeyi başlatır ve tamamlamaz. Spwig, ödeme başlatıldıktan yaklaşık 24 saat sonra bu siparişleri iptal eder, bu sayede ürünler ve voucher kodları tekrar serbest kalır. Bu işlem, ödeme sağlayıcısının siparişin daha fazla ödenemeyeceğini onaylaması durumunda yapılır. Nakit veya banka transferi için bekleyen siparişler otomatik olarak iptal edilmez.

## Toplu Eylemler

Sipariş listesinden, birden fazla siparişi seçebilir ve toplu eylemler uygulayabilirsiniz:

- **İşleniyor / Kargoda / Teslim Edildi / İptal Edildi olarak işaretle** — Siparişleri tek seferde seçilen duruma taşır
- **Ödendi / Ödenmedi / Ödeme Bekleniyor olarak işaretle** — Birden fazla siparişin ödeme durumunu aynı anda günceller
- **Paketleme fişleri oluştur** — Seçilen siparişler için yazdırılabilir paketleme fişleri oluşturur
- **Ticari faturalar oluştur** — Ticari faturalar oluşturur (uluslararası gönderimler için faydalıdır)
- **Gümrük formları oluştur** — Sınır ötesi siparişler için gümrük beyan formları oluşturur
- **Lisanslar oluştur** — Dijital ürünler için lisans anahtarı oluşturmayı manuel olarak tetikler

## Kargo Belgeleri

Bir sipariş için kargo oluşturulduğunda, kargo belgeleri sipariş detay sayfasındaki **Belgeler** bölümünde kullanılabilir hale gelir:

- **Paketleme Fişi** — Kargodaki ürünlerin yazdırılabilir listesi
- **Ticari Fatura** — Uluslararası siparişler için zorunludur
- **Gümrük Formu** — Sınır ötesi gönderimler için gümrük beyanı

Belgeler, sipariş detay sayfasından PDF olarak indirilebilir veya sipariş listesinden toplu olarak oluşturulabilir.

## Sipariş Bildirimleri

Müşteriler, önemli aşamalarda otomatik olarak e-posta alır:

- **Sipariş onayı** — Sipariş verildikten hemen sonra
- **Ödeme alındı** — Ödeme onaylandığında
- **Kargo bildirimi** — Bir kargo oluşturulduğunda (takip bağlantısı içerir)
- **Teslimat onayı** — Teslim edildi olarak işaretlendiğinde

E-posta şablonlarını **Ayarlar > E-posta Yapılandırması** bölümünde yapılandırın.

## İpuçları

- Hızlı kargo sürelerini korumak için siparişleri günlük olarak işleyin.
- Dikkat gerektiren siparişlere (Bekleyen ve İşleniyor) odaklanmak için durum filtrelerini kullanın.
- Özel işleme gereksinimlerini takip etmek için dahili notlar ekleyin.
- Yüksek hacimli dönemlerde, birden fazla siparişi aynı anda güncellemek için toplu işlemleri kullanın.
- Taşıyıcı seçimini sipariş ağırlığına ve varış noktasına göre otomatikleştirmek için kargo kuralları oluşturun.