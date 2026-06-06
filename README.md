# 🛒 Dolap Otomatik İlan Açma Scripti

Dolap uygulamasında (Android) aynı ürünün farklı numaralarını otomatik olarak toplu ilan olarak açar.

## 🚀 Hızlı Başlangıç

### 1. Gereksinimler

- **Python 3.10+**
- **ADB (Android Debug Bridge)** – [İndir](https://developer.android.com/tools/releases/platform-tools)
- **Android telefon** (USB Hata Ayıklama açık)
- **Dolap uygulaması** (giriş yapılmış)

### 2. Kurulum

```bash
cd D:\Kodlar\PROJEM\DolapOtomasyon
pip install -r requirements.txt
```

uiautomator2 ilk kurulumda telefona ATX-agent yüklemesi gerekir:

```bash
python -m uiautomator2 init
```

### 3. ADB Kurulumu

1. [Platform Tools](https://developer.android.com/tools/releases/platform-tools) indir
2. Zip'i çıkart (örn: `C:\platform-tools`)
3. Sistem PATH'ine ekle
4. Test et: `adb version`

### 4. Telefon Ayarları

1. **Ayarlar** → **Telefon Hakkında** → **Yapı Numarası**'na 7 kez dokun
2. **Ayarlar** → **Geliştirici Seçenekleri** → **USB Hata Ayıklama** → AÇ
3. Telefonu USB ile bağla
4. Telefondaki izin diyalogunu onayla
5. Test et: `adb devices`

### 5. Çalıştırma

```bash
python dolap_otomasyon.py
```

## 📁 Dosya Yapısı

```
DolapOtomasyon/
├── dolap_otomasyon.py    # Ana script
├── config.json           # Ayarlar & element tanımları
├── requirements.txt      # Python bağımlılıkları
├── README.md             # Bu dosya
└── logs/                 # Otomatik oluşturulan log dosyaları
```

## ⚙️ Konfigürasyon (config.json)

### Timeout Ayarları
`timeouts` bölümünde her adım için bekleme sürelerini (saniye) ayarlayabilirsiniz. Yavaş telefonlarda artırın.

### Element Tanımları
`element_identifiers` bölümünde her buton/alan için:
- `resource_ids` – Android resource ID'leri
- `texts` – Buton/alan metinleri
- `content_descs` – Erişilebilirlik açıklamaları

### Koordinat Fallback
`coordinates_fallback` bölümünde element bulunamazsa kullanılacak ekran koordinatları. Telefonunuzun çözünürlüğüne göre ayarlayın.

## 🔧 Sorun Giderme

| Sorun | Çözüm |
|-------|-------|
| `adb: command not found` | ADB'yi PATH'e ekleyin |
| `device not found` | USB kablosunu kontrol edin, izin verin |
| uiautomator2 bağlantı hatası | `python -m uiautomator2 init` çalıştırın |
| Türkçe karakter sorunu | ADBKeyboard yükleyin (opsiyonel) |
| Element bulunamıyor | config.json'daki ID'leri güncelleyin |
| Yanlış koordinat tıklıyor | `coordinates_fallback` değerlerini düzenleyin |

### Element ID'lerini Bulma

Dolap güncellendiğinde element ID'leri değişebilir. Yeni ID'leri bulmak için:

```bash
# UI hiyerarşisini dump et
adb shell uiautomator dump /sdcard/ui_dump.xml
adb pull /sdcard/ui_dump.xml

# Veya Android Studio'da Layout Inspector kullanın
```

## 📝 Örnek Kullanım

```
Ürün Başlığı: Nike Air Force 1 Beyaz
Açıklama: Sıfır kutusunda, orijinal ürün. Tüm numaralar mevcuttur.
Fiyat: 2500
Numara Başlangıç: 38
Numara Bitiş: 44
Fotoğraf: C:\Users\kullanici\Desktop\ayakkabi\foto1.jpg
Fotoğraf: C:\Users\kullanici\Desktop\ayakkabi\foto2.jpg
Fotoğraf: (boş bırakarak bitirin)
```

Bu 38, 39, 40, 41, 42, 43, 44 numaraları için toplam **7 ilan** oluşturacaktır.

## ⚠️ Uyarılar

- Script çalışırken telefona dokunmayın
- Dolap'ın giriş yapılmış durumda olduğundan emin olun
- İnternet bağlantısının stabil olduğundan emin olun
- İlk kullanımda 1-2 numara ile test edin
- Dolap'ın kullanım koşullarına uygun şekilde kullanın
