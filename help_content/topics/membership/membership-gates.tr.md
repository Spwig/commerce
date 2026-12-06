---
title: Yalnızca Üyelere Açık Kısıtlamalar
---

Bir kısıtlama, fiyatlandırma bağımsız olarak, bir ürün üzerinde üyeliği olmayan bir kişinin ne görebileceğini veya ne yapabileceğini kontrol eder. Bir ürünü üyelere özel olarak ayırmak istediğinizde bir kısıtlama kullanın — bu, fiyatını gizlemek, satın alma düğmesini engellemek veya ürünü tamamen gizlemek anlamına gelebilir.

## Üç Kısıtlama Modu

**Üyelik > Ürün Kısıtlamaları** bölümüne gidin, kısıtlamak istediğiniz ürünü bulun (veya ekleyin) ve bir **Yalnızca üyelere özel mod** seçin:

| Mod | Üyesi olmayan bir kişi ne görür |
|---|---|
| **Herkese açık** | Kısıtlama yok — her ürün için varsayılan |
| **Fiyatı üyelere gizle** | Ürün sayfası ve listeler ürünü gösterir, ancak müşteri uygun bir üye olana kadar fiyat gizli kalır |
| **Fiyatı göster, satın almayı üyelere engelle** | Fiyat görünür, ancak sepete ekleme ve ödeme işlemi üyelere engellenir |
| **Ürünü üyelere tamamen gizle** | Ürün, üyesi olmayan bir kişinin görebileceği hiçbir yerde görünmez — listeler, arama veya doğrudan bağlantı |

İsteğe bağlı olarak bir **Gerekli kademe** belirleyin — *herhangi* bir aktif üyenin kısıtlamadan geçmesine izin vermek için boş bırakın veya belirli bir kademe seçin (ör. yalnızca VIP) böylece diğer üyeler bu tek ürün için üyelere aynı muameleyi görür.

## Bir Mod Seçmek: SEO Takası

**Fiyatı gizle** ve **Fiyatı göster, satın almayı engelle** seçenekleri, ürünün keşfedilebilir olmasını sağlar — arama motorları tarafından dizine eklenir, site haritanızda ve ürün akışlarınızda görünür ve henüz üye olmayan kişilerden bile organik trafik ve "önizleme" ilgisini tetikleyebilir. Eşsizliğin kendisini pazarlamanızın bir parçası olarak kullanmak istiyorsanız, bu genellikle daha iyi bir seçimdir.

**Ürünü tamamen gizle**, ürünü mağaza listelerinden, aramadan ve (anonim ziyaretçilere sunulmadığı için) fiilen arama motoru dizinlemesinden de kaldırır. Bir ürünün gerçekten de halka keşfedilebilir olmaması gerektiği durumlarda bunu seçin — örneğin, bir iç ticari katalog veya lansman öncesi ambargo altındaki bir ürün serisi.

Emin değilseniz, **Fiyatı gizle** veya **Fiyatı göster, satın almayı engelle** ile başlayın — daha sonra her zaman **Tamamen gizle** olarak sıkılaştırabilirsiniz, ancak bir ürünü gizledikten sonra kaybedilen arama görünürlüğünü geri kazanmak daha yavaştır.

## Mağaza Geneli Varsayılan

Varsayılan olarak her ürün **Herkese açıktır**. *Tüm mağazayı* tek bir yerden üyelere özel yapmak için, **Site Ayarları > E-Ticaret** altında **Mağaza geneli üyelere özel mod** ayarlayın (isteğe bağlı olarak bir **Mağaza geneli gerekli kademe** ile eşleştirin). Her ürün o zaman o kısıtlamayı devralır — kendi kısıtlaması olan ürünler hariç, bunlar her zaman mağaza geneli varsayılanını geçersiz kılar (bireysel bir ürünü **Herkese açık** olarak ayarlamak dahil).

## Uygunluk Nasıl Çalışır

Bir ziyaretçi, aktif bir üyeliğe sahip olduğunda (aktif sayılanlar için [Üyelik Genel Bakış](membership-overview) bölümüne bakın) ve kısıtlama bir **Gerekli kademe** belirtiyorsa, üyeliği tam olarak o kademede olduğunda bir kısıtlama için "uygun" hale gelir. Uygun bir ziyaretçi, ürünü tam olarak kısıtlamasız bir ürün gibi görür — tam fiyat, tamamen satın alınabilir, tamamen görünür.

## Örnek: Erken Erişim Lansmanı

**Senaryo:** Yeni bir ürün serisi, ilk iki hafta boyunca yalnızca VIP kademeniz tarafından görülebilmeli ve satın alınabilmelidir.

1. Ürünü normal şekilde yayınlayın.
2. **Üyelik > Ürün Kısıtlamaları** bölümüne gidin, ürünü seçin ve **Yalnızca üyelere özel mod**'u **Ürünü üyelere tamamen gizle** olarak ayarlayın.
3. **Gerekli kademe**'yi `VIP` olarak ayarlayın.
4. Erken erişim penceresi sona erdikten sonra, ürünü mağaza genelinde kullanılabilir hale getirmek için modu **Herkese açık** olarak değiştirin.

## İpuçları

- Bir kapı, [Sadece Üyelere Özel Fiyatlandırma](member-pricing) özelliğinden bağımsızdır — bir ürünün görünürlüğünü kısıtlayabilir ve ona üyelere özel indirim uygulamayabilirsiniz, ya da tam tersini yapabilirsiniz.
- Bir ürün tamamen görünür kalmalı ve sadece üyelere daha düşük bir fiyatla ödül verilmeliyse, kapıya hiç gerek yoktur — Sadece Üyelere Özel Fiyatlandırma bunu tek başına halleder.
- **Gerekli seviye** ayarını en yüksek seviyenizle birleştirerek, yalnızca indirim alan alt seviyelerden farklı, gerçek bir "VIP özel" ürün yelpazesi oluşturun.
- Kapılı ürünleri düzenli olarak gözden geçirin — bir promosyon dönemi kapandıktan sonra **Tamamen Gizle** modunda bırakılan bir ürün, artık onu görüntülemesini istediğiniz müşteriler için görünmez hale gelir.
- Kapılar kategori bazında değil, ürün bazında uygulanır — tüm bir kategoriyi kapı altına almak için, kategori içindeki her ürüne aynı modu uygulayın.