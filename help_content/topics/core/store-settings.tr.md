---
title: Mağaza Ayarlarını Yapılandırma
---

Mağaza Ayarları, mağazanızın kimliğini, yerelleştirmesini, markalaşmasını ve operasyonel tercihlerini yapılandırmak için merkezi yerdir. Başlamak için **Ayarlar > Mağaza Ayarları** bölümüne gidin.

![Mağaza ayarları genel sekmesi](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Genel Sekmesi

**Genel** sekmesi, mağazanızın temel kimlik ayarlarını içerir.

### Mağaza Kimliği

- **Mağaza Adı** — Sayfa başlıklarında, e-postalarda ve yönetim paneli başlığında görünen görüntü adı.
- **Slogan** — Mağazanızın kısa açıklaması; SEO ve sosyal paylaşım için kullanılır.
- **Site URL'si** — Mağazanızın herkese açık web adresi. Bu, e-postalarda, site haritası oluşturulmasında ve bağlantı oluşturmada kullanılır.
- **Headless mağaza vitrini URL'si** — Yalnızca müşterileri Spwig API üzerinden bağlanan ayrı bir sitede alışveriş yapan mağazalar içindir. Bu sitenin adresini girin, örneğin `https://shop.example.com`. Müşteriler orada şifre sıfırlama istediğinde, e-postadaki bağlantı o siteyi açar. Müşteriler Spwig mağaza vitrininizde alışveriş yapıyorsa boş bırakın.

### İletişim Bilgileri

- **İletişim E-postası** — Sipariş bildirimlerini alır ve müşteri iletişimlerinde gösterilir.
- **Telefon Numarası** — Alt bilgide ve e-postalarda görüntülenen isteğe bağlı destek telefon numarası.

### İş Adresi

Tam adresinizi (sokak, şehir, eyalet, posta kodu, ülke) girin. Bu, aşağıdakiler için kullanılır:
- Kargo menşei hesaplamaları
- Vergi hesaplamaları
- Yasal gereklilikler ve faturalar

## Markalaştırma

### Logo

Mağaza logonuzu yükleyin (PNG veya SVG önerilir, şeffaf arka planlı ~200x50px). Logo aşağıdaki yerlerde görünür:
- Mağaza vitrini başlığı
- E-posta şablonları
- Yönetim paneli

### Favicon

Kare bir favicon yükleyin (ICO veya PNG, 32x32px). Aşağıdaki şekilde görünür:
- Tarayıcı sekmesi simgesi
- Yer imi simgesi
- Mobil ana ekran simgesi

## Yerelleştirme

### Varsayılan Dil

Mağazanızın birincil dilini 10 desteklenen seçenek arasından seçin:

| Dil | Kod |
|----------|------|
| İngilizce | en |
| İspanyolca | es |
| Fransızca | fr |
| Almanca | de |
| Portekizce | pt |
| Japonca | ja |
| Basitleştirilmiş Çince | zh-hans |
| Geleneksel Çince | zh-hant |
| Rusça | ru |
| Arapça | ar |

Varsayılan dil, yönetim arayüzü dilini ve mağaza vitrini içeriği için yedek dili kontrol eder.

### Saat Dilimi

Doğru sipariş zaman damgaları, planlanan promosyonlar ve raporlama için mağazanızın saat dilimini seçin.

### Para Birimi

- **Varsayılan Para Birimi** — Fiyatlama ve muhasebe için birincil para birimi.
- **Çoklu Para Birimi** — Müşterilerin gerçek zamanlı döviz kurları kullanılarak otomatik dönüşümle tercih ettikleri para biriminde fiyatları görmesini sağlamak için etkinleştirin.

Ek para birimlerini **Ayarlar > Mağaza Ayarları > Para Birimi** bölümünde yapılandırın.

## E-Ticaret Ayarları

### Misafir Ödeme

Hesap oluşturmaksızın alışverişe izin verin:
- Daha hızlı ödeme akışı
- İlk kez alışveriş yapanlar için daha düşük sürtünme
- Daha az müşteri verisi toplanması

### Hesap Oluşturma Zamanlaması

Müşterilerin ne zaman hesap oluşturmaya yönlendirileceğini kontrol edin:

| Seçenek | Açıklama |
|--------|-------------|
| **Satın Alma Sonrası (Önerilen)** | Başarılı bir siparişten sonra hesap oluşturma için yönlendirme yapın — en iyi dönüşüm için satın alma sonrası iyi niyeti kullanır |
| **Ödeme Sırasında** | Ödeme işlenmeden önce hesap oluşturun |
| **Ödeme Öncesi** | Alışveriş yapmadan önce hesap gerektirin (önerilmez — dönüşümü azaltır) |

Kaydolmanın faydalarını açıklamak için özel bir **Hesap Oluşturma Mesajı** da ayarlayabilirsiniz.

### Stok Varsayılanları

- **Stok Takibi** — Stok takibini küresel olarak etkinleştirin
- **Düşük Stok Eşiği** — Düşük stok uyarılarının yönetim e-postasına gönderildiği stok seviyesi (varsayılan: 10 birim)

### Stok Zekası

![Varsayılan Yeniden Sipariş Hazırlık Süresi, Güvenlik Stok Çarpanı, Hız Hesaplama Penceresi, Varsayılan Olarak İadeye İzin Ver ve Düşük Stok Uyarı Sıklığı alanlarını gösteren Stok Zekası kartı](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Bu ayarlar, otomatik yeniden sipariş, güvenlik stoku ve satış hızı hesaplamalarını ayarlar ve stokta yok ile düşük stok durumlarının nasıl ele alındığını kontrol eder.

- **Varsayılan Yeniden Sipariş Hazırlık Süresi (Gün)** — Sipariş verildikten sonra tedarikçinizden yeniden stok alımının tipik olarak kaç gün sürdüğünü belirtir (varsayılan: 14).

Tahminleme, yeni stok gelmeden önce stok tükenmesini önlemek için *şu an* yeniden sipariş verilmesi gereken ürünleri işaretlemek için bunu kullanır.
- **Güvenli Stok Çarpanı** — Beklenen talebin üzerine uygulanarak satış patlamalarını veya tedarikçi gecikmelerini emen bir tampon.

Örneğin, `1.5` çarpanı, hesaplanan güvenli stokunuzun üzerine %50'lik bir tampon ekler; `2.0` ise bunu ikiye katlar.

Stok tükenmesinin maliyetli olduğu ürünler (en çok satanlar, mevsimsel ürünler) için bunu artırın; fazla sipariş vermek istemediğiniz yavaş hareket eden stoklar için ise düşürün.
- **Hız Hesaplama Penceresi (Gün)** — Spwig'in her bir ürünün satış hızını hesaplamak için kullandığı geriye dönük pencere; bu da yeniden sipariş önerilerini ve stok gün sayısını belirler (varsayılan: 30).

Kısa bir pencere, son talep değişimlerine daha hızlı tepki verir; uzun bir pencere ise mevsimsel patlamaları yumuşatarak tek bir yoğun haftanın tahmini bozmasını engeller.
- **Varsayılan Olarak İade Siparişlerine İzin Ver** — Yeni oluşturulan ürünlere uygulanan başlangıç iade siparişi ayarı (varsayılan olarak kapalı).

Her ürün, kendi ürün sayfasında bu ayarı bireysel olarak geçersiz kılabilir ve mevcut ürünler zaten sahip oldukları ayarı korur — bu ayarı değiştirmek yalnızca yeni ürünlerin başlangıçta sahip olduğu varsayılanı değiştirir, kataloğunuzu geriye dönük olarak güncellemez.
- **Düşük Stok Uyarı Sıklığı** — Spwig mobil uygulamanızın düşük stok hakkında ne sıklıkla bilgilendirileceğini belirtir: **Gerçek Zamanlı**, bir ürün düşük stok eşiğini aştığı anda bir bildirim gönderir; **Günlük Özet** ve **Haftalık Özet** ise o zaman çizelgesinde o anda düşük stokta olan tüm ürünleri özetleyen tek bir bildirim gönderir.

Bu ayar yalnızca **Düşük Stok Uyarıları** (aşağıdaki E-posta Ayarları) etkinleştirildiğinde geçerlidir — uyarılar kapalıyken hiçbir sıklıkta bildirim gönderilmez.

### Belgeler ve Faturalama

![Vergi Kimlik No / KDV No, Fatura Alt Metni, Paketleme Fişi Alt Metni ve Belge Logo Genişliği alanlarının örnek değerlerle doldurulmuş Belgeler ve Faturalama kartı](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Bu alanlar, Spwig'in siparişler için oluşturduğu faturaları ve paketleme fişlerini doldurur — örneğin bir satıcı PDF fatura indirip e-posta ile gönderdiğinde veya bir gönderim için paketleme fişi bastığında.

- **Vergi Kimlik No / KDV No** — İşletmenizin vergi kimlik numarası. Yerel vergi belgeleme gereksinimlerini karşılaması için oluşturulan faturalarda basılır.
- **Fatura Alt Metni** — Oluşturulan her faturanın altında görünen serbest metin. Yaygın kullanımlar: ödeme koşulları ("30 gün içinde ödeme yapılmalıdır"), bir teşekkür mesajı veya banka havalesi detayları.
- **Paketleme Fişi Alt Metni** — Oluşturulan her paketleme fişinin altında görünen serbest metin. Yaygın kullanımlar: iade talimatları veya depoya/yerine getirme ekibine bir not.
- **Belge Logo Genişliği (px)** — Oluşturulan PDF faturalarda ve paketleme fişlerinde görünen mağaza logonuzun genişliği (varsayılan: 200px). Yükseklik orantıları korumak için otomatik olarak ölçeklenir. Logo görselinin kendisi **Logo** (yukarıdaki Marka Kimliği) ayarından gelir — SVG logolar PDF belgelerde çizilmez, bu nedenle mağaza vitrininde vektörel sanat kullanıyorsanız logonuzun PNG veya JPG sürümünü yükleyin.

## E-posta Ayarları

E-posta teslimat ayarlarını **Ayarlar > E-posta Hesapları** ve **Ayarlar > E-posta Şablonları** içinde yapılandırın. Tam ayrıntılar için [E-posta Yapılandırması](/help/email-configuration) sayfasına bakın.

Mağaza Ayarlarında kullanılabilir ana e-posta ayarları:

- **Sipariş Onay E-postaları** — Otomatik onay e-postalarını aç veya kapat
- **Kargo Bildirim E-postaları** — Kargo güncelleme bildirimlerini aç veya kapat
- **Düşük Stok Uyarıları** — Stok eşiğin altına düştüğünde yönetici e-postasına uyarı gönder
- **E-posta Teslimat Modu** — Canlı (normal teslimat), Duraklatıldı (tüm e-postaları beklet) veya Yalnızca Kaydet (kaydet ama asla gönderme)
- **Test Yönlendirme E-postası** — Test için tüm giden e-postaları tek bir adrese yönlendir

## Güvenlik Ayarları

### İki Faktörlü Kimlik Doğrulama (2FA)

İşçilerin iki faktörlü kimlik doğrulaması kullanmalarını kontrol edin:

| Ayar | Açıklama |
|------|----------|
| **Opsiyonel** | İşçiler 2FA'yı etkinleştirebilir ama gerekli değildir |
| **Tavsiye Edilir** | İşçiler 2FA kurulumunu yapmaları konusunda bir dizi uyarı görür |
| **Zorunludur** | 2FA etkinleştirilene kadar işçiler yöneticiye erişemez |

- **İzin Verilen Süre (Gün)** — 2FA kurulumunun zorunlu hale getirilmesinden sonra işçilerin ne kadar gününün 2FA kurulumu için olduğunu belirtir
- **Güvenli Cihazlara İzin Ver** — Belirli sayıda gün için tanıdık cihazlarda 2FA doğrulamasını atlayabilirler

Birinin hesabında 2FA varsa, şifre tek başına onu oturum açmaz. Kod girmeye veya güvenli bir cihaz kullanmaya kadar, her yerde oturumlu kalmazlar, hem mağaza dükkanında hem de mobil uygulamada. Birisi 2FA'yı açtığında, kullandığı tarayıcıda oturumlu kalır ve diğer tarayıcılar ve mobil uygulama ile tekrar oturum girmek zorundadır.

Nokta satış (POS) sistemi hariçtir: personel, şifreleriyle bir POS terminaline girer ve bu oturum, yöneticiyi açmaz.

## Çerez Onayı

Mağaza ziyaretçilerine gösterilen çerez onayı bannerını yapılandırın:

- **Çerez Onayı Etkin** — Çerez bannerını göster veya gizle
- **Banner Pozisyonu** — Ekran üzerindeki bannerin nerede görüneceğini belirtir (alt bar, köşe popupı vb.)
- **Onay Modu** — Basit bir duyuru, tercih edilen veya tercih edilme
- **Banner Başlığı ve Metni** — Ziyaretçilere gösterilebilecek özelleştirilebilir başlık ve açıklama
- **Kategori Açıklamaları** — Analitik, pazarlama ve işlevsel çerezler için ayrı ayrı açıklamalar

Tüm banner metin alanları, çok dilli mağazalar için çeviri destekler.

## İletişim

**İletişim** sekmesi, mağaza sitenizin pazarlama e-postası ve SMS için gerekli onayları nasıl alacağını, doğrulayacağını ve müşterilerin bunları nasıl yönetebileceğini kontrol eder. Bu ayarlar, GDPR için e-posta ve TCPA için SMS için yasal uyumunuzu şekillendirir, bu nedenle lütfen açıklamadan önce kendi hukuk danışmanınızla inceleyin — Spwig, danışmanlık vermez, sadece kontrolleri sağlar.

![İletişim sekmesi, E-posta Pazarlama Onayı, Tercihler & İptal, ve SMS Onayı kartlarını gösterir](/static/core/admin/img/help/store-settings/communications-tab.webp)

### E-posta Pazarlama Onayı

- **Pazarlama E-postaları İçin Çift Onay Etkin** — Açık olduğunda, bir müşteri pazarlama e-postasına kayıt olursa, Spwig ona herhangi bir pazarlama mesajı göndermeden önce onay e-postası gönderilir. Bu e-postada bir bağlantıya tıklamaları gerekir. Kapalı olduğunda, pazarlama onayı kutusunu işaretlemek yeterlidir. GDPR en iyi uygulamalarına uygun olarak varsayılan olarak etkindir.
- **Varsayılan Pazarlama Onay Durumu** — Yeni oluşturulan müşteri hesapları için uygulanacak ilk pazarlama onay durumu. Varsayılan olarak kapalıdır (GDPR opt-out), bu nedenle yeni müşteriler pazarlama e-postasına aktif olarak kaydolana kadar devre dışıdır.

Çift onay etkinse, onaylamak, onaylama e-postası gönderir ve müşteri onaylama bağlantısına tıklamadan önce, pazarlama mesajları onları atlar — işlem e-postaları (sipariş onayları, kargo güncellemeleri, şifre sıfırlama) bu ayar tarafından etkilenmez.

### Tercihler & İptal

- **Müşteri Tercih Merkezini Etkinleştir** — Açık olduğunda, müşteriler hesap dashboard'larından bağımsız bir sayfadan e-posta ve SMS tercihlerini yönetebilir. Kapalı olduğunda, bu sayfa ve destekleyici API'si mevcut değildir ve dashboard bağlantısı gizlenir. Her iki durumda da e-postalarınızdaki tek tıkla iptal bağlantıları çalışır — bu, uyumluluk için gerekli olan ve bu geçişin etkisi olmayan bir kaçık deliktir.
- **İptal Nedenlerini Topla** — Açık olduğunda, tek tıkla iptal sayfası müşteriye kısa bir neden sorar: *Çok fazla e-posta alıyorum*, *İçerik bana ait değil*, *Bunu kaydolmadım*, *Artık ilgilenmiyorum*, veya *Diğer*. Müşterinin seçtiği neden, onay incelemesi kayıtlarına kaydedilir ve zamanla iptal kalıplarını inceleyebilirsiniz.

### SMS Onayı

Tüm markdown formatlamasını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.

- **SMS Doğrulaması Zorunlu** — Açıkken (varsayılan), bir müşteri, Spwig onlara herhangi bir SMS göndermeden önce (pazarlama mesajları dahil) telefon numarasını tek kullanımlık bir kodla doğrulamalıdır.

Kapalıyken, SMS onay kutusunu işaretlemek gönderimlere başlamak için tek başına yeterlidir.

Bu varsayılan değer, TCPA güvenliği için **açık** olarak değiştirildi — yalnızca kayıt akışınızda başka bir doğrulama adımı varsa kapatın.

## Bakım Modu

Mağazanızı geçici olarak çevrimdışı almak için bakım modunu etkinleştirin:
- Ziyaretçilere özel bir bakım mesajı görüntüler
- Tamamen markalı bir bakım deneyimi için Sayfa Oluşturucu'da oluşturulan bir **Bakım Sayfası** bağlantısı verebilirsiniz
- Erişimi yalnızca yönetici kullanıcılarla sınırlar
- Büyük güncellemeler veya geçişler sırasında faydalıdır

## Sosyal Medya

Mağazanızın sosyal medya profillerini bağlayın. Bunlar alt bilgi ve e-posta şablonlarında görünür:

- **Facebook URL**
- **Twitter URL**
- **Instagram URL**
- **LinkedIn URL**

## SEO Varsayılanları

Sayfaların kendi SEO ayarları olmadığında kullanılan varsayılan meta etiketlerini ayarlayın:

- **Meta Başlık** — Varsayılan sayfa başlığı (en fazla 60 karakter)
- **Meta Açıklama** — Arama sonuçlarında görünen varsayılan açıklama (en fazla 160 karakter)
- **Meta Anahtar Kelimeler** — Varsayılan virgülle ayrılmış anahtar kelimeler

## Vergi Ayarları

Vergi tahsilatını **Ayarlar > Vergi Ayarları** bölümünde yapılandırın:

1. **Hesaplama Yöntemi** — Kargo adresine, fatura adresine veya mağaza konumuna göre
2. **Vergi Oranları** — Bölge ve ürün vergi sınıfına göre oranları tanımlayın
3. **Vergi Görünümü** — Fiyatları vergi dahil, vergisiz veya her ikisini birden gösterin

## İpuçları

- Herhangi bir sipariş işlemeden önce zaman diliminizi doğru ayarlayın — bu, tüm zaman damgalarını ve raporları etkiler.
- Dönüşüm oranlarını artırmak için misafir alışverişi etkinleştirin.
- Doğru kargo ve vergi hesaplamaları için işletme adresinizi doldurun.
- Profesyonel ve markalı bir deneyim için hem logo hem de favicon yükleyin.
- En iyi kayıt oranları için **Satın Alma Sonrası** hesap oluşturma zamanlamasını kullanın.
- Mağaza yönetiminizi korumak için personel için iki faktörlü kimlik doğrulama zorunluluğunu etkinleştirin.
- Yayına geçmeden önce **Test Yönlendirme E-postası** ayarını kullanarak e-posta akışlarını test edin.
- **Varsayılan Yeniden Sipariş Hazırlık Süresi**ni en yavaş düzenli tedarikçinize göre ayarlayın — yeniden sipariş tahmini, bu tek değeri tüm kataloğunuzda uygular, bu nedenle en uzun hazırlık süresine sahip ürünleriniz lehine hata yapın.
- Sık promosyonlar veya stok yenilemeleri yapıyorsanız ve tahminlemenin son birkaç günün satışlarına hızlı tepki vermesini istiyorsanız **Hız Hesaplama Penceresi**ni kısaltın; talebin daha kararlı ve tepe noktasına daha az yatkın bir görünümü için uzatın.
- **Varsayılan Olarak Stok Dışı Siparişlere İzin Ver** seçeneğini açarsanız, bunun yalnızca değişiklikten *sonra* oluşturulan ürünler için başlangıç noktasını ayarladığını unutmayın — mevcut kataloğunuzda da stok dışı siparişlerin etkinleştirilmesini istiyorsanız mevcut ürünleri tek tek gözden geçirin.
- **Düşük Stok Uyarı Sıklığı**nı stok yönetimini ne kadar aktif yaptığınıza göre ayarlayın: her stok tükenme riskinin acil dikkat gerektirdiği hızlı hareket eden kataloğlar için **Gerçek zamanlı**, daha büyük bir katalogda uyarı yorgunluğunu önlemek için **Günlük Özet** veya **Haftalık Özet**.
- İlk gerçek fatura bir müşteriye gitmeden önce **Vergi Kimlik No / KDV Numarası**nızı ve alt bilgi metninizi doldurun — her iki alan da varsayılan olarak boştur.
- **Logonuz** bir SVG ise, bir PNG veya JPG sürümünü de yükleyin — **Belge Logo Genişliği**, Spwig'in oluşturulan faturalarda ve paket fişlerinde SVG sanat eserlerini çizememesi nedeniyle PDF'ler üzerinde hiçbir etkiye sahip değildir.
- Pazarlama e-postaları için **Çift Onay Etkinleştir** seçeneğini, kapatmak için belirli bir nedeniniz olmadıkça açık bırakın — bu, GDPR için daha güvenli varsayılan değerdir ve doğrulanmamış adresleri pazarlama gönderilerinizden uzak tutarak gönderici itibarınızı korur.
- **Varsayılan Pazarlama Onay Durumu**nu kapalı bırakın.

Yeni hesaplar için pazarlama onayının önceden işaretlenmesi, bir müşterinin bunu teknik olarak geri işaretleyebilse bile GDPR onay gereksinimini zayıflatır.
- **Müşteri Tercih Merkezi'ni Etkinleştir** ayarını yalnızca hesap panelinizi basitleştirmek için devre dışı bırakmayın — bu ayar olmadan müşteriler hâlâ tek bir mesaj türünden ayrılabilir, ancak tercihleri ince ayar yapma yeteneğini kaybederler (ör. kargo güncellemelerini koruyup bülteni bırakmak).
- Kayıt akışınız telefon numaralarını başka bir yolla zaten doğruluyorsa (ör. SMS tabanlı giriş) **SMS Doğrulama Zorunlu** ayarını açık bırakın — bu ayar özellikle TCPA kuralları içinde kalmanızı sağlamak için mevcuttur.

## Sorun Giderme

**Değişiklikler mağazada görünmüyor:**
- Tarayıcı önbelleğinizi temizleyin
- Yönetim panelinden önbellek temizleme çalıştırın
- Bakım modunun yanlışlıkla etkinleştirilip etkinleştirilmediğini kontrol edin

**E-postalar gönderilmiyor:**
- E-posta yapılandırmasında e-posta sağlayıcı ayarlarınızı doğrulayın
- **E-posta Teslimat Modu**nun **Canlı** olarak ayarlandığından emin olun
- E-postaların gerçek alıcılara gönderilmesini istiyorsanız **Test Yönlendirme E-postası** alanının boş olduğundan emin olun

**Para birimi dönüşümü çalışmıyor:**
- Döviz kuru sağlayıcınızın bağlı olduğunu doğrulayın
- Döviz kuru ayarlarında API kimlik bilgilerini kontrol edin
- Kur oranlarını manuel olarak güncellemeyi deneyin

**Pazarlama e-postaları onay veren müşterilere ulaşmıyor:**
- **Pazarlama E-postaları için Çift Onay Etkinleştir** ayarının açık olup olmadığını kontrol edin — eğer açıksa, pazarlama gönderimleri yeniden başlamadan önce müşterinin doğrulama e-postasındaki onay bağlantısına tıklaması gerekir
- Müşterinin onay e-postasını spam/çöp klasöründe kontrol etmesini isteyin
- Müşterinin pazarlama onayının tercihlerinde hâlâ açık olduğunu doğrulayın — bir ayrılma tıklaması bunu tekrar kapatır

**Müşteriler tercih merkezini bulamadıklarını söylüyor:**
- **Müşteri Tercih Merkezi'ni Etkinleştir** ayarının açık olduğundan emin olun — kapalıyken, panel bağlantısı gizlenir ve sayfa tasarım gereği kullanılamaz
- Bu ayardan bağımsız olarak, herhangi bir pazarlama e-postasındaki ayrılma bağlantısı her zaman çalışır, bu nedenle müşterileri oraya yönlendirin