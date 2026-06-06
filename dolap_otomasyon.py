# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════╗
║               DOLAP OTOMATİK İLAN AÇMA SCRİPTİ                 ║
║                      v1.0 - Haziran 2026                        ║
╚══════════════════════════════════════════════════════════════════╝

AÇIKLAMA:
    Bu script, Dolap uygulamasında (Android) aynı ürünün farklı
    numaralarını (36-45 arası veya istenen aralıkta) otomatik
    olarak tek tek ilan olarak açar.

GEREKLI PIP PAKETLERİ:
    pip install uiautomator2 colorama tqdm Pillow

ADB KURULUMU:
    1. Android SDK Platform Tools indir:
       https://developer.android.com/tools/releases/platform-tools
    2. İndirilen klasörü bir yere çıkart (örn: C:\\platform-tools)
    3. Sistem PATH'ine ekle:
       - Windows Arama > "Ortam Değişkenleri" > Path > Düzenle > Yeni
       - C:\\platform-tools yolunu ekle
    4. CMD'de "adb version" yazarak test et

TELEFONDA USB HATA AYIKLAMA AÇMA:
    1. Ayarlar > Telefon Hakkında > Yapı Numarası'na 7 kez dokun
    2. "Geliştirici oldunuz" mesajı çıkacak
    3. Ayarlar > Geliştirici Seçenekleri > USB Hata Ayıklama'yı AÇ
    4. Telefonu USB ile PC'ye bağla
    5. Telefonda "USB hata ayıklamaya izin ver" diyalogunu ONAYLA
    6. CMD'de "adb devices" yazarak bağlantıyı doğrula

KULLANIM:
    1. Telefonu USB ile PC'ye bağla
    2. Dolap uygulamasının yüklü ve giriş yapılmış olduğundan emin ol
    3. CMD aç ve script dizinine git:
       cd D:\\Kodlar\\PROJEM\\DolapOtomasyon
    4. Scripti çalıştır:
       python dolap_otomasyon.py
    5. İstenen bilgileri gir ve otomasyonu başlat

NOT:
    - Dolap uygulaması güncellendiğinde element ID'leri değişebilir.
      Bu durumda config.json dosyasındaki element_identifiers kısmını
      güncelleyin.
    - Ekran çözünürlüğü farklıysa coordinates_fallback kısmını
      güncelleyin.
    - uiautomator2 bağlantı sorunu yaşarsanız:
      python -m uiautomator2 init
      komutunu çalıştırın.
"""

import os
import sys
import json

# Windows konsolunda Unicode karakter desteği (✓, ✗, 🛒 vb.)
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
import time
import subprocess
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import re

try:
    import uiautomator2 as u2
except ImportError:
    print("HATA: uiautomator2 kurulu değil. Kurmak için: pip install uiautomator2")
    sys.exit(1)

try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
except ImportError:
    print("HATA: colorama kurulu değil. Kurmak için: pip install colorama")
    sys.exit(1)

try:
    from tqdm import tqdm
except ImportError:
    print("HATA: tqdm kurulu değil. Kurmak için: pip install tqdm")
    sys.exit(1)


# ═══════════════════════════════════════════════════════════════
#  LOGGER KURULUMU
# ═══════════════════════════════════════════════════════════════

SCRIPT_DIR = Path(__file__).parent
LOG_DIR = SCRIPT_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

log_filename = LOG_DIR / f"dolap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_filename, encoding="utf-8"),
    ],
)
logger = logging.getLogger("DolapOtomasyon")


# ═══════════════════════════════════════════════════════════════
#  YARDIMCI FONKSİYONLAR - KONSOL ÇIKTISI
# ═══════════════════════════════════════════════════════════════

def banner():
    """Başlık bannerı göster."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}")
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║           🛒  DOLAP OTOMATİK İLAN AÇMA SCRİPTİ  🛒        ║")
    print("║                        v1.0                                ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print(Style.RESET_ALL)


def info(msg: str):
    """Bilgi mesajı yazdır."""
    print(f"  {Fore.CYAN}ℹ {Style.RESET_ALL} {msg}")
    logger.info(msg)


def success(msg: str):
    """Başarı mesajı yazdır."""
    print(f"  {Fore.GREEN}✓ {Style.RESET_ALL} {msg}")
    logger.info(f"BAŞARI: {msg}")


def warning(msg: str):
    """Uyarı mesajı yazdır."""
    print(f"  {Fore.YELLOW}⚠ {Style.RESET_ALL} {msg}")
    logger.warning(msg)


def error(msg: str):
    """Hata mesajı yazdır."""
    print(f"  {Fore.RED}✗ {Style.RESET_ALL} {msg}")
    logger.error(msg)


def step(msg: str):
    """Adım mesajı yazdır."""
    print(f"  {Fore.MAGENTA}▶ {Style.RESET_ALL} {msg}")
    logger.info(f"ADIM: {msg}")


def divider():
    """Ayırıcı çizgi."""
    print(f"  {Fore.WHITE}{Style.DIM}{'─' * 56}{Style.RESET_ALL}")


def try_fix_encoding_glitch(path_str: str) -> str:
    """Windows'ta Türkçe karakterli (Masaüstü vb.) yollarda oluşan kodlama hatalarını düzeltmeye çalışır."""
    if os.path.exists(path_str):
        return path_str
    
    # UTF-8 olarak kodlanmış ama CP1252/latin1 olarak okunmuş olabilir (Örn: MasaÃ¼stÃ¼ -> Masaüstü)
    try:
        for enc in ['cp1252', 'latin1', 'cp1254']:
            try:
                candidate = path_str.encode(enc).decode('utf-8')
                if os.path.exists(candidate):
                    return candidate
            except Exception:
                pass
    except Exception:
        pass

    # Tersine UTF-8 olarak okunmuş ama CP1254/CP1252 olarak kodlanmış olabilir
    try:
        for enc in ['cp1254', 'cp1252', 'latin1']:
            try:
                candidate = path_str.encode('utf-8').decode(enc)
                if os.path.exists(candidate):
                    return candidate
            except Exception:
                pass
    except Exception:
        pass

    return path_str


# ═══════════════════════════════════════════════════════════════
#  KONFİGÜRASYON YÖNETİMİ
# ═══════════════════════════════════════════════════════════════

class Config:
    """config.json dosyasından ayarları yükler."""

    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            config_path = SCRIPT_DIR / "config.json"

        if not Path(config_path).exists():
            error(f"Config dosyası bulunamadı: {config_path}")
            error("config.json dosyasının script ile aynı klasörde olduğundan emin olun.")
            sys.exit(1)

        with open(config_path, "r", encoding="utf-8") as f:
            self._data = json.load(f)

        success("Config dosyası yüklendi")

    def __getattr__(self, name):
        if name.startswith("_"):
            return super().__getattribute__(name)
        return self._data.get(name)

    def get(self, key, default=None):
        return self._data.get(key, default)

    @property
    def timeout(self):
        return self._data.get("timeouts", {})

    @property
    def elements(self):
        return self._data.get("element_identifiers", {})

    @property
    def coords(self):
        return self._data.get("coordinates_fallback", {})

    @property
    def retry_config(self):
        return self._data.get("retry", {"max_attempts": 3, "delay_between": 2})


# ═══════════════════════════════════════════════════════════════
#  ADB YÖNETİCİSİ
# ═══════════════════════════════════════════════════════════════

class ADBManager:
    """ADB komutlarını yönetir."""

    def __init__(self, adb_path: str = "adb"):
        self.adb_path = adb_path

    def run(self, *args, timeout: int = 30) -> tuple[bool, str]:
        """ADB komutu çalıştır. (başarı, çıktı) döner."""
        cmd = [self.adb_path] + list(args)
        logger.debug(f"ADB komutu: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stdout.strip()
            if result.returncode != 0:
                err_msg = result.stderr.strip()
                logger.debug(f"ADB hata: {err_msg}")
                return False, err_msg
            return True, output
        except FileNotFoundError:
            return False, "ADB bulunamadı. PATH'e eklendiğinden emin olun."
        except subprocess.TimeoutExpired:
            return False, "ADB komutu zaman aşımına uğradı."

    def check_connection(self) -> bool:
        """Telefon bağlantısını kontrol et."""
        ok, output = self.run("devices")
        if not ok:
            return False
        lines = [l for l in output.split("\n") if "\tdevice" in l]
        return len(lines) > 0

    def get_device_info(self) -> dict:
        """Telefon bilgilerini al."""
        info_dict = {}
        ok, output = self.run("shell", "getprop", "ro.product.model")
        if ok:
            info_dict["model"] = output
        ok, output = self.run("shell", "getprop", "ro.build.version.release")
        if ok:
            info_dict["android_version"] = output
        ok, output = self.run("shell", "wm", "size")
        if ok:
            info_dict["screen_size"] = output.replace("Physical size: ", "")
        return info_dict

    def push_file(self, local_path: str, remote_path: str) -> bool:
        """PC'deki dosyayı telefona kopyala."""
        ok, output = self.run("push", local_path, remote_path)
        if ok:
            logger.debug(f"Dosya kopyalandı: {local_path} -> {remote_path}")
        else:
            logger.error(f"Dosya kopyalama başarısız: {output}")
        return ok

    def create_remote_dir(self, remote_dir: str) -> bool:
        """Telefonda klasör oluştur."""
        ok, _ = self.run("shell", "mkdir", "-p", remote_dir)
        return ok

    def refresh_media(self, remote_path: str):
        """Galeriyi tazele (media scanner'ı tetikle)."""
        self.run(
            "shell", "am", "broadcast",
            "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
            "-d", f"file://{remote_path}",
        )
        # Ek olarak tüm klasörü tara
        parent_dir = "/".join(remote_path.replace("\\", "/").rsplit("/", 1)[:-1])
        if parent_dir:
            self.run(
                "shell", "am", "broadcast",
                "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                "-d", f"file://{parent_dir}",
            )

    def launch_app(self, package: str, activity: str) -> bool:
        """Uygulamayı başlat."""
        if not activity:
            ok, output = self.run(
                "shell", "monkey",
                "-p", package,
                "-c", "android.intent.category.LAUNCHER",
                "1"
            )
        else:
            ok, output = self.run(
                "shell", "am", "start",
                "-n", f"{package}/{activity}",
                "--activity-clear-top",
            )
        return ok

    def force_stop_app(self, package: str) -> bool:
        """Uygulamayı zorla durdur (force stop)."""
        ok, _ = self.run("shell", "am", "force-stop", package)
        return ok

    def input_text(self, text: str) -> bool:
        """Metin gir. Türkçe karakterler için clipboard yöntemi kullanır."""
        # Strateji 1: Clipboard üzerinden yapıştır (Türkçe karakter desteği)
        ok = self._input_via_clipboard(text)
        if ok:
            return True

        # Strateji 2: ADBKeyboard broadcast (kuruluysa)
        ok, _ = self.run(
            "shell", "am", "broadcast",
            "-a", "ADB_INPUT_TEXT",
            "--es", "msg", text,
        )
        if ok:
            return True

        # Strateji 3: input text (Türkçe karakter sorunu olabilir)
        safe_text = text.replace(" ", "%s").replace("&", "\\&").replace("<", "\\<").replace(">", "\\>")
        ok, _ = self.run("shell", "input", "text", safe_text)
        return ok

    def _input_via_clipboard(self, text: str) -> bool:
        """Clipboard üzerinden metin yapıştır (Türkçe karakter desteği)."""
        try:
            # Metni clipboard'a kopyala
            # Android 10+ için service call clipboard ile
            escaped = text.replace("'", "'\\''")
            self.run("shell", "am", "broadcast",
                     "-a", "clipper.set", "--es", "text", escaped)

            # Alternatif: input ile yapıştır (Ctrl+V)
            ok, _ = self.run("shell", "input", "keyevent", "279")  # KEYCODE_PASTE
            if ok:
                return True

            # Fallback: service call ile
            self.run("shell", "service", "call", "clipboard", "2",
                     "i32", "1", "i32", "0",
                     "s16", text)
            ok, _ = self.run("shell", "input", "keyevent", "279")
            return ok
        except Exception as e:
            logger.debug(f"Clipboard yapıştırma başarısız: {e}")
            return False

    def input_tap(self, x: int, y: int) -> bool:
        """Ekrana dokun."""
        ok, _ = self.run("shell", "input", "tap", str(x), str(y))
        return ok

    def input_swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 500) -> bool:
        """Ekranı kaydır."""
        ok, _ = self.run(
            "shell", "input", "swipe",
            str(x1), str(y1), str(x2), str(y2), str(duration),
        )
        return ok

    def press_back(self) -> bool:
        """Geri tuşuna bas."""
        ok, _ = self.run("shell", "input", "keyevent", "KEYCODE_BACK")
        return ok

    def press_home(self) -> bool:
        """Ana ekran tuşuna bas."""
        ok, _ = self.run("shell", "input", "keyevent", "KEYCODE_HOME")
        return ok

    def dump_ui(self, output_path: Optional[str] = None) -> Optional[str]:
        """UI hiyerarşisini dump et (hata ayıklama için)."""
        if output_path is None:
            output_path = str(SCRIPT_DIR / "logs" / f"ui_dump_{int(time.time())}.xml")
        remote = "/sdcard/ui_dump.xml"
        self.run("shell", "uiautomator", "dump", remote)
        self.run("pull", remote, output_path)
        if Path(output_path).exists():
            return output_path
        return None

    def screenshot(self, output_path: Optional[str] = None) -> Optional[str]:
        """Ekran görüntüsü al."""
        if output_path is None:
            output_path = str(SCRIPT_DIR / "logs" / f"screenshot_{int(time.time())}.png")
        remote = "/sdcard/screenshot_tmp.png"
        self.run("shell", "screencap", "-p", remote)
        ok, _ = self.run("pull", remote, output_path)
        if ok and Path(output_path).exists():
            return output_path
        return None


# ═══════════════════════════════════════════════════════════════
#  ELEMENT BULUCU (AKILLI FALLBACK MEKANİZMASI)
# ═══════════════════════════════════════════════════════════════

class ElementFinder:
    """
    Dolap uygulamasının elementlerini bulur.
    Strateji sırası:
    1. resource-id ile bul
    2. content-description ile bul
    3. text ile bul
    4. Koordinat bazlı tıkla (son çare)
    """

    def __init__(self, device: u2.Device, config: Config):
        self.device = device
        self.config = config

    def find_and_click(self, element_key: str, scroll: bool = False) -> bool:
        """
        Element'i bul ve tıkla. Tüm stratejileri sırayla dener.
        Başarılı olursa True, tüm denemeler başarısız olursa False döner.
        """
        element_config = self.config.elements.get(element_key, {})
        resource_ids = element_config.get("resource_ids", [])
        texts = element_config.get("texts", [])
        content_descs = element_config.get("content_descs", [])
        fallback_coords = self.config.coords.get(element_key)

        # Strateji 1: resource-id ile
        for rid in resource_ids:
            try:
                el = self.device(resourceId=rid)
                if el.exists(timeout=2.0):
                    logger.debug(f"[{element_key}] resource-id ile bulundu: {rid}")
                    el.click()
                    return True
            except Exception as e:
                logger.debug(f"[{element_key}] resource-id denemesi başarısız ({rid}): {e}")

        # Strateji 2: content-description ile
        for desc in content_descs:
            try:
                el = self.device(description=desc)
                if el.exists(timeout=2.0):
                    logger.debug(f"[{element_key}] content-desc ile bulundu: {desc}")
                    el.click()
                    return True
            except Exception as e:
                logger.debug(f"[{element_key}] content-desc denemesi başarısız ({desc}): {e}")

        # Strateji 3: text ile
        for text in texts:
            try:
                el = self.device(text=text)
                if el.exists(timeout=2.0):
                    logger.debug(f"[{element_key}] text ile bulundu: {text}")
                    el.click()
                    return True
                # textContains ile de dene
                el = self.device(textContains=text)
                if el.exists(timeout=2.0):
                    logger.debug(f"[{element_key}] textContains ile bulundu: {text}")
                    el.click()
                    return True
            except Exception as e:
                logger.debug(f"[{element_key}] text denemesi başarısız ({text}): {e}")

        # Scroll yaparak tekrar dene
        if scroll:
            logger.debug(f"[{element_key}] Scroll yaparak tekrar deneniyor...")
            try:
                self.device(scrollable=True).scroll.vert.forward(steps=30)
                time.sleep(0.2)
                # text ile tekrar dene
                for text in texts:
                    el = self.device(textContains=text)
                    if el.exists(timeout=2.0):
                        logger.debug(f"[{element_key}] Scroll sonrası bulundu: {text}")
                        el.click()
                        return True
            except Exception as e:
                logger.debug(f"[{element_key}] Scroll denemesi başarısız: {e}")

        # Strateji 4: Koordinat bazlı tıkla (son çare)
        if fallback_coords:
            x, y = fallback_coords
            warning(f"[{element_key}] Koordinat bazlı tıklama yapılıyor: ({x}, {y})")
            try:
                self.device.click(x, y)
                return True
            except Exception as e:
                logger.error(f"[{element_key}] Koordinat tıklama başarısız: {e}")

        error(f"[{element_key}] Element hiçbir strateji ile bulunamadı!")
        return False

    def find_and_type(self, element_key: str, text: str) -> bool:
        """Element'i bul, tıkla ve metin gir."""
        element_config = self.config.elements.get(element_key, {})
        resource_ids = element_config.get("resource_ids", [])
        texts_to_find = element_config.get("texts", [])
        content_descs = element_config.get("content_descs", [])
        fallback_coords = self.config.coords.get(element_key)

        target_element = None

        # resource-id ile dene
        for rid in resource_ids:
            try:
                el = self.device(resourceId=rid)
                if el.exists(timeout=1.5):
                    target_element = el
                    logger.debug(f"[{element_key}] Metin girişi: resource-id ile bulundu: {rid}")
                    break
            except Exception:
                pass

        # content-description ile dene
        if target_element is None:
            for desc in content_descs:
                try:
                    el = self.device(description=desc)
                    if el.exists(timeout=1.5):
                        target_element = el
                        logger.debug(f"[{element_key}] Metin girişi: content-desc ile bulundu: {desc}")
                        break
                except Exception:
                    pass

        # text ile dene
        if target_element is None:
            for t in texts_to_find:
                try:
                    el = self.device(text=t)
                    if el.exists(timeout=1.5):
                        target_element = el
                        logger.debug(f"[{element_key}] Metin girişi: text ile bulundu: {t}")
                        break
                    el = self.device(textContains=t)
                    if el.exists(timeout=1.5):
                        target_element = el
                        break
                except Exception:
                    pass

        if target_element is not None:
            try:
                target_element.click()
                time.sleep(0.2)
                # Dolap bazen başlığı otomatik olarak açıklamaya kopyalar.
                target_element.set_text("")
                target_element.clear_text()
                
                # Odaklanan alandaki metni son bir kez klavye ile silmeyi dene
                for _ in range(2):
                    self.device.press("del")
                    
                target_element.set_text(text)
                return True
            except Exception as e:
                logger.debug(f"[{element_key}] set_text başarısız, send_keys deneniyor: {e}")
                try:
                    target_element.click()
                    time.sleep(0.2)
                    self.device.clear_text()
                    self.device.send_keys(text)
                    return True
                except Exception as e2:
                    logger.error(f"[{element_key}] send_keys de başarısız: {e2}")

        # Koordinat fallback'i
        if fallback_coords:
            x, y = fallback_coords
            warning(f"[{element_key}] Metin girişi: koordinat fallback ({x}, {y})")
            try:
                self.device.click(x, y)
                time.sleep(0.2)
                self.device.clear_text()
                self.device.send_keys(text)
                return True
            except Exception as e:
                logger.error(f"[{element_key}] Koordinat metin girişi başarısız: {e}")

        error(f"[{element_key}] Metin giriş alanı bulunamadı!")
        return False

    def wait_for_element(self, element_key: str, timeout: int = 10) -> bool:
        """Element görünene kadar bekle."""
        element_config = self.config.elements.get(element_key, {})
        resource_ids = element_config.get("resource_ids", [])
        texts = element_config.get("texts", [])

        end_time = time.time() + timeout
        while time.time() < end_time:
            for rid in resource_ids:
                try:
                    if self.device(resourceId=rid).exists(timeout=0.5):
                        return True
                except Exception:
                    pass
            for text in texts:
                try:
                    if self.device(textContains=text).exists(timeout=0.5):
                        return True
                except Exception:
                    pass
            time.sleep(0.2)
        return False


# ═══════════════════════════════════════════════════════════════
#  FOTOĞRAF YÖNETİCİSİ
# ═══════════════════════════════════════════════════════════════

class PhotoManager:
    """Fotoğrafları telefona aktarır ve galeri üzerinden seçer."""

    def __init__(self, adb: ADBManager, device: u2.Device, config: Config):
        self.adb = adb
        self.device = device
        self.config = config

    def select_photos_from_gallery(self, photo_count: int) -> bool:
        """Form veya kamera ekranından galeriyi açar ve verilen sayı kadar fotoğraf seçer."""
        step(f"{photo_count} fotoğraf galeriden seçilecek...")

        # 1. Önce kamera ekranında mıyız yoksa form ekranında mı kontrol et
        gallery_btn = self.device(resourceId="com.dolap.android:id/imageViewGallery")
        
        if not gallery_btn.exists(timeout=2.0):
            # Kamera ekranında değiliz, form ekranındayız
            # Form ekranındaki "Fotoğraf Ekle" butonuna tıkla
            # Satır sonları (newline) olabileceği için (?isu) kullanıyoruz.
            photo_add = self.device(textMatches="(?isu).*Foto.raf.*(Ekle|Seç).*")
            if not photo_add.exists(timeout=3.0):
                photo_add = self.device(resourceId="com.dolap.android:id/addPhotoTextView")
            if not photo_add.exists(timeout=1.0):
                photo_add = self.device(resourceId="com.dolap.android:id/imageViewAddPhoto")
            if not photo_add.exists(timeout=1.0):
                photo_add = self.device(resourceId="com.dolap.android:id/addPhotoImageView")
            
            if photo_add.exists:
                photo_add.click()
                success("'Fotoğraf Ekle' butonuna tıklandı.")
            else:
                # Video (147, 552)'de (1. slot merkezi 135).
                # Fotoğraf hemen sağında ise 2. slotun merkezi (405, 552) olmalı.
                info("'Fotoğraf Ekle' butonu bulunamadı, 2. slot (405, 552) koordinatına tıklanıyor...")
                self.device.click(405, 552)
            time.sleep(2.0)
            
            # Kamera ekranı açıldı mı tekrar kontrol et
            gallery_btn = self.device(resourceId="com.dolap.android:id/imageViewGallery")
            
        # 2. Galeri butonuna tıkla (kamera ekranında)
        if gallery_btn.exists(timeout=5.0):
            gallery_btn.click()
            time.sleep(0.5)
        else:
            error("Kamera/Galeri ekranı açılamadı! 'Fotoğraf Ekle' butonuna basılamadı.")
            return False
            
        # 3. Özel albümü ("DolapOtomasyon") seçmek için üstteki albüm adına tıkla
        # KULLANICI TALEBİ: "Fotoğraf seçe bastıktan sonra sırayla fotoları seçsin, tekrar bir yere girmesine gerek yok"
        # Bu yüzden albüm seçimi adımını atlıyoruz.
        '''
        try:
            album_title = self.device(resourceId="com.dolap.android:id/textViewAlbumName")
            if not album_title.exists:
                album_title = self.device(textContains="Fotoğraflar")
            if album_title.exists:
                album_title.click()
                time.sleep(0.5)
                # Açılan listeden DolapOtomasyon'u bul ve tıkla
                dolap_album = self.device(text="DolapOtomasyon")
                if dolap_album.exists(timeout=2.0):
                    dolap_album.click()
                    time.sleep(0.3)
                    success("DolapOtomasyon albümü seçildi.")
                else:
                    warning("DolapOtomasyon albümü listede bulunamadı, varsayılan albümden devam ediliyor.")
                    self.device.press("back")  # Menüyü kapat
                    time.sleep(0.3)
        except Exception as e:
            warning(f"Albüm seçimi yapılamadı: {e}")
        '''
        
        # 4. Fotoğrafları tek tek seç (Grid X-Y formülünü kullanarak)
        # Galeri gridi Y ekseninde yaklaşık 1352'den başlar. Her bir kare 270x270 px.
        # İlk kare (index 0) 'Fotoğraf Çek' butonudur. Fotoğraflar index 1'den başlar.
        for i in range(1, photo_count + 1):
            grid_index = i  # 0: Fotoğraf Çek, 1: 1. Fotoğraf, vb.
            row = grid_index // 4
            col = grid_index % 4
            x = col * 270 + 135
            y = 1352 + row * 270 + 135
            info(f"Fotoğraf {i} seçiliyor... Koordinat: ({x}, {y})")
            self.device.click(x, y)
            time.sleep(0.15)
            
        # 5. Devam butonuna tıkla (galeri ekranı)
        devam_btn = self.device(resourceId="com.dolap.android:id/textViewContinue", text="Devam")
        if not devam_btn.exists:
            devam_btn = self.device(text="Devam")
        if devam_btn.exists:
            devam_btn.click()
            time.sleep(0.5)
        else:
            warning("Galeri Devam butonu bulunamadı, devam ediliyor...")
            
        # 6. Kamera ekranındaki Devam butonuna tıkla
        cam_devam = self.device(resourceId="com.dolap.android:id/textViewStepAction", text="Devam")
        if not cam_devam.exists(timeout=2.0):
            cam_devam = self.device(text="Devam")
        if cam_devam.exists:
            cam_devam.click()
            time.sleep(0.5)
            
        # 7. Popupları kapat
        close_btn = self.device(description="Kapat")
        if close_btn.exists(timeout=1.0):
            close_btn.click()
        time.sleep(0.3)
        
        # 8. Çıkış onay ekranı çıktıysa touch outside yap
        exit_touch = self.device(resourceId="com.dolap.android:id/touch_outside")
        if exit_touch.exists:
            self.device.click(500, 500)
            time.sleep(0.3)
            
        success("Fotoğraflar başarıyla yüklendi! ✓")
        return True

    def upload_video(self) -> bool:
        """Video yükle."""
        step("Video yükleniyor...")
        
        # 1. Video Ekle butonuna tıkla
        video_btn = self.device(resourceId="com.dolap.android:id/addVideoTextView")
        if not video_btn.exists:
            video_btn = self.device(textContains="Video")
            
        if not video_btn.exists:
            warning("Video Ekle butonu bulunamadı, video yüklenemedi!")
            return False
            
        video_btn.click()
        time.sleep(1.5)
        
        # 2. Onay kutusuna tıkla (Video Taahhütnamesi - yeşil daire, koordinat bazlı)
        onay_kutusu = self.device(resourceId="com.dolap.android:id/checkboxAccept")
        if not onay_kutusu.exists:
            onay_kutusu = self.device(className="android.widget.RadioButton")
        if not onay_kutusu.exists:
            onay_kutusu = self.device(className="android.widget.CheckBox")
            
        if onay_kutusu.exists(timeout=1.5):
            onay_kutusu.click()
        else:
            # Koordinat bazlı tıkla - Ekrandaki yeşil daire pozisyonu
            self.device.click(57, 1170)
        time.sleep(0.5)
        
        # 3. 'Video Seç' butonuna tıkla
        video_sec = self.device(text="Video Seç")
        if not video_sec.exists:
            video_sec = self.device(textContains="Video Seç")
            
        if video_sec.exists(timeout=2.0):
            video_sec.click()
            time.sleep(1.0)
        else:
            warning("Video Seç butonu bulunamadı, farklı bir seçenek aranıyor...")
            alt_btn = self.device(text="Seç")
            if alt_btn.exists:
                alt_btn.click()
                time.sleep(1.0)
            
        # 3. 'Galeriden Seç' butonuna tıkla
        galeriden_sec = self.device(text="Galeriden Seç")
        if not galeriden_sec.exists:
            galeriden_sec = self.device(textContains="Galeriden")
            
        if galeriden_sec.exists(timeout=2.0):
            galeriden_sec.click()
            time.sleep(1.0)
            
        # 4. "SON DOSYALAR" altındaki videoyu seç
        info("Galeriden video seçiliyor (Son Dosyalar)...")
        time.sleep(1.5)
        
        video_secildi = False
        try:
            son_dosyalar = self.device(text="SON DOSYALAR")
            if not son_dosyalar.exists:
                son_dosyalar = self.device(textContains="SON DOSYA")
            if not son_dosyalar.exists:
                son_dosyalar = self.device(text="Son dosyalar")
                
            if son_dosyalar.exists:
                bounds = son_dosyalar.info.get("bounds", {})
                bottom_y = bounds.get("bottom", 550)
                click_y = bottom_y + 200
                self.device.click(200, click_y)
                video_secildi = True
        except Exception as e:
            warning(f"Son Dosyalar araması hatası: {e}")
        
        if not video_secildi:
            self.device.click(200, 750)
        
        time.sleep(1.5)
        
        # 6. Video yüklenene kadar bekle (en fazla 3 dakika)
        info("Video yükleniyor, bekleniyor...")
        max_wait = 180  # 3 dakika
        waited = 0
        upload_done = False
        
        while waited < max_wait:
            devam_btn = self.device(resourceId="com.dolap.android:id/textViewContinue")
            if not devam_btn.exists:
                devam_btn = self.device(text="Devam")
            if not devam_btn.exists:
                devam_btn = self.device(text="Tamam")
                
            if devam_btn.exists:
                upload_done = True
                info(f"Video yüklendi! ({waited} saniye beklendi)")
                break
                
            time.sleep(3)
            waited += 3
        
        # 7. Devam butonuna tıkla
        devam_btn = self.device(resourceId="com.dolap.android:id/textViewContinue")
        if not devam_btn.exists:
            devam_btn = self.device(text="Devam")
        if devam_btn.exists:
            devam_btn.click()
            time.sleep(1.5)
        
        # 8. Popup varsa Tamam'a bas
        tamam_btn = self.device(text="Tamam")
        if tamam_btn.exists(timeout=3.0):
            tamam_btn.click()
            time.sleep(1.0)
        
        success("Video eklendi! ✓")
        return True

    def cleanup_remote_photos(self):
        """Telefondaki geçici fotoğrafları temizle."""
        remote_dir = self.config.get("phone_photo_dir", "/sdcard/DCIM/DolapOtomasyon")
        step(f"Geçici fotoğraflar siliniyor: {remote_dir}")
        ok, _ = self.adb.run("shell", "rm", "-rf", remote_dir)
        if ok:
            success("Geçici fotoğraflar temizlendi.")
        else:
            warning("Geçici fotoğraflar silinemedi.")


# ═══════════════════════════════════════════════════════════════
#  ANA OTOMASYON SINIFI
# ═══════════════════════════════════════════════════════════════

class DolapAutomation:
    """Dolap uygulamasında otomatik ilan açma."""

    STATE_FILE = SCRIPT_DIR / ".dolap_state.json"

    # Varsayılan ürün bilgileri
    DEFAULT_PRODUCT_INFO = {
        "condition": "Yeni",
        "defect": "Yok",
        "category": "Ayakkabı",
        "subcategory": "Spor Ayakkabı",
        "sub_subcategory": "Sneaker",
        "gender": "Unisex",
        "brand": "Nike",
        "color": "Beyaz",
        "cargo_size": "Küçük",
        "material": "Devam",
    }

    CONDITION_OPTIONS = ["Yeni", "Az Kullanılmış", "Kullanılmış", "Çok Kullanılmış"]
    DEFECT_OPTIONS = ["Yok", "Var"]
    GENDER_OPTIONS = ["Kadın", "Erkek", "Unisex"]
    CARGO_SIZE_OPTIONS = ["Küçük", "Orta", "Büyük"]

    def __init__(self):
        self.config = Config()
        self.adb = ADBManager(self.config.adb_path or "adb")
        self.device = None
        self.finder = None
        self.photo_manager = None

        self.product_info = dict(self.DEFAULT_PRODUCT_INFO)
        self.results = {
            "success": [],
            "failed": [],
            "skipped": [],
        }

    def _ask_choice(self, prompt: str, options: list[str], default: str = "") -> str:
        print(f"\n  {Fore.CYAN}{prompt}{Style.RESET_ALL}")
        for i, opt in enumerate(options, 1):
            marker = f" {Fore.GREEN}(varsayılan){Style.RESET_ALL}" if opt == default else ""
            print(f"    {Fore.YELLOW}{i}.{Style.RESET_ALL} {opt}{marker}")

        while True:
            if default:
                raw = input(f"  {Fore.WHITE}Seçiminiz [{default}]: {Style.RESET_ALL}").strip()
            else:
                raw = input(f"  {Fore.WHITE}Seçiminiz: {Style.RESET_ALL}").strip()

            if not raw and default:
                return default
            try:
                idx = int(raw)
                if 1 <= idx <= len(options):
                    return options[idx - 1]
            except ValueError:
                pass
            for opt in options:
                if raw.lower() == opt.lower():
                    return opt
            print(f"    {Fore.RED}Geçersiz seçim! 1-{len(options)} arası bir numara girin.{Style.RESET_ALL}")

    def _ask_text(self, prompt: str, default: str = "", required: bool = False) -> str:
        if default:
            raw = input(f"  {Fore.WHITE}{prompt} [{Fore.GREEN}{default}{Fore.WHITE}]: {Style.RESET_ALL}").strip()
        else:
            raw = input(f"  {Fore.WHITE}{prompt}: {Style.RESET_ALL}").strip()

        if not raw and default:
            return default
        if not raw and required:
            error(f"{prompt} boş olamaz!")
            return self._ask_text(prompt, default, required)
        return raw

    def collect_product_info(self) -> dict:
        print(f"\n{Fore.CYAN}{Style.BRIGHT}")
        print("╔══════════════════════════════════════════════════════════════╗")
        print("║          📝  ÜRÜN BİLGİLERİ GİRİŞ SİHİRBAZI  📝          ║")
        print("╚══════════════════════════════════════════════════════════════╝")
        print(Style.RESET_ALL)

        defaults = self.DEFAULT_PRODUCT_INFO

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}📦 TEMEL BİLGİLER{Style.RESET_ALL}")

        title = self._ask_text("Ürün Başlığı (örn: Nike Air Force 1 Beyaz)", required=True)
        description = self._ask_text("Açıklama", required=True)
        price = self._ask_text("Fiyat (TL)", required=True)

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}🏷️  ÜRÜN DURUMU{Style.RESET_ALL}")

        condition = self._ask_choice(
            "Kullanım Durumu:",
            self.CONDITION_OPTIONS,
            default=defaults["condition"],
        )

        defect = self._ask_choice(
            "Defo (Kusur) Durumu:",
            self.DEFECT_OPTIONS,
            default=defaults["defect"],
        )

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}📂 KATEGORİ BİLGİLERİ{Style.RESET_ALL}")

        category = self._ask_text("Ana Kategori (örn: Ayakkabı, Giyim, Aksesuar)",
                                   default=defaults["category"], required=True)
        subcategory = self._ask_text("Alt Kategori (örn: Spor Ayakkabı, Tişört)",
                                      default=defaults["subcategory"], required=True)
        sub_subcategory = self._ask_text("Alt-Alt Kategori (örn: Sneaker, Koşu)",
                                          default=defaults["sub_subcategory"])

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}⚙️  ÜRÜN ÖZELLİKLERİ{Style.RESET_ALL}")

        gender = self._ask_choice(
            "Cinsiyet:",
            self.GENDER_OPTIONS,
            default=defaults["gender"],
        )

        brand = self._ask_text("Marka (örn: Nike, Adidas, Puma)",
                                default=defaults["brand"], required=True)

        color = self._ask_text("Renk (örn: Beyaz, Siyah, Kırmızı)",
                                default=defaults["color"], required=True)

        material = self._ask_text(
            "Materyal (boş bırakırsanız 'Devam' ile atlanır)",
            default=defaults["material"],
        )

        cargo_size = self._ask_choice(
            "Kargo Boyutu:",
            self.CARGO_SIZE_OPTIONS,
            default=defaults["cargo_size"],
        )

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}📏 BEDEN (NUMARA) LİSTESİ{Style.RESET_ALL}")

        sizes_input = self._ask_text("Yayınlanacak numaraları virgülle ayırarak girin (örn: 36, 37.5, 41)", required=True)
        sizes = [s.strip() for s in sizes_input.split(",")]

        divider()
        print(f"  {Fore.MAGENTA}{Style.BRIGHT}📸 MEDYA AYARLARI{Style.RESET_ALL}")
        photo_count = int(self._ask_text("Telefondan Seçilecek Foto Sayısı", default="5"))
        has_video = self._ask_choice("Video yüklenecek mi?", ["Hayır", "Evet"], default="Hayır") == "Evet"

        product_info = {
            "title": title,
            "description": description,
            "price": price,
            "condition": condition,
            "defect": defect,
            "category": category,
            "subcategory": subcategory,
            "sub_subcategory": sub_subcategory,
            "gender": gender,
            "brand": brand,
            "color": color,
            "material": material,
            "cargo_size": cargo_size,
            "sizes": sizes,
            "photo_count": photo_count,
            "has_video": has_video,
        }

        self._show_product_summary(product_info)

        return product_info

    def load_product_info_from_json(self, json_data: dict) -> dict:
        defaults = self.DEFAULT_PRODUCT_INFO

        def _clean_text(val):
            if not isinstance(val, str):
                val = str(val)
            return re.sub(r'\s+', ' ', val).strip()

        # photo_count ve has_video'yu photo_paths ve video_path'den türet
        photo_paths = json_data.get("photo_paths", [])
        video_path = json_data.get("video_path", "")
        photo_count = json_data.get("photo_count", len(photo_paths) if photo_paths else 5)
        has_video = json_data.get("has_video", bool(video_path))

        product_info = {
            "title": _clean_text(json_data.get("title", "")),
            "description": _clean_text(json_data.get("description", "")),
            "price": _clean_text(json_data.get("price", "")),
            "condition": _clean_text(json_data.get("condition", defaults["condition"])),
            "defect": _clean_text(json_data.get("defect", defaults["defect"])),
            "category": _clean_text(json_data.get("category", defaults["category"])),
            "subcategory": _clean_text(json_data.get("subcategory", defaults["subcategory"])),
            "sub_subcategory": _clean_text(json_data.get("sub_subcategory", defaults["sub_subcategory"])),
            "gender": _clean_text(json_data.get("gender", defaults["gender"])),
            "brand": _clean_text(json_data.get("brand", defaults["brand"])),
            "color": _clean_text(json_data.get("color", defaults["color"])),
            "material": _clean_text(json_data.get("material", defaults["material"])),
            "cargo_size": _clean_text(json_data.get("cargo_size", defaults["cargo_size"])),
            "sizes": json_data.get("sizes", []),
            "photo_count": photo_count,
            "has_video": has_video,
            "photo_paths": photo_paths,
            "video_path": video_path,
        }

        self._show_product_summary(product_info)

        return product_info

    def _show_product_summary(self, pi: dict):
        divider()
        print(f"\n  {Fore.CYAN}{Style.BRIGHT}📋 ÜRÜN BİLGİ ÖZETİ{Style.RESET_ALL}\n")
        print(f"    {Fore.WHITE}Başlık:          {Fore.GREEN}{pi['title']}")
        print(f"    {Fore.WHITE}Bedenler:        {Fore.GREEN}{', '.join(map(str, pi.get('sizes', [])))}")
        print(f"    {Fore.WHITE}Fotoğraf Sayısı: {Fore.GREEN}{pi.get('photo_count', 5)}")
        print(f"    {Fore.WHITE}Video:           {Fore.GREEN}{'Var' if pi.get('has_video') else 'Yok'}")
        print(f"{Style.RESET_ALL}\n")

    def _apply_product_info(self, product_info: dict):
        self.product_info = product_info

    def dismiss_popups(self):
        popup_dismiss_texts = [
            "Tamam", "Kapat", "İptal", "Hayır", "Anladım",
            "Daha Sonra", "Geç", "Vazgeç", "Reddet",
            "İZİN VER", "KABUL ET", "ALLOW", "DENY",
            "Got it", "Skip", "Close", "Not now", "No thanks",
        ]
        popup_dismiss_ids = [
            "com.dolap:id/btn_close",
            "com.dolap:id/iv_close",
            "com.dolap:id/btn_dismiss",
            "android:id/button1",
            "android:id/button2",
            "com.android.vending:id/0_resource_name_obfuscated",
        ]

        dismissed = False
        try:
            xml = self.device.dump_hierarchy()
            for rid in popup_dismiss_ids:
                if rid in xml:
                    try:
                        el = self.device(resourceId=rid)
                        if el.exists(timeout=0.2):
                            el.click()
                            dismissed = True
                            time.sleep(0.2)
                    except Exception:
                        pass
            if not dismissed:
                for text in popup_dismiss_texts:
                    if f'text="{text}"' in xml or f'content-desc="{text}"' in xml:
                        try:
                            el = self.device(text=text)
                            if not el.exists(timeout=0.2):
                                el = self.device(description=text)
                            if el.exists(timeout=0.2):
                                el.click()
                                dismissed = True
                                time.sleep(0.2)
                                break
                        except Exception:
                            pass
        except Exception as e:
            logger.debug(f"Popup kontrolü sırasında hata: {e}")
        return dismissed

    def save_state(self, sizes: list, title: str, description: str,
                   price: str, photo_count: int):
        state = {
            "title": title,
            "description": description,
            "price": price,
            "sizes": sizes,
            "photo_count": photo_count,
            "completed": self.results["success"],
            "failed": self.results["failed"],
            "timestamp": datetime.now().isoformat(),
        }
        with open(self.STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

    def load_state(self) -> Optional[dict]:
        if not self.STATE_FILE.exists():
            return None
        try:
            with open(self.STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def clear_state(self):
        if self.STATE_FILE.exists():
            self.STATE_FILE.unlink()

    def connect_device(self) -> bool:
        step("Telefon bağlantısı kontrol ediliyor...")

        if not self.adb.check_connection():
            error("Telefon bulunamadı!")
            return False

        device_info = self.adb.get_device_info()
        success(f"Telefon bağlı: {device_info.get('model', 'Bilinmeyen')}")

        step("uiautomator2 bağlantısı kuruluyor...")
        try:
            self.device = u2.connect()
            self.finder = ElementFinder(self.device, self.config)
            self.photo_manager = PhotoManager(self.adb, self.device, self.config)
            success("uiautomator2 bağlantısı başarılı")
            return True
        except Exception as e:
            error(f"uiautomator2 bağlantı hatası: {e}")
            return False

    def launch_dolap(self) -> bool:
        package = self.config.dolap_package
        activity = self.config.dolap_activity
        
        step("Dolap uygulaması sıfırlanıyor (force stop)...")
        self.adb.force_stop_app(package)
        time.sleep(0.2)
        
        step("Dolap uygulaması açılıyor...")
        self.adb.launch_app(package, activity)
        time.sleep(self.config.timeout.get("app_launch", 5))

        try:
            current = self.device.app_current()
            if package in current.get("package", ""):
                success("Dolap uygulaması açıldı")
                return True
        except Exception:
            pass
        return True

    def navigate_to_sell(self) -> bool:
        step("Satış ekranına gidiliyor...")
        retry = self.config.retry_config
        for attempt in range(retry.get("max_attempts", 3)):
            if self.finder.find_and_click("sell_button"):
                time.sleep(0.2)
                urun_ekle = self.device(text="Ürün Ekle")
                if not urun_ekle.exists:
                    urun_ekle = self.device(textContains="Ürün Ekle")
                if urun_ekle.exists:
                    urun_ekle.click()
                else:
                    self.device.click(540, 1960)
                time.sleep(self.config.timeout.get("page_load", 3))
                return True
            time.sleep(retry.get("delay_between", 2))
        return False

    def _select_category_item(self, text: str, label: str) -> bool:
        pattern_exact = f"(?iu)^{re.escape(text)}$"
        pattern_contains = f"(?iu).*{re.escape(text)}.*"
        
        el = self.device(resourceId="com.dolap.android:id/titleTextView", textMatches=pattern_exact)
        if not el.exists:
            el = self.device(textMatches=pattern_contains)
        if not el.exists:
            for _ in range(3):
                self.device.swipe(500, 1600, 500, 600, steps=30)
                time.sleep(0.2)
                el = self.device(resourceId="com.dolap.android:id/titleTextView", textMatches=pattern_exact)
                if not el.exists:
                    el = self.device(textMatches=pattern_contains)
                if el.exists:
                    break
        if not el.exists:
            return False
        el.click()
        time.sleep(0.2)
        return True

    def _skip_extra_screens_until(self, condition_func, max_attempts=4):
        for _ in range(max_attempts):
            found = False
            for _ in range(35):
                if condition_func():
                    found = True
                    break
                time.sleep(0.1)
            if found:
                return True
            devam_el = self.device(resourceId="com.dolap.android:id/textViewStepAction", textMatches="(?iu)^devam$")
            if not devam_el.exists:
                devam_el = self.device(resourceId="com.dolap.android:id/textViewAction", textMatches="(?iu)^devam$")
            if not devam_el.exists:
                devam_el = self.device(textMatches="(?iu)^devam$")
            if devam_el.exists:
                devam_el.click()
                time.sleep(0.2)
                continue
            first_opt = self.device(resourceId="com.dolap.android:id/attributeOptionNameTextView")
            if not first_opt.exists:
                first_opt = self.device(resourceId="com.dolap.android:id/titleTextView")
            if first_opt.exists:
                first_opt.click()
                time.sleep(0.2)
            else:
                break
        return condition_func()

    def fill_category_and_details(self, size: int) -> bool:
        step("Kategori ve Özellik Seçimi sihirbazı başlatılıyor...")
        pi = self.product_info
        for _ in range(2):
            self.device.swipe(500, 1600, 500, 600, steps=30)
            time.sleep(0.2)
        cat_el = self.device(text="Kategori")
        if not cat_el.exists:
            return False
        cat_el.click()
        time.sleep(0.2)
        if not self._select_category_item(pi["category"], "Kategori"):
            return False
        if not self._select_category_item(pi["subcategory"], "Alt Kategori"):
            return False
        if pi.get("sub_subcategory") and pi["sub_subcategory"].strip():
            if not self._select_category_item(pi["sub_subcategory"], "Alt-Alt Kategori"):
                return False
        gender_text = pi["gender"]
        pattern_contains = f"(?iu).*{re.escape(gender_text)}.*"
        def check_gender():
            return self.device(textMatches=pattern_contains).exists or self.device(textMatches="(?iu)^unisex$").exists
        self._skip_extra_screens_until(check_gender, max_attempts=2)
        
        gender_el = self.device(resourceId="com.dolap.android:id/attributeOptionNameTextView", text=gender_text)
        if not gender_el.exists:
            gender_el = self.device(textMatches=pattern_contains)
        if gender_el.exists:
            gender_el.click()
        else:
            first_gender = self.device(resourceId="com.dolap.android:id/attributeOptionNameTextView")
            if first_gender.exists:
                first_gender.click()
        time.sleep(0.2)
        devam_el = self.device(resourceId="com.dolap.android:id/textViewAction", text="Devam")
        if not devam_el.exists:
            devam_el = self.device(text="Devam")
        if devam_el.exists:
            devam_el.click()
        else:
            self.device.click(976, 157)
        time.sleep(0.2)
        brand_text = pi["brand"]
        def check_brand():
            return self.device(resourceId="com.dolap.android:id/editTextSearch").exists
        self._skip_extra_screens_until(check_brand)
        search_box = self.device(resourceId="com.dolap.android:id/editTextSearch")
        if search_box.exists:
            search_box.click()
            time.sleep(0.2)
            search_box.set_text(brand_text)
            brand_el = self.device(resourceId="com.dolap.android:id/textViewTitle", text=brand_text)
            if brand_el.wait(timeout=5.0):
                brand_el.click()
            else:
                fallback_brand = self.device(resourceId="com.dolap.android:id/textViewTitle")
                if fallback_brand.wait(timeout=2.0):
                    fallback_brand.click()
                else:
                    return False
        time.sleep(0.2)
        size_str = str(size)
        def check_size():
            return self.device(resourceId="com.dolap.android:id/titleTextView").exists or self.device(text=size_str).exists
        self._skip_extra_screens_until(check_size)
        size_found = False
        for _ in range(4):
            size_el = self.device(resourceId="com.dolap.android:id/titleTextView", text=size_str)
            if size_el.exists:
                size_el.click()
                size_found = True
                break
            self.device.swipe(500, 1600, 500, 600, steps=30)
            time.sleep(0.2)
        if not size_found:
            return False
        time.sleep(0.2)
        color_text = pi["color"]
        pattern_contains = f"(?iu).*{re.escape(color_text)}.*"
        def check_color():
            return self.device(resourceId="com.dolap.android:id/colorNameTextView").exists or self.device(textMatches=pattern_contains).exists
        self._skip_extra_screens_until(check_color)
        color_el = self.device(resourceId="com.dolap.android:id/colorNameTextView", text=color_text)
        if not color_el.exists:
            color_el = self.device(textMatches=pattern_contains)
        if color_el.exists:
            color_el.click()
        else:
            return False
        time.sleep(0.2)
        cargo_text = pi.get("cargo_size", "Küçük").strip().capitalize()
        if "Orta" in cargo_text: cargo_text = "Orta"
        elif "Büyük" in cargo_text: cargo_text = "Büyük"
        else: cargo_text = "Küçük"
        def check_cargo():
            return self.device(textMatches="(?iu).*(küçük|orta|büyük).*").exists
        self._skip_extra_screens_until(check_cargo)
        cargo_texts = [f"{cargo_text} Paket", cargo_text]
        for ct in cargo_texts:
            cargo_el = self.device(textMatches=f"(?iu)^{re.escape(ct)}.*")
            if cargo_el.exists:
                cargo_el.click()
                break
        time.sleep(0.3)

        # Kargo seçimi sonrası "İlerle" veya "Devam" butonuna bas
        devam_el = self.device(text="İlerle")
        if not devam_el.exists:
            devam_el = self.device(text="Devam")
        if not devam_el.exists:
            devam_el = self.device(textMatches="(?iu)^(devam|ilerle)$")
        if not devam_el.exists:
            devam_el = self.device(textContains="İlerle")
        if not devam_el.exists:
            devam_el = self.device(resourceId="com.dolap.android:id/textViewAction")
        
        if devam_el.exists:
            devam_el.click()
            time.sleep(0.3)
        return True

    def fill_title(self, title: str) -> bool:
        if self.finder.find_and_type("title_field", title):
            time.sleep(0.8)
            self.device.press("back")
            return True
        return False

    def fill_description(self, description: str) -> bool:
        if self.finder.find_and_type("description_field", description):
            time.sleep(0.8)
            self.device.press("back")
            return True
        return False

    def fill_condition(self) -> bool:
        pi = self.product_info
        cond_info = {"Yeni": "Yeni", "Az Kullanılmış": "Az Kullanılmış", "Kullanılmış": "Kullanılmış"}
        cond_el = self.device(text=pi.get("condition", "Yeni"))
        if cond_el.exists: cond_el.click()
        
        defect = pi.get("defect", "Yok")
        defect_el = self.device(text=defect)
        if defect_el.exists: defect_el.click()
        return True

    def fill_price(self, price: str) -> bool:
        price_clean = price.replace(".", "").replace(",", "").strip()
        price_el = self.device(resourceId="com.dolap.android:id/editTextSalePriceValue")
        if price_el.exists:
            price_el.click()
            for _ in range(8): self.device.press("del")
            price_el.set_text(price_clean)
            self.device.press("back")
            return True
        return False

    def publish_listing(self) -> bool:
        for _ in range(3):
            self.device.swipe(500, 1600, 500, 600, steps=30)
            time.sleep(0.2)
        publish_btn = self.device(resourceId="com.dolap.android:id/sendToApprovalButton")
        if not publish_btn.exists: publish_btn = self.device(text="Onaya Gönder")
        if publish_btn.exists:
            publish_btn.click()
            time.sleep(5)
            yeni_urun_btn = self.device(textContains="Yeni Ürün Ekle")
            if yeni_urun_btn.exists: yeni_urun_btn.click()
            return True
        return False

    def create_single_listing(self, title, description, price, size, photo_count: int, is_first=True, has_video=False):
        divider()
        print(f"\n  {Fore.CYAN}{Style.BRIGHT}📦 İlan: {title} - {size} Numara{Style.RESET_ALL}\n")

        if is_first:
            self.launch_dolap()
            self.dismiss_popups()
            if not self.navigate_to_sell():
                error("Satış ekranına gidilemedi!")
                return False
            self.dismiss_popups()

        # Dolap uygulama akışı: önce Video, sonra Fotoğraf
        # Video her ilan için yüklenmeli.
        if has_video:
            if not self.photo_manager.upload_video():
                error("Video yükleme başarısız!")
                return False

        if not self.photo_manager.select_photos_from_gallery(photo_count):
            error("Fotoğraflar seçilemedi!")
            return False
            
        if not self.fill_title(title):
            error("Başlık doldurulamadı!")
            return False
            
        if not self.fill_description(description):
            error("Açıklama doldurulamadı!")
            return False
            
        self.fill_condition()
        
        if not self.fill_category_and_details(size):
            error("Kategori ve Özellikler doldurulamadı!")
            return False
            
        if not self.fill_price(price):
            error("Fiyat doldurulamadı!")
            return False
            
        if not self.publish_listing():
            error("İlan onaya gönderilemedi!")
            return False
            
        return True

    def run(self):
        banner()
        
        auto_mode = "--auto" in sys.argv

        # ─── Cihaz Bağlantısı ───
        divider()
        if not self.connect_device():
            sys.exit(1)

        # ─── Ürün Bilgileri (JSON veya İnteraktif) ───
        divider()

        # JSON dosyasını kontrol et (Argüman olarak verilmişse veya varsayılan ilan.json varsa)
        json_path = None
        if len(sys.argv) > 1 and sys.argv[1].endswith(".json"):
            json_path = Path(sys.argv[1])
        elif (SCRIPT_DIR / "ilan.json").exists():
            json_path = SCRIPT_DIR / "ilan.json"

        json_data = None
        if json_path:
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    json_data = json.load(f)
                success(f"İlan bilgileri JSON dosyasından yüklendi: {json_path.name}")
            except Exception as e:
                warning(f"JSON dosyası okunamadı ({json_path}): {e}")

        if json_data:
            # JSON'dan tüm ürün bilgilerini yükle
            product_info = self.load_product_info_from_json(json_data)
        else:
            # İnteraktif sihirbaz ile topla
            product_info = self.collect_product_info()

        # Ürün bilgilerini uygula
        self._apply_product_info(product_info)

        # Temel alanları çıkar
        title = product_info["title"]
        description = product_info["description"]
        price = product_info["price"]
        sizes_input = product_info.get("sizes", [])
        photo_count = product_info.get("photo_count", 5)
        has_video = product_info.get("has_video", False)

        # Doğrulama
        if not title or not description or not price or not sizes_input:
            error("Eksik alanlar var! Başlık, açıklama, fiyat ve numaralar zorunludur.")
            sys.exit(1)

        # Numara listesi oluştur
        sizes = []
        for s in sizes_input:
            try:
                val = float(s)
                sizes.append(int(val) if val.is_integer() else val)
            except ValueError:
                pass

        if not sizes:
            error("Numara listesi boş veya geçersiz!")
            sys.exit(1)

        # Benzersiz yap ve sırala
        sizes = sorted(list(set(sizes)))

        # ─── Kaldığı Yerden Devam (Resume) ───
        # Eğer ilan.json üzerinden (Arayüzden) gelmişse, kullanıcının seçtiği numaraları es geçme.
        # Sadece terminalden manuel başlatılmışsa resume (kaldığı yerden devam) sor.
        if not json_data:
            saved_state = self.load_state()
            if saved_state and saved_state.get("title") == title:
                completed_before = saved_state.get("completed", [])
                if completed_before:
                    if auto_mode:
                        resume = "e"
                    else:
                        resume = input(
                            f"\n  {Fore.YELLOW}Önceki oturumda {len(completed_before)} ilan tamamlanmış. "
                            f"Kaldığı yerden devam edilsin mi? (E/h): {Style.RESET_ALL}"
                        ).strip().lower()
                    if resume not in ("h", "hayır", "n", "no"):
                        self.results["success"] = completed_before
                        sizes = [s for s in sizes if s not in completed_before]
                        success(f"{len(completed_before)} ilan atlandı (zaten tamamlanmış)")
                        info(f"Kalan: {len(sizes)} ilan")

        # ─── Onay ───
        print(f"\n  {Fore.YELLOW}Toplam {len(sizes)} ilan oluşturulacak: {', '.join(map(str, sizes))}{Style.RESET_ALL}")
        if auto_mode:
            confirm = "e"
        else:
            confirm = input(f"\n  {Fore.WHITE}Devam etmek istiyor musunuz? (E/h): {Style.RESET_ALL}").strip().lower()
            
        if confirm in ("h", "hayır", "n", "no"):
            info("İşlem iptal edildi.")
            sys.exit(0)

        # İlk tüm numara listesini kaydet (resume için)
        all_sizes = list(self.results["success"]) + sizes

        # ─── Medyayı Telefona Kopyala ───
        photo_paths_pc = product_info.get("photo_paths", [])
        video_path_pc = product_info.get("video_path", "")
        remote_dir = self.config.get("phone_photo_dir", "/sdcard/DCIM/DolapOtomasyon")

        if photo_paths_pc or video_path_pc:
            step("Medya dosyaları telefona kopyalanıyor...")
            self.adb.create_remote_dir(remote_dir)

            for i, local_path in enumerate(photo_paths_pc):
                local_path = try_fix_encoding_glitch(local_path)
                if not os.path.exists(local_path):
                    warning(f"Fotoğraf bulunamadı, atlanıyor: {local_path}")
                    continue
                remote_path = f"{remote_dir}/photo_{i+1}.jpg"
                if self.adb.push_file(local_path, remote_path):
                    self.adb.refresh_media(remote_path)
                    info(f"Fotoğraf {i+1}/{len(photo_paths_pc)} kopyalandı")
                else:
                    warning(f"Fotoğraf kopyalanamadı: {local_path}")

            if video_path_pc:
                video_path_pc = try_fix_encoding_glitch(video_path_pc)
                if os.path.exists(video_path_pc):
                    ext = os.path.splitext(video_path_pc)[1] or ".mp4"
                    remote_video = f"{remote_dir}/video{ext}"
                    if self.adb.push_file(video_path_pc, remote_video):
                        self.adb.refresh_media(remote_video)
                        success("Video telefona kopyalandı")
                    else:
                        warning("Video kopyalanamadı")
                else:
                    warning(f"Video dosyası bulunamadı: {video_path_pc}")

            # Galeri güncellemesi için kısa bekleme
            time.sleep(2)
            success("Medya dosyaları telefona aktarıldı")

        divider()

        # ─── İlan Oluşturma Döngüsü ───
        divider()
        print(f"\n  {Fore.CYAN}{Style.BRIGHT}🚀 İlan Oluşturma Başlıyor{Style.RESET_ALL}\n")

        progress = tqdm(
            total=len(sizes),
            desc=f"  {Fore.GREEN}İlanlar",
            bar_format="  {l_bar}{bar:30}{r_bar}",
            ncols=70,
            colour="green",
        )

        needs_full_start = True
        idx = 0
        max_retries = 3
        retry_counts = {s: 0 for s in sizes}
        
        while idx < len(sizes):
            size = sizes[idx]
            progress.set_postfix_str(f"Numara: {size}")

            try:
                result = self.create_single_listing(
                    title=title,
                    description=description,
                    price=price,
                    size=size,
                    photo_count=photo_count,
                    is_first=needs_full_start,
                    has_video=has_video
                )

                if result:
                    self.results["success"].append(size)
                    success(f"✓ {size} numarası yayınlandı")
                    needs_full_start = False # Başarılı olduysa direkt devam et
                    idx += 1
                    progress.update(1)
                else:
                    retry_counts[size] += 1
                    if retry_counts[size] < max_retries:
                        warning(f"✗ {size} numarası yayınlanamadı - tekrar deneniyor ({retry_counts[size]}/{max_retries})")
                        needs_full_start = True # Hata aldıysak uygulamayı baştan açsın
                    else:
                        self.results["failed"].append(size)
                        error(f"✗ {size} numarası {max_retries} denemeye rağmen yayınlanamadı - atlanıyor")
                        needs_full_start = True
                        idx += 1
                        progress.update(1)

            except KeyboardInterrupt:
                warning("\nKullanıcı tarafından durduruldu!")
                self.results["skipped"].extend(
                    [s for s in sizes if s not in self.results["success"] and s not in self.results["failed"]]
                )
                # Durumu kaydet (resume için)
                self.save_state(all_sizes, title, description, price, photo_count)
                info("Durum kaydedildi. Scripti tekrar çalıştırarak kaldığınız yerden devam edebilirsiniz.")
                break

            except Exception as e:
                error(f"✗ {size} numarası - beklenmeyen hata: {e}")
                logger.exception(f"Numara {size} - beklenmeyen hata")
                retry_counts[size] += 1
                if retry_counts[size] < max_retries:
                    warning(f"Beklenmeyen hata - tekrar deneniyor ({retry_counts[size]}/{max_retries})")
                    needs_full_start = True
                else:
                    self.results["failed"].append(size)
                    error(f"✗ {size} numarası atlanıyor (Çok fazla hata)")
                    needs_full_start = True
                    idx += 1
                    progress.update(1)

            # Her iterasyonda durumu kaydet
            self.save_state(all_sizes, title, description, price, photo_count)

        # ─── Özet Rapor ───
        total_count = len(self.results["success"]) + len(self.results["failed"]) + len(self.results["skipped"])
        self._print_summary(total_count)

        # Tüm ilanlar başarılıysa state dosyasını temizle
        if not self.results["failed"] and not self.results["skipped"]:
            self.clear_state()

        # ─── Temizlik ───
        if auto_mode:
            cleanup = "e"
        else:
            cleanup = input(f"\n  {Fore.WHITE}Telefondaki geçici fotoğraflar silinsin mi? (E/h): {Style.RESET_ALL}").strip().lower()
            
        if cleanup not in ("h", "hayır", "n", "no"):
            self.photo_manager.cleanup_remote_photos()

        print(f"\n  {Fore.CYAN}Log dosyası: {log_filename}{Style.RESET_ALL}\n")

    def _print_summary(self, total: int):
        """Sonuç özetini yazdır."""
        divider()
        print(f"\n  {Fore.CYAN}{Style.BRIGHT}📊 SONUÇ ÖZETİ{Style.RESET_ALL}\n")

        success_count = len(self.results["success"])
        failed_count = len(self.results["failed"])
        skipped_count = len(self.results["skipped"])

        # Başarı oranı
        if total > 0:
            rate = (success_count / total) * 100
        else:
            rate = 0

        if rate == 100:
            color = Fore.GREEN
            emoji = "🎉"
        elif rate >= 50:
            color = Fore.YELLOW
            emoji = "⚠️"
        else:
            color = Fore.RED
            emoji = "❌"

        print(f"  {color}{Style.BRIGHT}{emoji} {success_count}/{total} ilan başarıyla oluşturuldu ({rate:.0f}%){Style.RESET_ALL}")

        if self.results["success"]:
            print(f"\n    {Fore.GREEN}✓ Başarılı: {', '.join(map(str, self.results['success']))}")

        if self.results["failed"]:
            print(f"    {Fore.RED}✗ Başarısız: {', '.join(map(str, self.results['failed']))}")

        if self.results["skipped"]:
            print(f"    {Fore.YELLOW}⏭ Atlanan:   {', '.join(map(str, self.results['skipped']))}")

        print()
        divider()


# ═══════════════════════════════════════════════════════════════
#  BAŞLANGIÇ NOKTASI
# ═══════════════════════════════════════════════════════════════

def check_dependencies():
    """Gerekli bağımlılıkları kontrol et."""
    missing = []
    try:
        import uiautomator2  # noqa: F401
    except ImportError:
        missing.append("uiautomator2")
    try:
        import colorama  # noqa: F401
    except ImportError:
        missing.append("colorama")
    try:
        import tqdm as _tqdm  # noqa: F401
    except ImportError:
        missing.append("tqdm")

    if missing:
        print(f"\nEksik paketler: {', '.join(missing)}")
        print(f"Kurmak için: pip install {' '.join(missing)}\n")
        sys.exit(1)


def check_adb():
    """ADB'nin yüklü olduğunu kontrol et."""
    try:
        result = subprocess.run(
            ["adb", "version"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            version = result.stdout.split("\n")[0]
            success(f"ADB bulundu: {version}")
            return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    error("ADB bulunamadı!")
    print(f"    {Fore.YELLOW}İndirme: https://developer.android.com/tools/releases/platform-tools")
    print(f"    PATH'e eklemeyi unutmayın.{Style.RESET_ALL}")
    return False


def main():
    """Ana giriş noktası."""
    try:
        check_dependencies()

        if not check_adb():
            sys.exit(1)

        automation = DolapAutomation()
        automation.run()

    except KeyboardInterrupt:
        print(f"\n\n  {Fore.YELLOW}İşlem kullanıcı tarafından durduruldu.{Style.RESET_ALL}\n")
        sys.exit(0)

    except Exception as e:
        print(f"\n  {Fore.RED}Kritik hata: {e}{Style.RESET_ALL}")
        logger.exception("Kritik hata")
        sys.exit(1)


if __name__ == "__main__":
    main()
