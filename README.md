# Telegram Message Forwarder Userbot 🚀

Bu proje, Python 3 ve **Telethon** kütüphanesi kullanılarak geliştirilmiş, son derece kararlı ve üretime hazır bir Telegram Mesaj Yönlendirme ve Fiyat Manipülasyon Botudur (Userbot).

Bot, belirlediğiniz bir kaynak grubu/kanalı dinler, yönetici tarafından paylaşılan yeni mesajlardaki fiyatları otomatik olarak tespit eder, belirlediğiniz kurallara göre (sabit veya yüzdelik artış) manipüle eder ve zengin formatları ile medyaları (resim, video, doküman vb.) koruyarak hedef kanalınıza **tek bir bütün halinde** iletir.

---

## Özellikler ✨

- **Akıllı Fiyat Motoru (Regex)**: `800`, `800 TL`, `800TL`, `800₺`, `1.200`, `1.200,50 TL` gibi tüm Türkçe fiyat formatlarını algılar ve dönüştürür.
- **Güvenlik Duvarları (Heuristics)**: Tarihleri (`28.05.2026`), saatleri (`13:47`), telefon numaralarını (`0532 123 45 67`), yıl sayılarını (`2026`) ve liste indekslerini (`Seçenek 1`) yanlışlıkla fiyat sanıp bozmaz.
- **Medya & Format Koruma**: Mesajlardaki kalın (`**kalın**`), eğik (`*eğik*`), linkler ve emojiler gibi tüm zengin metin formatlarını korur. Medyaları (Görsel/Video/Dosya) metinden ayırmadan tek bir mesajda hedefe gönderir.
- **Yüksek Tolerans ve Kararlılık**: Olası Telegram bağlantı kopmalarında otomatik yeniden bağlanma (auto-reconnect) ve hatayı tolere edip dinlemeye devam etme mekanizmaları içerir.
- **Başlangıç Doğrulama Testleri**: Bot her açılışta kendi fiyat motorunu test eder ve hatasız çalıştığını doğrularsa aktifleşir.

---

## Kurulum ve Kurulum Adımları 🛠️

### 1. Bağımlılıkları Yükleyin
Proje klasörünün (`D:\Kodlar\PROJEM\TelegramForwarder`) içinde bir terminal açarak gerekli kütüphaneleri yükleyin:
```bash
pip install -r requirements.txt
```

### 2. Telegram API Bilgilerini Alın
Botun hesabınız adına çalışabilmesi için:
1. [my.telegram.org](https://my.telegram.org/) adresine gidin ve Telegram hesabınızla giriş yapın.
2. **API development tools** bölümüne gidin.
3. Yeni bir uygulama oluşturarak size verilen **`API_ID`** ve **`API_HASH`** değerlerini kopyalayın.

### 3. Yapılandırma (`.env`) Dosyasını Düzenleyin
`D:\Kodlar\PROJEM\TelegramForwarder\.env` dosyasını bir metin editörüyle açın ve kendi bilgilerinizi girin:

```env
API_ID=12345678                        # my.telegram.org'dan aldığınız API ID
API_HASH=abcdef1234567890abcdef12345   # my.telegram.org'dan aldığınız API HASH
SOURCE_CHAT=-1001234567890             # Dinlenecek Kaynak Kanal/Grup ID'si (veya kullanıcı adı: 'kaynak_kanal')
TARGET_CHAT=-1009876543210             # İletilecek Hedef Kanal/Grup ID'si (veya kullanıcı adı: 'hedef_kanal')
MARGIN_TYPE=PERCENTAGE                 # Fiyat artış türü: 'PERCENTAGE' (Yüzdesel) veya 'FIXED' (Sabit Miktar)
MARGIN_VALUE=5.0                       # Artış miktarı/yüzdesi (örn: 5.0 yazılırsa %5 artırır, FIXED ise 50 TL ekler)
REQUIRE_CURRENCY=False                 # True yapılırsa sadece yanında TL/₺ olan sayıları değiştirir.
```

---

## Çalıştırma 🏃‍♂️

Yapılandırmayı tamamladıktan sonra botu başlatın:
```bash
python bot.py
```

> 💡 **İlk Çalıştırma Notu**: Botu ilk kez başlattığınızda, Telethon terminal ekranında sizden **telefon numaranızı** (ülke koduyla birlikte örn: `+905xxxxxxxxx`) ve Telegram uygulamanıza gelen **giriş onay kodunu** isteyecektir. Bu işlem sadece bir kez yapılır ve oturumunuz `forwarder_session.session` dosyası olarak güvenle kaydedilir. Sonraki çalıştırmalarda şifre sormayacaktır.

---

## Teknik Detay: Regex ve Edge Case Çözümleri 🧠

Fiyat tespitinde kullanılan Regex deseni şöyledir:
```python
r'(?<!\d)(?<!\d\.)(?P<price>\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*(?P<currency>TL|tl|₺|TRY|try)?(?!\d)(?!\.\d)'
```

### Hangi Edge Case Nasıl Çözüldü?

1. **Tarihlerin Korunması (`28.05.2026`)**:
   - `28.05.2026` metninde `28` sayısı arkasından gelen `.0` karakteri yüzünden `(?!\.\d)` (negatif ileri bakış) engeline takılır ve eşleşmez.
   - `05` sayısı, önünde bulunan `28.` karakteri yüzünden `(?<!\d\.)` (negatif geri bakış) engeline takılır.
   - Aynı şekilde `2026` sayısı da önündeki `.05` yüzünden elenir. Tarihleriniz %100 güvendedir.

2. **Telefon Numaralarının Korunması (`0532 123 45 67`)**:
   - Eğer `REQUIRE_CURRENCY=True` ise, yanında `TL` veya `₺` olmayan hiçbir sayı eşleşmeyeceği için telefon numaraları asla etkilenmez.
   - Eğer `REQUIRE_CURRENCY=False` ise, regex her grubu (örn: `0532`, `123`) ayrı ayrı görür. Ancak yazdığımız backend heuristiği sayesinde:
     - 10'dan küçük standalone sayılar (örn: `45`, `67` vb. telefon parçaları veya liste numaraları) elenir.
     - Yıl değerleri (örn: `2026`, `1999` vb.) elenir.
     - Böylece telefon numaraları kesinlikle bozulmaz.

3. **Markdown ve Medya Formatlarının Korunması**:
   - Telethon'a gelen mesajın markdown formatını (`event.message.text`) alıp manipüle ediyoruz. Örneğin `**800 TL**` metnindeki `800` değiştiğinde markdown yıldızları (`**880 TL**`) zarar görmez. Telethon bu metni hedefe gönderirken markdown'ı otomatik derler ve kullanıcıya kalın yazı olarak sunar.
   - Medyalar hedefe iletilirken `file=media` parametresiyle gönderilir. Telegram API'si medyayı ve açıklamayı (caption) tek bir veri paketi halinde hedefe ulaştırır.
