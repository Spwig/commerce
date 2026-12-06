---
title: Müşterileri Üyeye Dönüştürme
---

Bir müşteri, beş yoldan biriyle üye olur: Müşteriler listesinden siz ona yetki verirsiniz, kendisi ücretsiz bir katmana katılır, ücretli bir katmanın planına abone olur, bir daveti kabul eder veya erişim ister ve siz onaylarsınız. Bu kılavuz, ilk üçünü ayrıntılı olarak ele alır, diğerlerini özetler ve ayrıca bir üyeliğin durumunu nasıl okuyacağınızı açıklar.

## Yönetim Panelinden Üyelik Verme

**Müşteriler > Tüm Müşteriler** bölümüne gidin, onay kutularını kullanarak bir veya daha fazla müşteri seçin, **Eylem** açılır menüsünden **Üyeye dönüştür** seçeneğini seçin ve **Git** düğmesine tıklayın.

![Müşterileri üyeye dönüştürme](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Onay ekranında, vereceğiniz **Üyelik katmanını** seçin ve **Üyelik Ver** düğmesine tıklayın. Bilmeniz gereken birkaç nokta:

- **Ücretli katmanlar hediye olarak verilebilir.** Burada bir ücretli katman seçmek, müşterinin ödeme veya abonelik sürecinden geçmesine gerek kalmadan doğrudan verilmesini sağlar — katman seçicisinde "hediye olarak verir" olarak işaretlenir. Bunu tanıtım üyelikleri, basın örnekleri veya iyi niyet jestleri için kullanın.
- **Seçilen katmanda zaten aktif olan üyeler atlanır.** Seçtiğiniz müşteri, seçtiğiniz katmanda zaten aktif bir üyeliğe sahipse, Spwig kaydını kopyalamak veya sıfırlamak yerine olduğu gibi bırakır — kaçının verildiğini ve kaçının atlandığını gösteren bir özet göreceksiniz.
- **Farklı bir katman vermek, müşteriyi o katmana taşır.** Seçilen bir müşteri zaten farklı bir katmana aitse, bu işlem onu yeni seçilen katmana taşır.

Bu şekilde yapılan her atama, kimin ne zaman verdiğini de içerecek şekilde yönetim denetim günlüğüne kaydedilir.

## Kendi Kendine Üyelik Yönetimi

Müşteriler, giriş yaptıklarında hesap panolarından erişilebilen **Hesap > Üyeliğim** (`/account/membership/`) adresinde kendi üyeliklerini yönetirler.

- **Ücretsiz katmanlar** bir **Ücretsiz Katıl** düğmesi gösterir. Tıkladığınızda üyelik anında etkinleşir — onay adımı veya ödeme gerekmez.
- **Onay gerektiren ücretsiz katmanlar** bunun yerine bir **Erişim iste** düğmesi gösterir. Tıkladıktan sonra, siz karar verene kadar müşteri **İstek bekleniyor** görür. Bkz. [Üyelik İsteklerini Onaylama](membership-requests).
- **Ücretli katmanlar** bir **Abone Ol** düğmesi gösterir; bu, müşteriyi o katmanın abonelik planına bağlı ürüne götürür. Normal bir abonelik ödeme işlemi tamamlarlar; Spwig o aboneliği **Aktif** (veya **Deneme**) olarak işaretlediğinde, üyelik otomatik olarak verilir — sizin tarafınızda herhangi bir işlem yapmanıza gerek yoktur.
- Müşterinin zaten bir üyeliği varsa, sayfa o katman için katıl/abone ol düğmesi yerine mevcut katmanlarını ve bir **Mevcut Plan** rozetini gösterir.
- Katmanında davet kotası olan ve davet hakkı kalan üyeler ayrıca bir **Arkadaşını Davet Et** kutusu görür. Bkz. [Bir Üyelik Katmanına Kişi Davet Etme](membership-invitations).

## Davetler

Ayrıca **Üyelik > Davetler** bölümünden e-posta yoluyla birini davet edebilirsiniz. Onlara, kabul sayfasına giden tek kullanımlık bir bağlantı (14 gün geçerli) gönderilir ve kabul ettiklerinde üye olurlar. Bkz. [Bir Üyelik Katmanına Kişi Davet Etme](membership-invitations).

## Ücretli Üyeliklerin Aboneliklerle Nasıl Senkronize Olduğu

Bir ücretli katmanın üyeliği, bağlı aboneliğinin durumunun bir aynasıdır:

- Abonelik **Aktif** olur veya **Deneme** dönemine girer → üyelik otomatik olarak verilir (veya yeniden etkinleştirilir).
- Abonelik **İptal Edilir** veya **Süresi Dolarsa** → üyelik otomatik olarak sona erer.

Bu uzlaştırma, abonelik kaydı her kaydedildiğinde çalışır, bu nedenle üyelikleri "senkronize etmek" için ayrı bir adım yoktur — iptal edilen bir abonelik, iptal yürürlüğe girdiği anda üye fiyatlarını ve kısıtlı erişimi kilidi açmayı durdurur.

## Üyelik Durumunu Anlama

Her üyelik (**Üyelik > Üyeler**, veya gösterge panelindeki **Üyeler** bağlantısı) beş durumdan birini gösterir:

| Durum | Anlamı |
|---|---|
| **Ücretsiz** | Katman verilmedi — müşterinin varsayılan durumu |
| **Beklemede** | Yedekte; şu anda bu durumu üreten bir şey yok. Onay bekleyen bir müşterinin bir *istemi* vardır (bkz. **Üyelik > İstemler**), beklemede bir üyeliği değil. Onayladığınızda **Aktif** olurlar |
| **Aktif** | Üyelik geçerli — müşteri üye fiyatlarını alır ve katmanları için tüm geçişlerden geçer |
| **Süresi Dolmuş** | Üyeliğin son kullanma tarihi geçmiş veya bağlı olduğu abonelik sona ermiştir |
| **İptal Edildi** | Üyelik açıkça iptal edilmiştir |

Yalnızca **Aktif** üyelikler (son kullanma tarihi geçmemiş olanlar) üye fiyatlandırması ve geçişler için sayılır — başka bir duruma sahip olan bir müşteri tam olarak bir üye olmayan gibi muamele görür.

## İpuçları

- Toplu kayıt için **Üyeye dönüştür** seçeneğini kullanın — örneğin, Müşteriler listesini önce filtreleyerek ve ardından tüm sonuçları seçerek mevcut en yüksek harcama yapan müşterilerinize toplu olarak VIP ücretsiz üyelik atayabilirsiniz.
- Ücretsiz verilen ücretli bir üyelik, fiyatlandırma ve geçiş amaçları için aboneliğe dayalı bir üyeliğin aynısı gibi davranır — tek fark, son kullanma tarihini sürdüren bir aboneliğin olmamasıdır, bu nedenle değiştirene kadar aktif kalır.
- Müşterileri kendi kayıt e-postalarınızda veya site banner'larınızda **Hesap > Üyeliğim** bölümüne yönlendirin — durumlarını görebilecekleri ve size başvurmadan katılabilecekleri veya abone olabilecekleri tek yer burasıdır.
- Bir müşteri üye fiyatının görünmediğini söylüyorsa, önce **Üyelik > Üyeler** bölümünde durumlarını kontrol edin — **Süresi Dolmuş** veya **İptal Edilmiş** bir kayıt en yaygın nedendir.
- Bu alanı tamamen destek personeline devredin, onları tam yönetici yapmayın — **Personel Rolleri** altında **Üyelik** izin kategorisini verin.