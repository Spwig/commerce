---
title: POS ile Başlamak
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS dashboard as it appears on a fresh install with no terminals registered
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Payment provider wizard first step showing available provider options
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Warehouse list showing a store location with the POS toggle enabled
  save-to: core/static/core/admin/img/help/pos/
-->

Spwig POS, herhangi bir tablet veya tarayıcıyı ürün kataloğunuza, envanterinize ve sipariş geçmişinize bağlı tam bir mağaza kasa sistemi haline getirir. Bu liste, yeni bir kurulumdan ilk satışı gerçekleştirmeye kadar size götürür. Her bir adım, detaylı bilgi almak isterseniz ayrılmış bir konuya sahiptir.

![POS Dashboard](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## 1. Adım: Mağaza konumu için POS'u Etkinleştirin

POS terminalleri, fiziksel bir mağaza konumuna bağlıdır. Spwig'de, mağaza konumları, retail konumu olarak işaretlenmiş depolardır.

1. Admin yan panelinde **Katalog > Depolar**'a gidin.
2. Mağaza olarak kullanmak istediğiniz depoyu açın ya da yeni bir tane oluşturun.
3. **Retail konumu** geçişini kontrol edin ve bir **POS görüntüleme adı** girin (örneğin, "High Street Mağazası"). Bu isim, faturalarda ve terminal seçicisinde görünür.
4. Depoyu kaydedin.

Birden fazla mağaza varsa ya da bölgesel raporlama için gruplamak istiyorsanız, önce **POS > Mağaza Grupları**'nda bir **Mağaza Grubu** oluşturun, ardından her depoyu bu gruba atayın. Mağaza grupları, gruptaki tüm konumlar tarafından devralınan paylaşılan bir para birimi, saat dilimi ve fatura şablonu belirlemenize olanak tanır.

## 2. Adım: POS erişimine sahip en az bir personel hesabı oluşturun veya kontrol edin

Personel, Spwig admin'i için kullandıkları kimlik bilgileriyle POS'a girer. Herhangi bir personel hesabı, **Aktif** durumu ve en az `pos_admin` izni varsa POS'a erişebilir.

Erişim kontrolü veya izin vermek için, **Ayarlar > Personel Yönetimi**'e gidin, personel hesabını açın ve onunla ilgili POS rolünün atandığını onaylayın. POS hesabı için ayrı bir hesap gerekmez.

> **Tümde iki faktörlü giriş:** bir hesap iki faktörlü giriş kullanıyorsa, kasa şifreden sonra oturum açma kodunu doğrulayıcı uygulamadan isteyecek. Bir kurtarma kodu da olabilir.

## 3. Adım: İlk POS terminalinizi kaydedin

Bir terminal, tek bir kasa veya cihaz temsil eder. Admin'de kaydeder, ardından bir adet tek seferlik eşleme kodu kullanarak fiziksel cihazı eşleştirirsiniz.

1. **POS > POS Terminal'leri**'ne gidin ve **+ POS Terminali Ekle**'ye tıklayın.
2. Terminal için bir isim verin (örneğin, "Ön Kasa") ve 1. adımda etkinleştirdiğiniz mağaza konumuna atayın.
3. Terminali kaydedin. Spwig, bir **8 karakterli eşleme kodu** üretir — terminalin detay sayfasında göreceksiniz.
4. Kasa olarak kullanmak istediğiniz cihazda, tarayıcıyı açın ve /pos/ adresine gidin.
5. İstendiğinde eşleme kodunu girin. Cihaz artık bu terminal ile eşleştirilmiştir.

Eşleme kodu tek kullanımlık bir koddur. Bir cihazı yeniden eşleştirmeniz gerekirse, admin'de terminali açın ve **Eşleme kodunu Yeniden Oluştur**'a tıklayın.

Donanım yapılandırması seçenekleri (fatura yazıcısı, barkod tarayıcısı, nakit dolabı) için [POS Terminal Kurulumu](pos-terminal-setup) sayfasına bakın.

## 4. Adım: Ödeme sağlayıcısını yapılandırın

Ödeme sağlayıcısı, karta okuyucuları için bir ödeme ağına (örneğin, Stripe Terminal veya Square) bağlanır. Kimlik bilgilerinizi girmek için 5 adımlık kurulum sihirbazını kullanın.

1. **POS > Ödeme Sağlayıcıları**'na gidin ve **Sağlayıcıyı Yapılandır**'a tıklayın.
2. Sihirbaz, /admin/pos/terminal-provider/wizard/step1/ adresinde açılır.

![Ödeme Sağlayıcısı Sihirbazı](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Lütfen sağlayıcınızı seçin (örneğin **Stripe Terminal**) ve tüm beş adımı boyunca ekran üzerindeki talimatları takip edin: sağlayıcı seçin → kurulum talimatları → kimlik bilgilerini girin → bağlantı testi → konumu yapılandırın.
4.
Yeşil bir **Bağlantılı** etiketi entegrasyonunun aktif olduğunu doğrular.

Sadece nakdi ve manuel kart girişi gerekiyorsa, sağlayıcı olarak **Manuel** seçin — kimlik bilgisi gerekmez.

Her bir desteklenen sağlayıcı için ayrıntılı kimlik bilgisi alanları için lütfen [POS Ödeme Sağlayıcısı Kurulumu](pos-payment-provider-setup) sayfasına bakın.

## Adım 5: Bir kart okuyucusu eşleştirmek

Bir ödeme sağlayıcısı bağlıyken, 3 adımlık okuyucu sihirbazını kullanarak fiziksel bir kart okuyucusunu bir terminalinize eşleştirebilirsiniz.

1. **POS > Kart Okuyucuları** sayfasına gidin ve **Okuyucu Ekle**'ye tıklayın.
2. Okuyucu sihirbazı /admin/pos/reader/wizard/step1/ adresinde başlar.
3. Sağlayıcınızı seçin ve okuyucunun ekranında görünen kodu girerek **Yeni Cihaz Kaydet**'i (veya zaten sağlayıcı ile kayıtlı olan okuyucuları tespit etmek için **Mevcut Olanı Ara**'yı seçin (Spwig, sağlayıcı ile zaten kayıtlı olan okuyucuları çeker).
4. Son adımda, 3. adımda oluşturduğunuz terminalin okuyucuyu atamasını sağlayın.

Her terminal için yalnızca bir adet kart okuyucusu atanabilir. Kart okuyucularını her zaman Kart Okuyucuları listesinden yeniden atayabilirsiniz.

## Adım 6: Fatura tasarımlarınızı oluşturun (birinci gün için gerekli değil)

Spwig, varsayılan bir fatura şablonu otomatik olarak oluşturur. Fatura şablonunu dokunmadan satış yapmaya başlayabilirsiniz — varsayılan, mağaza adınızı, adresinizi, ayrıntılı satışları, ödeme yöntemini ve "Lütfen alışverişin için teşekkür ederiz!" yazısını içeren bir alt bilgi yazar.

Özelleştirmeye hazır hale gelmek için lütfen **POS > Fatura Şablonları** sayfasına gidin. Seçenekleriniz logosu, vergi kimlik numaranız, QR kodu tanıtımı, iade politikası ve kağıt genişliği (termal yazıcılarda 58mm veya 80mm) olur. Her mağaza veya mağaza grubu için ayrı ayrı şablonlar oluşturabilirsiniz.

## Adım 7: İlk shift'inizi açın

Shift'ler, satışları kimin işlemiş olduğunu ve kasada ne kadar nakit olacağını takip eder. Kasiyerler, POS'un kendisinde shift'leri açar ve kapatır.

1. Eşleştirilmiş cihazda, /pos/ adresine gidin ve personel kimlik bilgilerinizle oturum açın.
2. Terminal ve mağaza konumunu seçin.
3. Spwig size **açılış float'ını** sayar — kasada zaten bulunan nakit miktarını girin (kasa boşsa 0 girin).
4. **Shift'i Aç**'a tıklayın. Kasa satış yapmaya hazırdır.

Shift'ler, nakit hareketleri ve dengeleme raporları hakkında daha fazla bilgi için lütfen [POS Shift'leri Yönetme](pos-shifts) sayfasına bakın.

## Adım 8: İlk satışınızı yapın

Bir shift açıkken, satış yapmak kolaydır:

1. Ürünleri isimlerine göre arayın, barkodu tarayın ya da kategorilere bakarak sepete ürün ekleyin.
2. Gerekirse bir indirim veya hediye kodu uygulayın.
3. Ödeme yapmaya başlamak için **Öde**'ye tıklayın. Ödeme yöntemi (nakit, okuyucu aracılığıyla kart veya parçalı ödeme) seçin.
4. Kart ödemeleri için, okuyucu müşteriye kartını tıklatmasını veya kartını sokmasını ister.
5. Fatura otomatik olarak basılır (veya dijital fatura seçeneği sunulur). Sipariş, sipariş tarihinizde anlık olarak sipariş geçmişinize kaydolur.

## Adım 9: Günü sonunda shift'i kapatın

Bir shift'i kapatmak, kasanın kilidini açar ve dengeleme özeti üretir.

1. POS menüsünden **Shift'i Kapat**'a tıklayın.
2. Kasadaki nakit miktarını sayın ve istenilen miktarı girin.
3. Spwig, açılış float'ı, nakit satışları ve shift boyunca olan herhangi bir nakit hareketlerine göre beklenen nakit miktarını hesaplar ve farkı size gösterir.
4. Onaylayın. Shift raporu, admininizdeki **POS > Shift'ler** bölümünde kaydedilir ve görünür hale gelir.

Gün boyu kasadan kaldırılan veya eklenen nakit miktarlarını **nakit hareketleri** (shift menüsünden) olarak kaydetmelisiniz — bu, dengelemenizde doğru olur.

## İpuçları

- İşe girişinizin ilk gününe kadar 1'den 5'e kadar adımları tamamlayın.

Tüm markdown formatını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.

6 ile 9. adımlar aynı günde yapılabilir.
- Kuvvetli ama unutulmaz bir personel şifresi kullanın — POS personeli kasiyede kimlik bilgilerini girer, bu yüzden çok karmaşık şifreler onları yavaşlatır.
- Kart okuyucusu çevrimiçi görünmüyorsa, **Kart Okuyucuları** sayfasında **Okuyucuları Senkronlaştır** butonuna tıklayın ve sağlayıcınızdan en yeni durumu alın.
- İşinizin yoğun olduğu dönemden önce bir $0.01 test işlemiyle tam akışı (shifti aç → satış yap → fatura al → shifti kapat) test edin.
- POS, temel nakdi satışlar için çevrimdışı çalışır.

Kart terminali ödemeleri, onaylamak için internet bağlantısına gerek duyarken.
- Aynı mağaza konumunda birden fazla terminal olabilir — adminde yeni bir terminal kaydı ekleyin ve farklı bir cihaza eşleyin.