---
title: Veritabanı Yedekleri
---

Düzenli yedekler, mağazanızın verilerini — siparişler, müşteriler, ürünler ve yapılandırma — donanım arızalarına, yanlışlıkla silinmelere ve diğer beklenmedik olaylara karşı korur. Spwig'in yedekleme sistemi, istek üzerine yedek oluşturma, otomatik zamanlamalar ayarlama, yedekleri yerel olarak indirme, kaydedilen herhangi bir yedekten geri yükleme ve yedekleri Amazon S3 veya Google Drive gibi uzak depolama hedeflerine kopyalama imkânı sunar.

**Yönetim > Sistem Metrikleri** bölümüne gidin ve yedekleme araçlarına erişmek için araç çubuğu bağlantılarını kullanın.

![Yedekleme araçlarıyla Sistem Paneli](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Manuel yedek oluşturma

Önemli değişiklikler yapmadan önce — örneğin ürün içe aktarma, tema güncelleme veya platform yükseltme — herhangi bir zamanda yedek çalıştırın.

1. **Yönetim > Sistem Metrikleri** bölümüne gidin
2. Araç çubuğundan **Tam Yedek Oluştur** seçeneğine tıklayın
3. Yedek için açıklayıcı bir **Ad** girin (ör. `before-july-import`)
4. Bir **Yedek Türü** seçin:
   - **Tam Sistem** — veritabanı, tüm medya dosyaları ve indirilebilir ürünlerin dosyaları (önerilen). Şifrelenmişse, sunucunun ayarları ve anahtarları da dahildir
   - **Sadece Veritabanı** — yüklenen görseller ve dosyalar olmadan yalnızca mağaza verileri. Medya dosyalarınızı S3'te tutuyorsanız bunu kullanın: diğer yedekler bunları içermez
5. İsteğe bağlı olarak **Yedeği Şifrele** seçeneğini etkinleştirin (bkz. [Yedekleri şifreleme](#encrypting-backups))
6. **Yedeği Başlat** düğmesine tıklayın

Spwig, yedeği arka planda oluşturur. Bir ilerleme göstergesi mevcut aşamayı gösterir. Tamamlandığında, yedek dosya boyutuyla birlikte **Geri Yükleme** sayfasında görünür. Yeterli boş disk alanı yoksa, yedek başlamadan önce durur ve ne kadar alana ihtiyaç duyduğunu bildirir.

## Yedek indirme

Bilgisayarınızda yerel bir kopya tutmak için tamamlanmış herhangi bir yedeği indirebilirsiniz.

1. **Yönetim > Sistem Metrikleri** bölümüne gidin
2. Araç çubuğundan **Geri Yükleme** seçeneğine tıklayın
3. Yedeğin yanındaki indirme düğmesine tıklayın

Yedek dosyası sıkıştırılmış bir arşiv olarak indirilir. Sunucunuzdan bağımsız bir kopyaya sahip olmanız için bunu güvenli bir yerde — ayrı bir cihazda veya bulut depolamada — saklayın. Müşterilerinizin bilgilerini içerdiğinden gizli tutun.

## Otomatik yedek zamanlaması

Otomatik yedekler, sizden herhangi bir eylem gerektirmeden arka planda çalışır, böylece manuel yedek oluşturmayı unutursanız bile verileriniz korunur.

1. **Yönetim > Sistem Metrikleri** bölümüne gidin
2. **Yedek Zamanlaması** seçeneğine tıklayın
3. **Otomatik Yedeklemeleri Etkinleştir** kutusunu işaretleyin
4. **Sıklığı** ayarlayın:
   - **Günlük** — belirlediğiniz saatte günde bir kez çalışır
   - **Haftalık** — seçtiğiniz günde haftada bir kez çalışır
   - **Aylık** — ayın belirli bir gününde çalışır
5. Yedeğin çalışması gereken **Saati** ayarlayın (sunucu saati, genellikle UTC — 03:00 sabahı düşük trafik için iyi bir zamandır)
6. **Yedek Türünü** seçin (Tam Sistem veya Sadece Veritabanı)
7. **Tutma Gün Sayısını** ayarlayın — bu sayıdan eski yedekler otomatik olarak silinir (varsayılan: 30 gün). En yeni iyi yedek her zaman korunur. Tam yedek, medya dosyalarınızla yaklaşık aynı boyuttadır, bu yüzden 30 tanesi küçük bir sunucuyu doldurabilir
8. İsteğe bağlı olarak yedek dosyasını dinlenme halindeyken şifrelemek için **Yedeği Şifrele** kutusunu işaretleyin
9. Uzak depolama hedefleri yapılandırıldıysa, zamanlanmış yedekleri otomatik olarak yüklemek için **Uzak Hedefler** altında bunları seçin
10. **Zamanlamayı Kaydet** düğmesine tıklayın

**Sonraki Çalıştırma** zaman damgası anında güncellenir ve bir sonraki otomatik yedeğin ne zaman gerçekleşeceğini gösterir.

## Yedekleri şifreleme

Şifrelenmiş bir yedek yalnızca yedek parolanızla açılabilir. Bunu öneriyoruz, özellikle de yedekleri indiriyorsanız veya uzak depolamaya gönderiyorsanız. Yalnızca şifrelenmiş yedekler, yeni bir sunucunun kaydedilmiş ödeme ve e-posta şifrelerinizi okuması için ihtiyaç duyduğu sunucu ayarlarını ve anahtarlarını içerir.

1.

Sunucunuzdaki `.env` dosyasına bir satır ekleyin: `BACKUP_PASSPHRASE=` ardından uzun bir parola
2.

Değişikliği uygulayın.

`.env` dosyasının bulunduğu klasörde, genellikle `/opt/spwig`, `docker compose up -d && docker compose restart nginx` komutunu çalıştırın.

Yalnızca mağazayı yeniden başlatmak yeterli değildir, çünkü `.env` dosyasını tekrar okumaz.

Mağaza bir veya iki dakika boyunca kullanılamaz durumda olacaktır
3. **Parola kopyasını sunucunun dışında bir yerde saklayın.** Bu parola olmadan, Spwig destek ekibi dahil kimse şifreli yedeklerinizi açamaz

Spwig olmadan şifreli bir yedeği açabilirsiniz: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Yedekten Geri Yükleme

Geri yükleme, mevcut mağaza verilerinizi bir yedeğin içeriğiyle değiştirir. Bunu veri kaybından kurtulmak veya istenmeyen değişiklikleri geri almak için kullanın.

> **Önemli:** Geri yükleme, tüm mevcut verileri yedek verileriyle değiştirecektir. Geri yükleme sırasında mağazanız bakım moduna alınacaktır. Geri yükleme çalıştırmadan önce ekibinizi bilgilendirin.

1. **Yönetim > Sistem Metrikleri** bölümüne gidin
2. Araç çubuğundan **Geri Yükle** seçeneğine tıklayın
3. Geri yükleme listesi, tüm kullanılabilir yedekleri tarihleri ve boyutlarıyla birlikte gösterir
4. Kullanmak istediğiniz yedeğin yanındaki **Geri Yükle** seçeneğine tıklayın
5. Veritabanını veya medya dosyalarını atlayıp atlamayacağınızı seçin
6. `RESTORE` yazın, ardından **Geri Yükleme Başlat** seçeneğine tıklayın

Spwig, yeni sipariş veya ödeme gelmemesi için mağazayı, API'sini ve arka plan işlerini kapatır. Geri yüklemeyi geri alabilmeniz için mevcut mağazanın güvenlik yedeğini alır. Ardından yedeğinizi ikinci bir veritabanına yükler ve yalnızca bu işlem başarıyla tamamlandığında ona geçer. Geçişten önce bir şey başarısız olursa, mağazanızın verileri değişmez ve mağaza tekrar açılır.

Bilmeniz gerekenler:

- Yedek alındıktan sonra verilen siparişler geri yüklenen mağazada yer almaz. Bunlar güvenlik yedeğindedir
- Yedek alındıktan sonra alınan ödemeler de geri yüklenen mağazada yer almaz ve ödeme sağlayıcınız bunları tekrar raporlamaz. Ödeme sağlayıcınızın panelindeki ödemeleri, yedeğin tarihinden başlayarak siparişlerinizle karşılaştırın
- Yedek alındıktan sonra eklenen görseller korunur
- Herkesin tekrar oturum açması gerekir
- **Otomatik işler duraklatılmış olarak kalır** ve siz onları yeniden başlatana kadar öyle kalır: abonelik ödemeleri, ödemeler, planlanan kampanyalar, müşteri yolculukları, hediye kartı e-postaları ve hatırlatmalar. Geri yüklenen mağaza, yedek alındıktan sonra ne yaptığını bilmez ve bunu tekrar yapacaktır. Her yönetici sayfasında, önce neyi kontrol etmeniz gerektiğini söyleyen bir bağlantı içeren bir bildirim gösterilir. Abonelikler, yedekteki gibi değil, bugünkü durumları gibi kalır: o tarihten sonra ödenmiş, duraklatılmış veya iptal edilmiş olanlar tekrar tahsil edilmez. Bildirim, iptal edilen veya duraklatılanları listeler, böylece yanlışlıkla durdurulanları yeniden etkinleştirebilirsiniz. Bir müşteri yedek alındıktan sonra kartını veya ek hizmetlerini değiştirdiyse, yeniden başlatmadan önce aboneliğini kontrol edin
- Birkaç e-posta ikinci kez gönderilebilir: yedek alındığında gönderilmeyi bekleyenler ve stokta var mesajları
- Yedekteki sunucu ayarları uygulanmaz. Bunlar yeni bir sunucu kurmak içindir
- Değiştirilen veritabanı, herhangi bir şey eksik olması durumunda sunucuda en fazla 7 gün kalır. Spwig destek ekibi size bakmanıza yardımcı olabilir
- Geri Yükleme sayfası, son geri yüklemenin nasıl sonuçlandığını gösterir. Mağazayı yeniden başlatmanız gerektiğini söylüyorsa, mağazanın klasöründe `docker compose restart` komutunu çalıştırın

### Yeni bir sunucuya geri yükleme

1. Spwig'in aynı sürümünü veya daha yeni bir sürümünü yükleyin
2. Yedek şifreliyse, açın ve `config/keys.env` dosyasını bulun. Satırlarını, yeni sunucudaki `.env` dosyasındaki aynı satırlarla değiştirmek için kullanın, ardından `docker compose up -d && docker compose restart nginx` komutunu çalıştırın. Bunlar olmadan, kayıtlı ödeme ve e-posta şifreleri okunamaz
3. Yedek dosyasını `celery` konteynerine kopyalayın, örneğin `docker cp backup.tar.gz spwig_celery:/tmp/`
4. `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz` komutunu çalıştırın. Yedek alındıktan sonra silinen abonelikler tekrar etkin hale gelir: otomatik işleri yeniden başlatmadan önce bunları iptal edin
5. Mağazayı `docker compose restart` komutuyla yeniden başlatın
6. Yedek alındıktan sonraki ödemeleri, iadeleri ve ödemeleri ödeme sağlayıcınızla karşılaştırın, ardından yönetici panelinde otomatik işleri yeniden başlatın
7. Lisansınızı tekrar etkinleştirin ve ödeme, kargo ve tema eklentilerinizi pazaryerinden yeniden yükleyin

Yalnızca güvendiğiniz bir yedekleme dosyasını geri yükleyin.

Başka biri tarafından oluşturulan bir dosya mağazanıza ait her şeyi değiştirebilir.

## Uzaktan depolama yapılandırması

Uzaktan depolama, yedeklerinizi otomatik olarak harici bir hedefe kopyalar — Amazon S3, Google Drive, Dropbox veya bir SFTP sunucusu. Bu, sunucu düzeyindeki arızalara karşı sizi korur.

1. **Yönetim > Sistem Metrikleri** bölümüne gidin
2. **Uzaktan Depolama** seçeneğine tıklayın
3. **Hedef Ekle** seçeneğine tıklayın
4. Kurulum sihirbazı sizi üç adımda yönlendirir:
   - **Adım 1**: Depolama türünüzü seçin (S3, Google Drive, Dropbox veya SFTP)
   - **Adım 2**: Seçtiğiniz sağlayıcı için kimlik bilgilerini girin (detaylar aşağıda)
   - **Adım 3**: Hedefe bir ad verin ve bağlantıyı test edin
5. Bağlantı testi başarılı olduktan sonra **Kaydet** seçeneğine tıklayın

### Amazon S3 (ve S3 uyumlu hizmetler)

Şunlara ihtiyacınız olacak:
- AWS IAM kullanıcınızdan **Erişim Anahtarı Kimliği** ve **Gizli Erişim Anahtarı**
- **Kova Adı** — yedeklemelerin yükleneceği S3 kovası
- **Bölge** — kovanın bulunduğu AWS bölgesi (ör. `us-east-1`)
- İsteğe bağlı olarak bir **Önek** (kova içindeki klasör yolu, ör. `spwig-backups/`)

S3 uyumlu hizmetler (Backblaze B2, Wasabi, MinIO vb.) aynı şekilde çalışır — istendiğinde özel uç nokta URL'sini girin.

### Google Drive

Kimlik bilgileri adımında **Google ile Bağlan** seçeneğine tıklayın. Spwig bir Google OAuth penceresi açar — oturum açın ve dosya yükleme izni verin. Manuel olarak kopyalanacak kimlik bilgisi gerekmez.

### Dropbox

Kimlik bilgileri adımında **Dropbox ile Bağlan** seçeneğine tıklayın. Dropbox'ta oturum açın ve erişimi onaylayın. Yedeklemeler, Dropbox'taki `Apps/Spwig` klasörüne yüklenir.

### SFTP

Şunlara ihtiyacınız olacak:
- SFTP sunucunuzun **Ana Makine Adı**
- **Port** (varsayılan: 22)
- **Kullanıcı Adı** ve **Şifre** (veya SSH özel anahtarı)
- **Uzak Yol** — yedeklemelerin yükleneceği sunucudaki dizin

### Bir hedefi varsayılan olarak ayarlama

**Uzaktan Depolama** sayfasında, herhangi bir hedefin yanındaki anahtara tıklayarak onu **varsayılan** yapabilirsiniz. Varsayılan hedef, her seferinde seçmenize gerek kalmadan tüm yedeklemeleri — manuel ve zamanlanmış — otomatik olarak alır.

## İpuçları

- Her önemli değişiklikten önce manuel bir yedekleme yapın: ürün içe aktarmaları, tema düzenlemeleri, platform yükseltmeleri veya indirim kampanyaları
- Performans etkisini en aza indirmek için yedeklemeleri düşük trafik saatlerinde (ör. 03:00) zamanlayın
- Sunucunun kendisinde bir sorun oluşsa bile yedeklerin korunması için en az bir uzaktan depolama hedefi yapılandırın
- **Günlük Tutmama** ayarı, yerel yedeklerin ne kadar süreyle tutulacağını kontrol eder — çoğu mağaza için 30 gün makul bir varsayılandır, ancak depolama alanı izin veriyorsa bunu artırın
- Geri yükleme işleminden sonra, verilerin doğru göründüğünü doğrulamak için birkaç siparişi ve ürünü kontrol edin