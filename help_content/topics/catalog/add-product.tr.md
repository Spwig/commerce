---
title: Ürün Ekleme
---

Bu kılavuz, mağazanızda yeni bir ürün oluşturma sürecini adım adım anlatır. Ürün formu; temel bilgiler, medya, fiyatlandırma, envanter, SEO ve daha fazlasını kapsayan bölümlere ayrılmıştır — böylece her şeyi tek seferde doldurabilir veya bölümleri daha sonra tamamlamak üzere geri dönebilirsiniz.

## Başlarken

Kenar çubuğundan **Ürünler > Tüm Ürünler** bölümüne giderek ürün kataloğunuzu görüntüleyin. Ürün oluşturma formunu açmak için sağ üst köşedeki **+ Ürün Ekle** düğmesine tıklayın.

![Ürün listesi sayfası](/static/core/admin/img/help/add-product/product-list-page.webp)

## Temel bilgiler

**Temel Bilgiler** bölümü, ürününüzün temel kimliğini tanımladığınız yerdir.

![Ürün ekleme formu](/static/core/admin/img/help/add-product/add-product-form.webp)

### Zorunlu alanlar

- **Ad** — Müşterilere gösterilen ürün adı. Diğer diller için çeviriler eklemek için küresel simgesine tıklayın.
- **Slug** — Adın URL uyumlu versiyonu (otomatik oluşturulur). Gerekirse özelleştirin.
- **SKU** — Dahili stok takip kodunuz.
- **Ürün Türü** — Şunlardan birini seçin: Basit, Değişken, Dijital, Paket, Hediye Kartı, Özelleştirilebilir, Yapılandırılabilir veya Rezervasyon.
- **Kategori** — Ürünü düzenleme ve mağaza vitrini gezinmesi için bir kategoriye atayın.

### Durum ve görünürlük

Formun alt kısmındaki **Durum** bölümünde bulunur:

- **Durum** — Çalışırken **Taslak**, satışa hazır olduğunda **Yayında**, artık sunmadığınız ürünler için ise **Kaldırıldı** olarak ayarlayın.
- **Öne Çıkan** — Bu ürünü mağaza vitrininizde öne çıkarmak için işaretleyin.
- **Dijital Ürün** — Bu ürün dijital indirmeler (dosyalar, lisanslar) içeriyorsa işaretleyin. Herhangi bir ürün türüyle birleştirilebilir.
- **Mağazadan Gizle** — Ürünü katalog listelerinden gizlerken, yapılandırıcı seçeneği veya paket bileşeni olarak kullanılabilir durumda tutar.

### İsteğe bağlı alanlar

- **Marka** — Uygulanabilirse bir markayla ilişkilendirin.
- **Etiketler** — Bu sekmenin alt kısmındaki **Etiketler** kartında bir veya daha fazla etiket atayın. Etiketler Koleksiyonlardan farklıdır — bunlar, ürünleri düzenlemek ve filtrelemek için hızlı, serbest biçimli etiketlerdir, bir satış grubu değildir. Mevcut bir etiketi aramak için yazmaya başlayın veya anında bir tane oluşturmak için yeni bir ad yazın. Etiketleri doğrudan oluşturma, yeniden adlandırma ve toplu silme işlemleri için **Ürün Etiketleri** yardım konusuna bakın.

![Temel Bilgi sekmesindeki Etiketler kartı, etiket seçicisinde iki etiket uygulanmış](/static/core/admin/img/help/add-product/tags-card.webp)

### Ürün açıklamaları

- **Kısa Açıklama** — Ürün listelerinde ve kartlarında görünür. Kısa ve etkileyici tutun.
- **Tam Açıklama** — Ürün detay sayfasında gösterilen ayrıntılı ürün açıklaması. Biçimlendirme, görseller, videolar ve tablolar eklemek için zengin metin düzenleyicisini kullanın.

Her iki açıklama alanı da çeviri özelliğini destekler — diğer dillerde içerik sağlamak için küresel simgesine tıklayın.

### Özellikler ve spesifikasyonlar

**Ürün Detayları** bölümü, iki yapılandırılmış veri alanı içerir:

- **Özellikler** — Ürün vurguları için anahtar-değer çiftleri (örn., "Batarya Ömrü: 20 saat").
- **Spesifikasyonlar** — Ürün sayfasındaki spesifikasyonlar sekmesi için teknik detaylar (örn., "İşlemci: Intel i7").

## Medya

**Medya** bölümü, entegre Medya Kitaplığı kullanarak ürün görsellerini yönetmenizi sağlar.

![Medya sekmesi](/static/core/admin/img/help/add-product/media-tab.webp)

1. Medya seçicisini açmak için **+ Medya Kitaplığından Görsel Ekle** düğmesine tıklayın.
2. Mevcut görselleri seçin veya doğrudan yeni görseller yükleyin.
3. Görselleri yeniden sıralamak için sürükleyin — **ilk görsel**, listelerde ve kartlarda gösterilen birincil ürün görseli olur.

Görsel listesinin altındaki **Galeri Ayarları** kartındaki **Galeri Türü** alanı, görsellerin mağaza vitrininde nasıl görüntülendiğini kontrol eder: Standart Galeri, Kaydırmalı Galeri, Izgara Düzeni, Yakınlaştırma Galerisi veya 360° Görünüm.

## Fiyatlandırma

Ürün fiyatlandırmanızı ayarlayın ve satışları yapılandırın.

![Fiyatlandırma sekmesi](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Normal fiyatlandırma

- **Normal Fiyat** — Müşterilerin göreceği standart perakende fiyatı.

Para birimi, fiyat tutarıyla birlikte ayarlanır.
- **Maliyet** — Kâr hesaplamalarında kullanılan mal maliyetiniz.

Bu bilgi asla müşterilere gösterilmez.

### İndirim ayarları

Geçici indirimleri yapılandırın:

- **İndirim Türü** — Şunlardan birini seçin: İndirim Yok, Sabit İndirimli Fiyat, Tutar İndirimi veya Yüzde İndirimi.
- **İndirim Değeri** — İndirim tutarı veya yüzdesi.
- **İndirim Başlangıç Tarihi / İndirim Bitiş Tarihi** — İndirimin ne zaman etkinleşeceğini ve sona ereceğini planlayın. Hemen başlatmak veya bitiş tarihi belirtmemek için boş bırakın.

### Çoklu para birimi fiyatlandırma

Mağazanızda çoklu para birimi etkinleştirilmişse, bir **Fiyatlandırma Stratejisi** alanı görünür:

- **Dinamik Fiyatlandırma** — Diğer para birimlerindeki fiyatlar, yapılandırdığınız döviz kurları kullanılarak otomatik olarak hesaplanır.
- **Sabit Fiyatlandırma** — Aşağıda görünen **Çoklu Para Birimi Fiyatlandırma** bölümünü kullanarak her para birimi için bağımsız olarak belirli bir fiyat belirleyin.

## Stok

Stok seviyelerini, kargo davranışını ve fiziksel ürün özelliklerini yönetin.

![Stok sekmesi](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Stok yönetimi

- **Stok Takibi** — Stok miktarlarını takip etmek için etkinleştirin (varsayılan olarak etkin).
- **Düşük Stok Eşiği** — Stok bu sayının altına düştüğünde uyarı alın (varsayılan: 5).
- **Stok Düşüklüğüne İzin Ver** — Stok tükendiğinde bile siparişleri kabul etmek için etkinleştirin. Yeni ürünler, **Ayarlar > Mağaza Ayarları > Ticaret** bölümündeki **Varsayılan Olarak Stok Düşüklüğüne İzin Ver** değerine başlar, ancak bunu her zaman burada ürün bazında geçersiz kılabilirsiniz.
- **Stok Tükendiğinde Aksiyon** — Bu ürün tükendiğinde site genelindeki veya kategori davranışını geçersiz kılın: gizleyin, kullanılamaz olarak gösterin, "Bana Bildirin" düğmesi gösterin veya stok düşüklüğüne izin verin.

Stok miktarları depo başına yönetilir. Ürünü kaydettikten sonra, her depo konumundaki miktarları ayarlamak için formun altındaki **Stok Kalemleri** bölümünü kullanın (veya **Ürünler > Stok Kalemleri** bölümüne gidin).

### Fiziksel özellikler

Doğru kargo hesaplamaları için ürünün ağırlığını (kg) ve boyutlarını (uzunluk, genişlik, yükseklik cm cinsinden) girin.

### Kargo

- **Kargo Gerekli** — Bu ürünün müşteriye kargolanıp kargolanmayacağı. Fiziksel ürünler için varsayılan olarak açıktır; mağaza vitrininiz ve ödeme ekranı, sipariş için kargo adresi toplayıp kargo ücreti teklif edip etmeyeceğine karar vermek için bunu kullanır. Spwig, dijital, rezervasyon ve hediye kartı ürünleri için bunu otomatik olarak kapatır, çünkü bunlar asla kargolanmaz — bu ürün türleri için geri açmanıza gerek yoktur (ve açamazsınız). Kutuda gönderilen basılı bir hediye kartı gibi dijital görünümlü bir fiziksel ürün için bunu işaretli bırakın.
- **Tercih Edilen Kargo Paketi** — İsteğe bağlı olarak yapılandırdığınız kargo paketlerinden birini seçin. Ayarlandığında, kargo ücreti hesaplamaları için bu ürünün yukarıdaki ağırlık ve boyutları yerine paketin kendi boyutları kullanılır — bir ürün her zaman aynı standart kutu veya zarf içinde gönderildiğinde faydalıdır. Ürünün kendi fiziksel özelliklerini kullanmak için boş bırakın. Kullanılabilir paketleri **Kargo > Paketler** altında yönetin.

### Ön sipariş

Bir ürünü stokta hiç yokken satmak için **Ön Sipariş** kartını kullanın — lansman öncesinde sipariş almaya başlamak istediğiniz yaklaşan çıkışlar için faydalıdır:

- **Ön Sipariş** — Müşterilerin bu ürünü stokta yokken satın almasına izin vermek için etkinleştirin.
- **Ön Sipariş Teslim Tarihi** — Müşterilere gösterilen beklenen kullanılabilirlik tarihi.
- **Ön Sipariş Mesajı** — Müşterilere gösterilen kısa özel bir mesaj, en fazla 200 karakter (ör. "Mart 2026'da gönderilir").

### Ürün tanımlayıcıları

Pazar yeri listelemeleri ve stok sistemleri için standart ürün kodları:

- **GTIN** — Global Ticaret Eşyası Numarası
- **EAN** — Avrupa Makale Numarası
- **UPC** — Evrensel Ürün Kodu (ABD)
- **ISBN** — Kitaplar için
- **ASIN** — Amazon tanımlayıcısı
- **MPN** — Üretici Parça Numarası

### Uluslararası kargo / gümrük

Uluslararası gönderimler için gereklidir (**Uluslararası Kargo / Gümrük** bölümünü genişletin):

- **HS Kodu** — Uyumlu Sistem sınıflandırma kodu
- **Menşe Ülke** — Ürünün üretildiği yer
- **Gümrük Birim Fiyatı** — Gümrük için beyan edilen birim başına değer
- **İhracat Lisans Numarası** — Yalnızca kontrollü veya kısıtlı ürünler için gereklidir
- **İhracat Lisansı Son Kullanma Tarihi** — İhracat lisansının sona erme tarihi

## SEO

Ürününüzün arama motorlarında görünürlüğünü optimize edin.

![SEO sekmesi](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Meta Başlık** — Arama motoru sonuçlarında görünen başlık. Çevirmek için küre simgesine tıklayın.
- **Meta Açıklama** — Arama sonuçları için kısa açıklama (en fazla 160 karakter). Çevirmek için küre simgesine tıklayın.
- **SEO Otomatik Oluştur** — Ürün kaydedildiğinde SEO içeriğini otomatik olarak oluşturmak için işaretleyin.

Canlı **Arama Sonucu Önizlemesi**, ürününüzün Google arama sonuçlarında tam olarak nasıl görüneceğini gösterir.

## Ürün sayfası ayarları

**Gelişmiş** sekmesinde, **Ürün Sayfası Ayarları** kartı, bu ürünün mağaza vitrini sayfasının nasıl görüneceğini kontrol etmenizi sağlar:

- **Sayfa Şablonu** — Bu tek ürün için site varsayılanı ürün sayfası düzenini geçersiz kılın: Klasik, Tam Genişlik, Galeri Odaklı veya Dijital. Tasarım ayarlarınızda belirtilen düzeni devralmak için **Site Varsayılanını Kullan** olarak bırakın — şablon değişikliklerinin otomatik olarak uygulanabilmesi için çoğu ürün varsayılanda kalmalıdır.
- **İlgili Ürünleri Göster** — Sayfanın altında ilgili ürünleri göster.
- **Yorumları Göster** — Müşteri yorumlarını göster.
- **Özellikleri Göster** — Özellikler sekmesini göster.

Ürün görsellerinin nasıl görüntülendiğini kontrol eden **Galeri Türü** alanı (Standart Galeri, Kaydırmalı, Izgara Düzeni, Yakınlaştırma Galerisi veya 360° Görünüm) ayrı olarak, **Medya** sekmesinde ayarlanır.

![Sayfa Şablonu açılır menüsü olan Ürün Sayfası Ayarları kartını ve altındaki Teknik Detaylar kartını gösteren Gelişmiş sekmesi](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Satış kanalı

**Satış Kanalı** alanı (Durum bölümünde), ürünün nerede satılabileceğini kontrol eder:

- **Tüm Kanallar** — Çevrimiçi ve mağazada (POS) kullanılabilir.
- **Yalnızca Çevrimiçi** — POS terminalleri üzerinden kullanılamaz.
- **Yalnızca Mağazada** — Çevrimiçi listelenmez; yalnızca fiziksel mağazanızda mevcuttur.

POS barkod taraması için bir **Barkod** alanı da mevcuttur.

## Ürününüzü kaydetme

Hazır olduğunuzda, sağ üst köşedeki kaydetme düğmelerini kullanın. Ürününüz, durumu **Yayınlandı** olarak ayarlandığında mağaza vitrininde görünür hale gelecektir.

## İpuçları

- Müşteriler görmesinden önce ürünü mükemmelleştirebilmek için **Taslak** durumuyla başlayın.
- Birden fazla görsel yükleyin — birkaç fotoğraflı ürünler daha iyi dönüşüm sağlar.
- Arama motorlarında keşfedilebilirliği artırmak için **SEO** alanlarını doldurun.
- Müşterilerin kataloğunuzda gezinmesine yardımcı olmak için **Kategoriler**, **Markalar** ve **Etiketler** kullanın.
- Değişken ürünler için (ör. farklı boyutlar veya renkler), **Değişken Ürün** türünü seçin ve kaydetmeden sonra varyantları ekleyin.
- Ürün sayfasında ayrı sekmelerde görüntülenen yapılandırılmış ürün verisi eklemek için **Özellikler** ve **Spesifikasyonlar** kullanın.
- **Kargo Gerekli** seçeneği işaretli kalmıyorsa, **Ürün Türü**ne bakın — Spwig, Dijital, Rezervasyon ve Hediye Kartı ürünleri için kargoyu otomatik olarak kapatır, çünkü bunların hiçbiri fiziksel olarak gönderilmez.
- Her zaman aynı kutuda gönderilen ürünler için bir **Tercih Edilen Kargo Paketi** ayarlayın — bu, ürünün kendi ağırlığını ve boyutlarını, aslında kullandığınız kutuyla senkronize tutmakla uğraşmaktan sizi kurtarır.