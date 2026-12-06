---
title: Üye-Only Fiyatlandırma
---

Üye-Only fiyatlandırma, bir ürünün elverişli olduğu bir seviyede oturum açmış birinin — ve diğer tüm kişilere göre daha düşük bir fiyatla — daha düşük bir fiyatını görebileceği ve ödeyebileceği anlamına gelir. Bu daha düşük fiyatın nasıl hesaplandığı, seviyenin **Fiyatlandırma modu**'na bağlıdır, bu da [üyelik seviyesi](membership-tiers) üzerinde ayarlanır.

## İki Fiyatlandırma Modu

**Normal fiyattın yüzdesi** — bu, seviyede bir kez ayarlanır (örneğin, `15` için %15 indirim) ve her elverişli ürünün normal fiyatına otomatik olarak uygulanır. Bu en basit seçenektir: her ürün için kurulum gerekmez.

**Ürün bazında fiyat listesi** — her ürün (hatta her bir varyant) için açık bir üye fiyatı belirlersiniz, **Üyelik > Üye Fiyatları** altında. Düz bir yüzdelik oran uymuyorsa kullanın — örneğin, ürün marjına göre değil, tek bir indirim oranı ile değişen ticari/daha büyük mağaza fiyatlandırması için.

## Fiyat Listesini Kurma

Eğer bir seviyenin fiyatlandırma modu **Ürün bazında fiyat listesi** ise, **Üyelik > Üye Fiyatları**'na gidin ve bu seviye için fiyatlandırılmak istediginiz her ürün için bir satır ekleyin:

| Alan | Açıklama |
|---|---|
| **Seviye** | Bu fiyatın geçerli olduğu seviye |
| **Ürün** | Fiyatlandırılmakta olan ürün |
| **Varyant** | Ürünün tamamını fiyatlandırmak için boş bırakın; aksi takdirde belirli bir varyantı fiyatlandırın |
| **Üye fiyatı** | Bu seviyenin bir üyesi tarafından ödenen fiyat |
| **Aktif** | Bu satırı silmeden devre dışı bırakmak için işareti kaldırın |

Bir ürün, her seviye başına en fazla bir fiyat listesi satırına sahip olabilir (ve isteğe bağlı olarak, belirli varyantlar için daha fazla satır) — Spwig, aynı seviye/ürün/varyant kombinasyonu için çakışmaları önler. **Üye fiyatı**, mağazanızın temel para biriminde (Site Ayarları'nda ayarlanmıştır) girilmelidir; Spwig, bir üye farklı bir para biriminde alışveriş yaparken bunu otomatik olarak çeker.

Eğer bir fiyat listesi seviyesinde bir ürüne ait bir satır yoksa, bu ürün o seviye için indirime tabi tutulmaz — hiçbir geçici indirim yoktur.

## Marjlarınızın ve Satışlarınızın Korunmasına Dair Kural

Bir seviyenin hangi fiyatlandırma modunu kullandığına bakılmaksızın, bir üyenin sadece **normal satış fiyatının ve üye fiyatının** daha düşük olanını ödediği söylenebilir — üye indirimi, aktif bir satışın üzerine eklenmez ve bir üye, bir üye olmayandan daha kötü olamaz. Somut olarak:

- Eğer bir ürün satışta değilse, üye indirimi olan fiyatı görür ve öder.
- Eğer bir ürün, üyenin indirimi tarafından verebileceği kadar daha derin bir satışta ise, üye sadece satış fiyatını alır — herkese aynı şekilde.
- Eğer bir ürünün satışının üyenin indirimi kadar derinliği yoksa, üye yine de kendi üye fiyatını alır.

Bu karşılaştırma — ve bir üyenin ödeme anında gerçekten ne ödediği — her yerde aynı şekilde çözülür: ürün sayfaları, sepet, ödeme ve sipariş onayları her zaman aynı fikri paylaşır.

## Hangi Ürünler Üyelik Fiyatlandırmasına Sahip

Üye fiyatlandırması **Basit**, **Değişken** ve **Dijital** ürünleri kapsar. Ürün Paketleri, Hediye Kartları, Özelleştirilebilir Ürünler, Yapılandırılamaz Ürünler veya Rezervasyon Ürünleri hariç tutulur — bu ürün türleri, şu anda bir üye indirimi desteklemeyen kendi fiyatlandırma yolları üzerinden ücretlendirilir. Eğer bu ürün türlerinden birinde sadece üye yararlanımı olsun istiyorsanız, [Üye-Only Gates](membership-gates) 'a bakarak bunu kapatmayı (örneğin) düşünün, fiyat indirimi yerine.

## Örnek: Ürün Listesi Fiyatlandırmasıyla Bir Ticari Seviye

**Senaryo:** "Ticari" seviyeniz, ürün bazında değişen, düz bir yüzdelik oran değil, daha çok ürün marjına göre değişen perakende fiyatları alıyor.

1. Ticari seviyede, **Fiyatlandırma modu**'nu **Ürün bazında fiyat listesi** olarak ayarlayın.
2. **Üyelik > Üye Fiyatları**'na gidin ve bir satır ekleyin: Seviye = `Ticari`, Ürün = `Seramik Çanak - Büyük`, Üye fiyatı = `18.00`.
3. Her bir ürün için bu işlemi tekrarlayın. Bu seviye için satır eklenmeyen ürünler, Ticari üyeler için kendi normal fiyatlarını korur.

## Örnek: Düz Bir İndirimle Bir VIP Seviyesi

**Senaryo:** "VIP" seviyeniz, her şey için %15 indirim, ürün bazında kurulum yok.

1. VIP seviyesinde, **Fiyatlandırma modu**'nu **Normal fiyattan yüzdelik indirim** olarak ayarlayın.
2. **İndirim yüzdesi**'ni `15` olarak ayarlayın.
3.

Mağazanızdaki her basit, değişken ve dijital ürün, VIP üyeler için %15 indirimli hale gelmiştir, ancak bir canlı satış zaten bu indirimi geçiyorsa bu durum geçerli değildir.

## İpuçları

- Küçük, seçkin bir ürün seti için bir fiyat listesi kullanın (örneğin, bir perakendecilik kataloğu); tüm mağaza için kolayca anlaşılebilir bir avantaj için yüzde kullanın.
- Varyantlar için bireysel fiyatlar, küçük boyutun farklı, büyük boyuttan farklı olduğunu belirtmenize olanak tanır; ürün düzeyinde satırı bir geçici çözüm olarak ayarlayın ve fiyat gerçekten farklıysa sadece varyant satırlarını ekleyin.
- Bireysel fiyatlandırma ve canlı bir satışın birlikte çalışmadığını unutmayın - beklenen bireysel indirim görünüyorsa, zaten daha düşük bir canlI satış fiyatının olup olmadığını kontrol edin.
- Bireysel bir fiyatı test etmek için gerçek bir üyeye (veya onu korsanlaştırmak) olarak oturum açın ve ürün sayfasını görün - bir fiyat listesi satırının doğru şekilde bağlandığını onaylamak için en hızlı yoldur.
- Paket, hediye kartı, özelleştirilebilir, yapılandırılamaz ve rezervasyon ürünleri bireysel bir fiyat göstermeyecektir - bunlar için bir fiyat listesi girişi üzerinde zaman harcamayın; sadece bunları alabilecek kimseyi sınırlamak isterseniz, "Yalnızca Üyeler" kapısını ekleyin.

Markdown formatlamasını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.