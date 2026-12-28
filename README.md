# Doxweld

**Türkçe** | [English](README.en.md)

Windows için çevrimdışı çalışan, reklamsız masaüstü PDF stüdyosu. **5 kategoride 40 PDF aracını** tek bir uygulamada birleştirir; **37 araç** ek bir program kurulumu gerektirmeden doğrudan çalışır.

![Doxweld Dark Studio](assets/screenshots/doxweld-dark.png)

![Doxweld Daylight Paper](assets/screenshots/doxweld-light.png)

## Özellikler ve Araçlar

| Kategori | Araçlar |
| :--- | :--- |
| **Office'ten PDF'ye (6)** | Word, Excel, PowerPoint, OpenOffice, Publisher *(sınırlı)*, iWork *(sınırlı)* |
| **Diğerleri PDF'ye (6)** | HTML, Görsel, AutoCAD (DXF / DWG *(sınırlı)*), eBooks (EPUB), DICOM, EPS |
| **PDF'den Dönüştürün (7)** | Word, Excel, PowerPoint, JPG, PNG, PDF Görüntülerini Çıkarın (ZIP), PDF/A |
| **Düzen ve Güvenlik (10)** | Birleştir, Böl, **Sayfaları Düzenle** (sürükle-bırak önizleme), Koru (AES-256), Kilidini Aç, **Görsel Sansürle**, **PDF'yi İmzala** (çizim / PNG), **Metadata Temizle**, **PDF Karşılaştır** (görsel & metin fark raporu), **Metin ve Form Doldur** |
| **PDF Araçları (11)** | Genel Dönüştürücü, Sıkıştır, Sayfaları Sil, Döndür, Düzleştir, Onar, Yazdırmaya Hazır PDF, **Filigran Ekle**, **Sayfa Numarası Ekle**, **OCR (Aranabilir PDF)**, **Toplu İşlem** (ZIP) |

- **Çift Tema & Çift Dil:** **Dark Studio** (koyu) ve **Daylight Paper** (açık) temaları, **TR / EN** arayüz.
- **Akıllı Dosya Akışı ve İşlem Zincirleme:** Ana ekrana bırakılan dosya uyumlu araçlara otomatik aktarılır; işlem bittiğinde tek tıkla **"Bu çıktıyla devam et"** ile sonraki araca geçilir veya **"Klasörde Göster"** ile Windows Gezgini'nde açılır.
- **Kısayollar & Windows Entegrasyonu:** `Ctrl+K` arama, `Ctrl+O` dosya seçme; kurulum sihirbazında isteğe bağlı PDF sağ tık menüsü (*Doxweld ile Aç*, *PDF'yi Sıkıştır*, *Word'e Dönüştür*, *OCR*) (`HKCU`, yönetici izni gerektirmez).

## Gizlilik ve Güvenlik

- **Yerel işleme:** Belgeler cihazınızdan hiçbir bulut sunucusuna yüklenmez; tüm dönüşümler yerel olarak yürütülür.
- **HTML → PDF güvenliği:** Dönüştürme öncesinde `<script>`, `<iframe>`, `<object>`, `<embed>`, `<applet>`, `<link>`, `<base>` ve `<meta http-equiv="refresh">` etiketleri; `onerror`/`onload`/`onclick` gibi tüm `on*` öznitelikleri; harici `http://` / `https://` / `//` / `file:///` adresleri, yerel dosya yolları, SVG harici referansları (`<image>`, `<use>`, `<feImage>`) ve CSS `@import` / harici `url(...)` ifadeleri temizlenir. Yalnızca belge içi `#id` bağlantıları ve satır içi `data:image/*;base64,...` görselleri korunur.
- **Gerçek kalıcı sansürleme (Görsel Sansürle):** Seçilen metin veya fareyle çizilen alanlar yalnızca siyah kutu ile örtülmez. PyMuPDF `apply_redactions(images=PDF_REDACT_IMAGE_PIXELS, graphics=PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED, text=PDF_REDACT_TEXT_REMOVE)` kullanılarak **altındaki metin, değen vektör çizgileri ve çakışan görsel pikselleri kalıcı olarak silinir**, ayrıca ilgili metadata ve içindekiler kayıtları temizlenir.
- **İsteğe bağlı güncelleme kontrolü:** Uygulama varsayılan olarak internete bağlanmaz. Yalnızca siz *"Güncellemeleri Kontrol Et"* düğmesine bastığınızda (veya açılış kontrolü ayarını kendiniz açtığınızda) GitHub Releases sürüm bilgisi sorgulanır ve indirilen kurulum dosyası `SHA256SUMS.txt` ile doğrulanır.

## Kurulum (Windows x64)

### Kurulum Sihirbazı (Önerilen)
1. [Releases sayfasından](https://github.com/mehmettasdmir/doxweld/releases/latest) `Doxweld-Setup-1.0.5.exe` (`~52 MB`) dosyasını indirin.
2. Türkçe veya İngilizce kurulum dilini seçin; isterseniz **Ghostscript**, **LibreOffice** veya **sağ tık menüsü** seçeneklerini işaretleyebilirsiniz.
3. Uygulama `%LOCALAPPDATA%\Programs\Doxweld` klasörüne kurulur ve kurulum bitince açılır.

### Taşınabilir Sürüm
1. [Releases sayfasından](https://github.com/mehmettasdmir/doxweld/releases/latest) `Doxweld-Windows-x64.zip` dosyasını indirin.
2. Bu ZIP arşivi `build_app.py --mode onefile` çıktısı olan **tek dosyalı `Doxweld.exe`** uygulamasını içerir; `Doxweld.exe` dosyasını arşivden çıkarıp doğrudan çalıştırabilirsiniz (kurulum gerektirmez).

### Windows SmartScreen ve SHA-256 Doğrulaması
Derlemeler henüz kod imzası ile imzalanmadığı için ilk çalıştırmada **Windows SmartScreen** *"Windows bilgisayarınızı korudu"* uyarısı gösterebilir. Dosyayı doğruladıktan sonra devam etmek için **Ek bilgi → Yine de çalıştır** seçeneğini kullanabilirsiniz.

İndirdiğiniz dosyanın bütünlüğünü `SHA256SUMS.txt` ile doğrulamak için PowerShell'de şu komutları çalıştırın:

```powershell
Get-FileHash .\Doxweld-Setup-1.0.5.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

`Get-FileHash` çıktısındaki SHA-256 değeri ile `SHA256SUMS.txt` içindeki aynı dosya adına ait değer **birebir aynı olmalıdır**; eşleşmiyorsa dosyayı çalıştırmayın.

### İsteğe Bağlı Sistem Araçları ve Sınırlı Format Notu
**40 aracın 37'si** ek kurulum olmadan doğrudan çalışır.

- **Çevrimdışı OCR:** Yerleşik **Windows OCR** dil paketlerini (`tr`, `en`) kullanır; yoksa sistemdeki **Tesseract OCR** yedek olarak devreye girer.

Office dönüştürmelerinde motor öncelik sırası şu şekildedir: **LibreOffice → MS Office COM → Gelişmiş Yerleşik Python**.

- **LibreOffice veya Microsoft Office:** Eski ikili **`.doc`, `.xls`, `.ppt`** dosyaları sistemde kurulu olan LibreOffice veya Microsoft Office ile dönüştürülebilir.
- **Yalnızca LibreOffice:** Publisher (`.pub`), iWork (`.pages`, `.numbers`, `.key`) ve AutoCAD `.dwg` dosyaları için LibreOffice gereklidir.
  > **Sınırlı destek:** `.dwg`, Publisher (`.pub`) ve iWork dönüşümleri tamamen LibreOffice'in içe aktarma desteğine bağlıdır; karmaşık katmanlı veya özel şablonlu dosyalarda mizanpaj kayıpları yaşanabilir. AutoCAD çizimleri için mümkünse **`.dxf`** formatını tercih edin.
- **Ghostscript:** EPS → PDF için zorunludur; PDF/A, sıkıştırma, onarım ve CMYK baskı profillerinde gelişmiş motor olarak kullanılır.

- **winget manifestleri:** `winget/manifests/m/mehmettasdmir/Doxweld/` altında sürüm manifestleri ve `scripts/update_winget_manifest.py` yardımcı betiği yer alır.

## Geliştirici Kurulumu

### Gereksinimler
- Python 3.11+ (3.13 ile doğrulandı)
- Node.js 20+
- Inno Setup 6 (isteğe bağlı, kurulum sihirbazı üretimi için)

### Kaynak Koddan Çalıştırma ve Test
```powershell
git clone https://github.com/mehmettasdmir/doxweld.git
cd doxweld
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend install
npm.cmd --prefix frontend run build
backend\.venv\Scripts\python.exe start.py
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Paketleme
```powershell
backend\.venv\Scripts\python.exe -m pip install pyinstaller
backend\.venv\Scripts\python.exe build_app.py --mode onedir
backend\.venv\Scripts\python.exe build_app.py --mode onefile
backend\.venv\Scripts\python.exe build_app.py --mode all --repo mehmettasdmir/doxweld
```
- `--mode onedir`: `dist\Doxweld\Doxweld.exe` klasör derlemesini (`_internal\` dahil), Inno Setup kuruluysa `dist\Doxweld-Setup-1.0.5.exe` kurucusunu ve `dist\SHA256SUMS.txt` dosyasını üretir.
- `--mode onefile`: Tek dosyalı taşınabilir `dist\Doxweld.exe` dosyasını, bunu içeren `dist\Doxweld-Windows-x64.zip` arşivini ve `dist\SHA256SUMS.txt` dosyasını üretir.
- `--mode all --repo mehmettasdmir/doxweld`: Hem kurulum sihirbazını (`onedir` + Inno Setup) hem de tek dosyalı taşınabilir ZIP paketini (`onefile`) üretir, birleşik `dist\SHA256SUMS.txt` yazar ve güncelleme repo bilgisini pakete gömer.

## GitHub Release Yayınlama

`v*` etiketi gönderildiğinde GitHub Actions otomatik olarak testleri çalıştırır ve kurulum sihirbazı, taşınabilir ZIP ve `SHA256SUMS.txt` dosyalarını Releases sayfasına yükler:

```powershell
git tag v1.0.5
git push origin main v1.0.5
```

## Lisans

Bu proje [GNU Affero General Public License v3.0 (AGPL-3.0)](LICENSE) ile lisanslanmıştır.
