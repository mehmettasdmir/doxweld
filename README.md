# Doxweld

Tamamen çevrimdışı (offline) çalışan, reklamsız ve MIT lisanslı modern Windows masaüstü PDF stüdyosu. **5 kategoride 36 PDF aracını** tek bir uygulamada birleştirir; dosyalarınız hiçbir koşulda cihaz dışına çıkmaz.

## Öne Çıkan Özellikler

- **36 PDF Aracı (33'ü ek kurulumsuz hazır):**
  - **Office'ten PDF'ye:** Word, Excel, PowerPoint, OpenOffice, Publisher, iWork
  - **Diğerleri PDF'ye:** HTML, Görsel, AutoCAD (DXF/DWG), eBooks (EPUB), DICOM, EPS
  - **PDF'den Dönüştürün:** Word, Excel, PowerPoint, JPG, PNG, PDF Görüntülerini Çıkarın (ZIP), PDF/A
  - **Düzen ve Güvenlik:** Birleştir, Böl, **Sayfaları Düzenle** (sürükle-bırak önizleme), Koru (AES-256), Kilidini Aç, **Görsel Sansürle** (fareyle kutu çizme), **PDF'yi İmzala** (çizim / PNG), **Metadata Temizle**
  - **PDF Araçları:** Genel Dönüştürücü, Sıkıştır, Sayfaları Sil, Döndür, Düzleştir, Onar, Yazdırmaya Hazır PDF, **Filigran Ekle**, **Sayfa Numarası Ekle**
- **Masaüstü Stüdyo Deneyimi:** **Dark Studio** ve **Daylight Paper** çift tema, **Türkçe / İngilizce (`TR` / `EN`)** arayüz, Kategori Matrisi ve Detaylı Kart görünümleri, akıllı dosya sürükle-bırak ve uyumlu araçlara otomatik dosya aktarımı.
- **3 Katmanlı Office Motoru:** `LibreOffice → MS Office COM → Gelişmiş Yerleşik Python` (gömülü görseller, renkler, tablolar, listeler ve gerçek slayt oran/koordinat yerleşimi).
- **Windows Entegrasyonu:** Kurulum sihirbazında isteğe bağlı sağ tık *"Doxweld ile Aç"* menüsü (`HKCU`, yönetici izni gerektirmez).
- **Gizlilik Dostu Güncelleme:** Varsayılan olarak internete bağlanmaz. İsteğe bağlı olarak GitHub Releases üzerinden `SHA256SUMS.txt` doğrulamalı uygulama içi güncelleme sunar.

## Kurulum (Windows x64)

### Kurulum Sihirbazı (Önerilen)
1. **Releases** sayfasından `Doxweld-Setup-1.0.0.exe` (`~52 MB`) dosyasını indirin.
2. Türkçe veya İngilizce kurulum dilini seçin; isterseniz **Ghostscript**, **LibreOffice** veya **sağ tık menüsü** seçeneklerini işaretleyebilirsiniz.
3. Uygulama `%LOCALAPPDATA%\Programs\Doxweld` klasörüne kurulur ve hızlıca açılır.

### Taşınabilir Sürüm
1. `Doxweld-Windows-x64.zip` arşivini indirin.
2. İçindeki `Doxweld.exe` dosyasını çıkarıp doğrudan çalıştırın.

### İsteğe Bağlı Sistem Araçları
**36 aracın 33'ü** ek kurulum olmadan çalışır. Aşağıdaki araçlar yüklendiğinde Doxweld bunları otomatik algılar:
- **LibreOffice:** Publisher (`.pub`), iWork (`.pages`/`.numbers`/`.key`), AutoCAD `.dwg` ve eski ikili (`.doc`, `.xls`, `.ppt`) dönüşümleri için.
- **Ghostscript:** EPS → PDF ve gelişmiş PDF/A, sıkıştırma, onarım ve CMYK baskı profilleri için.

## Geliştirici Kurulumu

### Gereksinimler
- Python 3.11+ (3.13 ile doğrulandı)
- Node.js 20+
- Inno Setup 6 (isteğe bağlı, kurulum sihirbazı üretimi için)

### Kaynak Koddan Çalıştırma ve Test
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend install
npm.cmd --prefix frontend run build
backend\.venv\Scripts\python.exe start.py
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Paketleme (Kurulum Sihirbazı + Taşınabilir ZIP)
```powershell
backend\.venv\Scripts\python.exe -m pip install pyinstaller
backend\.venv\Scripts\python.exe build_app.py --mode onedir
backend\.venv\Scripts\python.exe build_app.py --mode all --repo mehmettasdmir/doxweld
```
Çıktılar `dist\` klasöründe oluşturulur: `Doxweld-Setup-1.0.0.exe`, `Doxweld-Windows-x64.zip`, `SHA256SUMS.txt`.

## GitHub Release Yayınlama

`v*` formatında bir etiket gönderildiğinde GitHub Actions otomatik olarak testleri çalıştırır ve kurulum sihirbazı, taşınabilir ZIP ve `SHA256SUMS.txt` dosyalarını Releases sayfasına yükler:

```powershell
git tag v1.0.0
git push origin main --tags
```

## Lisans

[MIT](LICENSE)
