---
title: Personel Rolleri ve Yetkileri
---

Personel rolleri, her bir ekip üyelerinin neyi görebileceğini ve neler yapabileceğini hem yönetici paneli hem de POS terminali içinde kontrol etmenizi sağlar. Belirli yetkilara sahip roller tanımlayın, ardından bunları personel üyelerine atayın. Bir kullanıcı birden fazla role sahip olabilir ve etkili yetkileri, tüm atanan rollerin birleşimidir.

![Personel rolleri](/static/core/admin/img/help/staff-roles/role-list.webp)

## Nasıl Çalışar?

1. Siz, "Sipariş Yöneticisi", "Kasa Personeli" gibi bir dizi yetki tanımlayan **roller** oluşturursunuz
2. Her bir rol, iki tür erişimi kontrol eder: **yönetici paneli yetkileri** ve **POS yetkileri**
3. Profil sayfanızdan **rolleri** personel üyelerine atarsınız
4. Bir personelin etkili yetkileri, tüm rollerinin **birleşimidir** — herhangi bir rol erişim sağlarsa, kullanıcı o erişime sahip olur
5. Yetkiler **kullanım amacında** performans için **kullanılabilir** ve roller değiştiğinde otomatik olarak yeniden başlatılır

## Önceden Tanımlanmış Roller

Spwig, en yaygın ekip yapılarını kapsayan 7 yerleşik role sahiptir. Bu roller silinemez, ancak daha spesifik ihtiyaçlar için özel roller oluşturabilirsiniz.

| Rol | Erişim | Açıklama |
|------|--------|-------------|
| **Mağaza Sahibi** | Yönetici + POS | Her şeyi tam erişim. Birincil mağaza yöneticisi için. |
| **Mağaza Müdürü** | Yönetici + POS | Günlük işlemler — ürünler, siparişler, müşteri, pazarlama ve arama için tam erişim. Tasarım, e-posta, ödeme ve ayarlar için sadece görüntüleme. |
| **İçerik Düzenleyicisi** | Yönetici | Sayfalar, blog yazıları, tasarım ve medya yönetimi. Ürünler için sadece görüntüleme. |
| **Sipariş Yöneticisi** | Yönetici | Siparişler, kargo, iade ve müşteri hizmetleri. Ürünler için sadece görüntüleme. |
| **Pazarlama Müdürü** | Yönetici | Promosyonlar, vouches, ortaklık, fedakarlık, iade programları. Ürünler, müşteriler ve medya için sadece görüntüleme. |
| **Kasa Personeli** | Sadece POS | Frontline POS personeli. Satışları işlemek ve hediye kartı bakiyesini kontrol etmek. İndirim, iade veya nakit yönetimi yok. |
| **Deneyimli Kasa Personeli** | Sadece POS | Tecrübeli POS personeli. İade işlemini yapabilir, indirim uygulayabilir (en fazla %25), nakit yönetimi yapabilir ve vardiya kapatabilir. |

## Özel Bir Rol Oluşturun

**Ayarlar > Personel Roller** sayfasına gidin ve **Rol Ekle**'ye tıklayın.

### Genel Ayarlar

| Ayar | Açıklama |
|---------|-------------|
| **Gösterilen İsim** | Yönetici de görünen rol adı (örn. "Depo Personeli") |
| **Açıklama** | Bu rolün ne için olduğunu açıklayan kısa bir açıklama |
| **Sıralama Sırası** | Rol listesindeki görüntüleme sırasını kontrol eder |
| **İkon** | Rolü görsel olarak tanımlamak için 20 ikon seçin |
| **Badge Rengi** | Rol badajları için kullanılan renk (Mavi, Yeşil, Turuncu, Kırmızı, Turkuaz, Gri) |
| **Yönetici Paneli** | Bu rolün yönetici arka planı erişimini verip vermediğini ayarlayın |
| **POS Terminalleri** | Bu rolün POS terminali erişimini verip vermediğini ayarlayın |

### Yönetici Yetki Kategorileri

Yönetici yetki tablosu, platformdaki tüm özellikleri 13 kategoriye ayırır. Her kategori için üç erişim seviyesinden birini ayarlarsınız:

- **Hiçbiri** — Bu alana erişim yok (menü öğeleri gizlenir)
- **Görünüm** — Okuma erişimi (verileri görebilir, değiştiremez)
- **Tam** — Tam erişim (görmeyi, oluşturmayı, düzenlemeyi ve silmeyi kapsar)

![Yetki kategorileri](/static/core/admin/img/help/staff-roles/permission-categories.webp)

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
| **Kullanıcılar ve Roller** | Personel kullanıcı hesapları, roller, API anahtarları |

Bir kullanıcının birden fazla rolü varsa, **en yüksek** erişim düzeyi geçerli olur. Örneğin, Rol A Ürünlere "Görüntüle" yetkisi verirken Rol B "Tam" yetkisi veriyorsa, kullanıcı "Tam" erişime sahip olur.

### POS Yetki Bayrakları

Rol POS erişimi veriyorsa, POS Yetkileri sekmesi, bir POS operatörünün tam olarak ne yapabileceğini ince ayar yapmanızı sağlar. Bunlar yönetici yetkilerinden ayrıdır ve POS terminalinde kontrol edilir.

![POS yetkileri](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Grup | Yetki | Açıklama |
|-------|-----------|-------------|
| **Genel** | POS Erişimi | POS sistemini kullanabilir mi |
| **Satış ve İndirimler** | Manuel İndirimler | Manuel satır öğesi veya sepet düzeyi indirimleri uygulayabilir mi |
| | Maksimum İndirim % | İzin verilen en yüksek indirim yüzdesi (0–100) |
| | Fiyat Değiştirme | Kasa üzerinde ürün fiyatlarını değiştirebilir mi |
| **İadeler ve İptaller** | İade İşleme | POS siparişlerinde iade işleyebilir mi |
| | Sipariş İptali | Mevcut vardiyadan POS siparişlerini iptal edebilir mi |
| **Hediye Kartları** | Hediye Kartı Verme | Kasa üzerinde yeni hediye kartları verebilir mi |
| | Hediye Kartı Bakiyesi Kontrolü | Hediye kartı bakiyelerini görüntüleyebilir mi |
| **Nakit Yönetimi** | Nakit Yönetimi | Nakit giriş ve çıkış işlemlerini gerçekleştirebilir mi |
| | Nakit Kasası Açma | Satış olmadan nakit kasasını açabilir mi |
| | Vardiya Kapatma | Vardiyaları kapatabilir ve nakit mutabakatı yapabilir mi |
| **Raporlama** | POS Raporlarını Görüntüleme | Vardiya raporlarını ve satış özetlerini görüntüleyebilir mi |
| **Envanter** | Stok Ayarlamaları | Stok seviyelerini ayarlayabilir (alım, hasar, yeniden sayım, iade) |

Mantıksal (boolean) yetkiler için, kullanıcının rollerinden **herhangi biri** etkinleştiriyorsa, kullanıcıya bu yetki verilir. Maksimum İndirim % için, tüm rollerdeki **en yüksek** değer uygulanır.

## Personel Üyelerini Yönetme

Ekip üyelerinizi görüntülemek ve yönetmek için **Ayarlar > Personel Yönetimi** bölümüne gidin.

### Personel Listesi

Personel listesi, personel erişimine sahip tüm kullanıcıları gösterir. Her üye için şunları görebilirsiniz:
- **Ad ve e-posta**
- **Atanan roller** (renkli rozetler olarak gösterilir)
- **Erişim türü** — Sadece Yönetici, Sadece POS veya Her İkisi
- **2FA durumu** — İki faktörlü kimlik doğrulamanın etkin olup olmadığı
- **Aktif/Pasif** durumu

Rol, erişim türü veya 2FA durumuna göre daraltmak için filtreleri kullanın.

### Personele Rol Atama

1. Profilini açmak için bir personel üyesine tıklayın
2. **Roller** bölümünde, her mevcut rol için kartlar göreceksiniz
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

Gerektiğinde yeniden adlandırın ve izinleri ayarlayın
5.

Yeni rolü kaydedin

Bu, küçük farklılıklarla mevcut bir role benzer bir role ihtiyacınız olduğunda kullanışlıdır — örneğin, daha az izinle "Mağaza Müdürü"ne dayalı bir "Jr. Müdür".

## İzinler Nasıl Uygulanır

### Yönetim Paneli

- **Menü görünürlüğü** — Kullanıcının "Yok" erişimine sahip olduğu kategoriler için kenar çubuğu bölümleri gizlenir
- **Sayfa erişimi** — Kısıtlı bir sayfayı ziyaret etmeye çalışmak bir izin hatası gösterir
- **Eylem kısıtlamaları** — "Görüntüle" erişimiyle, düzenleme ve silme düğmeleri gizlenir ve kaydetme eylemleri engellenir
- **Süper kullanıcı atlaması** — Süper kullanıcı hesapları, rol atamalarından bağımsız olarak her zaman tam erişime sahiptir
- **Sadece sahibe özel ayarlar** — Bunları, bir rol neye izin verirse versin, yalnızca süper kullanıcı hesapları kullanabilir:
  - Alan adı ve SSL (mağazanızın web adresi ve güvenlik sertifikası)
  - Veritabanı tarayıcısı, sorgu çalıştırıcısı, yedeklemeler ve yedekleme hedefleri
  - Dosya yöneticisi ve sistem günlükleri
  - Veri geçişi ve mağaza senkronizasyonu
  - Güncelleme sunucusu adresi
- **Sahip hesapları korunur** — Kullanıcılar ve Roller için "Tam" erişime sahip personel diğer personeli yönetebilir ve roller atayabilir, ancak bir süper kullanıcı hesabını düzenleyemez veya kimseyi süper kullanıcı yapamaz
- **Medya kitaplığı** — Herhangi bir personel görüntüleri görüntüleyebilir. Yüklemek, Kataloğ veya İçerik gibi görüntü kullanan bir alana "Tam" erişim gerektirir. Görüntüleri düzenlemek veya silmek, Medya için "Tam" erişim gerektirir.
- **Kurulum Sihirbazı** — Ayarlar için "Tam" erişim gerektirir. Buna sahip olmayan personel sihirbaz pankartını veya menü bağlantısını görmez.

### Yalnızca tamamen güvendiğiniz kişilere verilecek roller

Bazı kategoriler, birine ne yapma imkânı verdikleri nedeniyle "Tam" seviyesinde güçlüdür:

- **Kullanıcılar ve Roller** — Roller oluşturabilir ve bunları, kendileri de dahil olmak üzere herkese atayabilir, bu da diğer tüm kategorilere ulaşabilir
- **İçerik** ve **Tasarım** — Mağaza vitrininize özel HTML ve JavaScript ekleyebilir, bu da sizi de dahil olmak üzere ziyaret eden herkes için çalışır
- **Sistem ve Güncellemeler** — Bileşenleri ve platform güncellemelerini yükleyebilir

Diğer herkes için, işlerini yapmalarına izin veren en düşük seviyeyi verin.

### POS Terminali

- **Giriş kapısı** — Yalnızca "POS Terminalleri" etkin olan en az bir role sahip kullanıcılar POS'a giriş yapabilir
- **Özellik anahtarları** — POS düğmeleri ve eylemleri (iade, indirim, iptal vb.), kullanıcının birleştirilmiş POS izinlerine göre gösterilir veya gizlenir
- **İndirim sınırı** — Maksimum İndirim %, bir POS operatörünün uygulayabileceği indirimin büyüklüğünü sert bir sınırla zorlar
- **API uygulaması** — Tüm POS izinleri, yalnızca arayüzde değil, API katmanında sunucu tarafında denetlenir

## İpuçları

- **Önceden tanımlı rollerle başlayın** — 7 yerleşik rol, çoğu ekip yapısını kapsar. Daha spesifik erişim kontrollerine ihtiyacınız olduğunda özel roller oluşturun.
- **Klonlama özelliğini kullanın** — Mevcut bir role benzer bir role ihtiyacınız olduğunda, sıfırdan oluşturmak yerine onu klonlayın ve ayarlayın.
- **Gerektiğinde birden fazla rol atayın** — Hem siparişleri hem de pazarlamayı yöneten bir personel, hem "Sipariş Müdürü" hem de "Pazarlama Müdürü" rollerine atanabilir. İzinler otomatik olarak birleşir.
- **Yönetim ve POS erişimini ayırın** — Kasiyerler genellikle yönetim erişimine ihtiyaç duymaz ve ofis personeli POS erişimine ihtiyaç duymaz. Şeyleri düzenli tutmak için erişim anahtarlarını kullanın.
- **POS personeli için indirim sınırları belirleyin** — Maksimum İndirim %, kasiyerlerin aşırı indirim uygulamasını engeller. İndirim yoksa 0'a ayarlayın veya kıdemli personel için 10–25% gibi makul bir sınır belirleyin.
- **Rolleri düzenli olarak gözden geçirin** — Ekibiniz büyüdükçe, personelin işleri için gereken minimum erişime sahip olduğundan emin olmak için rol atamalarını denetleyin. İnsanlar pozisyon değiştirdiğinde rolleri kaldırın.
- **Hassas roller için 2FA'yı etkinleştirin** — Ödemelere, ayarlara veya kullanıcı yönetimine erişimi olan personel, güvenlik için iki faktörlü kimlik doğrulama etkinleştirilmelidir.