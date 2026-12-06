---
title: Bir Üyelik Katmanına Kişi Davet Etme
---

Bir davet, belirli bir kişiyi e-posta yoluyla bir üyelik katmanına dahil etmenizi (veya üyelerinizin dahil etmesini) sağlar. Bu, yalnızca davet edilen kişilerin katılabileceği bir VIP kulübü gibi özel bir çevre oluşturmanın en iyi yoludur. Kişi, kişisel bağlantı içeren bir e-posta alır, hesabına giriş yapar ve daveti kabul eder.

## Davetler Nasıl Çalışır

![Davetler listesi](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Her davet, bir **e-posta adresine** ve bir **katmana** bağlıdır.
- E-posta, **14 gün sonra sona eren** **tek kullanımlık bir bağlantı** içerir.
- Bağlantı, yalnızca davetin gönderildiği **aynı e-posta adresini** kullanan hesap için geçerlidir. E-posta birine iletildiyse, davet edilen adresten giriş yapmadıkça daveti kabul edemez.
- Bir davet kabul edildikten sonra tekrar kullanılamaz.

## Yönetim Panelinden Davet Gönderme

![Yeni davet formu](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. **Üyelik > Davetler** bölümüne gidin ve **Üyelik Daveti Ekle**'ye tıklayın.
2. Kişinin **E-posta** adresini girin. **Ad** ve **Soyad** isteğe bağlıdır, ancak bir ad eklemek e-postayı daha kişisel hissettirir.
3. Davet edilecek **Katman**'ı seçin.
4. **Kaydet**'e tıklayın.

Spwig daveti oluşturur ve bağlantıyı hemen e-posta ile gönderir; ardından "Davet ... adresine gönderildi" onayını görürsünüz. E-posta kuyruğa alınamazsa bunun yerine bir uyarı görürsünüz. Bu durumda, tekrar denemeden önce e-posta ayarlarınızı kontrol edin.

**Davetler** listesi, her davetin e-posta adresini, katmanını, kaynağını (**Yönetici** veya **Üye**), kabul edilip edilmediğini ve ne zaman sona ereceğini gösterir. Kabul edilen davetleri bulmak veya yalnızca üyeler tarafından gönderilenleri görmek için filtreleri kullanın. Bir daveti açarak kimin gönderdiğini, ne zaman kabul edildiğini ve sona erme tarihini görebilirsiniz. Bu ayrıntılar salt okunurdur.

> **Not:** Bir yönetici tarafından gönderilen davet, onay olarak sayılır. Katman **Katılmak için onay gerekli** olarak ayarlanmış olsa bile, davet edilen kişi kabul ettiği anda üye olur. Ücretli bir katmana davet etmek, abonelik gerektirmeden doğrudan erişim sağlar; bu, bir hediye (comp) ile aynıdır (bkz. [Müşterileri Üyelere Dönüştürme](managing-members)).

## Üyelerin Diğer Kişileri Davet Etmesine İzin Verme

Üyelerinizin arkadaşlarını davet etmesine izin verebilirsiniz. Katmanı açın (**Üyelik > Katmanlar**) ve **Katılım ve davetler** bölümünde, **Üye davet kotası** değerini, o katmandaki her üyenin aynı anda kaç açık davete sahip olabileceğini belirten sayıya ayarlayın. Varsayılan değer olan `0`, o katman için üye davetlerini kapatır.

- Bir davet, **kabul edilene** veya **sona erene** kadar üyenin kotasından düşülür. Bundan sonra üye o daveti geri alır ve başka bir davet gönderebilir.
- Bir üye, yalnızca **kendi katmanına** kişileri davet edebilir.
- Yalnızca aktif üyeliğe sahip üyeler davet gönderebilir.

Üyeler, davetleri **Hesap > Üyeliğim** bölümünden gönderir. Davet hakkı kalmışsa, **Bir arkadaşını davet et** kutusu belirir ve kalan davet sayısını gösterir. Arkadaşlarının e-posta adresini yazıp **Davet gönder**'e tıklarlar.

### Üye Davetleri Onayınızı Gerektirmeli mi?

Aynı **Katılım ve davetler** bölümünde, arkadaşları içeri girmeden önce incelemek istiyorsanız **Üye davetleri onay gerektirir** seçeneğini işaretleyin. Davet edilen arkadaş kabul ettiğinde, hemen üye olmaz. Bunun yerine, kabulü onaylamanız veya reddetmeniz için [onay kuyruğunuzda](membership-requests) görünür. Bu ayar olmadan, bir üyenin daveti kabul edildiği anda üyelik sağlar. Tek istisna, **Katılmak için onay gerekli** olarak ayarlanmış katmanlardır; bu durumda üye kaynaklı davetler de kuyruğa gider.

## Davet Edilen Kişi Ne Görür

1.

E-postadaki bağlantıyı açarlar.

Giriş yapmamışlarsa, önce hesaplarına giriş yaparlar (veya davet edilen e-posta adresiyle bir hesap oluştururlar).
2.

"Davet edildiniz" yazan ve katmanın adını belirten bir sayfa görünür.

**Daveti kabul et**'e veya daha sonra için **Şimdi değil**'e tıklarlar.
3.

Karşılama mesajı görürler veya davetin onayınızı gerektirmesi durumunda "Üyeliğiniz onay bekliyor" mesajı görürler.

Bağlantı süresi dolmuş veya zaten kullanılmışsa, davetli "Bu davet artık geçerli değil" mesajını görür. Farklı bir e-posta adresiyle oturum açmışlarsa, sayfa onlardan davetin gönderildiği adresle oturum açmalarını ister.

Zaten aynı kademede (veya daha yüksek bir kademede) aktif üye olan bir davetli düşürülmez. Davet yalnızca kullanıldı olarak işaretlenir.

## İpuçları

- Davetler 14 gün sonra süresi dolar. Birisi davetini kaçırdıysa, **Üyelik > Davetler** bölümünden yeni bir tane gönderin.
- Davetlilerden, davet ettiğiniz aynı e-posta adresiyle oturum açmalarını isteyin. "Bu davet çalışmıyor" bildirimlerinin çoğu, hesaplarındaki adresle uyumsuzluktan kaynaklanır.
- İnsanları davet etmeden önce mağazanızın e-posta gönderebildiğinden emin olun (e-posta hesap ayarlarınıza bakın). Aksi takdirde, yönetici davetleri iletilemez.
- Küçük bir üye kotası (örneğin 3 davet), üyeliğinizi daha ayrıcalıklı hissettirir ve topluluğu yönetilebilir tutar.

- Gönderilen veya kabul edilen her davet, yönetici denetim günlüğüne kaydedilir.