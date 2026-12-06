---
title: Üyelik Genel Bakış
---

Üyelik, mağazanıza bir üyeler kulübü eklemenizi sağlar. Bir veya daha fazla **kademe** oluşturun — örneğin ücretsiz bir "Arkadaşlar ve Aile" kademesi veya ücretli bir "VIP" kademesi — ve her kademede yer alan müşterilere daha düşük fiyatlar, belirli ürünlere özel erişim veya her ikisini birden verin. Sadakat programının aksine (müşteriler harcama yaparak kazanır), üyelik **verilir**: sizin tarafınızdan, kendi kendine kayıt yoluyla veya ücretli bir plana abone olarak.

![Üyelik paneli](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Üyelik Nerede Bulunur

Üyelik, yönetim kenar çubuğunda kendi grubuna sahiptir ve altında altı alan bulunur:

| Kenar çubuğu öğesi | Ne için kullanılır |
|---|---|
| **Üyelik** (grubun kendisi) | Paneli açar — üyelik programınızın genel görünümü |
| **Üyeler** | Daha önce üyelik sahibi olmuş tüm müşterilerin listesi ve mevcut durumları |
| **Kademeler** | Müşterilerin ait olabileceği kademeleri oluşturma ve yapılandırma |
| **Üye Fiyatları** | Yüzde indirim yerine fiyat listesi kullanan kademeler için ürün bazında açık fiyatlar |
| **Ürün Kısıtlamaları** | Üye olmayanların görebileceği veya satın alabileceği ürünler için ürün bazında kurallar |
| **Davetler** | E-posta ile kişileri bir kademeye davet etme ve üyelerinizin gönderdiği davetleri görüntüleme |
| **İstekler** | Onay gerektiren bir kademeye katılmak isteyen müşteriler için onay kuyruğu |

Yukarıda gösterilen panele ulaşmak için kenar çubuğunda **Üyelik** öğesine tıklayın. Dört istatistik kartı, toplam üye sayınızı, şu anda **Aktif** olanların sayısını, **Beklemede** olanların sayısını ve etkinleştirdiğiniz kademelerin sayısını gösterir. Bunun altında, **Kademeler** bölümü her kademeyi fiyatlandırma modu ve üye sayısı ile birlikte listeler ve **Son Üyeler**, durumlarıyla birlikte en son verilen üyelikleri gösterir. Üstteki **Yeni Kademe** ve **Tüm Üyeler** düğmeleri, en sık kullanacağınız iki yönetim listesine kısayollardır.

## Bir Kademe Nasıl Seçilir

Bir müşteri aynı anda yalnızca bir üyeliğe ait olabilir, ancak kademeleriniz bağımsızdır — ücretsiz bir kademeye ve birkaç ücretli kademeye sahip olabilirsiniz. Her kademede bir **Sıra** vardır: bir müşterinin birden fazla kademeye uygun olabileceği bir senaryo tasarladıysanız, Spwig daha yüksek sıralı kademeyi yetkili olarak kabul eder. Pratikte, bir müşteri tek bir üyelik kaydına sahip olduğu için, sıra çoğunlukla kendi planlamanız için önemlidir — en iyi, en özel kademeye en yüksek sıra numarasını verin.

Bir üyeliğin fiyatlandırma ve görünürlük üzerindeki etkisi, saklanan bir "üye" bayrağına asla dayanmaz — Spwig, bir fiyat gösterildiğinde veya bir satın alma denendiğinde canlı kaydı (durumu ve son kullanma tarihi, ücretli kademeler için bağlı abonelik) her zaman yeniden kontrol eder. Bu, sona ermiş bir aboneliğin veya iptal edilmiş bir üyeliğin üye fiyatlarını hemen kilidi açmayı durdurduğu ve temizlenecek hiçbir şeyin kalmadığı anlamına gelir.

## Bir Üyelik Programının Kontrol Ettiği Dört Şey

1. **Fiyatlandırma** — üyeler, herkese açık fiyattan daha az ödeyebilir. Bunu kademeye göre nasıl yapılandıracağınızı [Üyelik Kademelerini Yapılandırma](membership-tiers) ve indirimin nasıl hesaplandığını ve tahsil edildiğini [Sadece Üyelere Özel Fiyatlandırma](member-pricing) konularında inceleyin.
2. **Görünürlük ve satın alma erişimi** — bir fiyatı gizleyebilir, bir satın almayı engelleyebilir veya bir ürünü üye olmayanlardan tamamen gizleyebilirsiniz. [Sadece Üyelere Özel Kısıtlamalar](membership-gates) konusuna bakın.
3. **Kim üye olur** — Müşteriler listesinden verirsiniz, müşteri kendisi katılır, siz veya üyeleriniz bir davet gönderirsiniz veya müşteri katılmak için ister ve siz onaylarsınız. [Müşterileri Üyeye Dönüştürme](managing-members), [Bir Üyelik Kadesine Kişi Davet Etme](membership-invitations) ve [Üyelik İsteklerini Onaylama](membership-requests) konularına bakın.
4. **Abonelik yoluyla ücretli üyelik** — bir kademe, tekrarlayan bir abonelik planı olarak satılabilir ve aboneliğin durumu değiştikçe üyelik otomatik olarak verilir ve kaldırılır.

## İpuçları

- Önce ücretsiz bir kademeyle başlayın, ardından ücretli kademeleri oluşturun — bu, herhangi bir para el değiştirmeden önce fiyatlandırma ve erişim kısıtlama tercihlerinizin gerçek bir müşteri tarafından doğru göründüğünü doğrulamanın en hızlı yoludur.
- Seçici bir kulüp mu?

Bir kademede **Katılım için onay gerekli** seçeneğini işaretleyin ve başvuruları **Üyelik > Talepler** altında inceleyin veya kişileri doğrudan **Üyelik > Davetler** altında davet edin.
- Bir kademeyi devre dışı bırakmak (**Etkin** seçeneğini kaldırma) geri alınabilir ve kademeye ait indirim veya erişim kısıtlamalarının verilmesini anında durdurur — kademeyi geçmişini silmeden duraklatmak için kullanın.
- Sadakat puanı programını da yürütüyorsanız, üyelik kademelerindeki isteğe bağlı **Bağlı sadakat kademesi** alanı yalnızca kendi kayıtlarınız için bir çapraz referanstır; puanları veya durumu otomatik olarak senkronize etmez.
- Bu alana belirli personel üyelerine tam yönetici yapmadan, **Personel Rolleri** üzerinden **Üyelik** izin kategorisi altında erişim izni verin.