---
title: Alan Adı & SSL Ayarları
---

Bu kılavuz, özel bir alan adını Spwig mağazanıza bağlamak ve güvenli HTTPS erişimi için SSL sertifikaları ayarlamak hakkında açıklar. Kurulum sırasında bir alan adı ayarlayabilirsiniz veya daha sonra ekleyebilirsiniz.

> **Ne zaman değiştirebilir:** Alan Adı & SSL, mağazanızın web adresini ve güvenlik sertifikasını kontrol eder, bu nedenle sadece süper kullanıcı (mağaza sahibi) hesapları bunu yönetemez. Herhangi bir personel rolü erişimine sahip değildir ve personel üyeleri, Site Ayarları'nda **Alan Adı & SSL** sekmesini göremez.

## Kurulumdan sonra alan adı ekleme

Spwig'i bir alan adı olmadan (sunucunun IP adresini kullanarak) kurduysanız, herhangi bir zaman bir tane ekleyebilirsiniz.

### 1. Adım: DNS kurulumu

Alan isminizi veya alt alan isminizi sunucunuzun IP adresine yönlendiren bir **A kaydı** oluşturun:

1. Alan isminizi (veya alt alan ismini) sunucunuzun IP adresine yönlendiren bir **A kaydı** oluşturun
2. `shop.example.com` gibi bir alt alan kullanıyorsanız, `shop` için A kaydını oluşturun
3. DNS yayılmasını bekleyin — bu genellikle 5-60 dakika sürer

DNS kaydının çalıştığını doğrulayın:

```bash

dig +short shop.example.com
```

Bu, sunucunuzun IP adresini döndürmelidir.

### 2. Adım: Alan yapılandırması betiğini çalıştırın

Sunucunuza SSH ile girin ve Spwig kurulum dizinine gidin:

```bash

./configure-domain.sh
```

Bu betik şunları yapar:

1. Alan adınızı sorar
2. DNS'in sunucunuza yönlendiğini doğrular
3. Mağaza ayarlarını günceller
4. Let's Encrypt'ten ücretsiz bir SSL sertifikası alır
5. Web sunucusunu HTTPS kullanmak üzere ayarlar
6. İlgili servisleri yeniden başlatır

Mağazanız artık `https://yourdomain.com` adresinden erişilebilir.

### 3. Adım: Mağaza ayarlarını güncelleme

Bir alan ekledikten sonra, yönetici paneline girin ve **Mağaza Ayarları**'na gidin. **Mağaza URL'sinin** yeni alan adınıza eşleştiğini doğrulayın. Bu, e-postaların, faturaların ve bağlantıların doğru adrese sahip olmasına olanak tanır.

## SSL sertifikaları

### Otomatik SSL (Let's Encrypt)

**Tek başına mod**da, kurulum aracı otomatik olarak Let's Encrypt'ten ücretsiz bir SSL sertifikası alır. Bu sertifikalar:

- Tüm büyük tarayıcılar tarafından güvenilir
- 90 gün geçerlidir
- Otomatik olarak yenilenir — günde bir kez yenileme kontrolü yapılır ve sertifikalar 30 günden az süresi kalmışsa yenilenir
- Sizin için tam olarak alan adınızı kapsar (örneğin `shop.example.com`)

Yenileme işlemini manuel olarak yönetmeniz gerekmez.

### Kendi imzalı sertifikalar

Bazı durumlarda, Spwig, Let's Encrypt'in sunucunuza erişememesi veya DNS'in henüz yayılmamış olması gibi nedenlerle kendi imzalı bir sertifikaya sahip olur:

- **Yerel mod** kurulumları (geliştirme/test)
- Let's Encrypt'in sunucunuza erişememesi (port 80'i engelleyen bir güvenlik duvarı, DNS henüz yayılmamış)
- Alan adı yapılandırılmamışken (sadece IP erişimi)

Kendi imzalı sertifikalar trafiği şifreler ancak tarayıcılar tarafından güvenilir değildir - ziyaretçiler bir güvenlik uyarısı görecektir. Bu, test için kabul edilebilir ancak üretimde kullanılmamalıdır.

### Sidecar modu SSL'si

**Sidecar modunda**, mevcut web sunucunuz (Apache, Nginx, Caddy vb.) SSL sonunu işler. Spwig, proxy'nin arkasında HTTP portunda çalışır. Web sunucunuzda SSL'i normalde ne şekilde yapılandırıyorsanız aynı şekilde yapılandırın.

Kurulum, web sunucunuza ekleyebileceğiniz bir proxy yapılandırma bloğu üretir. Nginx için, şu şekle benzer:

```nginx

location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Alan adınızı değiştirme

Farklı bir alan adına geçmek için:

1. Yeni alan adı için DNS kurulumu yapın (sunucunuza yönlendiren A kaydı)
2. Yeni alan adı ile `./configure-domain.sh`'i yeniden çalıştırın
3. Betik, tüm yapılandırmayı günceller, yeni bir sertikaçısı alır ve servisleri yeniden başlatır
4. Yeni URL ile yönetici panelinde **Mağaza Ayarları**'nı güncellediğinizden emin olun

Yeni yapılandırma güncellendiğinde eski alan adınız çalışmayacaktır.

## Sorun giderme

### "DNS doğrulama hatası"

Yeni bir sertifika istemek için, konfigürasyon betiği, sertifika talep etmeden önce alan adınızın sunucunuza yönlendirdiğini kontrol eder. Eğer bu kontrol başarısız olursa,

- `dig +short yourdomain.com` komutuyla A kaydının doğru olduğunu doğrulayın
- DNS yayılımı için birkaç dakika daha bekleyin
- Yabani karakter (wildcard) değil, tam olarak yapılandırdığınız alan adı veya alt alan adını kontrol edin

### "Let's Encrypt hız sınırı aşıldı"

Let's Encrypt, sertifika isteklerini alan adı başına haftada 5 ile sınırlar. Bu sınırı aşırsanız:

- Tekrar denemeden önce 7 gün bekleyin
- Bu arada farklı bir alt alan adı kullanın
- Bekleme süresince mağaza HTTP üzerinden veya kendi imzalı bir sertifika ile erişilebilir kalmaya devam eder

### "80. port erişilemiyor"

Let's Encrypt, alan adı sahipliğini doğrulamak için sunucunuza 80. porttan bağlanmalıdır. Şunları sağlayın:

- Güvenlik duvarınızın 80. porttan gelen TCP trafiğine izin verdiğinden emin olun
- 80. portu engelleyen başka bir uygulama olmadığından emin olun
- Bulut sağlayıcınızın güvenlik grubunun veya ağ güvenlik duvarının 80. portu izin verdiğinden emin olun

### Sertifika yenileme hataları

Otomatik yenileme başarısız olursa, sertifika 90 gün sonra sona erecektir. Manuel olarak yenilemek için:

```bash
docker exec spwig_nginx certbot renew
docker exec spwig_nginx nginx -s reload
```

Bu işlem başarısız olursa, ayrıntılar için yenileme günlüğünü kontrol edin. En yaygın neden, ilk kurulumdan sonra güvenlik duvarı değişikliği nedeniyle 80. portun engellenmesidir.