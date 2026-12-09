---
title: Ortaklık Programı Genel Bakış
---

Spwig ortaklık programı özelliği, komisyon karşılığında ürünlerinizi tanıtan ortaklar kazanmanızı sağlar. Bu pazarlama kanalı, benzersiz izleme bağlantılarını kitleleriyle paylaşan influencer'lar, blog yazarları, içerik üreticileri ve marka elçileri aracılığıyla erişiminizi genişletir. Birisi bir ortağın bağlantısına tıklayıp bir satın alma yaptığında, ortak komisyon kazanır ve siz bir müşteri kazanırsınız.

Bu genel bakış, ortaklık programının ne olduğunu, kime hitap ettiğini ve satıcıların satışları artıran bir ortak ağı oluşturmak için bunu nasıl kullandığını açıklar.

![Tedarikçi Paneli](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Temel Kavramlar

Ortaklık programınızı yapılandırmak ve yönetmek için bu temel terimleri anlamanız faydalı olacaktır:

| Terim | Tanım |
|------|------------|
| **Ortak (Affiliate)** | Ürünlerinizi tanıtan ve yönlendirilen satışlar üzerinden komisyon kazanan bir ortak |
| **Program** | Oranlar, kurallar ve ayarlar içeren bir komisyon yapısı (birden fazla program oluşturabilirsiniz) |
| **İzleme Bağlantısı** | Ortağın kodunu içeren benzersiz bir URL (ör. `yourstore.com/?ref=CODE`) |
| **Komisyon** | Yönlendirilen bir satış için ortağın kazandığı ödeme, program kurallarına göre hesaplanır |
| **Çerez Ömrü (Cookie Lifetime)** | Bir müşteri ortak bağlantısına tıkladıktan sonra izleme çerezinin ne kadar süre (gün cinsinden) kalıcı olduğu |
| **Ödeme (Payout)** | Birden fazla onaylanmış komisyonu tek seferde sonlandıran toplu ödeme |
| **Tedarikçi Paneli (Merchant Dashboard)** | Programları, ortakları, komisyonları ve ödemeleri yönetmek için yönetim arayüzünüz |
| **Ortak Portalı (Affiliate Portal)** | Ortakların kazançlarını görüntülediği, izleme bağlantılarını aldığı ve ödeme talebinde bulunduğu herkese açık panel |

## Nasıl Çalışır

Ortaklık iş akışı dört ana aşamayı izler:

### 1. Başvuru
Ortaklar, mağazanızdaki `/affiliate/` adresindeki herkese açık ortak portalı üzerinden programınızı keşfeder ve başvurularını gönderir. Açık programlar için **otomatik onay** veya davetli ortaklıklar için **manuel inceleme** etkinleştirebilirsiniz.

### 2. Onay
Bekleyen başvuruları **Pazarlama > Ortaklar** bölümünde incersiniz. Onaylamadan önce her başvuru sahibinin web sitesini, sosyal medya varlığını ve kitle uyumunu kontrol edin. Onaylandıktan sonra, ortak giriş bilgilerini alır ve paneline erişebilir.

### 3. Tanıtım
Onaylanan ortaklar, portallarından benzersiz yönlendirme bağlantıları alır. Bu bağlantıları blog gönderilerinde, sosyal medyada, e-posta bültenlerinde veya kitleleriyle bağlantı kurdukları her yerde paylaşırlar. Birisi bağlantıya tıkladığında Spwig bir izleme çerezi ayarlar.

### 4. Kazanç
Bir müşteri, çerez ömrü içinde ve bağlantıya tıkladığı tarayıcıda sipariş verdiğinde, Spwig siparişi ortağa atar. Birden fazla ortağın bağlantısına tıkladıysa, son tıklanan geçerli olur. Spwig, sipariş teslim edildiğinde komisyonu oluşturur. Kasada yapılan satışlar, abonelik yenilemeleri ve kendiniz oluşturduğunuz siparişler komisyon kazanmaz. Komisyonları **Pazarlama > Komisyonlar** bölümünde inceleyip onaylarsınız, ardından ortaklar minimum ödeme eşiğine ulaştığında ödemeleri işlersiniz.

## Tedarikçi İş Akışı Genel Bakış

Tedarikçi olarak, programın tüm yaşam döngüsünü yönetim panelinizden yönetirsiniz:

### Program Oluşturma
**Pazarlama > Ortaklık Programları** bölümünde bir veya daha fazla ortaklık programı oluşturarak başlayın. Her programın kendi komisyon yapısı, çerez ömrü ve onay ayarları vardır. Influencer'lar için (daha yüksek komisyon) ve genel ortaklar için (daha düşük komisyon) ayrı programlar oluşturabilirsiniz.

### Başvuruları İnceleme
Yeni ortak başvuruları **Pazarlama > Ortaklar** bölümünde **Beklemede** durumuyla görünür. Her başvuruyu inceleyerek ortağın markanız için uygun olup olmadığını doğrulayın. Hesabını etkinleştirmek için onaylayın veya bir neden vererek reddedin.

### Komisyonları Onaylama
Ortaklar satış ürettiğinde, komisyonlar **Pazarlama > Komisyonlar** bölümünde **Beklemede** durumuyla görünür. Bağlı siparişi inceleyerek meşru olup olmadığını doğrulayın (kendi kendine yönlendirme değil, iade edilmemiş bir sipariş değil) ve buna göre onaylayın veya reddedin.

### Ödeme İşlemlerinin İşlenmesi
Birimlerinize en az ödeme eşiği üzerinde onaylı komisyon birikmiş olduğunda, **Pazarlama > Ödemeler** üzerinden toplu ödeme işlemlerini gerçekleştirin. Spwig, otomatik ödemeler için PayPal ve Airwallex ile entegre, ya da manuel banka geçişlerini kaydedebilirsiniz.

## Üye Akışı Genel Bakış

Birlikte çalıştığınız programı nasıl algıladıkları hakkında anlaşılması, daha iyi bir onboarding ve destek tasarlamak için size yardımcı olur:

### Başvuru

Birlikte çalıştığınız portalı ziyaret eden birlikte çalışanlar, program detaylarını (komisyon oranı, kupon süresi, ödeme koşulları) okur ve iletişim bilgileri ve tanıtım kanalları ile birlikte bir başvuru sunar.

### Bağlantı Oluşturma

Onaylandıktan sonra, birlikte çalışanlar dashboardlarına girerek takip bağlantıları oluşturur. Genel mağaza bağlantıları ya da tanıtım yapmak istedikleri belirli ürünler/kategoriler için bağlantılar oluşturabilirler.

### Tanıtım

Birlikte çalışanlar, potansiyel müşterilerle bağlantı kurdukları her yerde takip bağlantılarını paylaşır: blog yazıları, YouTube videoları, Instagram hikayeleri, e-posta bültenleri ya da karşılaştırma siteleri.

### Ödeme Talebi

Birlikte çalışanlar, birlikte çalışan portalı dashboardu aracılığıyla anlık olarak kazançlarını takip eder. Onların onaylı bakiyesi en az ödeme eşiğine ulaştığında, bir ödeme talebi gönderebilirler.

## Her Özellik İçin Nerede Bulunur

| Özellik | Admin Yeri | Açıklama |
|---------|---------------|-------------|
| **Programlar** | Pazarlama > Birlikte Çalışan Programları | Komisyon yapılandırmasını oluşturun ve yapılandırın |
| **Birlikte Çalışanlar** | Pazarlama > Birlikte Çalışanlar | Başvuruları inceleyin, birlikte çalışan hesaplarını yönetin |
| **Komisyonlar** | Pazarlama > Komisyonlar | Bekleyen komisyonları inceleyin ve onaylayın |
| **Ödemeler** | Pazarlama > Ödemeler | Birlikte çalışanlara toplu ödeme işlemesi |
| **Ayarlar** | Pazarlama > Birlikte Çalışan Ayarları | Genel ayarlar, ödeme sağlayıcıları, portal özelleştirme |
| **Dashboard** | Pazarlama > Birlikte Çalışan Dashboardu | Tıklama, sipariş ve komisyon toplamları ile analizlerin özeti |

Birlikte çalışanlar tarafından kullanılan portal, mağaza URL'sinin genel URL'sindeki /affiliate/ adresinde otomatik olarak mevcuttur.

## Sık Kullanılan Kullanım Durumları

Spwig birlikte çalışan programını kullanarak işlerini büyütmek için satıcıların dört kanıtlanmış yolu vardır:

### Sosyal Medya Etkinlikleri

Hedef kitlenizde etkin bir şekilde çalışan sosyal medya etkinlikleri ile birlikte çalışın. Daha fazla kaliteli etkinlik çekmek için %15-20 arası daha yüksek komisyon oranları sunun. Her bir iş birliğini ölçmek için takip bağlantılarını kullanın.

### Marka Temsilcileri

Müşterilerinizi, marka savunucusu haline getiren sadık bir ağ oluşturun. Tekrarlayan müşterilere, arkadaşları ve aileleri için komisyon kazanmaları için birlikte çalışan hesapları sunun. Bu, tutkulu toplulukları olan özel ürünler için özellikle işe yarar.

### İçerik Üreticileri

Alışveriş rehberi, inceleme veya karşılaştırma içeriği oluşturan blog sahiplerini, YouTubers'ı ve podcast sahiplerini işe alın. Daha uzun süreli içerikleri olan birlikte çalışanlar, aylık olarak düzenli referanslar oluşturabilir.

### Referans Ağları

Müşterilerinize sevdikleri ürünleri paylaşmalarına ve komisyon kazanmalarına izin verin. Bu, memnun olan müşterilerin promosyoncu haline gelmesine ve yeni müşterilerin yanı sıra birlikte çalışanların da olmasına neden olan viral bir döngü oluşturur.

## İpuçları

- **Bir programla başlayın** — %10'luk bir komisyon oranı ve 30 günlük kupon süresiyle genel bir birlikte çalışma programı oluşturun.

Daha sonra, hangi birlikte çalışanların en iyi performans gösterdiğini anladığınızda özel programlar ekleyebilirsiniz.
- **Açıklayıcı beklentiler belirleyin** — birlikte çalışan portalında onay sürecinizi, komisyon zamanlamalarınızı ve ödeme planınızı belgeler.

Transparency, güveni artırır ve destek isteklerini azaltır.
- **Yalanlama kontrolü** — kendi bağlantılarından alışveriş yapma (birlikte çalışanların kendi bağlantılarından alışveriş yapması), çok yüksek iade oranları veya şüpheli tıklama desenleri gibi kırmızı bayrakları olan komisyonları inceleyin.

Yalanlama komisyonlarını hemen reddedin.
- **Düzenli iletişim kurun** — programla ilgili haberler, promosyon kalendarı vurguları ve en iyi performans sergileyenleri takdir etmek için birlikte çalışanlarınıza aylık güncellemeler gönderin.

Tüm markdown formatlamasını, resim yollarını, kod bloklarını ve teknik terimleri koruyun.

Aktif iletişim, bayilerin ilgi göstermesini ve tanıtım yapmasını sağlar.
- **Mobil için optimize edin** — Bayilerin çoğu bağlantıları sosyal medyada paylaşır ve tıklamaların büyük çoğunluğu mobil cihazlardan gelir.

Tavsiye edilen müşteriler için sorunsuz bir deneyim sağlamak üzere ödeme akışınızı telefonlarda test edin.
- **Yaratıcı varlıklar sağlayın** — Bayilerin içeriklerinde kullanabilecekleri banner görselleri, ürün fotoğrafları ve önceden yazılmış metinler sağlayarak ürünlerinizi tanıtmalarını kolaylaştırın.