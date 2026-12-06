---
title: Abonelik Planları
---

Abonelik planları, ürünleriniz için tekrarlayan faturalandırma sunmanızı sağlar — tüketilebilir ürünler, hizmetler, küratörlü kutular veya müşterilerin tekrar tekrar satın aldığı herhangi bir ürün için idealdir. Bu kılavuz, planları nasıl oluşturacağınızı ve yapılandıracağınızı, fiyatlandırma kademelerini nasıl ayarlayacağınızı, deneme sürelerini nasıl ekleyeceğinizi ve isteğe bağlı ek hizmetleri nasıl bağlayacağınızı açıklar.

## Başlarken

Yönetim kenar çubuğunda **Abonelikler > Abonelik Planları** bölümüne gidin. Plan listesi, tüm planlarınızı fiyatlandırma modeli, aktif abone sayısı ve görünürlük durumuyla birlikte gösterir.

![Abonelik planları listesi](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Yeni bir plan oluşturmak için **Sihirbazla Oluştur** düğmesine tıklayın — bu, plan oluşturma sihirbazını açar ve sizi kurulumda adım adım yönlendirir. Yanındaki **+ Plan Ekle** düğmesi, her şeyi elle yapılandırmayı tercih eden satıcılar için boş bir form açar.

Tek başına bir plan satın alınabilir değildir — bir şablondur. Burada oluşturduktan sonra, müşterilerin gerçekten abone olabilmesi için bunu ürünün **Abonelikler** sekmesinden (yalnızca Basit, Değişken ve Dijital ürünler) bir veya daha fazla ürüne bağlayın. Bu adım için [Ürünleri Abonelik Olarak Satma](/help/selling-products-as-subscriptions) bölümüne bakın.

## Plan düzenleyicisi

Mevcut bir planı açmak (listeden adının üzerine veya kalem simgesinin üzerine tıklamak), sizi plan düzenleyicisine götürür. Başlık, plan adını, fiyatlandırma modelini, **Aktif**/**Pasif** ve **Herkese Açık**/**Özel** durum rozetlerini ve oluşturulma tarihini gösterir. Başlığın sağ üst köşesindeki iki düğme değişikliklerinizi kaydeder — onay dairesi simgesi kaydeder ve listeye döner, düz onay simgesi kaydeder ve düzenlemeye devam edebilmeniz için sayfada kalmanızı sağlar.

Başlığın altında, bir istatistik şeridi planı bir bakışta özetler: **Aktif Abonelikler**, **Fiyatlandırma Kademeleri**, **Ek Hizmetler** ve **Toplam Gelir**.

Formun geri kalanı beş sekmeye ayrılmıştır:

| Sekme | İçeriği |
|-----|-------------------|
| **Genel** | Plan Bilgileri (ad, slug, açıklama) ve Durum (aktif/herkese açık) |
| **Fiyatlandırma** | Fiyatlandırma Yapılandırması, Deneme Süresi ve Sınırlar & Kısıtlamalar |
| **Kademeler & Ek Hizmetler** | Fiyatlandırma Kademeleri ve Ek Hizmetler düzenleyicileri |
| **Yaşam Döngüsü** | İptal Politikası ve Plan Değişikliği Davranışı |
| **Gelişmiş** | Sağlayıcı Entegrasyonu ve İstatistikler |

Aşağıdaki bölümler, her sekmenin ayarlarını adım adım açıklar. Doğrudan **+ Plan Ekle** düğmesinden (sihirbazdan değil) tamamen yeni bir plan oluşturduğunuzda, sekmeler yerine tek bir kaydırılabilir formda aynı alanlar görünür — tam sekmeli düzenleyiciyi almak için planı bir kez kaydedin ve yeniden açın.

## Plan bilgileri (Genel sekmesi)

**Plan Bilgileri** kartı, planınızın temel kimliğini alır.

- **Plan Adı** — Müşterilerin abone olurken gördüğü ad. Diğer mağaza dilleri için çeviriler eklemek için küre simgesine tıklayın.
- **Slug** — Adan otomatik olarak oluşturulan, URL dostu bir tanımlayıcı (ör. `premium-plan`). Bu, dahili olarak ve entegrasyonlarda kullanılır.
- **Açıklama** — Planın neleri içerdiğini açıklayan isteğe bağlı metin. Çevirileri destekler.

Aynı sekmedeki **Durum** kartı, **Aktif** ve **Herkese Açık** anahtarlarını kontrol eder — aşağıdaki [Görünürlük ve durum](#visibility-and-status) bölümüne bakın.

![Plan düzenleyicisinin Genel sekmesi](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Fiyatlandırma modeli (Fiyatlandırma sekmesi)

**Fiyatlandırma Yapılandırması** kartı, bu plan için fiyatlandırmanın nasıl yapılandırılacağını kontrol eder:

| Fiyatlandırma Modeli | En Uygun Olduğu Alan |
|---------------|----------|
| **Kademeli Fiyatlandırma** | Daha uzun vadeler için indirimlerle aylık, üç aylık ve yıllık taahhüt seçenekleri sunmak |
| **Miktar Bazlı** | Toplamın miktara göre ölçeklendiği koltuk başına veya kullanıcı başına fiyatlandırma (ör. ekip lisansları) |
| **Sabit Fiyat** | Değişkenlik olmadan tek bir sabit fiyat |

**Miktar Bazlı** planlar için, **Miktar İzin Ver** seçeneğini işaretleyin ve **Minimum Miktar**ı (gerekli minimum koltuk sayısı) ve isteğe bağlı olarak bir abonenin satın alabileceği koltuk sayısını sınırlamak için **Maksimum Miktar** ayarlayın.

![Plan editörünün Fiyatlandırma sekmesi](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Fiyatlandırma kademeleri (Kademeler ve Ekler sekmesi)

Fiyatlandırma kademeleri, bu planda müşterilere sunulan faturalandırma sıklığını ve indirim seçeneklerini tanımlar. Bunları, **Kademeler ve Ekler** sekmesindeki **Fiyatlandırma Kademeleri** kartına, Ekler editörünün yanında ekleyin.

Her kademenin şu alanları vardır:

- **Kademe Adı** — Müşterilere gösterilen etiket (ör. `Aylık`, `Yıllık — %20 Tasarruf`). Çevirileri destekler.
- **Faturalandırma Döngüsü** — Müşteriden tahsilatın ne sıklıkla yapılacağı: Günlük, Haftalık, Aylık, Çeyreklik, Yarı Yıllık veya Yıllık.
- **Faturalandırma Aralığı** — Faturalandırma döngüsünün çarpanı. Her 2 ayda bir fatura kesmek için Aylık ile birlikte `2` olarak ayarlayın.
- **İndirim Yüzdesi** — Bu kademede ürün fiyatına uygulanan indirim. Tam fiyat için `0`, %20 indirim için `20` olarak ayarlayın. Bu indirim, ürünün kendisindeki herhangi bir indirimli fiyatın üzerine eklenir.
- **Varsayılan Kademe** — Müşteriler abonelik seçeneklerini görüntülerken bir kademenin önceden seçilmesini sağlamak için bir kademe olarak işaretleyin.

İndirim, yalnızca yenilemelerde değil, müşterinin ilk faturalandırma döngüsünden itibaren uygulanır — %20 indirimli bir kademe, birinci günden itibaren (planın deneme süresi varsa, deneme sonrası ilk tahsilattan itibaren) %20 indirimle tahsilat yapar.

### Örnek: üç seçenekli kademeli plan

Bir "Kahve Kulübü" abonelik planı için:

| Kademe Adı | Faturalandırma Döngüsü | İndirim |
|-----------|---------------|----------|
| Aylık | Aylık | %0 |
| Çeyreklik — %10 Tasarruf | Çeyreklik | %10 |
| Yıllık — %20 Tasarruf | Yıllık | %20 |

## Plan ekleri (Kademeler ve Ekler sekmesi)

Ekler, abonelerin planlarına ekleyebilecekleri isteğe bağlı ekstralar. Bunları, aynı sekmede Fiyatlandırma Kademelerinin hemen altındaki **Ekler** kartına ekleyin:

- **Ek Adı** — Müşterilere gösterilen ad. Çevirileri destekler.
- **Açıklama** — Ekin ne sağladığı.
- **Fiyat** — Ekin maliyeti.
- **Faturalandırma Sıklığı** — Ekin **Faturalandırma Döngüsü Başına** (tekrarlayan) mı yoksa abonelik başlangıcında **Tek Seferlik** mi tahsil edileceği.
- **Miktar İzin Ver** — Müşterilerin ekin birden fazla birimini satın almasına izin vermek için etkinleştirin.
- **Zorunlu** — Ekin tüm yeni aboneliklerde otomatik olarak dahil edilmesini sağlamak için bunu işaretleyin. Zorunlu ekler müşteri tarafından kaldırılamaz.

![Plan editörünün Kademeler ve Ekler sekmesi](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Deneme süresi (Fiyatlandırma sekmesi)

Deneme süresi, müşterilerin ilk tam tahsilatlarından önce aboneliğinizi denemelerine olanak tanır. Bunu, Fiyatlandırma Yapılandırmasının altındaki **Deneme Süresi** kartında yapılandırın:

- **Deneme Süresi (Gün)** — Ücretsiz deneme gün sayısı. Denemeleri devre dışı bırakmak için `0` olarak ayarlayın. Maksimum 365 gündür.
- **Deneme Fiyatı** — Deneme sırasında isteğe bağlı indirimli fiyat (ör. ilk ay için 1$). Tamamen ücretsiz bir deneme için boş bırakın.

## Sınırlar ve kısıtlamalar (Fiyatlandırma sekmesi)

Yine Fiyatlandırma sekmesindeki **Sınırlar ve Kısıtlamalar** kartı şunları içerir:

- **Maksimum Faturalandırma Döngüsü** — Aboneliğin otomatik olarak sona ermesinden önceki toplam faturalandırma döngüsü sayısı. Sınırsız tekrarlayan faturalandırma için boş bırakın. Taksitli planlar veya süre sınırlı abonelikler için kullanışlıdır.

**Kurulum Ücreti** ve **Sıralama Sırası** bu kartın bir parçası değildir — bunlar, planı ilk kez **Sihirbazla Oluştur** akışıyla oluşturduğunuzda bir kez ayarlanır ve sonrasında düzenleme ekranından değiştirilemez. Değerlerden herhangi birini ayarlamanız gerekiyorsa, mevcut planı düzenlemek yerine planı devre dışı bırakın ve sihirbazla yeniden oluşturun. Bu sürümde kurulum ücretlerinin ödeme sırasında otomatik olarak tahsil edilmediğini unutmayın — bu alanı çalışan bir tahsilat olarak değil, gelecekteki bir güncelleme için ayrılmış olarak ele alın.

## İptal politikası (Yaşam Döngüsü sekmesi)

Müşterilerin aboneliklerini nasıl iptal edebileceklerini **İptal Politikası** kartında kontrol edin:

| Politika | Açıklama |
|--------|-------------|
| **Her Zaman İptal Et** | Müşteriler herhangi bir anda anında iptal edebilir |
| **Dönem Sonunda İptal Et** | İptal, ödenen dönemin sonunda geçerli olur — müşteriler süresi dolana kadar erişimlerini korur |
| **Minimum Taahhüt Gerekli** | Müşteriler iptal etmeden önce en az sayıda faturalandırma döngüsünü tamamlamalıdır |

Ek ayarlar:

- **Minimum Taahhüt (Döngü)** — Taahhüt politikası kullanıldığında, gerekli faturalandırma döngüsü sayısını ayarlayın (ör. `3` için 3 aylık minimum).
- **Kefalet Süresi (Gün)** — Ödeme başarısızlığından sonra aboneliğin askıya alınmasından önce erişimin devam ettiği gün sayısı. Anında askıya alma için `0` olarak ayarlayın.
- **Yeniden Aktivasyon Süresi (Gün)** — Müşterilerin aboneliklerini baştan abone olmadan yeniden etkinleştirebileceği iptal sonrası gün sayısı.

## Plan değişikliği davranışı (Yaşam Döngüsü sekmesi)

İptal Politikasının altındaki **Plan Değişikliği Davranışı** kartı, müşterilerin planlar arasında yükseltme veya düşürme yaptığında ne olacağını kontrol eder:

- **Yükseltme Davranışı** — **Anında** (şu anda orantılı tutar tahsil et) veya **Yenilemede** (sonraki faturalandırma tarihinde değiştir) olarak ayarlayın.
- **Düşürme Davranışı** — **Anında** (krediyi sonraki faturaya uygula) veya **Yenilemede** (sonraki faturalandırma tarihinde değiştir) olarak ayarlayın.

![Plan editörünün Yaşam Döngüsü sekmesi](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Gelişmiş sekmesi

**Gelişmiş** sekmesi, günlük işlerde nadiren ihtiyaç duyacağınız ayarları içerir:

- **Sağlayıcı Entegrasyonu** — Bu planı, ödeme sağlayıcılarınızdaki plan/fiyat kimliklerine eşleyin (ör. `{"stripe": "price_xxx", "paypal": "P-xxx"}`), abonelikleri Spwig'in kendi faturalandırma motoru yerine sağlayıcı üzerinden yerel olarak yöneten mağazalar için.
- **İstatistikler** — Salt okunur değerler: **Aktif Abonelikler**, **Toplam Gelir** ve planın **Oluşturulma** / **Güncellenme** zaman damgaları. Bunlar, sayfanın üstündeki istatistik şeridini yansıtır.

![Plan editörünün Gelişmiş sekmesi](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Görünürlük ve durum (Genel sekmesi)

- **Aktif** — Yeni aboneliklerin oluşturulamaması için bir planı devre dışı bırakmak için işareti kaldırın. Mevcut abonelikler etkilenmez.
- **Herkese Açık** — Planı müşteriye yönelik sayfalardan gizlemek için işareti kaldırın (mevcut abonelerin kalmaya devam ettiği dahili veya eski planlar için kullanışlıdır).

## İpuçları

- Tereddüdü azaltmak için bir **deneme süresi** kullanın — abonelik ürünlerinde dönüşüm oranlarını önemli ölçüde iyileştirebilecek kısa bir 7 günlük ücretsiz deneme bile olabilir.
- Nakit akışınızı iyileştirmek ve yıllık taahhütleri teşvik etmek için artan indirimlerle **üç fiyatlandırma katmanı** (aylık, üç aylık, yıllık) oluşturun.
- Hizmet tabanlı abonelikler için, müşterilerin ödenen dönem boyunca erişimlerini koruması için **İptal Politikasını** **Dönem Sonunda İptal Et** olarak ayarlayın — bu adil hissettirir ve iade taleplerini azaltır.
- Ödeme başarısızlıkları için **Kefalet Süresini** 3–7 günde tutun. Bu, müşterilerin erişimlerini kaybetmeden önce ödeme yöntemlerini güncellemeleri için zaman tanır.
- Eklentilerde **Zorunlu** bayrağını az kullanın — yalnızca gerçekten zorunlu olan şeyler için (ör. bir hizmet sözleşmesi) kullanın, fiyatlandırmayı şişirmek için bir yöntem olarak değil.
- Abonesi olmayan planları silmek yerine devre dışı bırakın — bu, daha önce abone olan müşteriler için geçmiş verileri korur.