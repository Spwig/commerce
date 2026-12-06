---
title: Üyelik Kademelerini Yapılandırma
---

Kademe, üyelik programınızın temel yapı taşıdır. Bu kademede yer alan üyelerin ne ödeyeceğini, katılımın bir maliyeti olup olmadığını, müşterilerin anında katılıp katılmayacağını veya onayınıza ihtiyaç duyup duymadığını ve bir üyenin kaç davet verebileceğini tanımlar. Bu kılavuz, kademe formundaki her alanı ele alır.

**Üyelik > Kademeler** bölümüne gidin ve **Üyelik Kademesi Ekle**'ye (veya panelden **Yeni Kademe**'ye) tıklayın.

![Üyelik kademe formu](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Temel Bilgiler

| Alan | Açıklama |
|---|---|
| **Ad** | Kadenemin adı, müşterilere gösterilir (ör. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | URL uyumlu tanımlayıcı, ad alanından otomatik doldurulur |
| **Açıklama** | Üyelik Sayfamda müşterilere gösterilen isteğe bağlı notlar |
| **Sıra** | Daha yüksek sayılar önceliklidir — bunun neden önemli olduğunu görmek için [Üyelik Genel Bakış](membership-overview) bölümüne bakın |
| **Simge** | Kadenemin rozetinde kullanılan bir Font Awesome simge sınıfı (ör. `fa-crown`) |
| **Renk** | Kadenemin rozetinde kullanılan bir hex renk (ör. `#C9A227`) |
| **Etkin** | Kademeyi duraklatmak için işareti kaldırın — üyeler statülerini korur, ancak kimse yeni katılamaz ve indirim sunumu durur |

## Fiyatlandırma

**Fiyatlandırma modu** alanı, bu kadenenin diğerlerinden daha iyi bir fiyata sahip olup olmayacağını (ve nasıl olacağını) belirler:

| Mod | Ne yapar |
|---|---|
| **Üye fiyatlandırması yok** | Kademe yalnızca kısıtlı erişim için var — fiyat değişikliği yok |
| **Normal fiyattan yüzde indirim** | Her uygun ürün, belirlediğiniz **İndirim yüzdesi** kadar (0–100) indirimli olur |
| **Ürün bazlı fiyat listesi** | Her ürün için ayrı ayrı açık bir fiyat belirlersiniz, **Üyelik > Üye Fiyatları** altında |

**Normal fiyattan yüzde indirim** seçeneğini seçerseniz, **İndirim yüzdesi** alanını doldurun — örneğin, %15 indirim için `15`. **Ürün bazlı fiyat listesi** seçeneğini seçerseniz, indirim yüzdesi alanı yok sayılır; bunun yerine, fiyatları ürün bazında belirlemek için [Yalnızca Üyeler İçin Fiyatlandırma](member-pricing) bölümüne gidin.

Bir kademe **fiyatlandırmayı** ve kimin uygun olduğunu kontrol eder — kendi görünürlük ayarlarını taşımaz. Bir üyenin bir ürünü görüp göremeyeceği veya satın alıp alamayacağı, **Üyelik > Ürün Kısıtlamaları** altında (ürün bazında veya mağaza genelinde) ayrı olarak yapılandırılır ve isteğe bağlı olarak belirli bir kademe gerektirebilir — bkz. [Yalnızca Üyeler İçin Kısıtlamalar](membership-gates).

## Ücretli Üyelik

Bu kademeyi ücretsiz vermek yerine tekrarlayan bir abonelik olarak satmak için **Ücretli üyelik** kutusunu işaretleyin. İşaretlendikten sonra, açılır menüden bir **Abonelik planı** seçin — bu, Spwig'in diğer yerlerinde de kullanılan aynı abonelik planı motorudur (bkz. [Abonelik Planları](subscription-plans)). Bir müşteri, o plana abone olarak ücretli bir kademeye katılır; Spwig, aboneliğin durumu değiştikçe üyeliği otomatik olarak verir ve kaldırır — senkronize tutmak için başka bir şey yapmanıza gerek yoktur. Bunun tam olarak nasıl çalıştığını ve ücretli bir kademeyi bir müşteriye manuel olarak nasıl hediye edebileceğinizi görmek için [Müşterileri Üyelere Dönüştürme](managing-members) bölümüne bakın.

Ücretsiz bir kademe için **Ücretli üyelik** kutusunu işaretli bırakmayın — müşteriler tek tıkla kendileri katılabilir.

## Katılım ve Davetler

Bu bölüm, müşterilerin kademeye nasıl katıldığını kontrol eder.

| Alan | Açıklama |
|---|---|
| **Katılım için onay gerekli** | Müşteriler ücretsiz bir kademeye doğrudan katılamaz. **Erişim iste** butonuna tıklar ve siz **Üyelik > İstekler** altında onaylar veya reddedersiniz. Müşterilerin ücretsiz kademelere anında katılmasına izin vermek için işareti kaldırın. Abonelik yoluyla katılınan ücretli kademeler üzerinde hiçbir etkisi yoktur. |
| **Üye davet kotası** | Bu kademede her üyenin aynı anda kaç bekleyen daveti olabileceği. `0` (varsayılan) üyelerin kimseyi davet edemeyeceği anlamına gelir. |
| **Üye davetleri onay gerektirir** | İşaretlendiğinde, bir üyenin davetini kabul eden bir arkadaş, hemen üye olmak yerine onay kuyruğunuza gider. |

Tam iş akışları için [Üyelik İsteklerini Onaylama](membership-requests) ve [Bir Üyelik Kademesine Kişi Davet Etme](membership-invitations) bölümlerine bakın.

## Bağlantılar ve Meta

Daraltılmış **Bağlantılar** bölümü, isteğe bağlı bir **Bağlı sadakat kademesi** içerir — sadakat puanı programınızdaki bir kademeye çapraz referans, yalnızca kendi muhasebe kayıtlarınız içindir; otomatik olarak senkronize edilmez.

Daraltılmış **Meta** bölümü, kadenenin dahili referans UUID'sini ve zaman damgalarını gösterir; bunlara genellikle dokunmanıza gerek yoktur.

## İpuçları

- Ücretli bir kadenenin abonelik planına, üyeleri gerçekten nasıl tutmak istediğinize uygun bir fatura aralığı verin — aylık başlamak için en kolayıdır ve fiyatlandırma ayarlanırsa iptal etmek de en kolayıdır.
- **Fiyatlandırma modu** **Üye fiyatlandırması yok** olarak ayarlanmış bir kade, tek başına bile faydalıdır — onu, fiyat üzerinden değil de Ürün Kapıları üzerinden kısıtlanan "Erken Erişim" gibi saf bir erişim kadesi olarak kullanın.
- Daha sonra iki mevcut kade arasına yeni bir kade eklemek için her şeyi yeniden numaralandırmak zorunda kalmamak için, aralıklı sıra numaraları (10, 20, 30) seçin.
- Bir kadenin fiyatlandırma modunu veya indirim yüzdesini değiştirmek, o kadenin tüm mevcut üyeleri için anında geçerli olur — bireysel üyelikleri yeniden kaydetmenize gerek yoktur.
- Devre dışı bırakılmış bir kadenin mevcut üyeleri üyelik durumlarını korur, ancak [Sadece Üyelere Özel Fiyatlandırma](member-pricing) ve [Sadece Üyelere Özel Kapılar](membership-gates) her ikisi de onları uygun olarak kabul etmeyi durdurur — buna hazır olduğunuzda bir kadeyi devre dışı bırakın.