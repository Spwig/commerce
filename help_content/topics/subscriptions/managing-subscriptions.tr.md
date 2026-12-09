---
title: Müşteri Aboneliklerini Yönetme
---

Müşteri abonelikleri bölümü, mağazanızdaki tüm aktif, duraklatılmış ve iptal edilmiş tekrarlayan abonelikleri tam olarak görmenizi sağlar. Buradan faturalandırma sağlığını izleyebilir, bireysel abonelik detaylarını görüntüleyebilir ve sorunlar olduğunda eylem alabilirsiniz.

## Müşteri aboneliklerini görüntüleme

**Abonelikler > Müşteri Abonelikleri**'ne gitmek, tüm müşteriler arasında aboneliklerin tamamını görmenizi sağlar.

![Müşteri abonelikleri listesi](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

Liste, her abonelik için müşteri, plan adı, mevcut durum, bir sonraki faturalandırma tarihi ve tamamlanan faturalandırma döngüsü sayısını gösterir.

### Filtreleme ve arama

Aşağıdakileri içeren abonelikleri daraltmak için sağdaki filtre panelini kullanın:

- **Durum** — Aktif, Deneme, Vadesi Doldurulmamış, Duraklatılmış, İptal Edilmiş veya Süresi Doldurulmuş olmak üzere filtreleme
- **Plan** — Belirli bir plan için abonelikleri görüntüleme
- **Sağlayıcı Modu** — Özgün (Stripe/PayPal tarafından yönetilen) veya Geri Dönüş (iç faturalandırma)
- **İlk Sipariş: Hiç Ödenmedi** — İlk siparişleri ödenmemiş veya iptal edilmiş abonelikler

Abonelikler, ilk siparişleri ödenmiş olduğunda başlar. Banka transferi veya nakit için, siparişi ödenmiş olarak işaretlersiniz. 1.9.1 versiyonundan önce bir abonelik ödeme olmadan başlayabilir. Güncellemeyi bir kez **Aktif** olanlarla birlikte **İlk Sipariş: Hiç Ödenmedi** olarak inceleyin. Para gelmişse, örneğin banka transferiyle, siparişi ödenmiş olarak işaretleyin. Aksi takdirde aboneliği iptal edin, aksi takdirde bir sonraki yenileme müşteriye ait karttan alınır.

Bir siparişin iadesi veya iptali, zaten başlamış bir aboneliği sona erdirmez. Başlamışsa aboneliği de iptal edin.

Müşteri e-posta adresine göre abonelikleri aramak için arama çubuğunu kullanın.

## Abonelik durumları

Her durumun ne anlama geldiğini anlamak, dikkat çeken abonelikleri tespit etmenize yardımcı olur:

| Durum | Ne Anlama Gelir |
|--------|----------------|
| **Deneme** | Müşteri, ücretsiz veya indirimli fiyatlı deneme dönemindedir |
| **Aktif** | Abonelik sağlıklıdır — faturalandırma güncel ve erişim aktiftir |
| **Vadesi Doldurulmamış** | Bir ödeme denemesi başarısız oldu — sistem yeniden denemektedir. Müşteri, geçim süresi boyunca erişimine devam eder |
| **Duraklatılmış** | Abonelik geçici olarak askıya alınmıştır — faturalandırma yapılmaz, erişim yok |
| **İptal Edilmiş** | İptal talebi yapılmıştır. Müşteri, dönem sonuna kadar erişimine devam edebilir |
| **Süresi Doldurulmuş** | Abonelik tamamen sona ermiştir — deneme süresi doldu, maksimum faturalandırma döngüsü eklendi veya iptal süresi geçti |

**Vadesi Doldurulmamış** olan abonelikler, en çok dikkat çekenlerdir — ödeme devam ederse ve geçim süresi biterse, abonelik askıya alınır.

## Aboneliğin detaylarını görüntüleme

Herhangi bir aboneliğe tıklayarak detay görünümünü açın. Bunu gösterir:

### Şu anki faturalandırma dönemi

- **Şu anki Dönem Başlangıç / Bitiş** — Aktif faturalandırma penceresinin tarihleri
- **Bir Sonraki Faturalandırma Tarihi** — Bir sonraki tahsilatın yapılacağı tarih
- **Son Faturalandırma Tarihi** ve **Son Faturalandırma Durumu** — En son faturalandırma denemesinin sonucu
- **Faturalandırma Döngüsü Sayısı** — Tamamlanan başarılı faturalandırma döngüsü sayısı

### Abonelik bilgisi

- **Plan** ve **Faturalandırma Seviyesi** — Müşterinin hangi plan ve faturalandırma sıklığına sahip olduğu
- **Ürün / Variant** — Bu abonelikle ilişkili olan katalog ürününü (varsa)
- **Miktar** — Koltuk veya birim sayısı (miktar temelli planlar için)
- **Ödeme Tokenı** — Tekrarlayan faturalandırma için kullanılan saklı ödeme yöntemi

### Deneme detayları

Abonelik deneme aşamasındaysa, **Deneme Bitiş Tarihi** müşteri denemesinin ne zaman sona ereceğini ve tam faturalandırmanın başlayacağını gösterir.

### İptal detayları

İptal edilmiş abonelikler için şunları görebilirsiniz:

- **İptal Türü** — İptalin anında, dönem sonunda mı yoksa planlı mı olduğu
- **İptal Edilme Zamanı** — İptal talebinin yapıldığı zaman
- **İptal Nedeni** — Müşterinin iptal nedeniyle notlar (varsa)
- **Yeniden Aktivasyon Süresi** — Müşterinin yeniden abone olmadan önce aktarım yapabileceği son tarih

### Geçim süresi ve taahhütler

Tüm markdown formatını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.

- **Gecikme Süresi Bitiş Tarihi** — Bir ödeme başarısız olduysa, erişimin askıya alınmasından önceki son tarihi gösterir
- **Minimum Taahhüt Bitiş Tarihi** — Minimum taahhüt içeren planlar için, en erken iptal tarihi

## Bir aboneliği duraklatma

Duraklatılmış bir abonelik, erişimi askıya alırken faturalandırmayı geçici olarak durdurur. Bu, tamamen iptal etmeden bir mola vermek isteyen müşteriler için kullanışlıdır.

Duraklatılmış abonelikleri görüntülemek için **Durum: Duraklatıldı** filtresini kullanın. Detay görünümü şunları gösterir:

- **Duraklatılma Zamanı** — Duraklatmanın ne zaman başladığı
- **Duraklatma Nedeni** — Neden duraklatıldığına dair notlar
- **Otomatik Devam Tarihi** — Ayarlandıysa, aboneliğin faturalandırmayı ve erişimi otomatik olarak yeniden başlatacağı tarih

Abonelikler, otomatik devam tarihinde veya müşteri manuel olarak yeniden etkinleştirdiğinde devam eder.

## Faturalandırma döngüsü günlükleri

Her faturalandırma denemesi — başarılı veya başarısız — faturalandırma döngüsü günlüğüne kaydedilir. Bu geçmişi görüntülemek için **Abonelikler > Faturalandırma Döngüsü Günlükleri** bölümüne gidin.

![Faturalandırma döngüsü günlüğü listesi](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Bir faturalandırma döngüsü günlüğü girdisini okuma

Her günlük girdisi şunları kaydeder:

- **Abonelik** — Bu faturalandırma denemesinin hangi müşteri aboneliğine ait olduğu
- **Döngü Numarası** — Sıralı faturalandırma döngüsü (Döngü 1 = deneme sonrası ilk tahsilat)
- **Faturalandırma Tarihi** — Tahsilatın ne zaman denendiği
- **Durum** — Beklemede, İşleniyor, Başarılı, Başarısız veya Yeniden Deneniyor
- **Tutar dökümü**:
  - **Taban Tutar** — Herhangi bir ayarlama öncesi plan fiyatı
  - **Miktar Tutarı** — Koltuk/birim miktarı için ek ücret
  - **Eklentiler Tutarı** — Aktif eklentilerin toplam maliyeti
  - **İndirim Tutarı** — Uygulanan toplam indirimler
  - **Toplam Tutar** — Tahsil edilen (veya denenen) nihai tutar
- **Ödeme Yöntemi** — Kullanılan kart veya ödeme yöntemi
- **Sağlayıcı İşlem Kimliği** — Ödeme sağlayıcısının referans numarası (iade aramaları için faydalıdır)
- **Başarısızlık Nedeni** — Faturalandırma başarısız olduysa, neden başarısız olduğu (örn., kart reddedildi, yetersiz bakiye)

### Ödeme başarısızlıklarını teşhis etme

Bir müşteri faturalandırma sorunu hakkında size ulaşırsa, aboneliğini bulun ve faturalandırma döngüsü günlüklerini kontrol edin. **Başarısızlık Nedeni** alanı, neyin yanlış gittiğini açıklar. Yaygın başarısızlık nedenleri şunlardır:

- **Kart reddedildi** — Müşterinin kartı bankası tarafından reddedildi
- **Yetersiz bakiye** — Faturalandırma sırasında hesap bakiyesi çok düşüktü
- **Kartın süresi doldu** — Kayıtlı ödeme yönteminin süresi doldu
- **Ağ hatası** — Ödeme sağlayıcısıyla geçici bir bağlantı sorunu — genellikle yeniden denemede çözülür

Süregelen başarısızlıklar için, müşteriyi hesap ayarlarında ödeme yöntemini güncellemeye yönlendirin.

## Yenilemelerin nasıl yerine getirildiği

Her başarılı yenileme tahsilatı, o faturalandırma döngüsü için yepyeni bir ücretli sipariş oluşturur — bu sadece bir ödeme kaydı değildir. O sipariş, tıpkı ödeme sırasında verilen bir sipariş gibi normal yerine getirme sürecinizden geçer:

- **Fiziksel ürünler** — Yenileme siparişi, toplama, paketleme ve gönderim için normal yerine getirme kuyruğunuza girer. Kart tahsil edildiği anda otomatik olarak stok tahsisi yapılmaz, bu nedenle geçici bir stok eksikliği zaten başarılı olmuş bir tahsilatı asla engellemez — siparişi yine de göreceksiniz ve stok elverdiği sürece yerine getirebilirsiniz.
- **Dijital ürünler** — Erişim (indirme bağlantıları, lisans anahtarları), ilk satın alma sırasında olduğu gibi, yenileme siparişi oluşturulduğu anda otomatik olarak yeniden sağlanır.

Yenileme siparişleri, aboneliği başlatan siparişten kargo ve fatura bilgilerini kopyalar, bu nedenle hiçbir şeyi yeniden girmenize gerek yoktur. **Siparişler** listenizde özel bir rozet taşımazlar, ancak belirli bir döngüyü her zaman siparişine geri izleyebilirsiniz: **Abonelikler > Faturalandırma Döngüsü Günlükleri** bölümünü açın, o döngüye ait günlük girdisine tıklayın ve **Sipariş** alanı doğrudan o siparişe bağlanır.

## Otomatik abonelik e-postaları

Spwig, abonelik yaşam döngüsü e-postalarını otomatik olarak gönderir — bunları manuel olarak tetiklemenize gerek yoktur. Satıcıların en sık sorduğu e-postalar:

| Email | When it sends |
|-------|----------------|
| **Yenileme hatırlatması** | Bir sonraki yenileme ücretlendirme işlemi öncesinde |
| **Deneme süresi sona eriyor** | Ücretsiz ya da indirimli bir deneme süresinin tamamlayıcı faturalandırma ile başlayacağından önce |
| **Ödeme başarısız** | Bir yenileme ücretlendirme işleminin başarısız olduğunda hemen sonra, ve kurtarma süresi sona ermek üzereyken bir son kez bildirim olarak |
| **İptal onayı** | Bir aboneliğin iptal edildiğinde |

Spwig, aboneliğin yaşam döngüsünde ilgili noktalarda hoşgeldiniz, ödeme başarılı, duraklatma/devam ettirme, sona erme, yeniden başlatma, plan değişikliği ve ödeme yöntemi sona eren e-postaları da gönderir. Bütün bunlar, sadece e-posta şablonlarıdır — içeriklerini inceleyin veya özelleştirin ve etkin olduklarını onaylayın.

## Müşteri tarafından kendi kendine hizmet

Müşteriler, rutin abonelik değişiklikleri için sizi aramak zorunda kalmazlar — hesaplarında bulunan aboneliklerini yönetebilirler: detayları ve faturalandırma tarihlerini görüntüleyin, duraklatın, devam ettirin, iptal edin ve dosyadaki ödeme yöntemini güncelleyin. Bu, destek kuyruğuna gelenlerin çoğu için yeterli olur. Bir müşteri aboneliği hakkında sizi ararsa, değişikliği admin'de yapmadan önce önce onun hesap sayfasını deneyip denemediğini kontrol etmek önemlidir.

## İpuçları

- Haftada bir kez **Vadesi Geçmiş** filtresini kontrol ederek, çekişmaya açık abonelikleri yakalayın. Müşteriye kısa bir e-posta atmak, kurtarma süresi sona ermeden önce ödeme sorunlarını çözmeye yeterli olabilir.
- Faturalandırma döngüsü kayıtları sadece okunur olur — otomatik olarak oluşturulur ve değiştirilemez. Bunu yapmak, güvenilir bir denetim izi sağlar.
- Eğer bir müşterinin aboneliği **Vadesi Geçmiş** olsa da zaten ödeme yöntemini güncellediğini, bir sonraki otomatik tekrar denemesi yeni kartı alır. Tekrar denemeleri, plan içinde yapılandırılan kurtarma süresi planına göre gerçekleşir.
- **Süresi Doldurulmuş** abonelikler silinmez — raporlama için görünür kalır. Şu anki aktif aboneliklere odaklanmak için tarih filtrelerini kullanın.
- **Deneme** durumdaki abonelikler için, önümüzdeki ilk faturalandırma işlemini öngörmek ve ödeme yöntemi sorunlarını proaktif olarak çözmek için **Deneme Bitiş Tarihi**'ni kontrol edin.
- Eğer bir müşteri, fiziksel bir yenilemenin "hiç gönderilmediğini" söylüyorsa, abonelik kaydına değil, normal teslimat kuyruğuna bakın — yenileme siparişleri, diğer siparişlerle aynı şekilde işlenir ve kuyruğu atlamaz.

Tüm markdown formatlamalarını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.