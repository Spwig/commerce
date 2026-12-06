---
title: Personel Rolleri ve İzinleri
---

Personel rolleri, her bir ekip üyesinin yönetim panelinde ve POS terminalinde ne görebileceğini ve ne yapabileceğini tam olarak kontrol etmenizi sağlar. Belirli izinlere sahip roller tanımlayın, ardından bunları personele atayın. Bir kullanıcı birden fazla role sahip olabilir ve etkin izinleri, atanan tüm rollerin birleşimidir.

![Personel rolleri](/static/core/admin/img/help/staff-roles/role-list.webp)

## Nasıl Çalışır

1. İzinler setini tanımlayan **roller** oluşturursunuz (ör. "Sipariş Yöneticisi", "Kasiyer")
2. Her rol iki tür erişimi kontrol eder: **yönetim paneli izinleri** ve **POS izinleri**
3. Personel rollerini, profil sayfalarından **atarsınız**
4. Bir personelin etkin izinleri, rollerinin **birleşimidir** — herhangi bir rol erişim sağlıyorsa, kullanıcıya da erişim sağlanır
5. Performans için izinler **önbelleğe alınır** ve roller değiştiğinde otomatik olarak yenilenir

## Ön Tanımlı Roller

Spwig, en yaygın ekip yapılarını kapsayan 7 yerleşik rol içerir. Bunlar silinemez, ancak daha spesifik ihtiyaçlar için özel roller oluşturabilirsiniz.

| Rol | Erişim | Açıklama |
|------|--------|-------------|
| **Mağaza Sahibi** | Yönetim + POS | Her şeye tam erişim. Birincil mağaza yöneticisi içindir. |
| **Mağaza Yöneticisi** | Yönetim + POS | Günlük operasyonlar — ürünler, siparişler, müşteriler, pazarlama ve arama için tam erişim. Tasarım, e-posta, ödemeler ve ayarlar için yalnızca görüntüleme. |
| **İçerik Editörü** | Yönetim | Sayfaları, blog yazılarını, tasarımı ve medyayı yönetir. Ürünler için yalnızca görüntüleme. |
| **Sipariş Yöneticisi** | Yönetim | Siparişleri, kargoyu, iadeleri ve müşteri hizmetlerini yönetir. Ürünler için yalnızca görüntüleme. |
| **Pazarlama Yöneticisi** | Yönetim | İndirimleri, kuponları, ortaklık, sadakat ve tavsiye programlarını yönetir. Ürünler, müşteriler ve medya için yalnızca görüntüleme. |
| **Kasiyer** | Sadece POS | Ön saha POS personeli. Satışları işleyebilir ve hediye kartı bakiyelerini kontrol edebilir. İndirim, iade veya nakit yönetimi yapamaz. |
| **Kıdemli Kasiyer** | Sadece POS | Deneyimli POS personeli. İadeleri işleyebilir, indirim uygulayabilir (en fazla %25), nakit yönetimi yapabilir ve vardiya kapatabilir. |

## Özel Rol Oluşturma

**Ayarlar > Personel Rollerine** gidin ve **Rol Ekle**'ye tıklayın.

### Genel Ayarlar

| Ayar | Açıklama |
|---------|-------------|
| **Görünen Ad** | Yönetim panelinde gösterilen rol adı (ör. "Depo Personeli") |
| **Açıklama** | Bu rolün ne için kullanıldığına dair kısa bir açıklama |
| **Sıralama Sırası** | Rol listesindeki görüntüleme sırasını kontrol eder |
| **Simge** | Rolü görsel olarak tanımlamak için 20 simgeden birini seçin |
| **Rozet Rengi** | Rol rozetleri için kullanılan renk (Mavi, Yeşil, Turuncu, Kırmızı, Turkuaz, Gri) |
| **Yönetim Paneli** | Bu rolün yönetim arka uç erişimi sağlayıp sağlamadığını aç/kapat |
| **POS Terminalleri** | Bu rolün POS terminal erişimi sağlayıp sağlamadığını aç/kapat |

### Yönetim İzin Kategorileri

Yönetim izinleri sekmesi, tüm platform özelliklerini 13 kategoriye ayırır. Her kategori için üç erişim seviyesinden birini ayarlarsınız:

- **Yok** — Bu alana erişim yok (menü öğeleri gizlenir)
- **Görüntüle** — Salt okunur erişim (verileri görebilir ama değiştiremez)
- **Tam** — Tam erişim (görüntüleme, oluşturma, düzenleme ve silme)

![İzin kategorileri](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Kategori | Ne Kontrol Eder |
|----------|-----------------|
| **Ürün Kataloğu** | Ürünler, kategoriler, markalar, öznitelikler, stok, depolar, dijital varlıklar |
| **Siparişler ve Karşılama** | Siparişler, iadeler, geri dönüşler, gönderimler, kargo yapılandırması |
| **Müşteriler** | Müşteri profilleri, segmentler, analitik |
| **İçerik ve Sayfalar** | Sayfalar, blog yazıları, duyurular, formlar |
| **Tasarım ve Tema** | Temalar, üst/alt bilgi şablonları, menüler, tasarım belirteçleri, özel CSS |
| **Pazarlama ve Kampanyalar** | Kampanyalar, kuponlar, ortaklık, sadakat, yönlendirmeler, ürün beslemeleri |
| **Medya Kitaplığı** | Görseller, videolar, klasörler, etiketler |
| **E-posta Sistemi** | E-posta hesapları, şablonlar, teslim kuyruğu |
| **Ödemeler ve Faturalandırma** | Ödeme sağlayıcıları, işlemler, web kancaları, abonelikler, döviz kurları |
| **Arama** | Arama ayarları, eş anlamlılar, yönlendirmeler, analitik |
| **Mağaza Ayarları** | Site ayarları, coğrafi konum, ülke eşlemeleri, iş kuralları |
| **POS Yönetimi** | POS terminalleri, vardiya, nakit hareketleri, fiş şablonları |
| **Kullanıcılar ve Roller** | Personel kullanıcı hesapları, roller, API jetonları |

Bir kullanıcının birden fazla rolü varsa, **en yüksek** erişim düzeyi geçerli olur. Örneğin, Rol A Ürünlere "Görüntüle" yetkisi verirken Rol B "Tam" yetkisi veriyorsa, kullanıcı "Tam" erişime sahip olur.

### POS Yetki Bayrakları

Rol POS erişimi veriyorsa, POS Yetkileri sekmesi, bir POS operatörünün tam olarak ne yapabileceğini ince ayar yapmanıza olanak tanır. Bunlar, yönetici yetkilerinden ayrıdır ve POS terminalinde kontrol edilir.

![POS yetkileri](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grup | Yetki | Açıklama |
|-------|-----------|-------------|
| **Genel** | POS Erişimi | POS sistemini kullanabilir mi |
| **Satış ve İndirimler** | Manuel İndirimler | Manuel satır öğesi veya sepet düzeyi indirimleri uygulayabilir mi |
| | Maksimum İndirim % | İzin verilen en yüksek indirim yüzdesi (0–100) |
| | Fiyat Değiştirme | Kasa üzerinde ürün fiyatlarını değiştirebilir mi |
| **İadeler ve İptaller** | İade İşleme | POS siparişlerinde iade işleyebilir mi |
| | Sipariş İptali | Mevcut vardiya için POS siparişlerini iptal edebilir mi |
| **Hediye Kartları** | Hediye Kartı Verme | Kasa üzerinde yeni hediye kartları verebilir mi |
| | Hediye Kartı Bakiyesi Kontrolü | Hediye kartı bakiyelerini görüntüleyebilir mi |
| **Nakit Yönetimi** | Nakit Yönetimi | Nakit giriş ve çıkış işlemlerini gerçekleştirebilir mi |
| | Nakit Kasasını Açma | Satış olmadan nakit kasasını açabilir mi |
| | Vardiya Kapatma | Vardiyaları kapatabilir ve nakit mutabakatı yapabilir |
| **Raporlama** | POS Raporlarını Görüntüleme | Vardiya raporlarını ve satış özetlerini görüntüleyebilir mi |
| **Envanter** | Stok Ayarlamaları | Stok seviyelerini ayarlayabilir (alım, hasar, yeniden sayım, iade) |

Booleen yetkiler için, kullanıcının rollerinden **herhangi biri** etkinleştiriyorsa, kullanıcıya bu yetki verilir. Maksimum İndirim % için, tüm rollerdeki **en yüksek** değer uygulanır.

## Personel Üyelerinin Yönetimi

Ekip üyelerinizi görüntülemek ve yönetmek için **Ayarlar > Personel Yönetimi** bölümüne gidin.

### Personel Listesi

Personel listesi, personel erişimine sahip tüm kullanıcıları gösterir. Her üye için şunları görebilirsiniz:
- **Ad ve e-posta**
- **Atanan roller** (renkli rozetler olarak gösterilir)
- **Erişim türü** — Yalnızca Yönetici, Yalnızca POS veya Her İkisi
- **2FA durumu** — İki faktörlü kimlik doğrulama etkinleştirilmiş mi
- **Aktif/Pasif** durumu

Rol, erişim türü veya 2FA durumuna göre daraltmak için filtreleri kullanın.

### Personele Rol Atama

1. Profilini açmak için bir personel üyesine tıklayın
2. **Roller** bölümünde, her kullanılabilir rol için kartlar göreceksiniz
3. Herhangi bir rol kartındaki anahtara tıklayarak rolü atayın veya kaldırın
4. Değişiklikler anında geçerli olur — kayıt düğmesine gerek yoktur
5. Aşağıdaki **Geçerli Yetkiler** özeti, atanan tüm rollerin birleşik sonucunu gösterir

### Yeni Personel Üyesi Ekleme

1. **Ayarlar > Personel Yönetimi** bölümüne gidin ve **Personel Üyesi Ekle** düğmesine tıklayın
2. Kullanıcının e-posta adresini, adını ve soyadını girin
3. Geçici bir şifre belirleyin
4. Bir veya birden fazla rol atayın
5. Kullanıcı artık rollerinin sağladığı erişimle giriş yapabilir

## Rollerin Kopyalanması

Mevcut bir role dayalı yeni bir rol oluşturmak için:

1.

Kopyalamak istediğiniz rolü açın
2.

Sayfanın altındaki **Rolü Klonla** seçeneğine tıklayın
3.

Tüm izinlerle aynı yeni bir rol oluşturulur
4.

Gerekli olduğunda yeniden adlandırın ve izinleri ayarlayın
5.

Yeni rolü kaydedin

Bu, küçük farklılıklarla mevcut bir role benzer bir role ihtiyacınız olduğunda kullanışlıdır — örneğin, daha az izinle "Mağaza Müdürü"ne dayalı bir "Jr. Müdür".

## İzinler Nasıl Uygulanır

### Yönetim Paneli

- **Menü görünürlüğü** — Kullanıcının "Yok" erişimine sahip olduğu kategoriler için kenar çubuğu bölümleri gizlenir
- **Sayfa erişimi** — Kısıtlı bir sayfayı ziyaret etmeye çalışmak bir izin hatası gösterir
- **Eylem kısıtlamaları** — "Görüntüle" erişimiyle, düzenleme ve silme düğmeleri gizlenir ve kaydetme eylemleri engellenir
- **Süper kullanıcı atlaması** — Süper kullanıcı hesapları, rol atamalarından bağımsız olarak her zaman tam erişime sahiptir
- **Sadece sahibi ayarları** — Alan Adı ve SSL (mağazanızın web adresi ve güvenlik sertifikası) yalnızca süper kullanıcı hesapları tarafından yönetilebilir. İzin seviyeleri ne olursa olsun, hiçbir rol bunu vermez.
- **Kurulum Sihirbazı** — Ayarlar için "Tam" erişim gerektirir. Buna sahip olmayan personel, sihirbaz pankartını veya menü bağlantısını görmez.

### POS Terminali

- **Giriş kontrolü** — Yalnızca "POS Terminalleri" etkin olan en az bir role sahip kullanıcılar POS'a giriş yapabilir
- **Özellik anahtarları** — POS düğmeleri ve eylemleri (iade, indirim, iptal vb.), kullanıcının birleştirilmiş POS izinlerine göre gösterilir veya gizlenir
- **İndirim sınırı** — Maksimum İndirim %, bir POS operatörünün uygulayabileceği indirimin büyüklüğünü sert bir sınırla zorlar
- **API uygulaması** — Tüm POS izinleri, yalnızca arayüzde değil, API katmanında sunucu tarafında kontrol edilir

## İpuçları

- **Önceden tanımlı rollerle başlayın** — 7 yerleşik rol, çoğu ekip yapısını kapsar. Daha spesifik erişim kontrollerine ihtiyacınız olduğunda yalnızca özel roller oluşturun.
- **Klonlama özelliğini kullanın** — Mevcut bir role benzer bir role ihtiyacınız olduğunda, sıfırdan oluşturmak yerine onu klonlayın ve ayarlayın.
- **Gerekli olduğunda birden fazla rol atayın** — Hem sipariş hem de pazarlamayla ilgilenen bir personel, hem "Sipariş Müdürü" hem de "Pazarlama Müdürü" rollerine atanabilir. İzinler otomatik olarak birleşir.
- **Yönetim ve POS erişimini ayırın** — Kasiyerler genellikle yönetim erişimine ihtiyaç duymaz ve ofis personeli POS erişimine ihtiyaç duymaz. Şeyleri düzenli tutmak için erişim anahtarlarını kullanın.
- **POS personeli için indirim sınırları belirleyin** — Maksimum İndirim %, kasiyerlerin aşırı indirim uygulamasını engeller. İndirim yoksa 0'a ayarlayın veya kıdemli personel için 10–25% gibi makul bir sınır belirleyin.
- **Rolleri düzenli olarak gözden geçirin** — Ekibiniz büyüdükçe, personelin işleri için gereken minimum erişime sahip olduğundan emin olmak için rol atamalarını denetleyin. İnsanlar pozisyon değiştirdiğinde rolleri kaldırın.
- **Hassas roller için 2FA'yı etkinleştirin** — Ödemelere, ayarlara veya kullanıcı yönetimine erişimi olan personelin güvenlik için iki faktörlü kimlik doğrulama etkinleştirilmelidir.